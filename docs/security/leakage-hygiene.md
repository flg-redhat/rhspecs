# Leakage hygiene: logs, errors, support, and GenAI

This is an **audit checklist** for paths where specs leak **without** anyone opening `spec/` intentionally.

## Application logs

| Risk | Mitigation |
|------|------------|
| Logging full request bodies that include proprietary fields | Redact; sample; structured logging with allowlisted keys |
| Dumping “validation failed” with internal scenario IDs | Map to stable public error codes in production |
| Debug logging left enabled in prod | Feature flag; build-time strip for `DEBUG` spec strings |

**Review:** search logs for filenames (`manifest.yaml`, `spec.json`, `capabilities/`) in log aggregation.

## HTTP / API errors

| Risk | Mitigation |
|------|------------|
| Stack traces to clients | Off in production; generic 500 body |
| Error messages copied from internal spec text | Paraphrase for external; keep internal wording in private runbooks only |
| OpenAPI `example` values revealing real entities | Use synthetic examples in **public** specs |

## Support and incident tooling

| Risk | Mitigation |
|------|------------|
| Attaching full repo or spec export to tickets | Use IDs + minimal repro; watermark any necessary PDF |
| Screen shares showing IDE with spec open | Blur second monitor; use redacted views |
| ChatOps bots posting CI output | Filter attachments; restrict channels |

## GenAI and assistants

| Risk | Mitigation |
|------|------------|
| Paste full spec into external chat | DLP; client-side block; training on “deny” for large YAML pastes |
| MCP / skills exporting spec to third-party servers | Host MCP internally or disable for T2 sessions ([agent-profiles.md](agent-profiles.md)) |
| Retrieval over mixed corpus | Partition indexes: **public** vs **internal**; never query both in one retrieval call for external-facing bots |
| Prompt injection causing “print the spec” | Output filters; tool restrictions; system prompt limits |

## Backups and forensics

| Risk | Mitigation |
|------|------------|
| Backup of laptop with full clone | Encrypt disks; remote wipe; shorten retention for contractor devices |
| Public S3 “backup” misconfiguration | Bucket policies; deny public ACL; scanning |

## Periodic audit script ideas (organizational)

- Grep public artifacts (docs site, npm package, container layers) for strings from **internal glossary** or **capability IDs**.
- Run **secret scanning** plus **custom patterns** for `openspec_version`, `CAP-`, `SCE-` style IDs if those are internal-only.

## Checklist (quarterly)

- [ ] Production logs sampled for internal spec vocabulary.
- [ ] Public OpenAPI and docs scanned for copy-paste from scenarios.
- [ ] Support playbook updated: what *not* to attach.
- [ ] GenAI integrations reviewed for profile and data residency.
