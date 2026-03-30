# Pull request checklist (OpenSpec)

Use this when behavior or contracts change. Adjust section headings to match your team’s template.

## Specification

- [ ] **Context**: If the change shifts goals, non-goals, or technical constraints, update [`context.yaml`](../examples/golden/spec/context.yaml) (or your repo’s equivalent paths).
- [ ] **Interfaces**: If HTTP/event/schema contracts change, update the attached OpenAPI/AsyncAPI/JSON Schema files and bump the spec **version** in `manifest.yaml` when the change is externally visible.
- [ ] **Capabilities & scenarios**: Add or update capability YAML under `capabilities/` with stable IDs; include negative and edge cases where behavior matters.
- [ ] **Traceability**: Link scenarios to `operation_id` / `interface_id` / `test_id` where applicable.
- [ ] **Decisions**: Record non-obvious choices in `decisions.yaml` (ADR-style) so agents do not re-litigate them.

## Automation

- [ ] `openspec validate <spec_dir>` passes locally and in CI.
- [ ] If you reference OpenAPI files, optional: `openspec check-openapi <spec_dir> <openapi.yaml>` passes.
- [ ] If you keep golden examples, update [`examples/golden/spec/`](../examples/golden/spec/) when the v0 layout or conventions change.

## Review

- [ ] Reviewers can follow **Given / When / Then** and agree on acceptance without reading implementation code.
- [ ] Breaking API changes are called out in the PR description (consumers and agents).

## Confidentiality (when specs are sensitive)

- [ ] Confirm this change does not expand **public** artifacts (docs, OpenAPI, container layers) with internal-only content; see [security / release redaction](security/release-redaction.md).
- [ ] If using GenAI tooling, session matches an appropriate **profile** (no T2 spec in external chat); see [agent profiles](security/agent-profiles.md).
