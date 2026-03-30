"""Semantic validation beyond Pydantic (files exist, optional OpenAPI parse)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from openspec.load import load_spec_dir, resolve_interface_path
from openspec.models import OpenSpecDocument

if TYPE_CHECKING:
    pass


def validate_files_exist(doc: OpenSpecDocument, spec_root: Path) -> list[str]:
    """Return list of error messages for missing interface files."""
    errors: list[str] = []
    for iface in doc.interfaces:
        p = resolve_interface_path(spec_root, iface.path)
        if not p.is_file():
            errors.append(f"interface {iface.id}: file not found: {iface.path}")
    return errors


def validate_openapi_file(path: Path) -> list[str]:
    """Validate OpenAPI document if openapi-spec-validator is installed."""
    errors: list[str] = []
    try:
        from openapi_spec_validator import validate  # type: ignore[import-untyped]
    except ImportError:
        return [
            "warning: openapi-spec-validator not installed; "
            "pip install 'openspec[openapi]' to validate OpenAPI files"
        ]

    try:
        import yaml

        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        validate(data)
    except Exception as e:  # noqa: BLE001 - surface validation errors
        errors.append(f"{path}: OpenAPI validation failed: {e}")
    return errors


def validate_spec_dir(spec_root: Path) -> tuple[OpenSpecDocument, list[str]]:
    """
    Load spec and run semantic checks.
    Returns (document, warnings_or_errors).
    """
    doc = load_spec_dir(spec_root)
    messages = validate_files_exist(doc, spec_root)
    for iface in doc.interfaces:
        if iface.kind != "openapi":
            continue
        p = resolve_interface_path(spec_root, iface.path)
        if p.is_file():
            messages.extend(validate_openapi_file(p))
    return doc, messages
