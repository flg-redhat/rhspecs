# Release redaction and CI gates

## Two channels

| Channel | Contents | Audience |
|---------|----------|----------|
| **Internal** | Full OpenSpec tree, full OpenAPI, ADRs, glossary | Employees, audited contractors |
| **External / public** | Redacted OpenAPI (or subset), public docs, minimal error contracts | Customers, internet, competitors |

**Rule:** anything that reaches **external** must pass a **redaction policy**. “Export JSON for agents” is still **internal** unless explicitly approved for release.

## What to strip or reshape for external release

- **Capabilities / scenarios**: remove internal-only acceptance detail; publish **user-facing** behavior descriptions only if needed.
- **Glossary**: drop terms that reveal strategy or non-public partnerships.
- **Decisions (ADRs)**: almost never publish verbatim; summarize at a marketing/architecture level if at all.
- **OpenAPI**:
  - Remove internal `operationId` patterns that mirror private capability IDs if that aids mapping.
  - Collapse verbose schemas to **public DTOs**; avoid leaking internal enum names that encode business rules.
  - Ensure **error responses** do not echo internal invariant text copied from scenarios.

## CI gate concepts (policy as code)

Implement gates in the pipeline that match your tiers (see [threat-model.md](threat-model.md)):

1. **Target detection**: job knows build target (`public-image`, `partner-sdk`, `internal-only`).
2. **Artifact allowlist**: only named files may enter the public artifact; `spec/` is not on the list for public targets.
3. **Lint rules** (examples):
   - Fail if `interfaces/` contains paths not listed in a **public interface manifest**.
   - Fail if export JSON is uploaded to a **public** bucket (path-based policy).
4. **Human review**: required reviewer for any PR that changes **visibility** metadata (below).

### Recommended metadata convention (optional, forward-looking)

Teams can extend YAML with a **visibility** field on sensitive nodes (capabilities, scenarios, or interfaces) so gates have a single source of truth:

```yaml
# Example convention (not required by OpenSpec core today)
visibility: internal   # or: public | partner
```

**CI behavior (example):**

- On `release-public` builds: fail validation if any `visibility: internal` (or unset, if default-internal) appears in files included in the public bundle.
- On `partner` builds: allow `partner` + `public` only.

When OpenSpec grows first-class fields for this, migrate from ad-hoc keys to schema-validated properties.

## Relationship to `openspec` commands

Shipped commands:

- **`openspec classify`** — fail CI when `visibility` on capabilities/scenarios/interfaces would not be safe for `--release-target public` or `partner`. Optional `--strict-decisions` blocks releases that still contain `decisions.yaml` entries.
- **`openspec redact --profile public|partner`** — writes a new spec directory plus an OpenAPI **subset** (only operations still traced by kept scenarios).

You can still maintain a separate **public** OpenAPI + markdown if you prefer; `redact` is the integrated path.

## Partner drops

For **partner** tiers:

- Ship **one** reviewed OpenAPI + changelog; avoid full scenario dumps.
- Version partner packages; rotate when internal spec changes materially.

## Checklist

- [ ] Public pipeline cannot read T2 encrypted bundles without a dedicated role.
- [ ] Public container / SDK build excludes `spec/` and full `export` JSON.
- [ ] OpenAPI exposed externally reviewed for schema and error message leakage.
- [ ] Optional: `visibility` (or equivalent) enforced by CI on release branches.
