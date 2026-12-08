# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Private helpers for writing files strictly inside a destination directory.

``transfer_manager.download_many_to_path`` validates that every destination
path resolves inside ``destination_directory`` before any download starts. The
actual file is opened later, inside a thread or process worker, so a directory
component that is replaced by a symbolic link in between could redirect the
write outside of ``destination_directory`` (a symlink TOCTOU race).

The helpers in this module close that window by performing the containment
check at the time of use. On POSIX platforms every path component is opened
relative to a pinned directory file descriptor with ``O_NOFOLLOW``, so the
file that is created, truncated, removed or has its mtime updated is
guaranteed to live inside the destination root. Platforms lacking ``dir_fd``
support (e.g. Windows) use a best-effort verify-before-truncate fallback.
"""

from __future__ import annotations

import errno
import os
import stat
from pathlib import Path
from types import TracebackType
from typing import BinaryIO, Optional, Sequence, Tuple, Type, Union

try:
    import fcntl
except ImportError:  # pragma: NO COVER  (Windows)
    fcntl = None

from google.cloud.storage.exceptions import InvalidPathError

_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_NONBLOCK = getattr(os, "O_NONBLOCK", 0)
_O_BINARY = getattr(os, "O_BINARY", 0)
_O_NOINHERIT = getattr(os, "O_NOINHERIT", 0)

_DIR_FLAGS = os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC
_LEAF_FLAGS = (
    os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _O_NOFOLLOW | _O_NONBLOCK | _O_CLOEXEC
)
_LEAF_EXCL_FLAGS = (
    os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_NONBLOCK | _O_CLOEXEC
)
_FALLBACK_LEAF_FLAGS = os.O_WRONLY | os.O_CREAT | _O_BINARY | _O_NOINHERIT
_FALLBACK_LEAF_EXCL_FLAGS = (
    os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_BINARY | _O_NOINHERIT
)

# Whether descriptor-relative (``dir_fd``) operations with ``O_NOFOLLOW`` are
# available. False on Windows; tests monkeypatch it to cover the fallback.
SAFE_OPEN_SUPPORTED = (
    os.open in os.supports_dir_fd
    and os.stat in os.supports_dir_fd
    and os.unlink in os.supports_dir_fd
    and os.mkdir in os.supports_dir_fd
    and os.utime in os.supports_fd
    and hasattr(os, "O_NOFOLLOW")
    and hasattr(os, "O_DIRECTORY")
    and fcntl is not None
)


class _ContainedPath(str):
    """A destination filename that must stay inside ``destination_root``.

    Behaves exactly like the plain ``str`` path (so it can be passed anywhere a
    filename is accepted) while carrying the canonical destination root along
    to the worker that performs the download. It survives pickling, so it
    works for both THREAD and PROCESS workers.
    """

    __slots__ = ("destination_root", "exclusive")

    def __new__(
        cls,
        path: str,
        destination_root: Union[str, os.PathLike[str]],
        exclusive: bool = False,
    ) -> _ContainedPath:
        self = super().__new__(cls, path)
        self.destination_root = str(destination_root)
        self.exclusive = bool(exclusive)
        return self

    def __reduce__(self) -> Tuple[Type[_ContainedPath], Tuple[str, str, bool]]:
        return (
            _ContainedPath,
            (str(self), self.destination_root, self.exclusive),
        )


class _SkippedFileExists(object):
    """Picklable sentinel returned by a worker when an exclusive open skips."""


def _not_contained(path: str, root: str) -> InvalidPathError:
    return InvalidPathError(f"{path} is not contained within {root}")


def _relative_parts(root: str, path: str) -> Tuple[str, ...]:
    """Return the path components of ``path`` below ``root`` (may be empty)."""
    try:
        parts = Path(path).relative_to(Path(root)).parts
    except ValueError:
        raise _not_contained(path, root) from None
    if any(part in (".", "..") for part in parts):
        raise _not_contained(path, root)
    return parts


def relative_parts_within(root: str, path: str) -> Tuple[str, ...]:
    """Return the non-empty components of ``path`` strictly inside ``root``.

    :raises: :exc:`~google.cloud.storage.exceptions.InvalidPathError` if
        ``path`` is not strictly inside ``root``.
    """
    parts = _relative_parts(root, path)
    if not parts:
        raise _not_contained(path, root)
    return parts


def _is_symlink_at(name: str, dir_fd: int) -> bool:
    """Return True if ``name`` (relative to ``dir_fd``) is a symbolic link."""
    try:
        st = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    except OSError:
        return False
    return stat.S_ISLNK(st.st_mode)


def _open_root(root: str) -> int:
    """Open the canonical ``root`` directory without following symlinks."""
    try:
        fd = os.open(root, _DIR_FLAGS)
    except OSError as err:
        if os.path.islink(root):
            raise _not_contained(root, root) from err
        raise
    try:
        if not os.path.samestat(os.fstat(fd), os.lstat(root)):
            raise _not_contained(root, root)
        # Best-effort detection of a swapped ancestor of the root.
        if str(Path(root).resolve(strict=True)) != str(Path(root)):
            raise _not_contained(root, root)
    except BaseException:
        os.close(fd)
        raise
    return fd


def _walk(
    fd: int, parts: Sequence[str], create: bool, path: str, root: str
) -> int:
    """Descend ``parts`` from directory ``fd`` without following symlinks.

    Takes ownership of ``fd`` and returns a descriptor for the final
    directory, which the caller must close. Every intermediate descriptor is
    closed, including when an exception is raised.
    """
    try:
        for part in parts:
            if create:
                try:
                    os.mkdir(part, 0o777, dir_fd=fd)
                except FileExistsError:
                    pass
            try:
                next_fd = os.open(part, _DIR_FLAGS, dir_fd=fd)
            except OSError as err:
                # Classify by lstat rather than errno: Linux reports ENOTDIR
                # for O_DIRECTORY|O_NOFOLLOW on a symlink, other systems may
                # report ELOOP or EMLINK.
                if _is_symlink_at(part, fd):
                    raise _not_contained(path, root) from err
                raise
            os.close(fd)
            fd = next_fd
    except BaseException:
        os.close(fd)
        raise
    return fd


def _fallback_check_component(path: str, root: str) -> os.stat_result:
    """``lstat`` ``path`` and reject symbolic links / reparse points."""
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode) or getattr(st, "st_reparse_tag", 0):
        raise _not_contained(path, root)
    return st


def _fallback_check_within(path: str, root: str) -> None:
    """Reject ``path`` if its real path is not inside ``root``."""
    if not Path(os.path.realpath(path)).is_relative_to(Path(root)):
        raise _not_contained(path, root)


def _fallback_verify_leaf(path: str, root: str, fd_stat: os.stat_result) -> None:
    """Verify the path still names the file behind ``fd_stat``."""
    st = _fallback_check_component(path, root)
    if not os.path.samestat(st, fd_stat):
        raise _not_contained(path, root)
    _fallback_check_within(path, root)


def makedirs_within(root: str, directory: str) -> None:
    """Create ``directory`` (and parents) strictly inside ``root``.

    ``directory`` may be equal to ``root``. ``root`` itself must already
    exist. A symbolic link encountered at any component raises
    :exc:`~google.cloud.storage.exceptions.InvalidPathError`; every other
    ``OSError`` propagates unchanged.
    """
    parts = _relative_parts(root, directory)
    if SAFE_OPEN_SUPPORTED:
        os.close(_walk(_open_root(root), parts, True, directory, root))
        return

    current = root
    _fallback_check_component(current, root)
    for part in parts:
        current = os.path.join(current, part)
        try:
            os.mkdir(current)
        except FileExistsError:
            pass
        _fallback_check_component(current, root)
    _fallback_check_within(current, root)


class ContainedFile(object):
    """An open, writable file pinned inside a destination root.

    ``file`` is a regular binary file object whose ``name`` is the requested
    path. Cleanup and mtime updates are performed against the pinned
    descriptors (POSIX) or after re-verification (fallback), never by blindly
    following the path.
    """

    def __init__(
        self,
        file: BinaryIO,
        leaf: str,
        parent_fd: Optional[int],
        path: str,
        root: str,
    ) -> None:
        self.file = file
        self._leaf = leaf
        self._parent_fd = parent_fd
        self._path = path
        self._root = root
        self._stat = os.fstat(file.fileno())
        self._closed = False

    def __enter__(self) -> ContainedFile:
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_value: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        self.close()

    def remove(self) -> None:
        """Close and delete the file, only if the path still names it."""
        # Close first: Windows cannot unlink a file that is still open.
        self.file.close()
        try:
            if self._parent_fd is not None:
                st = os.stat(self._leaf, dir_fd=self._parent_fd, follow_symlinks=False)
                if os.path.samestat(st, self._stat):
                    os.unlink(self._leaf, dir_fd=self._parent_fd)
            else:
                _fallback_verify_leaf(self._path, self._root, self._stat)
                os.unlink(self._path)
        except (FileNotFoundError, InvalidPathError):
            # The file is already gone or was replaced; leave it alone.
            pass

    def set_mtime(self, mtime: float) -> None:
        """Set the access and modification times of the file to ``mtime``."""
        if self._parent_fd is not None:
            self.file.flush()
            os.utime(self.file.fileno(), (mtime, mtime))
            return
        self.file.close()
        _fallback_verify_leaf(self._path, self._root, self._stat)
        os.utime(self._path, (mtime, mtime))

    def close(self) -> None:
        """Close the file and the pinned parent directory (idempotent)."""
        if self._closed:
            return
        self._closed = True
        try:
            self.file.close()
        finally:
            if self._parent_fd is not None:
                os.close(self._parent_fd)


def _fallback_open_for_write(
    root: str, path: str, parts: Sequence[str], exclusive: bool = False
) -> ContainedFile:
    current = root
    _fallback_check_component(current, root)
    for part in parts[:-1]:
        current = os.path.join(current, part)
        _fallback_check_component(current, root)
    _fallback_check_within(current, root)
    try:
        _fallback_check_component(path, root)
    except FileNotFoundError:
        pass

    # Do not truncate until the opened file has been verified.
    leaf_flags = _FALLBACK_LEAF_EXCL_FLAGS if exclusive else _FALLBACK_LEAF_FLAGS
    fd = os.open(path, leaf_flags, 0o666)
    try:
        fd_stat = os.fstat(fd)
        if not stat.S_ISREG(fd_stat.st_mode):
            raise _not_contained(path, root)
        _fallback_verify_leaf(path, root, fd_stat)
        os.ftruncate(fd, 0)
        file = open(path, "wb", opener=lambda _path, _flags: fd)
    except BaseException:
        os.close(fd)
        raise
    return ContainedFile(file, parts[-1], None, path, root)


def open_for_write_within(
    root: str, filename: str, *, exclusive: bool = False
) -> ContainedFile:
    """Open ``filename`` for binary writing, strictly inside ``root``.

    The file is created if needed and truncated (or created exclusively with
    ``O_EXCL`` when ``exclusive=True``). Intermediate directories are not
    created.

    :raises: :exc:`~google.cloud.storage.exceptions.InvalidPathError` if a
        symbolic link or a non-regular file is encountered. Other ``OSError``
        subclasses (``FileExistsError`` when ``exclusive=True``,
        ``FileNotFoundError``, ``NotADirectoryError``, ``IsADirectoryError``,
        ``PermissionError``...) propagate unchanged.
    :rtype: :class:`ContainedFile`
    """
    path = str(filename)
    parts = relative_parts_within(root, path)
    if not SAFE_OPEN_SUPPORTED:
        return _fallback_open_for_write(root, path, parts, exclusive=exclusive)

    parent_fd = _walk(_open_root(root), parts[:-1], False, path, root)
    leaf = parts[-1]
    leaf_flags = _LEAF_EXCL_FLAGS if exclusive else _LEAF_FLAGS
    try:
        try:
            # O_NONBLOCK keeps a reader-less FIFO from blocking the worker.
            fd = os.open(leaf, leaf_flags, 0o666, dir_fd=parent_fd)
        except OSError as err:
            if err.errno == errno.ENXIO or _is_symlink_at(leaf, parent_fd):
                raise _not_contained(path, root) from err
            raise
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise _not_contained(path, root)
            flags = fcntl.fcntl(fd, fcntl.F_GETFL)
            fcntl.fcntl(fd, fcntl.F_SETFL, flags & ~_O_NONBLOCK)
            file = open(path, "wb", opener=lambda _path, _flags: fd)
        except BaseException:
            os.close(fd)
            raise
    except BaseException:
        os.close(parent_fd)
        raise
    return ContainedFile(file, leaf, parent_fd, path, root)
