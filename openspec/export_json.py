"""Canonical JSON export for agents and diff."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openspec.models import OpenSpecDocument


def export_json(doc: OpenSpecDocument) -> str:
    """Stable, pretty-printed JSON (sorted keys for nested dicts via model_dump)."""
    data = doc.model_dump_canonical()
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)


def write_export(path: Path, doc: OpenSpecDocument) -> None:
    path.write_text(export_json(doc) + "\n", encoding="utf-8")


def export_dict(doc: OpenSpecDocument) -> dict[str, Any]:
    return doc.model_dump_canonical()
