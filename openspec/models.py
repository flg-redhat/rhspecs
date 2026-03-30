"""v0 canonical spec model (Pydantic)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

OPENSPEC_SCHEMA_VERSION = "0.1"

VisibilityTier = Literal["public", "partner", "internal"]


class ProductContext(BaseModel):
    """Product / problem framing."""

    model_config = ConfigDict(extra="forbid")

    goals: list[str] = Field(default_factory=list)
    non_goals: list[str] = Field(default_factory=list)
    personas: list[str] = Field(default_factory=list)
    success_metrics: list[str] = Field(default_factory=list)


class TechnicalContext(BaseModel):
    """Stack and runtime constraints."""

    model_config = ConfigDict(extra="forbid")

    stack: list[str] = Field(default_factory=list)
    deployment: str | None = None
    baselines: list[str] = Field(default_factory=list)
    data_residency: str | None = None


class DecisionEntry(BaseModel):
    """ADR-style decision."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, pattern=r"^[A-Z][A-Z0-9_-]+$")
    title: str
    status: Literal["proposed", "accepted", "superseded", "deprecated"] = "accepted"
    context: str = ""
    decision: str = ""
    consequences: list[str] = Field(default_factory=list)
    visibility: VisibilityTier | None = None


class GlossaryEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    term: str = Field(..., min_length=1)
    definition: str = ""
    visibility: VisibilityTier | None = None


class InterfaceRef(BaseModel):
    """External contract attachment (OpenAPI, AsyncAPI, JSON Schema)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_-]*$")
    kind: Literal["openapi", "asyncapi", "json_schema"]
    path: str = Field(..., description="Path relative to spec root")
    description: str | None = None
    visibility: VisibilityTier | None = None


class TraceRef(BaseModel):
    """Links scenario to implementation / tests."""

    model_config = ConfigDict(extra="forbid")

    operation_id: str | None = None
    test_id: str | None = None
    interface_id: str | None = None


class Scenario(BaseModel):
    """Testable slice of behavior."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, pattern=r"^[A-Z][A-Z0-9_-]+$")
    title: str
    visibility: VisibilityTier | None = None
    given: list[str] = Field(default_factory=list)
    when: list[str] = Field(default_factory=list)
    then: list[str] = Field(default_factory=list)
    negative_cases: list[str] = Field(default_factory=list)
    edge_cases: list[str] = Field(default_factory=list)
    trace: TraceRef | None = None


class NfrRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)


class Capability(BaseModel):
    """Named capability with scenarios."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, pattern=r"^[A-Z][A-Z0-9_-]+$")
    title: str
    visibility: VisibilityTier | None = None
    summary: str = ""
    in_scope: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)
    scenarios: list[Scenario] = Field(default_factory=list)
    nfr_refs: list[NfrRef] = Field(default_factory=list)


class Nfr(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_-]*$")
    visibility: VisibilityTier | None = None
    category: Literal[
        "performance",
        "security",
        "reliability",
        "compliance",
        "operability",
        "cost",
        "other",
    ] = "other"
    description: str
    measurable: str | None = None


class Manifest(BaseModel):
    """Root manifest for a spec tree."""

    model_config = ConfigDict(extra="forbid")

    openspec_version: str = Field(default=OPENSPEC_SCHEMA_VERSION)
    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_-]*$")
    title: str
    version: str = Field(..., description="Semver of this spec document set")
    summary: str | None = None

    @field_validator("openspec_version")
    @classmethod
    def supported_schema(cls, v: str) -> str:
        if v != OPENSPEC_SCHEMA_VERSION:
            raise ValueError(
                f"unsupported openspec_version {v!r}; expected {OPENSPEC_SCHEMA_VERSION}"
            )
        return v


class OpenSpecDocument(BaseModel):
    """
    Canonical assembled document (single logical spec).
    Typically built from manifest + split YAML files under a directory.
    """

    model_config = ConfigDict(extra="forbid")

    manifest: Manifest
    product: ProductContext = Field(default_factory=ProductContext)
    technical: TechnicalContext = Field(default_factory=TechnicalContext)
    glossary: list[GlossaryEntry] = Field(default_factory=list)
    decisions: list[DecisionEntry] = Field(default_factory=list)
    interfaces: list[InterfaceRef] = Field(default_factory=list)
    capabilities: list[Capability] = Field(default_factory=list)
    nfrs: list[Nfr] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_ids(self) -> OpenSpecDocument:
        cap_ids = [c.id for c in self.capabilities]
        if len(cap_ids) != len(set(cap_ids)):
            raise ValueError(f"duplicate capability ids: {cap_ids}")

        scen_ids: list[str] = []
        for c in self.capabilities:
            for s in c.scenarios:
                scen_ids.append(s.id)
        if len(scen_ids) != len(set(scen_ids)):
            raise ValueError(f"duplicate scenario ids across capabilities: {scen_ids}")

        dec_ids = [d.id for d in self.decisions]
        if len(dec_ids) != len(set(dec_ids)):
            raise ValueError(f"duplicate decision ids: {dec_ids}")

        if_ids = [i.id for i in self.interfaces]
        if len(if_ids) != len(set(if_ids)):
            raise ValueError(f"duplicate interface ids: {if_ids}")

        nfr_ids = [n.id for n in self.nfrs]
        if len(nfr_ids) != len(set(nfr_ids)):
            raise ValueError(f"duplicate nfr ids: {nfr_ids}")

        nfr_set = set(nfr_ids)
        for cap in self.capabilities:
            for ref in cap.nfr_refs:
                if ref.id not in nfr_set:
                    raise ValueError(f"capability {cap.id} references unknown nfr id {ref.id!r}")

        iface_set = set(if_ids)
        for cap in self.capabilities:
            for s in cap.scenarios:
                if s.trace and s.trace.interface_id and s.trace.interface_id not in iface_set:
                    raise ValueError(
                        f"scenario {s.id} trace references unknown interface_id "
                        f"{s.trace.interface_id!r}"
                    )

        return self

    def model_dump_canonical(self) -> dict[str, Any]:
        """JSON-serializable dict with stable key order via model_dump."""
        return self.model_dump(mode="json", exclude_none=True)
