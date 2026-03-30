"""Render OpenSpecDocument as Markdown for humans."""

from __future__ import annotations

from openspec.models import OpenSpecDocument


def render_markdown(doc: OpenSpecDocument) -> str:
    m = doc.manifest
    lines: list[str] = [
        f"# {m.title}",
        "",
        f"- **Spec id**: `{m.id}`",
        f"- **Version**: `{m.version}`",
        f"- **OpenSpec schema**: `{m.openspec_version}`",
        "",
    ]
    if m.summary:
        lines.extend(["## Summary", "", m.summary, ""])

    lines.extend(["## Product context", ""])
    if doc.product.goals:
        lines.append("### Goals")
        lines.extend(f"- {g}" for g in doc.product.goals)
        lines.append("")
    if doc.product.non_goals:
        lines.append("### Non-goals")
        lines.extend(f"- {g}" for g in doc.product.non_goals)
        lines.append("")
    if doc.product.personas:
        lines.append("### Personas")
        lines.extend(f"- {g}" for g in doc.product.personas)
        lines.append("")
    if doc.product.success_metrics:
        lines.append("### Success metrics")
        lines.extend(f"- {g}" for g in doc.product.success_metrics)
        lines.append("")

    lines.extend(["## Technical context", ""])
    if doc.technical.stack:
        lines.append("### Stack")
        lines.extend(f"- {s}" for s in doc.technical.stack)
        lines.append("")
    if doc.technical.deployment:
        lines.append(f"**Deployment**: {doc.technical.deployment}")
        lines.append("")
    if doc.technical.baselines:
        lines.append("### Baselines")
        lines.extend(f"- {s}" for s in doc.technical.baselines)
        lines.append("")
    if doc.technical.data_residency:
        lines.append(f"**Data residency**: {doc.technical.data_residency}")
        lines.append("")

    if doc.glossary:
        lines.extend(["## Glossary", ""])
        for e in doc.glossary:
            lines.append(f"- **{e.term}**: {e.definition}")
        lines.append("")

    if doc.decisions:
        lines.extend(["## Decisions", ""])
        for d in doc.decisions:
            lines.append(f"### {d.id}: {d.title}")
            lines.append(f"- **Status**: {d.status}")
            if d.context:
                lines.extend(["", d.context, ""])
            if d.decision:
                lines.extend(["**Decision**", "", d.decision, ""])
            if d.consequences:
                lines.append("**Consequences**")
                lines.extend(f"- {c}" for c in d.consequences)
                lines.append("")
            lines.append("")

    if doc.interfaces:
        lines.extend(["## Interfaces", ""])
        for i in doc.interfaces:
            desc = f" — {i.description}" if i.description else ""
            lines.append(f"- `{i.id}` ({i.kind}): `{i.path}`{desc}")
        lines.append("")

    if doc.nfrs:
        lines.extend(["## Non-functional requirements", ""])
        for n in doc.nfrs:
            meas = f" ({n.measurable})" if n.measurable else ""
            lines.append(f"- **{n.id}** [{n.category}]: {n.description}{meas}")
        lines.append("")

    lines.extend(["## Capabilities", ""])
    for cap in doc.capabilities:
        lines.append(f"### {cap.id}: {cap.title}")
        if cap.summary:
            lines.extend(["", cap.summary, ""])
        if cap.in_scope:
            lines.append("**In scope**")
            lines.extend(f"- {x}" for x in cap.in_scope)
            lines.append("")
        if cap.out_of_scope:
            lines.append("**Out of scope**")
            lines.extend(f"- {x}" for x in cap.out_of_scope)
            lines.append("")
        for s in cap.scenarios:
            lines.append(f"#### {s.id}: {s.title}")
            if s.given:
                lines.append("**Given**")
                lines.extend(f"- {x}" for x in s.given)
            if s.when:
                lines.append("**When**")
                lines.extend(f"- {x}" for x in s.when)
            if s.then:
                lines.append("**Then**")
                lines.extend(f"- {x}" for x in s.then)
            if s.negative_cases:
                lines.append("**Negative cases**")
                lines.extend(f"- {x}" for x in s.negative_cases)
            if s.edge_cases:
                lines.append("**Edge cases**")
                lines.extend(f"- {x}" for x in s.edge_cases)
            if s.trace:
                t = s.trace
                parts = []
                if t.operation_id:
                    parts.append(f"operationId `{t.operation_id}`")
                if t.interface_id:
                    parts.append(f"interface `{t.interface_id}`")
                if t.test_id:
                    parts.append(f"test `{t.test_id}`")
                if parts:
                    lines.append("**Trace**: " + ", ".join(parts))
            lines.append("")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
