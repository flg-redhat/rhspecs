# Spec confidentiality and reengineering cost

This folder captures **actionable guidance** for teams using OpenSpec / `rhspecs` to protect specification artifacts and reduce leakage (aligned with the *Spec secrecy and guardrails* design discussion).

| Document | Purpose |
|----------|---------|
| [threat-model.md](threat-model.md) | Assets, actors, data flows, where specs must and must not live |
| [controls-iam-encryption.md](controls-iam-encryption.md) | IAM, encryption-at-rest, ephemeral CI decrypt |
| [release-redaction.md](release-redaction.md) | Public vs internal artifacts and CI gate concepts |
| [agent-profiles.md](agent-profiles.md) | Guardrails and profiles (RBAC, pipeline stages, LLM vs policy) |
| [leakage-hygiene.md](leakage-hygiene.md) | Logs, errors, support, and GenAI exfiltration checklist |

**Reality check:** shipped software behavior can always be observed; the goal is to **protect spec artifacts**, **reduce accidental leakage**, and **raise the cost** of inferring internal intent—not to achieve impossible concealment of functionality.
