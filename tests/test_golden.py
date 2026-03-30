from pathlib import Path

from openspec.diff_specs import diff_specs
from openspec.load import load_spec_dir
from openspec.openapi_check import check_traces_against_openapi
from openspec.validate_semantic import validate_spec_dir

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "examples" / "golden" / "spec"
OPENAPI = GOLDEN / "interfaces" / "rest.yaml"


def test_load_golden() -> None:
    doc = load_spec_dir(GOLDEN)
    assert doc.manifest.id == "golden-demo"
    assert len(doc.capabilities) == 1
    assert doc.capabilities[0].id == "CAP-ORDERS"


def test_validate_golden() -> None:
    doc, messages = validate_spec_dir(GOLDEN)
    hard = [m for m in messages if not m.lower().startswith("warning:")]
    assert not hard, messages
    assert doc.manifest.title


def test_openapi_traces() -> None:
    errors = check_traces_against_openapi(GOLDEN, OPENAPI)
    assert errors == []


def test_diff_self_empty() -> None:
    delta = diff_specs(GOLDEN, GOLDEN)
    assert delta == ""
