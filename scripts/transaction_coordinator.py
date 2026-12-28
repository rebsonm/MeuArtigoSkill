"""Conservative cross-operation interlock for local research journals.

The four existing journals protect overlapping canonical registers. Their
presence blocks OTHER operations and recovery so two workflows cannot
silently clobber each other's scientific or bibliographic state. The additional local OS lock serializes cooperating write paths; independent
direct file writers are outside this protocol. No remote Drive or human authenticity guarantee is made.
"""
from __future__ import annotations

from pathlib import Path

MGMT = "00_Gestao_e_Continuidade"
JOURNALS = {
    "bibliographic": ".pending_bibliographic_import",
    "method_route": ".pending_method_route_change",
    "gate_snapshot": ".pending_gate_snapshot",
    "cada_continuity": ".pending_cada_continuity",
}


class ConflictingResearchTransaction(ValueError):
    """A distinct pending journal requires explicit reconciliation."""


def active_journals(root: Path) -> set[str]:
    mgmt = Path(root) / MGMT
    return {name for name, marker in JOURNALS.items()
            if (mgmt / marker).exists() or (mgmt / marker).is_symlink()}


def require_no_conflict(root: Path, *, allow: tuple[str, ...] = ()) -> None:
    active = active_journals(root) - set(allow)
    if active:
        raise ConflictingResearchTransaction(
            "OTHER_PENDING_RESEARCH_TRANSACTION_REQUIRES_RECOVERY: "
            + ", ".join(sorted(active)))

# Protect cooperating local writers with an OS-backed, nonblocking lock.
# File existence is not the lock; the kernel releases it when a process dies.
# This is deliberately not a distributed lock for Drive or network mounts.
from contextlib import contextmanager
from functools import wraps
import os
import threading
import hashlib
import tempfile
import stat

_local = threading.local()


@contextmanager
def project_write_lock(root: Path):
    root = Path(root).resolve()
    mgmt = root / MGMT
    if not mgmt.is_dir() or mgmt.is_symlink():
        raise ConflictingResearchTransaction("CANONICAL_MANAGEMENT_DIRECTORY_MISSING_OR_UNSAFE")
    held = getattr(_local, "held", None)
    if held is None or getattr(_local, "pid", None) != os.getpid():
        held = _local.held = set()
        _local.pid = os.getpid()
    if root in held:
        yield
        return
    # Stable per-user local directory, never shipped or included in canonical evidence.
    lock_dir = Path(tempfile.gettempdir()) / ("meu-artigo-locks-" + str(getattr(os, "getuid", lambda: "local")()))
    lock_dir.mkdir(mode=0o700, exist_ok=True)
    info = lock_dir.lstat()
    if not stat.S_ISDIR(info.st_mode) or (os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077)):
        raise ConflictingResearchTransaction("UNSAFE_LOCAL_LOCK_DIRECTORY")
    path = lock_dir / (hashlib.sha256(os.path.normcase(str(root)).encode()).hexdigest()+".lock")
    if path.is_symlink():
        raise ConflictingResearchTransaction("UNSAFE_LOCAL_WRITE_LOCK")
    fd = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "r+b") as stream:
        try:
            if os.name == "posix":
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            elif os.name == "nt":
                import msvcrt
                if not os.fstat(stream.fileno()).st_size:
                    stream.write(b"0")
                    stream.flush()
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                raise ConflictingResearchTransaction("LOCAL_LOCK_UNSUPPORTED")
        except OSError as exc:
            raise ConflictingResearchTransaction("LOCAL_RESEARCH_WRITE_IN_PROGRESS") from exc
        held.add(root)
        try:
            yield
        finally:
            held.remove(root)
            # Closing the descriptor releases the lock, including on errors.


def serialized_project_write(fn):
    @wraps(fn)
    def wrapper(root, *args, **kwargs):
        with project_write_lock(root):
            return fn(root, *args, **kwargs)
    return wrapper


def serialized_project_args(fn):
    @wraps(fn)
    def wrapper(args):
        with project_write_lock(Path(args.project)):
            return fn(args)
    return wrapper
