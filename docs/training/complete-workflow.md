# OpenSpec training: complete workflow

This guide walks through an end-to-end workflow for using `openspec` / `rhspecs` from authoring to release.

Role-based quick paths:

- [Developer workflow](developer-workflow.md)
- [Release engineer workflow](release-engineer-workflow.md)
- [Security reviewer workflow](security-reviewer-workflow.md)

## 1) Setup

```bash
cd /path/to/rhspecs
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[openapi,dev]"
```

Choose one entrypoint:

- `openspec ...` (pip-installed script)
- `python -m openspec.cli ...`
- `rhspecs ...` (bash wrapper)

## 2) Start from the golden example

```bash
cp -r examples/golden/spec /tmp/my-spec
```

Core files:

- `manifest.yaml`
- `context.yaml`
- `capabilities/*.yaml`
- `interfaces.yaml`
- `interfaces/*.yaml` (OpenAPI)
- optional: `glossary.yaml`, `decisions.yaml`, `nfrs.yaml`

## 3) Author and update spec content

Typical authoring order:

1. Update product/technical framing in `context.yaml`.
2. Add or modify capability files in `capabilities/`.
3. Keep scenario traces (`trace.operation_id`, `trace.interface_id`) aligned with OpenAPI.
4. Set `visibility` (`public`, `partner`, `internal`) on capability/scenario/interface data.

Example snippet:

```yaml
id: CAP-ORDERS
title: Order listing
visibility: public
scenarios:
  - id: SCE-LIST-001
    title: List orders returns 200
    visibility: public
    trace:
      operation_id: listOrders
      interface_id: rest
```

## 4) Validate early and often

```bash
openspec validate /tmp/my-spec
openspec check-openapi /tmp/my-spec /tmp/my-spec/interfaces/rest.yaml
```

Use these as local pre-commit checks and CI gates.

## 5) Export and render

Generate machine + human outputs:

```bash
openspec export /tmp/my-spec -o /tmp/my-spec.json
openspec render /tmp/my-spec -o /tmp/my-spec.md
```

Use `diff` to compare versions:

```bash
openspec diff /tmp/my-spec baseline-spec/
```

- Exit `0` = identical
- Exit `1` = differences found

## 6) Enforce release visibility with classify

For internal-only builds:

```bash
openspec classify /tmp/my-spec --release-target internal
```

For partner/public targets:

```bash
openspec classify /tmp/my-spec --release-target partner
openspec classify /tmp/my-spec --release-target public
```

Stricter policy options:

```bash
openspec classify /tmp/my-spec \
  --release-target public \
  --require-explicit-visibility \
  --strict-decisions
```

Recommended CI default for public releases: always include `--require-explicit-visibility`.

## 7) Redact for partner/public distributions

Create a sanitized tree:

```bash
openspec redact /tmp/my-spec --profile public -o /tmp/my-spec-public
```

Or partner profile:

```bash
openspec redact /tmp/my-spec --profile partner -o /tmp/my-spec-partner
```

By default, OpenAPI is subset-filtered to only referenced operationIds. To copy OpenAPI as-is:

```bash
openspec redact /tmp/my-spec --profile public -o /tmp/my-spec-public --no-openapi-subset
```

Validate output before publishing:

```bash
openspec validate /tmp/my-spec-public
openspec classify /tmp/my-spec-public --release-target public
```

## 8) Bundle and encrypt for CI handoff

Generate a key once and store in your secret manager:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Set key for shell session:

```bash
export OPENSPEC_ENCRYPTION_KEY='PASTE_KEY_HERE'
```

Bundle and encrypt in one step:

```bash
openspec bundle /tmp/my-spec -o /tmp/my-spec.tar.gz.enc --encrypt
```

Or bundle plain then encrypt:

```bash
openspec bundle /tmp/my-spec -o /tmp/my-spec.tar.gz
openspec encrypt /tmp/my-spec.tar.gz -o /tmp/my-spec.tar.gz.enc
```

Decrypt in ephemeral CI workspace:

```bash
openspec decrypt /tmp/my-spec.tar.gz.enc -o /tmp/my-spec.tar.gz
mkdir -p /tmp/spec-unpacked
cd /tmp/spec-unpacked && tar -xzf /tmp/my-spec.tar.gz
openspec validate /tmp/spec-unpacked
```

## 9) Optional adapter exports

Skill bundle:

```bash
rhspecs skills-export /tmp/my-spec --out /tmp/skill-pack
```

MCP-style resource JSON:

```bash
rhspecs mcp-export /tmp/my-spec --out /tmp/mcp-resources.json
```

Treat both outputs as sensitive if generated from internal specs.

## 10) Package and run in RHEL/UBI environments

Build RPM:

```bash
VERSION=0.1.0
mkdir -p ~/rpmbuild/{BUILD,RPMS,SOURCES,SPECS,SRPMS}
tar -czf ~/rpmbuild/SOURCES/rhspecs-${VERSION}.tar.gz --transform "s,^,rhspecs-${VERSION}/," \
  pyproject.toml README.md bin/ openspec/ docs/ examples/ tests/ packaging/
cp packaging/rhspecs.spec ~/rpmbuild/SPECS/
rpmbuild -bb ~/rpmbuild/SPECS/rhspecs.spec
```

Build UBI images (split build/runtime):

```bash
# Run from repository root so build context includes packaging/ and source files.
podman build -f containers/rpm-build/Containerfile -t rhspecs:rpm-build .
rpm_cid="$(podman create rhspecs:rpm-build)"
mkdir -p build/rpms
podman cp "${rpm_cid}:/root/rpmbuild/RPMS/noarch/." build/rpms/
podman rm "${rpm_cid}"

cp build/rpms/rhspecs-*.noarch.rpm rhspecs.noarch.rpm
podman build -f containers/runtime/Containerfile \
  --build-arg RPM_FILE=rhspecs.noarch.rpm \
  -t rhspecs:runtime .

podman run --rm rhspecs:runtime --help
```

## 11) Suggested CI pipeline sequence

1. `openspec validate spec/`
2. `openspec check-openapi spec/ spec/interfaces/rest.yaml`
3. `openspec classify spec/ --release-target <target>`
4. For external release: `openspec redact ...` then validate/classify redacted output
5. `openspec bundle ... --encrypt` for internal transfer
6. Publish only approved artifacts

## 12) Troubleshooting quick references

- Missing key error for encrypt/bundle: set `OPENSPEC_ENCRYPTION_KEY`.
- `classify` fails on visibility: add explicit `visibility` fields or lower release target.
- `redact` output invalid: check interface traces and that referenced OpenAPI operationIds exist.
- `check-openapi` failures: ensure scenario `trace.operation_id` matches OpenAPI `operationId` exactly.

## 13) Minimal day-to-day command set

```bash
openspec validate spec/
openspec check-openapi spec/ spec/interfaces/rest.yaml
openspec classify spec/ --release-target public --require-explicit-visibility
openspec redact spec/ --profile public -o build/public-spec
openspec bundle spec/ -o build/spec.tar.gz.enc --encrypt
```
