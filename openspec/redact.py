"""Redact OpenSpec documents and OpenAPI subsets for partner/public profiles."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Literal

import yaml

from openspec.load import resolve_interface_path
from openspec.models import (
    Capability,
    GlossaryEntry,
    InterfaceRef,
    Nfr,
    OpenSpecDocument,
    Scenario,
)
from openspec.visibility import (
    allowed_visibilities_for_target,
    effective_scenario_visibility,
    visibility_or_internal,
)

RedactProfile = Literal["public", "partner"]


def _dump_yaml(data: Any) -> str:
    return yaml.safe_dump(
        data,
        default_flow_style=False,
        allow_unicode=True,
        sort_keys=False,
    )


def _filter_openapi_dict(spec: dict[str, Any], keep_operation_ids: set[str]) -> dict[str, Any]:
    paths = spec.get("paths")
    if not isinstance(paths, dict):
        return spec
    new_paths: dict[str, Any] = {}
    http_methods = frozenset(
        {"get", "put", "post", "delete", "options", "head", "patch", "trace"}
    )
    for pth, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        new_item: dict[str, Any] = {}
        kept_any = False
        for key, value in path_item.items():
            lk = key.lower()
            if lk in http_methods:
                if isinstance(value, dict):
                    oid = value.get("operationId")
                    if isinstance(oid, str) and oid in keep_operation_ids:
                        new_item[key] = value
                        kept_any = True
                continue
            if key == "parameters" or key.startswith("x-"):
                new_item[key] = value
        if kept_any:
            new_paths[pth] = new_item
    out = dict(spec)
    out["paths"] = new_paths
    return out


def redact_document(doc: OpenSpecDocument, profile: RedactProfile) -> OpenSpecDocument:
    """
    Return a new document containing only content allowed for the profile.
    - Drops decisions, empties product/technical context.
    - Keeps capabilities/scenarios whose effective visibility is allowed.
    - Filters glossary, NFRs, interfaces by visibility and by reference from kept scenarios.
    """
    allowed = allowed_visibilities_for_target("public" if profile == "public" else "partner")

    new_caps: list[Capability] = []
    for cap in doc.capabilities:
        kept_scens: list[Scenario] = []
        for scen in cap.scenarios:
            ev = effective_scenario_visibility(cap, scen)
            if ev in allowed:
                kept_scens.append(scen)
        if not kept_scens:
            continue
        new_caps.append(cap.model_copy(update={"scenarios": kept_scens}))

    used_iface_ids: set[str] = set()
    used_nfr_ids: set[str] = set()
    for cap in new_caps:
        for scen in cap.scenarios:
            if scen.trace and scen.trace.interface_id:
                used_iface_ids.add(scen.trace.interface_id)
        for ref in cap.nfr_refs:
            used_nfr_ids.add(ref.id)

    new_ifaces: list[InterfaceRef] = []
    for iface in doc.interfaces:
        iv = visibility_or_internal(iface.visibility)
        if iface.id not in used_iface_ids:
            continue
        if iv not in allowed:
            continue
        new_ifaces.append(iface)

    new_nfrs: list[Nfr] = [
        n
        for n in doc.nfrs
        if n.id in used_nfr_ids and visibility_or_internal(n.visibility) in allowed
    ]

    new_glossary: list[GlossaryEntry] = [
        g for g in doc.glossary if visibility_or_internal(g.visibility) in allowed
    ]

    # Strip nfr_refs on capabilities pointing to removed nfrs
    nfr_ok = {n.id for n in new_nfrs}
    fixed_caps: list[Capability] = []
    for cap in new_caps:
        refs = [r for r in cap.nfr_refs if r.id in nfr_ok]
        fixed_caps.append(cap.model_copy(update={"nfr_refs": refs}))

    return OpenSpecDocument(
        manifest=doc.manifest.model_copy(
            update={"summary": None} if profile == "public" else {}
        ),
        product=doc.product.model_copy(
            update={
                "goals": [],
                "non_goals": [],
                "personas": [],
                "success_metrics": [],
            }
        ),
        technical=doc.technical.model_copy(
            update={
                "stack": [],
                "deployment": None,
                "baselines": [],
                "data_residency": None,
            }
        ),
        glossary=new_glossary,
        decisions=[],
        interfaces=new_ifaces,
        capabilities=fixed_caps,
        nfrs=new_nfrs,
    )


def write_redacted_tree(
    spec_root: Path,
    doc: OpenSpecDocument,
    out_dir: Path,
    *,
    openapi_subset: bool = True,
) -> None:
    """Write a multi-file spec tree from a (possibly redacted) document."""
    spec_root = spec_root.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "manifest.yaml").write_text(
        _dump_yaml(doc.manifest.model_dump(mode="json", exclude_none=True)),
        encoding="utf-8",
    )

    ctx = {"product": doc.product.model_dump(mode="json", exclude_none=True)}
    ctx["technical"] = doc.technical.model_dump(mode="json", exclude_none=True)
    (out_dir / "context.yaml").write_text(_dump_yaml(ctx), encoding="utf-8")

    if doc.glossary:
        gloss = [g.model_dump(mode="json", exclude_none=True) for g in doc.glossary]
        (out_dir / "glossary.yaml").write_text(
            _dump_yaml({"glossary": gloss}),
            encoding="utf-8",
        )
    elif (out_dir / "glossary.yaml").exists():
        (out_dir / "glossary.yaml").unlink()

    if doc.decisions:
        (out_dir / "decisions.yaml").write_text(
            _dump_yaml(
                {"decisions": [d.model_dump(mode="json", exclude_none=True) for d in doc.decisions]}
            ),
            encoding="utf-8",
        )
    elif (out_dir / "decisions.yaml").exists():
        (out_dir / "decisions.yaml").unlink()

    if doc.interfaces:
        ifaces = [i.model_dump(mode="json", exclude_none=True) for i in doc.interfaces]
        (out_dir / "interfaces.yaml").write_text(
            _dump_yaml({"interfaces": ifaces}),
            encoding="utf-8",
        )
    elif (out_dir / "interfaces.yaml").exists():
        (out_dir / "interfaces.yaml").unlink()

    if doc.nfrs:
        (out_dir / "nfrs.yaml").write_text(
            _dump_yaml({"nfrs": [n.model_dump(mode="json", exclude_none=True) for n in doc.nfrs]}),
            encoding="utf-8",
        )
    elif (out_dir / "nfrs.yaml").exists():
        (out_dir / "nfrs.yaml").unlink()

    cap_dir = out_dir / "capabilities"
    cap_dir.mkdir(parents=True, exist_ok=True)
    for old in cap_dir.glob("*.yaml"):
        old.unlink()
    for cap in doc.capabilities:
        safe = f"{cap.id}.yaml"
        (cap_dir / safe).write_text(
            _dump_yaml(cap.model_dump(mode="json", exclude_none=True)),
            encoding="utf-8",
        )

    keep_ops: dict[str, set[str]] = {}
    for cap in doc.capabilities:
        for scen in cap.scenarios:
            if not scen.trace or not scen.trace.operation_id or not scen.trace.interface_id:
                continue
            iid = scen.trace.interface_id
            keep_ops.setdefault(iid, set()).add(scen.trace.operation_id)

    for iface in doc.interfaces:
        src = resolve_interface_path(spec_root, iface.path)
        rel = Path(iface.path)
        dest = out_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if iface.kind == "openapi" and openapi_subset and iface.id in keep_ops:
            raw = yaml.safe_load(src.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError(f"{src}: expected OpenAPI mapping")
            filtered = _filter_openapi_dict(raw, keep_ops[iface.id])
            dest.write_text(_dump_yaml(filtered), encoding="utf-8")
        else:
            shutil.copy2(src, dest)
