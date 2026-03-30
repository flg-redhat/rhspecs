# Release engineer workflow

This guide is for producing partner/public artifacts safely.

## Goal

Prevent internal-only spec content from being released while keeping delivery reproducible.

## 1) Validate source spec

```bash
openspec validate spec/
openspec check-openapi spec/ spec/interfaces/rest.yaml
```

## 2) Enforce release policy

For a public release:

```bash
openspec classify spec/ \
  --release-target public \
  --require-explicit-visibility \
  --strict-decisions
```

For a partner release:

```bash
openspec classify spec/ \
  --release-target partner \
  --require-explicit-visibility
```

## 3) Produce sanitized output

```bash
openspec redact spec/ --profile public -o build/public-spec
```

Partner variant:

```bash
openspec redact spec/ --profile partner -o build/partner-spec
```

Validate the redacted output:

```bash
openspec validate build/public-spec
openspec classify build/public-spec --release-target public
```

## 4) Package for CI handoff (encrypted)

```bash
export OPENSPEC_ENCRYPTION_KEY='...from secret manager...'
openspec bundle build/public-spec -o build/public-spec.tar.gz.enc --encrypt
```

In downstream CI job:

```bash
openspec decrypt build/public-spec.tar.gz.enc -o build/public-spec.tar.gz
mkdir -p build/public-unpack
tar -xzf build/public-spec.tar.gz -C build/public-unpack
```

## 5) Release artifact policy

- Publish only redacted spec artifacts for public/partner channels.
- Do not publish full `spec/` tree to public registries.
- Keep internal bundles and plaintext exports in internal storage only.
