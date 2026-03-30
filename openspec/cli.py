"""CLI: validate, export, render, diff, check-openapi, bundle, encrypt, classify, redact."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated, Literal

import typer
from rich.console import Console

from openspec.bundle_crypto import (
    bundle_and_encrypt,
    bundle_spec_dir,
    decrypt_file,
    encrypt_file,
    encryption_key_from_env,
)
from openspec.diff_specs import diff_specs
from openspec.export_json import export_json
from openspec.openapi_check import check_traces_against_openapi
from openspec.redact import redact_document, write_redacted_tree
from openspec.render_md import render_markdown
from openspec.validate_semantic import validate_spec_dir
from openspec.visibility import (
    ReleaseTarget,
    classify_violations,
    require_explicit_visibility_violations,
)

app = typer.Typer(add_completion=False, no_args_is_help=True)
console = Console(stderr=True)


def _print_messages_and_failed(messages: list[str]) -> bool:
    """Print messages; return True if any hard (non-warning) message."""
    failed = False
    for m in messages:
        if m.lower().startswith("warning:"):
            console.print(f"[yellow]{m}[/yellow]")
        else:
            console.print(f"[red]{m}[/red]")
            failed = True
    return failed


@app.command()
def validate(
    path: Annotated[Path, typer.Argument(help="Spec directory (contains manifest.yaml)")],
) -> None:
    """Load and validate a spec directory."""
    try:
        doc, messages = validate_spec_dir(path)
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]error:[/red] {e}")
        raise typer.Exit(code=1) from e

    if _print_messages_and_failed(messages):
        console.print("[red]validation failed[/red]")
        raise typer.Exit(code=1)

    console.print(
        f"[green]ok[/green] — {doc.manifest.id} v{doc.manifest.version} "
        f"({len(doc.capabilities)} capabilities)"
    )


@app.command("export")
def export_cmd(
    path: Annotated[Path, typer.Argument(help="Spec directory")],
    out: Annotated[
        Path | None,
        typer.Option("--out", "-o", help="Write JSON to file (default: stdout)"),
    ] = None,
) -> None:
    """Emit canonical JSON for agents and diff."""
    try:
        doc, messages = validate_spec_dir(path)
        if _print_messages_and_failed(messages):
            raise typer.Exit(code=1)
        text = export_json(doc)
    except typer.Exit:
        raise
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]error:[/red] {e}")
        raise typer.Exit(code=1) from e

    if out:
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"[green]wrote[/green] {out}")
    else:
        sys.stdout.write(text + "\n")


@app.command()
def render(
    path: Annotated[Path, typer.Argument(help="Spec directory")],
    out: Annotated[
        Path | None,
        typer.Option("--out", "-o", help="Write Markdown to file (default: stdout)"),
    ] = None,
) -> None:
    """Render human-readable Markdown."""
    try:
        doc, messages = validate_spec_dir(path)
        if _print_messages_and_failed(messages):
            raise typer.Exit(code=1)
        text = render_markdown(doc)
    except typer.Exit:
        raise
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]error:[/red] {e}")
        raise typer.Exit(code=1) from e

    if out:
        out.write_text(text, encoding="utf-8")
        console.print(f"[green]wrote[/green] {out}")
    else:
        sys.stdout.write(text)


@app.command()
def diff(
    left: Annotated[Path, typer.Argument(help="Left spec dir or .json")],
    right: Annotated[Path, typer.Argument(help="Right spec dir or .json")],
) -> None:
    """Unified diff of canonical JSON for two specs."""
    try:
        delta = diff_specs(left, right)
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]error:[/red] {e}")
        raise typer.Exit(code=1) from e
    sys.stdout.write(delta)
    if delta:
        raise typer.Exit(code=1)


@app.command("check-openapi")
def check_openapi(
    spec: Annotated[Path, typer.Argument(help="Spec directory")],
    openapi: Annotated[Path, typer.Argument(help="OpenAPI YAML/JSON file")],
) -> None:
    """Ensure trace.operation_id values exist in the OpenAPI document."""
    try:
        errors = check_traces_against_openapi(spec, openapi)
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]error:[/red] {e}")
        raise typer.Exit(code=1) from e
    if errors:
        for e in errors:
            console.print(f"[red]{e}[/red]")
        raise typer.Exit(code=1)
    console.print("[green]openapi trace check passed[/green]")


@app.command()
def bundle(
    path: Annotated[Path, typer.Argument(help="Spec directory to archive")],
    out: Annotated[Path, typer.Option("--out", "-o", help="Output .tar.gz path")],
    encrypt: Annotated[
        bool,
        typer.Option("--encrypt", help="Encrypt tarball with Fernet (key from --key-env)"),
    ] = False,
    key_env: Annotated[
        str,
        typer.Option(
            "--key-env",
            help="Env var for Fernet key (default OPENSPEC_ENCRYPTION_KEY)",
        ),
    ] = "OPENSPEC_ENCRYPTION_KEY",
) -> None:
    """Create a gzip tar of the spec directory (excludes .git, .venv, caches)."""
    try:
        if encrypt:
            key = encryption_key_from_env(key_env)
            bundle_and_encrypt(path, out, key=key)
        else:
            bundle_spec_dir(path, out)
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]error:[/red] {e}")
        raise typer.Exit(code=1) from e
    console.print(f"[green]wrote[/green] {out}")


@app.command()
def encrypt(
    path_in: Annotated[
        Path,
        typer.Argument(help="File to encrypt (e.g. bundle.tar.gz)"),
    ],
    out: Annotated[Path, typer.Option("--out", "-o", help="Output ciphertext path")],
    key_env: Annotated[
        str,
        typer.Option("--key-env", help="Env var holding Fernet key"),
    ] = "OPENSPEC_ENCRYPTION_KEY",
) -> None:
    """Encrypt a file with Fernet (symmetric); key from environment."""
    try:
        key = encryption_key_from_env(key_env)
        encrypt_file(path_in, out, key=key)
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]error:[/red] {e}")
        raise typer.Exit(code=1) from e
    console.print(f"[green]wrote[/green] {out}")


@app.command()
def decrypt(
    path_in: Annotated[Path, typer.Argument(help="Encrypted file")],
    out: Annotated[Path, typer.Option("--out", "-o", help="Output plaintext path")],
    key_env: Annotated[
        str,
        typer.Option("--key-env", help="Env var holding Fernet key"),
    ] = "OPENSPEC_ENCRYPTION_KEY",
) -> None:
    """Decrypt a file produced by openspec encrypt or bundle --encrypt."""
    try:
        key = encryption_key_from_env(key_env)
        decrypt_file(path_in, out, key=key)
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]error:[/red] {e}")
        raise typer.Exit(code=1) from e
    console.print(f"[green]wrote[/green] {out}")


@app.command()
def classify(
    path: Annotated[Path, typer.Argument(help="Spec directory")],
    release_target: Annotated[
        ReleaseTarget,
        typer.Option(
            "--release-target",
            help="public | partner | internal — which audience the build ships to",
        ),
    ],
    require_explicit_visibility: Annotated[
        bool,
        typer.Option(
            "--require-explicit-visibility",
            help="Fail if any capability or scenario omits visibility",
        ),
    ] = False,
    strict_decisions: Annotated[
        bool,
        typer.Option(
            "--strict-decisions",
            help="Fail public/partner targets if any ADR entries exist (naive copy protection)",
        ),
    ] = False,
) -> None:
    """
    Check visibility tags: fail if internal-only scenarios would ship to the given target.
    """
    try:
        doc, messages = validate_spec_dir(path)
        if _print_messages_and_failed(messages):
            raise typer.Exit(code=1)
    except typer.Exit:
        raise
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]error:[/red] {e}")
        raise typer.Exit(code=1) from e

    bad = classify_violations(
        doc,
        release_target,
        strict_decisions=strict_decisions,
    )
    if require_explicit_visibility:
        bad.extend(require_explicit_visibility_violations(doc))

    if bad:
        for line in bad:
            console.print(f"[red]{line}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]classify ok[/green] (release_target={release_target})")


@app.command()
def redact(
    path: Annotated[Path, typer.Argument(help="Source spec directory")],
    profile: Annotated[
        Literal["public", "partner"],
        typer.Option("--profile", help="public or partner"),
    ],
    out: Annotated[Path, typer.Option("--out", "-o", help="Output spec directory")],
    no_openapi_subset: Annotated[
        bool,
        typer.Option(
            "--no-openapi-subset",
            help="Copy OpenAPI files verbatim instead of filtering operations",
        ),
    ] = False,
) -> None:
    """Emit a sanitized multi-file spec tree and OpenAPI subset for partners/public."""
    try:
        doc, messages = validate_spec_dir(path)
        if _print_messages_and_failed(messages):
            raise typer.Exit(code=1)
        redacted = redact_document(doc, profile)
        write_redacted_tree(
            path,
            redacted,
            out,
            openapi_subset=not no_openapi_subset,
        )
        _, msg2 = validate_spec_dir(out)
        if _print_messages_and_failed(msg2):
            raise typer.Exit(code=1)
    except typer.Exit:
        raise
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]error:[/red] {e}")
        raise typer.Exit(code=1) from e
    console.print(f"[green]redacted spec written to[/green] {out}")


if __name__ == "__main__":
    app()
