"""classify, redact, bundle/encrypt integration tests."""

from __future__ import annotations

import os
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
import yaml
from cryptography.fernet import Fernet

from openspec.bundle_crypto import (
    bundle_and_encrypt,
    bundle_spec_dir,
    decrypt_bytes,
    decrypt_file,
    encrypt_bytes,
)
from openspec.redact import redact_document, write_redacted_tree
from openspec.validate_semantic import validate_spec_dir
from openspec.visibility import classify_violations, effective_scenario_visibility

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "examples" / "golden" / "spec"


def test_effective_scenario_visibility_narrowest_wins() -> None:
    from openspec.models import Capability, Scenario

    cap = Capability(id="CAP", title="t", visibility="partner", scenarios=[])
    s = Scenario(id="SCE", title="x", visibility="public")
    assert effective_scenario_visibility(cap, s) == "partner"


def test_classify_golden_public_ok() -> None:
    doc, messages = validate_spec_dir(GOLDEN)
    assert not [m for m in messages if not m.lower().startswith("warning:")]
    assert classify_violations(doc, "public") == []


def test_classify_strict_decisions_flags_golden() -> None:
    doc, messages = validate_spec_dir(GOLDEN)
    assert not [m for m in messages if not m.lower().startswith("warning:")]
    bad = classify_violations(doc, "public", strict_decisions=True)
    assert any("decision" in b.lower() for b in bad)


def test_redact_public_drops_decisions(tmp_path: Path) -> None:
    doc, messages = validate_spec_dir(GOLDEN)
    assert not [m for m in messages if not m.lower().startswith("warning:")]
    red = redact_document(doc, "public")
    assert red.decisions == []
    out = tmp_path / "redacted"
    write_redacted_tree(GOLDEN, red, out)
    doc2, _m2 = validate_spec_dir(out)
    assert doc2.decisions == []
    assert doc2.capabilities


def test_bundle_encrypt_roundtrip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    key = Fernet.generate_key()
    monkeypatch.setenv("OPENSPEC_ENCRYPTION_KEY", key.decode("ascii"))
    enc_path = tmp_path / "b.tar.gz.enc"
    bundle_and_encrypt(GOLDEN, enc_path, key=key)
    plain_path = tmp_path / "out.tar.gz"
    decrypt_file(enc_path, plain_path, key=key)
    with tarfile.open(plain_path, "r:gz") as tf:
        names = tf.getnames()
    assert "manifest.yaml" in names


def test_bundle_excludes_venv(tmp_path: Path) -> None:
    root = tmp_path / "spec"
    (root / ".venv" / "lib").mkdir(parents=True)
    (root / ".venv" / "lib" / "x.txt").write_text("secret", encoding="utf-8")
    (root / "manifest.yaml").write_text(
        yaml.safe_dump(
            {
                "openspec_version": "0.1",
                "id": "x",
                "title": "t",
                "version": "1.0.0",
            }
        ),
        encoding="utf-8",
    )
    (root / "capabilities").mkdir()
    (root / "capabilities" / "CAP.yaml").write_text(
        yaml.safe_dump(
            {
                "id": "CAP",
                "title": "c",
                "visibility": "public",
                "scenarios": [{"id": "S", "title": "s", "visibility": "public"}],
            }
        ),
        encoding="utf-8",
    )
    out = tmp_path / "b.tar.gz"
    bundle_spec_dir(root, out)
    with tarfile.open(out, "r:gz") as tf:
        names = tf.getnames()
    assert not any(".venv" in n for n in names)


def test_encrypt_bytes_roundtrip() -> None:
    key = Fernet.generate_key()
    t = encrypt_bytes(b"hello", key=key)
    assert decrypt_bytes(t, key=key) == b"hello"


def test_cli_classify_help() -> None:
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    r = subprocess.run(
        [sys.executable, "-m", "openspec.cli", "classify", "--help"],
        capture_output=True,
        text=True,
        check=False,
        cwd=ROOT,
        env=env,
    )
    assert r.returncode == 0
    assert "--release-target" in r.stdout
