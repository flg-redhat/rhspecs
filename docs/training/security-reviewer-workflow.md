# Security reviewer workflow

This guide is for reviewers auditing confidentiality controls and leakage risk.

## Goal

Confirm spec protection controls are active pre-build and post-build.

## 1) Threat model and scope check

Review:

- `docs/security/threat-model.md`
- target release audience (`internal`, `partner`, `public`)
- whether specs include sensitive architecture, roadmap, or partner data

## 2) Access and encryption controls

Confirm:

- IAM least privilege for CI decryption paths
- encrypted bundle handling (`openspec bundle --encrypt`)
- keys are sourced from secret manager, not hard-coded in repo/CI logs

Reference: `docs/security/controls-iam-encryption.md`

## 3) Policy gate verification

Run or verify pipeline runs:

```bash
openspec validate spec/
openspec classify spec/ --release-target public --require-explicit-visibility --strict-decisions
openspec redact spec/ --profile public -o build/public-spec
openspec validate build/public-spec
```

## 4) Leakage review

Check these paths for accidental disclosures:

- public docs and OpenAPI examples
- CI logs and artifacts
- support bundles and incident exports
- agent prompts and external AI tool usage

Reference: `docs/security/leakage-hygiene.md`

## 5) Sign-off checklist

- No internal scenarios in public outputs.
- No internal-only terms in public OpenAPI/docs.
- Decisions/ADRs stripped for public release where policy requires.
- Encryption and key handling validated in CI.
- Exceptions documented with owner and expiration date.
