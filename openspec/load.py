"""Load multi-file OpenSpec trees into OpenSpecDocument."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from openspec.models import Capability, OpenSpecDocument


def _read_yaml(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected YAML mapping at root")
    return data


def load_spec_dir(root: Path) -> OpenSpecDocument:
    """
    Load from a directory using conventional layout:

    - manifest.yaml (required)
    - context.yaml — optional: product, technical
    - glossary.yaml — optional: glossary: [...]
    - decisions.yaml — optional: decisions: [...]
    - interfaces.yaml — optional: interfaces: [...]
    - nfrs.yaml — optional: nfrs: [...]
    - capabilities/*.yaml — one capability per file (required keys: id, title)
    """
    root = root.resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"not a directory: {root}")

    manifest_path = root / "manifest.yaml"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"missing manifest.yaml in {root}")

    from openspec.models import (  # noqa: PLC0415 - circular import guard
        DecisionEntry,
        GlossaryEntry,
        InterfaceRef,
        Manifest,
        Nfr,
        ProductContext,
        TechnicalContext,
    )

    m = _read_yaml(manifest_path)
    manifest = Manifest.model_validate(m)

    product = ProductContext()
    technical = TechnicalContext()
    ctx_path = root / "context.yaml"
    if ctx_path.is_file():
        ctx = _read_yaml(ctx_path)
        if "product" in ctx:
            product = ProductContext.model_validate(ctx["product"])
        if "technical" in ctx:
            technical = TechnicalContext.model_validate(ctx["technical"])

    glossary: list[GlossaryEntry] = []
    gpath = root / "glossary.yaml"
    if gpath.is_file():
        g = _read_yaml(gpath)
        entries = g.get("glossary", g.get("entries", []))
        glossary = [GlossaryEntry.model_validate(x) for x in entries]

    decisions: list[DecisionEntry] = []
    dpath = root / "decisions.yaml"
    if dpath.is_file():
        d = _read_yaml(dpath)
        decisions = [DecisionEntry.model_validate(x) for x in d.get("decisions", [])]

    interfaces: list[InterfaceRef] = []
    ipath = root / "interfaces.yaml"
    if ipath.is_file():
        i = _read_yaml(ipath)
        interfaces = [InterfaceRef.model_validate(x) for x in i.get("interfaces", [])]

    nfrs: list[Nfr] = []
    npath = root / "nfrs.yaml"
    if npath.is_file():
        n = _read_yaml(npath)
        nfrs = [Nfr.model_validate(x) for x in n.get("nfrs", [])]

    capabilities: list[Capability] = []
    cap_dir = root / "capabilities"
    if cap_dir.is_dir():
        for p in sorted(cap_dir.glob("*.yaml")):
            c = _read_yaml(p)
            capabilities.append(Capability.model_validate(c))
    elif cap_dir.exists():
        raise ValueError(f"capabilities must be a directory: {cap_dir}")

    return OpenSpecDocument(
        manifest=manifest,
        product=product,
        technical=technical,
        glossary=glossary,
        decisions=decisions,
        interfaces=interfaces,
        capabilities=capabilities,
        nfrs=nfrs,
    )


def resolve_interface_path(spec_root: Path, interface_path: str) -> Path:
    """Resolve interface.path relative to spec root."""
    p = (spec_root / interface_path).resolve()
    try:
        p.relative_to(spec_root.resolve())
    except ValueError as e:
        raise ValueError(f"interface path escapes spec root: {interface_path!r}") from e
    return p
