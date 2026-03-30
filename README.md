# OpenSpec (Python) / rhspecs

A transport-agnostic specification toolkit: human-editable YAML, validated into a canonical JSON model for agents and CI. **No IDE skills or MCP servers are required** to author or validate a spec; optional exporters exist for those ecosystems.

## Requirements

- Python **3.11+**
- Optional: `pip install 'openspec[openapi]'` for OpenAPI file validation during `validate` / `export` / `render`

## Install

From a checkout:

```bash
python3 -m venv .venv
source .venv/bin/activate   # or: . .venv/bin/activate.fish
pip install -e ".[openapi,dev]"
```

The package installs the **`openspec`** console script (`openspec.cli`).

### Training guide

For a complete end-to-end workflow (authoring, validate/check-openapi, classify, redact,
bundle/encrypt, adapters, CI, RPM/UBI), see:

- [`docs/training/complete-workflow.md`](docs/training/complete-workflow.md)
- [`docs/training/developer-workflow.md`](docs/training/developer-workflow.md)
- [`docs/training/release-engineer-workflow.md`](docs/training/release-engineer-workflow.md)
- [`docs/training/security-reviewer-workflow.md`](docs/training/security-reviewer-workflow.md)

### `rhspecs` wrapper (bash)

This repository includes [`bin/rhspecs`](bin/rhspecs), a small bash front end that invokes the same Python modules as `openspec`. Use it when you prefer a single script on `PATH` without relying on the pip entry point.

```bash
chmod +x bin/rhspecs
export PATH="/path/to/rhspecs/repo/bin:$PATH"
rhspecs validate examples/golden/spec
```

| Environment variable | Meaning |
|----------------------|--------|
| `RHSPECS_PYTHON` | Python executable to use. If unset, the wrapper uses **`.venv/bin/python`** in the repo root when present, otherwise **`python3`**. |
| `PYTHONPATH` | When the wrapper lives next to the `openspec` package in a git checkout, it **prepends the repo root** so `python -m openspec…` works without `pip install -e`. |

Wrapper subcommands:

| Invocation | Delegates to |
|------------|----------------|
| `rhspecs validate`, `export`, `render`, `diff`, `check-openapi`, … | `python -m openspec.cli …` |
| `rhspecs skills-export …` | `python -m openspec.adapters.skills_export …` |
| `rhspecs mcp-export …` | `python -m openspec.adapters.mcp_export …` |
| `rhspecs help` (also `-h` / `--help` on the wrapper only) | Prints wrapper usage |

Any other first argument is forwarded to `openspec.cli` (forward compatibility).

---

## CLI reference (`openspec` / `python -m openspec.cli`)

Invocations:

- `openspec …` (after `pip install -e .`)
- `python -m openspec.cli …`
- `rhspecs …` (see [wrapper](#rhspecs-wrapper-bash))

Global behavior:

- Running `openspec` with no arguments prints Typer help and exits with code **2** (Typer default).
- Per-command help: `openspec <command> --help`.

### `validate`

Load and validate a spec directory (expects `manifest.yaml` and the conventional layout).

```text
openspec validate <path>
```

| Argument | Required | Description |
|----------|----------|-------------|
| `path` | yes | Directory containing `manifest.yaml`. |

**Exit codes:** `0` on success; `1` on load/validation errors.

---

### `export`

Emit **canonical JSON** (sorted keys) for agents, diffing, or archival.

```text
openspec export [OPTIONS] <path>
```

| Argument / option | Required | Description |
|-------------------|----------|-------------|
| `path` | yes | Spec directory. |
| `--out`, `-o` | no | Write JSON to this file. If omitted, JSON is written to **stdout**. |

Validation runs first; warnings (e.g. missing optional OpenAPI validator) go to **stderr**; hard errors fail the command.

**Exit codes:** `0` on success; `1` on validation or I/O errors.

---

### `render`

Render a **Markdown** document for humans.

```text
openspec render [OPTIONS] <path>
```

| Argument / option | Required | Description |
|-------------------|----------|-------------|
| `path` | yes | Spec directory. |
| `--out`, `-o` | no | Write Markdown to this file. If omitted, Markdown is written to **stdout**. |

**Exit codes:** `0` on success; `1` on validation or I/O errors.

---

### `diff`

Compare two specs by canonical JSON (directories are loaded and exported; `.json` files are normalized through the model).

```text
openspec diff <left> <right>
```

| Argument | Required | Description |
|----------|----------|-------------|
| `left` | yes | Left spec: directory or `.json` file. |
| `right` | yes | Right spec: directory or `.json` file. |

Unified diff is written to **stdout**. **Exit code `1`** if there is any difference (typical for CI gates); **`0`** if identical.

---

### `check-openapi`

Ensure every scenario `trace.operation_id` (when set) exists as an `operationId` in the given OpenAPI document.

```text
openspec check-openapi <spec_dir> <openapi_file>
```

| Argument | Required | Description |
|----------|----------|-------------|
| `spec_dir` | yes | Spec directory. |
| `openapi_file` | yes | OpenAPI **YAML or JSON** file (e.g. the REST contract referenced under `interfaces/`). |

**Exit codes:** `0` if all traced operation IDs exist; `1` on mismatch or load errors.

---

### `bundle`

Create a **gzip tar** of a spec directory for CI handoff. Top-level noise (`.git`, `.venv`, pytest/ruff caches) is excluded.

```text
openspec bundle <path> --out FILE.tar.gz [--encrypt] [--key-env NAME]
```

| Argument / option | Required | Description |
|-------------------|----------|-------------|
| `path` | yes | Spec root directory. |
| `--out`, `-o` | yes | Output path (typically `.tar.gz`). |
| `--encrypt` | no | If set, encrypt the tarball with **Fernet** using the key from `--key-env`. |
| `--key-env` | no | Environment variable holding the Fernet key (default: `OPENSPEC_ENCRYPTION_KEY`). |

---

### `encrypt` / `decrypt`

Encrypt or decrypt a **single file** with Fernet (same key format as `bundle --encrypt`).

```text
openspec encrypt <path> --out FILE.enc [--key-env NAME]
openspec decrypt <path> --out FILE [--key-env NAME]
```

| Argument / option | Required | Description |
|-------------------|----------|-------------|
| First argument | yes | Input file path. |
| `--out`, `-o` | yes | Output path. |
| `--key-env` | no | Env var for the key (default: `OPENSPEC_ENCRYPTION_KEY`). |

Generate a key once (store in your secret manager):

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

---

### `classify`

Enforce **visibility** before shipping to a given audience. Uses `visibility` on capabilities, scenarios, and interface refs (unset means **internal**). The most restrictive of capability vs scenario visibility wins.

```text
openspec classify <path> --release-target public|partner|internal
    [--require-explicit-visibility] [--strict-decisions]
```

| Option | Description |
|--------|-------------|
| `--release-target` | `public` — only effectively **public** scenarios; `partner` — public or partner; `internal` — no visibility check. |
| `--require-explicit-visibility` | Fail if any capability or scenario lacks an explicit `visibility` field. |
| `--strict-decisions` | For `public`/`partner`, fail if **any** `decisions.yaml` entries exist (guards naive `cp -r spec/` releases). |

Also checks that each traced `interface_id` is at least as **open** as the scenario (e.g. a public scenario cannot point at an internal-only interface record).

**Exit codes:** `0` if allowed; `1` if validation or policy fails.

---

### `redact`

Emit a **sanitized** multi-file spec tree for `--profile public` or `partner`: drops ADRs, clears product/technical context, filters glossary/NFRs/interfaces by visibility, keeps only scenarios allowed for that profile, and writes an **OpenAPI subset** (only `operationId`s still referenced) unless `--no-openapi-subset` is set.

```text
openspec redact <path> --profile public|partner --out <dir> [--no-openapi-subset]
```

| Option | Description |
|--------|-------------|
| `--profile` | `public` or `partner`. |
| `--out`, `-o` | Output directory (created). |
| `--no-openapi-subset` | Copy OpenAPI files verbatim instead of filtering operations. |

Runs validation on the output tree before succeeding.

---

## Optional adapters

These are **thin exporters** over the same validated model. They are not required for authoring specs.

### Skills pack (`skills-export`)

Writes `SKILL.md` plus `spec.json` for toolchains that consume Cursor-style skill folders.

```text
python -m openspec.adapters.skills_export <spec_dir> --out <dir>
rhspecs skills-export <spec_dir> --out <dir>
```

| Argument / option | Required | Description |
|-------------------|----------|-------------|
| `spec_dir` | yes | Spec root (`manifest.yaml`). |
| `--out`, `-o` | yes | Output directory for the pack (created if needed). |

### MCP resource JSON (`mcp-export`)

Writes a JSON document with a `resources` array embedding the canonical spec as `text`.

```text
python -m openspec.adapters.mcp_export <spec_dir> --out <file> [--uri URI]
rhspecs mcp-export <spec_dir> --out <file> [--uri URI]
```

| Argument / option | Required | Description |
|-------------------|----------|-------------|
| `spec_dir` | yes | Spec root (`manifest.yaml`). |
| `--out`, `-o` | yes | Output JSON file. |
| `--uri` | no | Resource URI string (default: `openspec://canonical`). |

---

## Spec layout

See [`examples/golden/spec/`](examples/golden/spec/) for a reference multi-file layout (`manifest.yaml`, `context.yaml`, `capabilities/*.yaml`, `interfaces/`, …).

Optional **`visibility`** (`public` \| `partner` \| `internal`) may appear on capabilities, scenarios, interfaces, glossary entries, NFRs, and decisions. It drives [`classify`](#classify) and [`redact`](#redact); omitted fields are treated as **internal** for classification.

---

## Security and confidentiality

If specs are sensitive (product intent, security posture, partner-specific behavior), use the **[security documentation](docs/security/README.md)**:

- [Threat model](docs/security/threat-model.md) (assets, actors, where specs must not live)
- [IAM and encryption](docs/security/controls-iam-encryption.md) (including ephemeral CI decrypt)
- [Release redaction and CI gates](docs/security/release-redaction.md)
- [Agent guardrails and profiles](docs/security/agent-profiles.md)
- [Leakage hygiene checklist](docs/security/leakage-hygiene.md)

---

## CI and review

- Run `openspec validate spec/` (or `rhspecs validate spec/`) in CI.
- Optionally: `openspec check-openapi spec/ path/to/openapi.yaml`.
- PR expectations: [`docs/pr-checklist.md`](docs/pr-checklist.md).
- Example workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

---

## RPM packaging (RHEL/Red Hat derivatives)

This repository ships an RPM spec at [`packaging/rhspecs.spec`](packaging/rhspecs.spec) that installs executables to `/usr/local/bin`:

- `/usr/local/bin/rhspecs` (bash wrapper)
- `/usr/local/bin/openspec` (Python console script)

Build steps:

```bash
VERSION=0.1.0
mkdir -p ~/rpmbuild/{BUILD,RPMS,SOURCES,SPECS,SRPMS}
tar -czf ~/rpmbuild/SOURCES/rhspecs-${VERSION}.tar.gz --transform "s,^,rhspecs-${VERSION}/," \
  pyproject.toml README.md bin/ openspec/ docs/ examples/ tests/ packaging/
cp packaging/rhspecs.spec ~/rpmbuild/SPECS/
rpmbuild -bb ~/rpmbuild/SPECS/rhspecs.spec
```

Install:

```bash
sudo rpm -Uvh ~/rpmbuild/RPMS/noarch/rhspecs-${VERSION}-1*.noarch.rpm
```

---

## Container images (UBI)

Two separate container definitions are provided:

- [`containers/rpm-build/Containerfile`](containers/rpm-build/Containerfile) — builds RPMs.
- [`containers/runtime/Containerfile`](containers/runtime/Containerfile) — runs `rhspecs` from an RPM.

The RPM build path uses the tested lock file
[`packaging/requirements-openapi-locked.txt`](packaging/requirements-openapi-locked.txt)
to avoid broad version resolution during image builds.

Build RPM image and extract RPM artifact:

```bash
# Run from repository root so the context includes packaging/ and openspec/ trees.
podman build -f containers/rpm-build/Containerfile -t rhspecs:rpm-build .
rpm_cid="$(podman create rhspecs:rpm-build)"
mkdir -p build/rpms
podman cp "${rpm_cid}:/root/rpmbuild/RPMS/noarch/." build/rpms/
podman rm "${rpm_cid}"
```

Build runtime image from produced RPM:

```bash
cp build/rpms/rhspecs-*.noarch.rpm rhspecs.noarch.rpm
podman build -f containers/runtime/Containerfile \
  --build-arg RPM_FILE=rhspecs.noarch.rpm \
  -t rhspecs:runtime .
```

Run:

```bash
podman run --rm rhspecs:runtime --help
podman run --rm -v "$PWD/examples:/work/examples:Z" rhspecs:runtime validate /work/examples/golden/spec
```

---

## Publishing on GitHub

1. Push this repository (include `bin/rhspecs` if you want the wrapper in the default branch).
2. Enable GitHub Actions if you want the sample CI workflow to run.
3. In the repo **About** section, set the website or README as the entry point; the **CLI reference** above is intended to be the single source of truth for flags and exit codes.

---

## License

See [`pyproject.toml`](pyproject.toml) (project metadata).
