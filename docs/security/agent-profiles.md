# Guardrails and profiles (GenAI and automation)

“**Fine-tuning profiles**” is ambiguous. This document covers **both** interpretations and maps them to **RBAC** and **pipeline stages**.

## 1) Agent / tooling policy profiles (recommended default meaning)

A **profile** is a bundle of rules attached to a session, repo, or CI job:

| Policy area | Examples |
|-------------|----------|
| **Data access** | Which git refs, artifact paths, and vector indexes are readable |
| **Spec tier** | T0/T1/T2 from [threat-model.md](threat-model.md); block T2 in copilot sessions on unsecured laptops |
| **Tool allowlist** | Disable web upload, public gist, or third-party MCP servers when working on restricted specs |
| **Output rules** | Block pastes > N lines from `manifest.yaml`; redact secrets; require citation to internal doc IDs only |
| **Model routing** | Internal-hosted model only for T2; external API allowed only after redaction step |

### Map profiles to RBAC

| Role | Typical profile |
|------|-----------------|
| **Contributor** | `internal-read`, no T2 decrypt |
| **Spec owner** | `internal-write`, T2 decrypt JIT |
| **Release engineer** | `public-release` transform only; no T2 in same job as public publish (split jobs) |
| **Contractor** | `partner-scoped` indexes and branches only |

### Map profiles to pipeline stages

```mermaid
flowchart LR
  subgraph internal [Internal_stages]
    Dev[Dev_profile]
    CI_internal[CI_internal_validate]
  end
  subgraph gate [Gate]
    Redact[Redact_or_subset]
  end
  subgraph public [Public_stages]
    CI_public[CI_public_build]
  end
  Dev --> CI_internal --> Redact --> CI_public
```

- **Same pipeline, different jobs**: internal job may use full spec; public job consumes **only** redacted outputs from a trusted artifact, not the raw repo tree.

## 2) LLM fine-tuning / preference training (actual model weights)

Use when you need **consistent org style** or **refusal behavior** at scale.

| Benefit | Risk |
|---------|------|
| Models less likely to dump long internal docs if trained with refusals | **Training data hygiene**: accidental inclusion of specs in corpora |
| Better formatting of safe public docs | **Overfitting** to internal examples that should not exist in weights |

**Controls:**

- **Data classification** on every training example; T2 never enters shared fine-tune sets without legal review.
- **Separate** fine-tunes per tier where needed (`model-public-doc` vs `model-internal-code`).
- **Evaluation suites** that probe for spec exfiltration patterns (regression tests on completions).

## 3) Practical combined pattern

- **Policy profiles** enforce *who sees what when*.
- **Fine-tuning** (if used) reinforces *default safe completions* but does not replace access control.

## Checklist

- [ ] Every agent/IDE integration documents which profile it runs under.
- [ ] T2 work never shares a session with unapproved external tools.
- [ ] Release automation uses a **different** profile than day-to-day authoring.
- [ ] If fine-tuning: training pipeline includes classification gates and DLP scans.
