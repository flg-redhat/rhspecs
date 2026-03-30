"""Tarball bundles and Fernet encryption for CI handoff."""

from __future__ import annotations

import io
import os
import tarfile
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

# Paths skipped when bundling a spec directory (common junk / SCM)
BUNDLE_EXCLUDE_NAMES = frozenset({".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"})


def bundle_spec_dir(spec_root: Path, out_path: Path) -> None:
    """
    Write a gzip-compressed tar of spec_root preserving relative paths.
    Excludes dot-directories like .git and .venv by top-level name only.
    """
    spec_root = spec_root.resolve()
    if not spec_root.is_dir():
        raise NotADirectoryError(spec_root)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out_path, "w:gz") as tf:
        for path in sorted(spec_root.rglob("*")):
            if not path.is_file():
                continue
            try:
                rel = path.relative_to(spec_root)
            except ValueError:
                continue
            parts = rel.parts
            if parts and parts[0] in BUNDLE_EXCLUDE_NAMES:
                continue
            if any(p in BUNDLE_EXCLUDE_NAMES for p in parts):
                continue
            tf.add(path, arcname=str(rel), recursive=False)


def _fernet_from_key(key: bytes) -> Fernet:
    return Fernet(key)


def encryption_key_from_env(var_name: str = "OPENSPEC_ENCRYPTION_KEY") -> bytes:
    raw = os.environ.get(var_name)
    if not raw:
        raise ValueError(
            f"missing encryption key: set environment variable {var_name}. "
            "Generate a key with: python -c \"from cryptography.fernet import Fernet; "
            "print(Fernet.generate_key().decode())\""
        )
    return raw.strip().encode("ascii")


def encrypt_bytes(data: bytes, *, key: bytes) -> bytes:
    return _fernet_from_key(key).encrypt(data)


def decrypt_bytes(token: bytes, *, key: bytes) -> bytes:
    try:
        return _fernet_from_key(key).decrypt(token)
    except InvalidToken as e:
        raise ValueError("decryption failed: invalid key or corrupted ciphertext") from e


def encrypt_file(in_path: Path, out_path: Path, *, key: bytes) -> None:
    data = in_path.read_bytes()
    out_path.write_bytes(encrypt_bytes(data, key=key))


def decrypt_file(in_path: Path, out_path: Path, *, key: bytes) -> None:
    plain = decrypt_bytes(in_path.read_bytes(), key=key)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(plain)


def bundle_and_encrypt(spec_root: Path, out_path: Path, *, key: bytes) -> None:
    buf = io.BytesIO()
    spec_root = spec_root.resolve()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for path in sorted(spec_root.rglob("*")):
            if not path.is_file():
                continue
            try:
                rel = path.relative_to(spec_root)
            except ValueError:
                continue
            parts = rel.parts
            if parts and parts[0] in BUNDLE_EXCLUDE_NAMES:
                continue
            if any(p in BUNDLE_EXCLUDE_NAMES for p in parts):
                continue
            tf.add(path, arcname=str(rel), recursive=False)
    out_path.write_bytes(encrypt_bytes(buf.getvalue(), key=key))
