# Threat model: specs and reengineering

## Objectives

1. **Prevent unauthorized read** of OpenSpec sources (YAML trees, canonical JSON exports, attached OpenAPI) **before and after** GenAI-assisted builds.
2. **Increase cost and error rate** for third parties who only see the **shipped product** and attempt to reconstruct internal specifications.

## Non-goals (honest bounds)

- A determined analyst with **full product access** can infer **external behavior** (APIs, UI flows, error patterns). You cannot hide *what the product does* from physics; you can hide **the spec artifact**, **internal rationale**, and **rich internal models**.

## Assets (classify every artifact)

| Asset | Typical sensitivity | Examples |
|-------|---------------------|----------|
| **Spec tree** (`manifest.yaml`, `capabilities/`, `context.yaml`, …) | High | Product intent, roadmap hints, security assumptions |
| **Canonical JSON export** | High | Same content, machine-friendly for agents |
| **Attached contracts** (OpenAPI, JSON Schema) | Medium–High | May equal public API or may include internal operations |
| **Decisions / ADRs** | High | Architecture and tradeoffs |
| **Glossary** | Medium | Domain language; aids competitors mapping your model |
| **Rendered Markdown** | Same as source | Do not treat as “safe” if derived from internal spec |
| **Skills / MCP exports** | High | Often embed full JSON; treat like spec exports |
| **CI logs** | Medium | May print paths, snippets, validation errors |
| **Build attestations** (hashes, signatures) | Low–Medium | Usually safe; avoid embedding spec text |

Define **tiers** for your org (example):

- **T0 – public**: safe to mirror on the internet; partner-facing OpenAPI subset only.
- **T1 – internal**: full spec in private git; CI with standard employee access.
- **T2 – restricted**: M&A, regulated, or customer-specific specs; break-glass and watermarking.

## Actors

| Actor | Motivation | Typical access |
|-------|------------|------------------|
| **Insider** (employee, contractor) | Speed, mistake, malice | Git, CI, tickets, local clones |
| **Competitor** (external) | Copy features, undercut | Shipped binaries/images, public docs, marketing |
| **Supply-chain** (compromised dep, leaked artifact) | Broad | PyPI, container registries, backup stores |
| **GenAI vendor session** (if misused) | Training, logging | Chat uploads, browser extensions, MCP servers |

## Where specs live (and must not live)

```mermaid
flowchart TB
  subgraph safe [Preferred_storage]
    PrivateGit[Private_git_repo]
    KMS[KMS_wrapped_secrets]
    InternalArtifacts[Internal_artifact_store]
  end
  subgraph build [Build_pipeline]
    EphemeralCI[Ephemeral_CI_workspace]
    PublicImage[Public_container_image]
  end
  PrivateGit --> EphemeralCI
  KMS --> EphemeralCI
  EphemeralCI --> PublicImage
  EphemeralCI -.->|must_not_copy| PublicImage
```

| Location | Rule |
|----------|------|
| **Private git** | Default home for T1/T2; branch protections, CODEOWNERS on `spec/` (or your layout). |
| **CI workspace** | Ephemeral; decrypt only in job; no long-lived plaintext caches for T2. |
| **Container images (runtime)** | **Do not** bake spec trees or full exports into images served to customers unless explicitly required. |
| **Public registries / buckets** | Never store T1/T2 spec tarballs without encryption + IAM. |
| **Tickets / chat / email** | No full spec pastes; use IDs and redacted excerpts. |
| **Developer laptops** | Disk encryption, MDM, clone minimization for T2; consider confidential VMs for highest tiers. |

## Abuse cases (starter set)

1. **Read**: clone public fork or leaked tarball → full spec disclosure.
2. **Infer**: call public API + read verbose errors → map to old internal scenario wording.
3. **Exfiltrate via agent**: paste spec into external LLM; retrieval indexes leak.
4. **Recover from backup**: misconfigured S3 bucket with `spec.json` exports.

Review this list quarterly and map each to controls in [controls-iam-encryption.md](controls-iam-encryption.md), [release-redaction.md](release-redaction.md), [agent-profiles.md](agent-profiles.md), and [leakage-hygiene.md](leakage-hygiene.md).
