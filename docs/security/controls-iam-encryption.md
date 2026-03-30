# IAM, encryption, and CI handling

This document defines **patterns** for protecting specs at rest and during builds. Adapt names (AWS KMS, Vault, HCP, Azure Key Vault, on-prem HSM) to your platform.

## Identity and access (IAM)

### Source control

- **Private repositories** for T1/T2 assets; no “public mirror” jobs that copy `spec/` unredacted.
- **Branch protection**: required reviews, signed commits if policy requires.
- **CODEOWNERS** (or equivalent) on directories that hold manifests, capabilities, and interface attachments.
- **Separation of duties**: merge to `main`/`release` requires spec-aware reviewer for behavioral changes.

### CI/CD service accounts

- Pipeline identity can **decrypt** spec bundles; human developers use **separate** credentials where possible.
- **Least privilege**: job role may read one secret + one artifact path—not org-wide admin.
- **Audit**: log who triggered builds that consumed T2 bundles.

### Runtime and distribution

- Production workloads should **not** need read access to full internal specs; grant **runtime** roles access only to **runtime config** (feature flags, public config).

## Encryption at rest

### What to encrypt

- **Tarball or archive** of the spec directory (or encrypted JSON export) stored next to source or in artifact storage.
- **Per-environment keys**: staging vs production decryptors differ where policy requires.

### Key management options

| Approach | When to use |
|----------|-------------|
| **Cloud KMS envelope** (data key encrypted under KMS CMK) | Default for cloud-native teams |
| **age / GPG** with offline master + CI decryption subkey | Small teams, air-gapped-ish flows |
| **HSM-backed keys** | Regulated or high-assurance tiers |

### Operational rules

- **Rotate** keys on schedule; document re-encryption of historical artifacts.
- **Never** commit plaintext keys; CI reads from secret store only.
- **Version** encrypted blobs (header with key id / algorithm) so rotation does not break old builds unexpectedly.

## Ephemeral CI decrypt pattern

Goal: plaintext exists **only inside the job** and is **destroyed** when the job ends.

1. **Fetch** encrypted bundle from internal artifact store (short-lived signed URL or authenticated pull).
2. **Decrypt** in workspace using KMS/secret (no echo of key material to logs).
3. **Run** `openspec validate`, tests, code generation—whatever needs the spec.
4. **Emit only** derived, policy-checked outputs to public artifacts (see [release-redaction.md](release-redaction.md)).
5. **Discard** workspace; disable caching layers that might snapshot spec trees for T2.

### Anti-patterns

- Storing decrypted specs in **Docker layer cache** shared across untrusted jobs.
- Printing **full YAML** or **canonical JSON** to CI logs on failure.
- Uploading **debug bundles** containing `spec/` to public crash reporters.

## Supply chain tie-ins

- **Signed release artifacts** (containers, RPMs) prove integrity; pair with **private** build manifests (e.g. spec content hash) for internal audit.
- **SBOM** for dependencies does not replace spec protection; keep spec attestations **internal** unless redacted.

## Checklist (copy into runbooks)

- [ ] T2 specs are encrypted at rest with KMS/HSM-backed keys.
- [ ] CI role can decrypt; developer laptops cannot by default (or use JIT access).
- [ ] No spec directory in production container layers (`docker inspect` / `rpm -ql` verification).
- [ ] Logs and uploaded artifacts scanned for accidental `manifest.yaml` / `spec.json` paths.
