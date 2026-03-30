"""Diff two specs (directories or JSON exports)."""

from __future__ import annotations

import json
from difflib import unified_diff
from pathlib import Path

from openspec.export_json import export_json
from openspec.load import load_spec_dir


def _load_json_path(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected JSON object at root")
    return data


def diff_specs(left: Path, right: Path) -> str:
    """
    Compare two spec roots or two canonical JSON exports.
    If both paths are directories, load and export to JSON for comparison.
    If both are `.json` files, compare parsed JSON (sorted keys in file matter).
    Mixed directory/json is supported: one side dir, one side json.
    """
    left = left.resolve()
    right = right.resolve()

    def canonical_export(p: Path) -> str:
        if p.is_dir():
            return export_json(load_spec_dir(p))
        if p.suffix.lower() == ".json":
            # normalize through round-trip for stable comparison
            d = _load_json_path(p)
            from openspec.models import OpenSpecDocument

            doc = OpenSpecDocument.model_validate(d)
            return export_json(doc)
        raise ValueError(f"unsupported path (need directory or .json): {p}")

    a = canonical_export(left)
    b = canonical_export(right)
    return "".join(
        unified_diff(
            a.splitlines(keepends=True),
            b.splitlines(keepends=True),
            fromfile=str(left),
            tofile=str(right),
        )
    )
