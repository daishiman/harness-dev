#!/usr/bin/env python3
# /// script
# name: dev-graph-common
# purpose: Share stdlib-only fail-closed process, JSON, containment, atomic-write, file-lock, identity, package-membership (is_package_member) and artifact-frontmatter (frontmatter_block) primitives.
# inputs: ["Python imports only"]
# outputs: ["Reusable helper functions"]
# requires-python: ">=3.10"
# dependencies: []
# contexts: [A, B, C, E]
# network: false
# write-scope: caller-defined atomic bytes/JSON target only
# ///
"""Shared stdlib-only safety primitives for dev-graph scripts."""
from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
from contextlib import ExitStack, contextmanager, suppress
from pathlib import Path
from typing import Any, BinaryIO, Callable, Iterator, Sequence


MARKDOWN_FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")
LEASE_EVENTS_LOCK = "leases.lock"


def markdown_fence_after(line: str, open_fence: str | None) -> str | None:
    """Return the fence still open after this Markdown line."""
    match = MARKDOWN_FENCE.match(line)
    if match is None:
        return open_fence
    marker, tail = match.groups()
    if open_fence is None:
        return marker if marker[0] == "~" or "`" not in tail else None
    if marker[0] == open_fence[0] and len(marker) >= len(open_fence) and not tail.strip():
        return None
    return open_fence


class ContractError(RuntimeError):
    """A fail-closed contract violation (exit 1)."""


class ParentNotDirectoryError(ContractError):
    """The parent of a write target (or one of its ancestors) exists but is not a directory.

    Kept distinct from FileExistsError so that create-only callers can tell "the target
    already exists" apart from "the target's parent path is occupied by a file".
    """


class LockBusyError(BlockingIOError):
    """A nonblocking acquisition lost to another holder of the lock."""


def _on_first_byte(fd: int, operation: Callable[[], None]) -> None:
    """Run a CRT byte-range call on byte zero, then put the file position back.

    msvcrt.locking counts from the OS file position. A buffered stream's seek(0)
    can be served from data it has already read, leaving that position elsewhere,
    so the descriptor is moved directly. Restoring it keeps the stream's own view
    of the file valid for a caller that reads or writes under the lock.
    """
    position = os.lseek(fd, 0, os.SEEK_CUR)
    os.lseek(fd, 0, os.SEEK_SET)
    try:
        operation()
    finally:
        os.lseek(fd, position, os.SEEK_SET)


@contextmanager
def lock_stream(stream: BinaryIO, *, shared: bool = False, blocking: bool = True) -> Iterator[None]:
    """Hold an open coordination file lock for the duration of the context.

    Windows CRT read locks are exclusive too, including when shared=True.
    """
    fd = stream.fileno()
    if os.name == "nt":
        import msvcrt

        # _locking can lock beyond EOF. Byte zero also covers existing empty
        # lock files without writing from a read-only caller.
        mode = msvcrt.LK_NBRLCK if shared else msvcrt.LK_NBLCK
        while True:
            try:
                _on_first_byte(fd, lambda: msvcrt.locking(fd, mode, 1))
            except OSError as exc:
                if exc.errno != errno.EACCES:
                    raise
                if not blocking:
                    raise LockBusyError(exc.errno, exc.strerror) from exc
                time.sleep(0.05)
            else:
                break

        def release() -> None:
            _on_first_byte(fd, lambda: msvcrt.locking(fd, msvcrt.LK_UNLCK, 1))
    elif os.name == "posix":
        import fcntl

        mode = fcntl.LOCK_SH if shared else fcntl.LOCK_EX
        try:
            fcntl.flock(fd, mode if blocking else mode | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise LockBusyError(exc.errno, exc.strerror) from exc

        def release() -> None:
            fcntl.flock(fd, fcntl.LOCK_UN)
    else:
        raise ContractError("この OS ではファイルロックを利用できません")
    try:
        yield
    except BaseException:
        # Closing the stream releases the lock as well. A failed release must
        # not replace the exception that is already leaving the body.
        with suppress(OSError):
            release()
        raise
    release()


@contextmanager
def lock_stream_or_busy(stream: BinaryIO, busy: Exception, *, shared: bool = False) -> Iterator[None]:
    """Take the lock without waiting and raise busy only when that acquisition loses.

    A LockBusyError raised later by the body, such as one from another lock,
    leaves unchanged instead of being reported as this lock's contention.
    """
    with ExitStack() as held:
        try:
            held.enter_context(lock_stream(stream, shared=shared, blocking=False))
        except LockBusyError as exc:
            raise busy from exc
        yield


def run(argv: Sequence[str], *, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        cp = subprocess.run(list(argv), cwd=cwd, text=True, capture_output=True, check=False)
    except OSError as exc:
        raise ContractError(f"cannot execute {argv[0]}: {exc}") from exc
    if check and cp.returncode:
        detail = (cp.stderr or cp.stdout).strip()
        raise ContractError(f"command failed ({cp.returncode}): {' '.join(argv)}: {detail}")
    return cp


def git(args: Sequence[str], root: Path, *, check: bool = True) -> str:
    return run(["git", "-C", str(root), *args], check=check).stdout.strip()


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractError(f"invalid JSON {path}: {exc}") from exc


def dump(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))


def json_bytes(value: Any) -> bytes:
    """Canonical readable JSON used by graph files and immutable receipts."""
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def _ensure_parent_directory(parent: Path) -> None:
    """Create ``parent`` (and missing ancestors) or raise ParentNotDirectoryError.

    ``Path.mkdir(parents=True, exist_ok=True)`` raises FileExistsError when the parent is a
    regular file and NotADirectoryError when a deeper ancestor is; both are reported as
    ParentNotDirectoryError so they never read as the create-only "target exists" signal.
    """
    for ancestor in (parent, *parent.parents):
        if ancestor.exists() or ancestor.is_symlink():
            if not ancestor.is_dir():
                raise ParentNotDirectoryError(f"parent path is not a directory: {ancestor}")
            break
    try:
        parent.mkdir(parents=True, exist_ok=True)
    except (FileExistsError, NotADirectoryError) as exc:
        raise ParentNotDirectoryError(f"parent path is not a directory: {parent}") from exc


def atomic_bytes(path: Path, data: bytes, *, create_only: bool = False) -> None:
    """Write complete bytes; create-only preserves an existing target and raises FileExistsError.

    FileExistsError means only that the target itself already exists. A parent path that is
    occupied by a non-directory raises ParentNotDirectoryError (a ContractError) instead.
    The file is created with the umask-derived mode, like an ordinary ``open(..., "w")``.
    """
    _ensure_parent_directory(path.parent)
    fd, temp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        # mkstemp creates 0o600; give the target the same mode an ordinary create would get.
        os.fchmod(fd, 0o666 & ~_current_umask())
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if create_only:
            os.link(temp, path)
        else:
            os.replace(temp, path)
    finally:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass


def _current_umask() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return mask


def atomic_json(path: Path, value: Any, *, create_only: bool = False) -> None:
    atomic_bytes(path, json_bytes(value), create_only=create_only)


LINE_BREAKERS = {"\x85": "\\u0085", "\u2028": "\\u2028", "\u2029": "\\u2029"}


def frontmatter_block(node: dict[str, Any], keys: list[str], unmanaged: list[str] | None = None) -> str:
    """The artifact frontmatter both C02 writers emit (build-graph-node and register-package)."""
    # One JSON value per line: escape the code points str.splitlines() treats as line ends.
    rows = []
    for key in keys:
        # sort_keys matches graph.json, so an update re-serialising a node read back from the graph moves no keys.
        value = json.dumps(node[key], ensure_ascii=False, sort_keys=True)
        for raw, escaped in LINE_BREAKERS.items():
            value = value.replace(raw, escaped)
        rows.append(f"{key}: {value}\n")
    return "---\n" + "".join(rows) + "".join(unmanaged or []) + "---\n"


PACKAGE_KEYS = frozenset({"parent_feature", "feature_package_id", "phase_ref"})


def is_package_member(node: dict[str, Any]) -> bool:
    return any(node.get(key) is not None for key in PACKAGE_KEYS)


def contained(path: Path, root: Path, *, must_exist: bool = True) -> Path:
    candidate = path.resolve(strict=must_exist)
    authority = root.resolve(strict=True)
    try:
        candidate.relative_to(authority)
    except ValueError as exc:
        raise ContractError(f"path escapes authority root: {candidate} not within {authority}") from exc
    return candidate


def repository_eval_root(root: Path) -> Path:
    """Return a real repository-owned eval-log directory, rejecting symlink roots."""
    authority = root.resolve(strict=True)
    logical = authority / "eval-log"
    if logical.is_symlink():
        raise ContractError("repository eval-log root must not be a symbolic link")
    logical.mkdir(parents=True, exist_ok=True)
    resolved = contained(logical, authority, must_exist=True)
    if not resolved.is_dir():
        raise ContractError("repository eval-log root is not a directory")
    return resolved


def stable_id(prefix: str, *parts: str, size: int = 16) -> str:
    digest = hashlib.sha256("\0".join(parts).encode()).hexdigest()[:size]
    return f"{prefix}{digest}"


def utc_now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
