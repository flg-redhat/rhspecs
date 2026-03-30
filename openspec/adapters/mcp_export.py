"""
Export an MCP-style static resource list pointing at the canonical JSON payload.

Usage:
  python -m openspec.adapters.mcp_export <spec_dir> --out mcp-resources.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from openspec.export_json import export_json
from openspec.validate_semantic import validate_spec_dir


def main() -> None:
    p = argparse.ArgumentParser(description="Export OpenSpec as MCP resource JSON")
    p.add_argument("spec_dir", type=Path, help="Path to spec root (manifest.yaml)")
    p.add_argument("--out", "-o", type=Path, required=True, help="Output JSON file")
    p.add_argument(
        "--uri",
        default="openspec://canonical",
        help="Resource URI identifier for the embedded document",
    )
    args = p.parse_args()
    spec_root = args.spec_dir.resolve()
    doc, messages = validate_spec_dir(spec_root)
    hard = [m for m in messages if not m.lower().startswith("warning:")]
    if hard:
        raise SystemExit("validation failed:\n" + "\n".join(hard))
    payload = export_json(doc)
    bundle = {
        "resources": [
            {
                "uri": args.uri,
                "name": doc.manifest.title,
                "mimeType": "application/json",
                "description": "OpenSpec canonical JSON document",
                "text": payload,
            }
        ]
    }
    args.out.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
