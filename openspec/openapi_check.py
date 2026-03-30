"""Cross-check scenario traces against an OpenAPI document."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from openspec.load import load_spec_dir


def _collect_operation_ids(spec: dict[str, Any]) -> set[str]:
    ids: set[str] = set()
    paths = spec.get("paths")
    if not isinstance(paths, dict):
        return ids
    for _path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        for method, op in path_item.items():
            if not method or method.startswith("x-"):
                continue
            if method == "parameters":
                continue
            if not isinstance(op, dict):
                continue
            oid = op.get("operationId")
            if isinstance(oid, str):
                ids.add(oid)
    return ids


def load_openapi_dict(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: OpenAPI root must be a mapping")
    return data


def check_traces_against_openapi(spec_root: Path, openapi_path: Path) -> list[str]:
    """
    For every scenario with trace.operation_id, ensure that id exists in the OpenAPI doc.
    Returns a list of error messages (empty if ok).
    """
    doc = load_spec_dir(spec_root)
    oas = load_openapi_dict(openapi_path)
    op_ids = _collect_operation_ids(oas)
    errors: list[str] = []
    for cap in doc.capabilities:
        for s in cap.scenarios:
            if not s.trace or not s.trace.operation_id:
                continue
            oid = s.trace.operation_id
            if oid not in op_ids:
                errors.append(
                    f"{cap.id} / {s.id}: trace.operation_id {oid!r} not found in "
                    f"{openapi_path.name}"
                )
    return errors
