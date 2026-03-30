import pytest

from openspec.models import (
    Capability,
    Manifest,
    NfrRef,
    OpenSpecDocument,
    Scenario,
    TraceRef,
)


def test_duplicate_scenario_ids_rejected() -> None:
    with pytest.raises(ValueError, match="duplicate scenario"):
        OpenSpecDocument(
            manifest=Manifest(id="x", title="t", version="1.0.0"),
            capabilities=[
                Capability(
                    id="CAP-A",
                    title="a",
                    scenarios=[
                        Scenario(id="SAME", title="s1"),
                    ],
                ),
                Capability(
                    id="CAP-B",
                    title="b",
                    scenarios=[
                        Scenario(id="SAME", title="s2"),
                    ],
                ),
            ],
        )


def test_nfr_ref_must_exist() -> None:
    with pytest.raises(ValueError, match="unknown nfr"):
        OpenSpecDocument(
            manifest=Manifest(id="x", title="t", version="1.0.0"),
            nfrs=[],
            capabilities=[
                Capability(
                    id="CAP-A",
                    title="a",
                    nfr_refs=[NfrRef(id="missing")],
                    scenarios=[Scenario(id="SCE-1", title="s")],
                )
            ],
        )


def test_interface_trace_must_exist() -> None:
    with pytest.raises(ValueError, match="unknown interface_id"):
        OpenSpecDocument(
            manifest=Manifest(id="x", title="t", version="1.0.0"),
            interfaces=[],
            capabilities=[
                Capability(
                    id="CAP-A",
                    title="a",
                    scenarios=[
                        Scenario(
                            id="SCE-1",
                            title="s",
                            trace=TraceRef(interface_id="nope"),
                        )
                    ],
                )
            ],
        )
