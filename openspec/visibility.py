"""Visibility tiers for release targets and classification."""

from __future__ import annotations

from typing import Literal

from openspec.models import Capability, InterfaceRef, OpenSpecDocument, Scenario, VisibilityTier

# Wider (more exposed) = higher rank
_OPENNESS = {"internal": 0, "partner": 1, "public": 2}
_RANK_TO_VIS: dict[int, VisibilityTier] = {0: "internal", 1: "partner", 2: "public"}

ReleaseTarget = Literal["public", "partner", "internal"]


def visibility_or_internal(v: VisibilityTier | None) -> VisibilityTier:
    return v if v is not None else "internal"


def effective_scenario_visibility(cap: Capability, scen: Scenario) -> VisibilityTier:
    """
    Most restrictive visibility wins between capability and scenario.
    Scenario inherits capability when scenario.visibility is unset.
    """
    c = visibility_or_internal(cap.visibility)
    s_raw = scen.visibility
    s = visibility_or_internal(s_raw if s_raw is not None else cap.visibility)
    r = min(_OPENNESS[c], _OPENNESS[s])
    return _RANK_TO_VIS[r]


def allowed_visibilities_for_target(target: ReleaseTarget) -> frozenset[VisibilityTier]:
    if target == "internal":
        return frozenset({"public", "partner", "internal"})
    if target == "partner":
        return frozenset({"public", "partner"})
    return frozenset({"public"})


def classify_violations(
    doc: OpenSpecDocument,
    release_target: ReleaseTarget,
    *,
    strict_decisions: bool = False,
) -> list[str]:
    """
    Return human-readable violations if this spec tree is unsafe for the release target.

    - For non-internal targets: every scenario's effective visibility must be in the allowed set.
    - Referenced interfaces must be at least as open as the scenario (public scenario needs public
      interface attachment metadata).
    - Optional strict_decisions: reject any ADR for public/partner targets when the build copies
      spec/ verbatim.
    """
    violations: list[str] = []
    if release_target == "internal":
        return violations

    allowed = allowed_visibilities_for_target(release_target)
    iface_by_id: dict[str, InterfaceRef] = {i.id: i for i in doc.interfaces}

    if strict_decisions and doc.decisions:
        for d in doc.decisions:
            violations.append(
                f"decision {d.id}: strict_decisions set but decisions present in tree "
                f"(release_target={release_target})"
            )

    for cap in doc.capabilities:
        for scen in cap.scenarios:
            ev = effective_scenario_visibility(cap, scen)
            if ev not in allowed:
                violations.append(
                    f"{cap.id} / {scen.id}: effective visibility {ev!r} not allowed "
                    f"for release_target={release_target!r}"
                )
            if scen.trace and scen.trace.interface_id:
                iface = iface_by_id.get(scen.trace.interface_id)
                if iface is None:
                    continue
                iv = visibility_or_internal(iface.visibility)
                if _OPENNESS[iv] < _OPENNESS[ev]:
                    violations.append(
                        f"{cap.id} / {scen.id}: interface {iface.id!r} visibility {iv!r} "
                        f"is narrower than scenario visibility {ev!r}"
                    )

    return violations


def require_explicit_visibility_violations(doc: OpenSpecDocument) -> list[str]:
    """Fail if capability or scenario omits explicit visibility (classification discipline)."""
    violations: list[str] = []
    for cap in doc.capabilities:
        if cap.visibility is None:
            violations.append(f"capability {cap.id}: missing explicit visibility")
        for scen in cap.scenarios:
            if scen.visibility is None:
                violations.append(
                    f"capability {cap.id} / {scen.id}: missing explicit scenario visibility"
                )
    return violations
