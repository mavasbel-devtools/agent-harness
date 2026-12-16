# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The digest list: "{sha256}  {path}" per installed file.

Text is decoded from bytes with surrogate escapes, so every byte of a path or
a list line survives a round trip unchanged, as it did through the shell.
"""

import hashlib
from pathlib import Path
from typing import cast

from tools.common.ports import FileSystem
from tools.installer.paths import TEMPORARY_SUFFIX, removable_parents

BLANKS = " \t"
SKIPPED = ".DS_Store"
# The mode a shell redirection creates a file with, before the umask.
NEW_FILE_MODE = 0o666
# The shell commands whose failure messages the installer repeats.
RM = "rm"
CP = "cp"
MKDIR = "mkdir"


class CommandError(Exception):
    """A step failed; the text is what the replaced shell command printed."""


def failed(command: str, error: OSError) -> CommandError:
    """Return the error of a failed `rm`, `cp` or `mkdir` with its message."""
    filename = cast("object", error.filename)
    return CommandError(f"{command}: {filename}: {error.strerror}")


def decode(data: bytes) -> str:
    """Return the text of file bytes, keeping undecodable bytes."""
    return data.decode("utf-8", "surrogateescape")


def encode(text: str) -> bytes:
    """Return the bytes decode() read."""
    return text.encode("utf-8", "surrogateescape")


def parse_list(text: str) -> list[tuple[str, str]]:
    """Split each complete line like `read -r sum f` with the default IFS.

    A last line without a newline is not read, as `while read` skips it.
    """
    entries = []
    for line in text.split("\n")[:-1]:
        fields = line.lstrip(BLANKS)
        end = next(
            (index for index, char in enumerate(fields) if char in BLANKS),
            len(fields),
        )
        entries.append((fields[:end], fields[end:].strip(BLANKS)))
    return entries


def lines(*texts: str) -> list[str]:
    """Return the non-empty lines of the texts, as `printf | grep -v '^$'`."""
    return [line for text in texts for line in text.split("\n") if line]


def merge(new: str, old: "str | None") -> str:
    """Return the new and earlier lines, unique and in C byte order."""
    merged = sorted(set(lines(new, old or "")), key=encode)
    return "".join(line + "\n" for line in merged)


def file_digest(fs: FileSystem, path: Path) -> str:
    """Return the file's SHA-256, or "" when it cannot be read (as `sha`)."""
    try:
        data = fs.read_bytes(path)
    except OSError:
        return ""
    return hashlib.sha256(data).hexdigest()


def source_inventory(fs: FileSystem, src: Path) -> str:
    """Return "{sha256}  {path}" for every regular file below src, C byte order.

    Equal to `find . -type f ! -name .DS_Store | LC_ALL=C sort` with the
    digests; unreadable folders are skipped and the text has no final newline.
    """
    names = []
    for folder, _, files in fs.walk(src, strict=False):
        for name in files:
            path = Path(folder, name)
            if name != SKIPPED and fs.is_file(path) and not fs.is_symlink(path):
                names.append(path.relative_to(src).as_posix())
    names.sort(key=encode)
    return "\n".join(file_digest(fs, src / name) + "  " + name for name in names)


def read_text(fs: FileSystem, path: Path) -> str:
    """Return a file's text, or "" when it cannot be read."""
    try:
        return decode(fs.read_bytes(path))
    except OSError:
        return ""


def write_list(fs: FileSystem, path: Path, text: str) -> None:
    """Write the list through {path}.harness-tmp, then rename it over path."""
    temporary = Path(str(path) + TEMPORARY_SUFFIX)
    remove_if_present(fs, temporary)
    fs.create_exclusive(temporary, encode(text), NEW_FILE_MODE, sync=False)
    fs.replace(temporary, path)


def remove_if_present(fs: FileSystem, path: Path) -> None:
    """Remove a file; a missing one is not an error (`rm -f`)."""
    try:
        fs.unlink(path)
    except FileNotFoundError:
        pass
    except OSError as error:
        raise failed(RM, error) from error


def remove_empty_parents(fs: FileSystem, dst: Path, name: str) -> list[str]:
    """Remove the entry's empty folders deepest first; return the removed ones."""
    removed = []
    for folder in removable_parents(name):
        try:
            fs.rmdir(dst / folder)
        except OSError:
            break
        removed.append(folder)
    return removed


def entry_matches(listing: str, digest: str, name: str) -> bool:
    """Return whether a line of the listing is exactly "{digest}  {name}"."""
    return digest + "  " + name in listing.split("\n")
