# Developer workflow

This guide is for day-to-day spec authors and feature engineers.

## Goal

Ship feature changes with clean traceability and visibility tags, without breaking release policy.

## 1) Local setup

```bash
cd /path/to/rhspecs
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[openapi,dev]"
```

## 2) Edit spec files

Typical files:

- `spec/manifest.yaml`
- `spec/context.yaml`
- `spec/capabilities/*.yaml`
- `spec/interfaces.yaml`
- `spec/interfaces/*.yaml`

Keep these aligned:

- Scenario `trace.operation_id` must exist in OpenAPI.
- Scenario `trace.interface_id` must exist in `interfaces.yaml`.
- Use `visibility` on capabilities and scenarios: `public`, `partner`, `internal`.

## 3) Local quality gate

```bash
openspec validate spec/
openspec check-openapi spec/ spec/interfaces/rest.yaml
openspec classify spec/ --release-target internal
```

If your team requires explicit visibility:

```bash
openspec classify spec/ --release-target internal --require-explicit-visibility
```

## 4) Generate outputs for reviews

```bash
openspec render spec/ -o build/spec.md
openspec export spec/ -o build/spec.json
openspec diff spec/ baseline/spec/
```

## 5) Before opening a PR

```bash
openspec validate spec/
openspec check-openapi spec/ spec/interfaces/rest.yaml
openspec classify spec/ --release-target partner --require-explicit-visibility
```

Then use checklist guidance in `docs/pr-checklist.md`.
