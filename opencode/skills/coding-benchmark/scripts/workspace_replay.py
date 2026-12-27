# ruff: noqa: CPY001, INP001, EM101, EM102, TRY003, TRY301, T201, S603, S311, PLR0913, PLR0917, C901, PLR0915, PLR0912, N818, PERF401, E501, D401, B007, RUF100
# mypy: disable-error-code="misc"
"""Safely replay a declared case workspace in fresh scratch and capture results."""

from __future__ import annotations

import argparse
import hashlib
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


class Refusal(Exception):
    """The replay cannot run without path, manifest or output safety."""


def load_manifest(path: Path) -> tuple[Path, list[str], str]:
    """Validate the manifest shape before touching any workspace."""
    if not path.is_file():
        raise Refusal(f"manifest does not exist: {path}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise Refusal(f"invalid manifest JSON: {error}") from error
    if not isinstance(value, dict):
        raise Refusal("manifest must be a JSON object")
    root_text = value.get("source_root")
    files = value.get("files")
    adapter = value.get("adapter", "")
    if not isinstance(root_text, str) or not isinstance(files, list) or not files:
        raise Refusal("manifest requires source_root and non-empty files")
    if not all(isinstance(item, str) for item in files):
        raise Refusal("manifest files must be strings")
    if not isinstance(adapter, str):
        raise Refusal("manifest adapter must be a string")
    return Path(root_text), list(files), adapter


def checked_source(root: Path, relative: str) -> Path:
    """Resolve one declared file and reject escapes and symlinks."""
    candidate = Path(relative)
    if not relative or candidate.is_absolute() or ".." in candidate.parts:
        raise Refusal(f"unsafe manifest path: {relative!r}")
    source = root / candidate
    if not source.exists() or source.is_symlink() or not source.is_file():
        raise Refusal(f"missing or unsafe source file: {relative}")
    resolved_root = root.resolve()
    resolved = source.resolve()
    # pragma: no mutate  equivalent: ReplaceComparisonOperator_NotEq_IsNot: an accepted source is a file under the root directory, so resolved_root != resolved always holds just as identity does
    if resolved_root != resolved and resolved_root not in resolved.parents:
        raise Refusal(f"path escapes source_root: {relative}")
    return source


def file_digest(path: Path) -> str:
    """Return one file's SHA-256 digest."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(argv: list[str]) -> int:
    """Parse arguments, replay into scratch and write exclusive evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args(argv)
    try:
        if args.timeout <= 0:
            raise Refusal("timeout must be positive")
        if args.output.exists():
            raise Refusal(f"output already exists: {args.output}")
        root, files, adapter_text = load_manifest(args.manifest)
        if not root.is_dir():
            raise Refusal(f"source_root does not exist: {root}")
        sources = [(relative, checked_source(root, relative)) for relative in files]
        original = {relative: file_digest(path) for relative, path in sources}
        args.output.mkdir(parents=True, exist_ok=False)
        try:
            with tempfile.TemporaryDirectory(prefix="workspace-replay-") as scratch:
                scratch_root = Path(scratch)
                for relative, source in sources:
                    target = scratch_root / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
                adapter_evidence: dict[str, object] = {"status": "not-run"}
                if adapter_text.strip():
                    adapter = shlex.split(adapter_text)
                    try:
                        result = subprocess.run(
                            adapter,
                            cwd=scratch_root,
                            capture_output=True,
                            text=True,
                            timeout=args.timeout,
                            check=False,
                        )
                        adapter_evidence = {
                            "status": "ok" if result.returncode == 0 else "failed",
                            "exit_status": result.returncode,
                            "stdout": result.stdout[-2000:],
                            "stderr": result.stderr[-2000:],
                        }
                    except subprocess.TimeoutExpired:
                        adapter_evidence = {"status": "timeout"}
                    except OSError as error:
                        adapter_evidence = {
                            "status": "adapter-error",
                            "error": str(error),
                        }
                changed: list[str] = []
                created: list[str] = []
                for path in sorted(scratch_root.rglob("*")):
                    if not path.is_file():
                        continue
                    relative = str(path.relative_to(scratch_root))
                    if relative not in original:
                        created.append(relative)
                    elif file_digest(path) != original[relative]:
                        changed.append(relative)
            cleanup_verified = not scratch_root.exists()
            payload = {
                "schema": "workspace-replay/v1",
                "files": files,
                "adapter": adapter_evidence,
                "changed": changed,
                "created": created,
                "cleanup_verified": cleanup_verified,
            }
            result_path = args.output / "result.json"
            with result_path.open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        except (OSError, ValueError) as error:
            result_path = args.output / "result.json"
            if result_path.exists():
                result_path.unlink()
            args.output.rmdir()
            raise Refusal(f"cannot write replay evidence: {error}") from error
    except Refusal as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"replay: {len(files)} files, cleanup {cleanup_verified}")
    return 0


def main() -> int:
    """Run from the process arguments."""
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
