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

"""Path-containment helpers for TOCTOU-safe downloads in ``transfer_manager``."""

import errno
import os
import stat
from dataclasses import dataclass
from pathlib import Path

from google.cloud.storage.exceptions import InvalidPathError

try:
    import fcntl
except ImportError:  # pragma: NO COVER
    fcntl = None

# Windows NTFS name-surrogate reparse bit (covers symlinks 0xA000000C and
# directory junctions/mount points 0xA0000003 while allowing benign reparse
# points such as OneDrive/Cloud Files, WOF compression, and deduplication).
_IO_REPARSE_TAG_NAME_SURROGATE = 0x20000000

SAFE_OPEN_SUPPORTED = (
    os.open in os.supports_dir_fd
    and os.stat in os.supports_dir_fd
    and os.mkdir in os.supports_dir_fd
    and os.unlink in os.supports_dir_fd
    and os.utime in os.supports_fd
    and hasattr(os, "O_NOFOLLOW")
    and hasattr(os, "O_DIRECTORY")
    and hasattr(os, "O_NONBLOCK")
    and fcntl is not None
)

_HAS_O_PATH = hasattr(os, "O_PATH")

_DIR_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_PATH", 0)
    | getattr(os, "O_DIRECTORY", 0)
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_NONBLOCK", 0)
    | getattr(os, "O_CLOEXEC", 0)
)


@dataclass(frozen=True)
class _SkippedInvalidPath:
    """Picklable worker sentinel indicating an unsafe/escaping path skip."""

    message: str


@dataclass(frozen=True)
class _SkippedFileExists:
    """Picklable worker sentinel indicating a ``skip_if_exists`` skip."""

    message: str


def _reconstruct_contained_path(
    path, destination_root, root_id, blob_name, exclusive, create_directories
):
    return _ContainedPath(
        path,
        destination_root,
        root_id=root_id,
        blob_name=blob_name,
        exclusive=exclusive,
        create_directories=create_directories,
    )


class _ContainedPath(str):
    """Picklable ``str`` subclass carrying containment metadata for workers."""

    def __new__(
        cls,
        path,
        destination_root,
        *,
        root_id=None,
        blob_name="",
        exclusive=False,
        create_directories=False,
    ):
        obj = super().__new__(cls, path)
        obj.destination_root = destination_root
        obj.root_id = root_id
        obj.blob_name = blob_name
        obj.exclusive = exclusive
        obj.create_directories = create_directories
        return obj

    def __reduce__(self):
        return (
            _reconstruct_contained_path,
            (
                str(self),
                self.destination_root,
                self.root_id,
                self.blob_name,
                self.exclusive,
                self.create_directories,
            ),
        )


def _is_unsafe_reparse_point(st):
    """Return True if ``st`` is a symlink or Windows name-surrogate reparse point."""
    reparse_tag = getattr(st, "st_reparse_tag", 0)
    is_name_surrogate = bool(reparse_tag & _IO_REPARSE_TAG_NAME_SURROGATE)
    return stat.S_ISLNK(st.st_mode) or is_name_surrogate


def _is_symlink_path(path):
    try:
        return _is_unsafe_reparse_point(os.lstat(path))
    except OSError:
        return False


def _is_symlink_at(name, dir_fd):
    try:
        st = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
        return stat.S_ISLNK(st.st_mode)
    except OSError:
        return False


def _is_non_regular_at(name, dir_fd):
    try:
        st = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
        return not stat.S_ISREG(st.st_mode)
    except OSError:
        return False


def _is_windows_volume_mount(path_str):
    """Return True if ``path_str`` is a Windows mounted volume (not a junction)."""
    return os.name == "nt" and os.path.ismount(path_str)


def get_root_identity(root):
    """Return ``(st_dev, st_ino)`` for an existing directory root, or ``None``."""
    root_str = str(root)
    try:
        st = os.lstat(root_str)
    except OSError:
        return None
    is_mount = _is_windows_volume_mount(root_str)
    is_bad_link = _is_unsafe_reparse_point(st) and not is_mount
    if is_bad_link or not stat.S_ISDIR(st.st_mode):
        return None
    if st.st_ino == 0:
        return None
    return (st.st_dev, st.st_ino)


def _relative_parts(root, target):
    """Return validated relative path components of ``target`` beneath ``root``."""
    try:
        rel = Path(target).relative_to(Path(root))
    except ValueError as err:
        raise InvalidPathError(
            f"Target path {str(target)!r} escapes destination root {str(root)!r}."
        ) from err
    parts = rel.parts
    for part in parts:
        if part in ("", ".", ".."):
            raise InvalidPathError(
                f"Target path {str(target)!r} contains invalid component {part!r}."
            )
    return parts


def _open_root_posix(root, expected_root_id=None):
    """Open canonical ``root`` with ``O_NOFOLLOW | O_DIRECTORY`` and verify identity."""
    root_str = str(root)
    try:
        fd = os.open(root_str, _DIR_FLAGS)
    except OSError as err:
        if err.errno == errno.ELOOP or _is_symlink_path(root_str):
            raise InvalidPathError(
                f"Destination root {root_str!r} is a symbolic link."
            ) from err
        raise

    try:
        fst = os.fstat(fd)
        lst = os.lstat(root_str)
        if _is_unsafe_reparse_point(lst) or not os.path.samestat(fst, lst):
            raise InvalidPathError(
                f"Destination root {root_str!r} changed during open."
            )
        if os.path.realpath(root_str) != os.path.abspath(root_str):
            raise InvalidPathError(
                f"Destination root {root_str!r} contains a symbolic link."
            )
        if expected_root_id is not None and fst.st_ino != 0:
            if (fst.st_dev, fst.st_ino) != expected_root_id:
                raise InvalidPathError(
                    f"Destination root {root_str!r} was replaced after validation."
                )
    except BaseException:
        os.close(fd)
        raise

    return fd


def _walk_posix(root_fd, parts, *, create=False):
    """Walk ``parts`` relative to ``root_fd`` using ``O_NOFOLLOW``; takes ownership of ``root_fd``."""
    fd = root_fd
    try:
        for part in parts:
            next_fd = None
            for _ in range(3):
                try:
                    next_fd = os.open(part, _DIR_FLAGS, dir_fd=fd)
                    break
                except FileNotFoundError:
                    if not create:
                        raise
                    try:
                        os.mkdir(part, dir_fd=fd)
                    except FileExistsError:
                        pass
                except OSError as err:
                    if err.errno == errno.ELOOP or _is_symlink_at(part, fd):
                        raise InvalidPathError(
                            f"Path component {part!r} is a symbolic link."
                        ) from err
                    raise
            if next_fd is None:
                raise InvalidPathError(
                    f"Unable to safely traverse directory component {part!r}."
                )
            os.close(fd)
            fd = next_fd
    except BaseException:
        os.close(fd)
        raise
    return fd


def _verify_fallback_root(root, expected_root_id=None):
    """Verify ``root`` in Windows/fallback mode and return its resolved ``Path``."""
    root_str = str(root)
    lst = os.lstat(root_str)
    if _is_unsafe_reparse_point(lst) and not _is_windows_volume_mount(root_str):
        raise InvalidPathError(
            f"Destination root {root_str!r} is a symbolic link or reparse point."
        )
    if not stat.S_ISDIR(lst.st_mode):
        raise NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), root_str)
    abs_root = os.path.abspath(root_str)
    if os.name == "nt":
        cur = Path(abs_root)
        for ancestor in (cur, *cur.parents):
            if ancestor == ancestor.parent:
                break
            anc_st = os.lstat(ancestor)
            if _is_unsafe_reparse_point(anc_st):
                if not os.path.ismount(str(ancestor)):
                    raise InvalidPathError(
                        f"Destination root {root_str!r} contains a symbolic link or reparse point."
                    )
    elif os.path.realpath(root_str) != abs_root:
        raise InvalidPathError(
            f"Destination root {root_str!r} contains a symbolic link."
        )
    if expected_root_id is not None and lst.st_ino != 0:
        if (lst.st_dev, lst.st_ino) != expected_root_id:
            raise InvalidPathError(
                f"Destination root {root_str!r} was replaced after validation."
            )
    return Path(os.path.realpath(root_str))


def _walk_fallback(
    root,
    parts,
    *,
    create=False,
    expected_root_id=None,
    file_exists_on_final=False,
):
    """Component-by-component directory walk for Windows/fallback platforms."""
    try:
        root_real = _verify_fallback_root(root, expected_root_id=expected_root_id)
    except NotADirectoryError as err:
        if file_exists_on_final and not parts:
            # Done to keep the return error type the same as os.makedirs(..., exist_ok=True)
            # and not introduce a breaking change.
            raise FileExistsError(
                errno.EEXIST, os.strerror(errno.EEXIST), str(root)
            ) from err
        raise
    cur = Path(root)
    last_idx = len(parts) - 1
    for idx, part in enumerate(parts):
        cur = cur / part
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            if not create:
                raise
            try:
                os.mkdir(cur)
            except FileExistsError:
                pass
            st = os.lstat(cur)
        if _is_unsafe_reparse_point(st):
            raise InvalidPathError(
                f"Path component {part!r} is a symbolic link or reparse point."
            )
        if not stat.S_ISDIR(st.st_mode):
            if file_exists_on_final and idx == last_idx:
                # Done to keep the return error type the same as os.makedirs(..., exist_ok=True)
                # and not introduce a breaking change.
                raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), str(cur))
            raise NotADirectoryError(
                errno.ENOTDIR, os.strerror(errno.ENOTDIR), str(cur)
            )
        if not Path(os.path.realpath(cur)).is_relative_to(root_real):
            raise InvalidPathError(
                f"Directory {str(cur)!r} escapes destination root {str(root)!r}."
            )
    return root_real


def _fallback_verify_leaf(root, target_path, expected_stat, expected_root_id=None):
    """Verify ``target_path`` still points to ``expected_stat`` inside ``root``."""
    try:
        root_real = _verify_fallback_root(root, expected_root_id=expected_root_id)
        lst = os.lstat(target_path)
    except (OSError, InvalidPathError):
        return False
    if _is_unsafe_reparse_point(lst) or not stat.S_ISREG(lst.st_mode):
        return False
    if not os.path.samestat(lst, expected_stat):
        return False
    return Path(os.path.realpath(target_path)).is_relative_to(root_real)


def _raise_dir_error(target_path, cause=None):
    if os.name == "nt":
        err = PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(target_path))
    else:
        err = IsADirectoryError(
            errno.EISDIR, os.strerror(errno.EISDIR), str(target_path)
        )
    if cause is not None:
        raise err from cause
    raise err


class ContainedFile:
    """Context manager wrapping a file opened safely within a destination root."""

    def __init__(
        self,
        file_obj,
        *,
        leaf,
        parent_fd,
        stat_result,
        root,
        target_path,
        expected_root_id=None,
    ):
        self.file = file_obj
        self._leaf = leaf
        self._parent_fd = parent_fd
        self._stat = stat_result
        self._root = str(root)
        self._target_path = str(target_path)
        self._expected_root_id = expected_root_id

    def set_mtime(self, mtime):
        """Safely set file mtime without following swapped paths."""
        if self._parent_fd is not None:
            self.file.flush()
            os.utime(self.file.fileno(), (mtime, mtime))
            return
        if not self.file.closed:
            self.file.close()
        if _fallback_verify_leaf(
            self._root, self._target_path, self._stat, self._expected_root_id
        ):
            try:
                os.utime(self._target_path, (mtime, mtime))
            except FileNotFoundError:
                pass

    def remove(self):
        """Safely unlink only the exact opened file (never following symlinks)."""
        if not self.file.closed:
            self.file.close()
        if self._parent_fd is not None:
            try:
                lst = os.stat(self._leaf, dir_fd=self._parent_fd, follow_symlinks=False)
            except FileNotFoundError:
                return
            if stat.S_ISREG(lst.st_mode) and os.path.samestat(lst, self._stat):
                try:
                    os.unlink(self._leaf, dir_fd=self._parent_fd)
                except FileNotFoundError:
                    pass
            return
        if _fallback_verify_leaf(
            self._root, self._target_path, self._stat, self._expected_root_id
        ):
            try:
                os.unlink(self._target_path)
            except FileNotFoundError:
                pass

    def close(self):
        try:
            if not self.file.closed:
                self.file.close()
        finally:
            if self._parent_fd is not None:
                fd = self._parent_fd
                self._parent_fd = None
                os.close(fd)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False


def _makedirs_posix(root, directory, parts, *, expected_root_id=None):
    if not parts:
        try:
            root_fd = _open_root_posix(root, expected_root_id=expected_root_id)
        except NotADirectoryError as err:
            # Done to keep the return error type the same as
            # os.makedirs(..., exist_ok=True) and not introduce a breaking change.
            raise FileExistsError(
                errno.EEXIST, os.strerror(errno.EEXIST), str(directory)
            ) from err
        os.close(root_fd)
        return

    root_fd = _open_root_posix(root, expected_root_id=expected_root_id)
    parent_fd = _walk_posix(root_fd, parts[:-1], create=True)
    try:
        final_fd = _walk_posix(parent_fd, parts[-1:], create=True)
    except NotADirectoryError as err:
        # Done to keep the return error type the same as
        # os.makedirs(..., exist_ok=True) and not introduce a breaking change.
        raise FileExistsError(
            errno.EEXIST, os.strerror(errno.EEXIST), str(directory)
        ) from err
    os.close(final_fd)


def makedirs_within(root, directory, *, expected_root_id=None):
    """Create ``directory`` beneath ``root`` without following symlinks/junctions."""
    parts = _relative_parts(root, directory)
    if SAFE_OPEN_SUPPORTED:
        try:
            _makedirs_posix(root, directory, parts, expected_root_id=expected_root_id)
            return
        except PermissionError:
            # On POSIX platforms without O_PATH (e.g., macOS), opening a
            # search-only (0100/0300) directory with O_RDONLY raises EACCES.
            # Fall back to lstat/realpath containment, which only needs +x.
            if _HAS_O_PATH:
                raise
    _walk_fallback(
        root,
        parts,
        create=True,
        expected_root_id=expected_root_id,
        file_exists_on_final=True,
    )


def _open_for_write_posix(
    root, target_path, *, exclusive, create_directories, expected_root_id
):
    parts = _relative_parts(root, target_path)
    if not parts:
        raise InvalidPathError(
            f"Target path {str(target_path)!r} resolves to destination root."
        )
    parent_parts, leaf = parts[:-1], parts[-1]
    root_fd = _open_root_posix(root, expected_root_id=expected_root_id)
    parent_fd = _walk_posix(root_fd, parent_parts, create=create_directories)

    file_fd = None
    try:
        flags = (
            os.O_WRONLY
            | os.O_CREAT
            | os.O_NOFOLLOW
            | os.O_NONBLOCK
            | getattr(os, "O_CLOEXEC", 0)
        )
        if exclusive:
            flags |= os.O_EXCL

        try:
            file_fd = os.open(leaf, flags, 0o666, dir_fd=parent_fd)
        except FileExistsError as err:
            try:
                lst = os.stat(leaf, dir_fd=parent_fd, follow_symlinks=False)
            except OSError:
                raise err
            if stat.S_ISLNK(lst.st_mode):
                raise InvalidPathError(f"Target {leaf!r} is a symbolic link.") from err
            if stat.S_ISDIR(lst.st_mode):
                raise IsADirectoryError(
                    errno.EISDIR, os.strerror(errno.EISDIR), str(target_path)
                ) from err
            if stat.S_ISREG(lst.st_mode):
                raise
            raise InvalidPathError(f"Target {leaf!r} is not a regular file.") from err
        except OSError as err:
            is_loop_or_nxio = err.errno in (errno.ELOOP, errno.ENXIO)
            eopnotsupp = getattr(errno, "EOPNOTSUPP", None)
            is_unsupported = eopnotsupp is not None and err.errno == eopnotsupp
            is_bad_special = is_unsupported and _is_non_regular_at(leaf, parent_fd)
            is_symlink = _is_symlink_at(leaf, parent_fd)
            if is_loop_or_nxio or is_bad_special or is_symlink:
                raise InvalidPathError(
                    f"Target {leaf!r} is a symbolic link or non-regular file."
                ) from err
            raise

        fst = os.fstat(file_fd)
        if not stat.S_ISREG(fst.st_mode):
            raise InvalidPathError(f"Target {leaf!r} is not a regular file.")

        cur_flags = fcntl.fcntl(file_fd, fcntl.F_GETFL)
        fcntl.fcntl(file_fd, fcntl.F_SETFL, cur_flags & ~os.O_NONBLOCK)

        if not exclusive:
            os.ftruncate(file_fd, 0)

        file_obj = os.fdopen(file_fd, "wb")
        file_fd = None  # Ownership transferred to file_obj.
    except BaseException:
        if file_fd is not None:
            os.close(file_fd)
        os.close(parent_fd)
        raise

    return ContainedFile(
        file_obj,
        leaf=leaf,
        parent_fd=parent_fd,
        stat_result=fst,
        root=root,
        target_path=target_path,
        expected_root_id=expected_root_id,
    )


def _open_for_write_fallback(
    root, target_path, *, exclusive, create_directories, expected_root_id
):
    parts = _relative_parts(root, target_path)
    if not parts:
        raise InvalidPathError(
            f"Target path {str(target_path)!r} resolves to destination root."
        )
    parent_parts, leaf = parts[:-1], parts[-1]
    _walk_fallback(
        root, parent_parts, create=create_directories, expected_root_id=expected_root_id
    )
    target_str = str(target_path)

    # Reject pre-existing symlinks/junctions/special files before os.open so
    # O_CREAT cannot follow a dangling leaf symlink on Windows.
    try:
        pre_st = os.lstat(target_str)
    except FileNotFoundError:
        pre_st = None
    if pre_st is not None:
        if _is_unsafe_reparse_point(pre_st):
            raise InvalidPathError(
                f"Target {leaf!r} is a symbolic link or reparse point."
            )
        if stat.S_ISDIR(pre_st.st_mode):
            _raise_dir_error(target_str)
        if not stat.S_ISREG(pre_st.st_mode):
            raise InvalidPathError(f"Target {leaf!r} is not a regular file.")

    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NOINHERIT", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    if exclusive:
        flags |= os.O_EXCL

    try:
        file_fd = os.open(target_str, flags, 0o666)
    except FileExistsError as err:
        try:
            lst = os.lstat(target_str)
        except OSError:
            raise err
        if _is_unsafe_reparse_point(lst):
            raise InvalidPathError(
                f"Target {leaf!r} is a symbolic link or reparse point."
            ) from err
        if stat.S_ISDIR(lst.st_mode):
            _raise_dir_error(target_str, cause=err)
        if stat.S_ISREG(lst.st_mode):
            raise
        raise InvalidPathError(f"Target {leaf!r} is not a regular file.") from err
    except OSError as err:
        if _is_symlink_path(target_str):
            raise InvalidPathError(
                f"Target {leaf!r} is a symbolic link or reparse point."
            ) from err
        raise

    try:
        fst = os.fstat(file_fd)
        if not stat.S_ISREG(fst.st_mode):
            raise InvalidPathError(f"Target {leaf!r} is not a regular file.")
        try:
            lst = os.lstat(target_str)
        except FileNotFoundError as err:
            raise InvalidPathError(f"Target {leaf!r} changed during open.") from err
        if _is_unsafe_reparse_point(lst) or not os.path.samestat(fst, lst):
            raise InvalidPathError(f"Target {leaf!r} changed during open.")
        root_real = _verify_fallback_root(root, expected_root_id=expected_root_id)
        if not Path(os.path.realpath(target_str)).is_relative_to(root_real):
            raise InvalidPathError(
                f"Target {target_str!r} escapes destination root {str(root)!r}."
            )
        if not exclusive:
            os.ftruncate(file_fd, 0)
        file_obj = os.fdopen(file_fd, "wb")
    except BaseException:
        os.close(file_fd)
        raise

    return ContainedFile(
        file_obj,
        leaf=leaf,
        parent_fd=None,
        stat_result=fst,
        root=root,
        target_path=target_str,
        expected_root_id=expected_root_id,
    )


def open_for_write_within(
    root,
    target_path,
    *,
    exclusive=False,
    create_directories=False,
    expected_root_id=None,
):
    """Open ``target_path`` for binary writing safely contained within ``root``."""
    if SAFE_OPEN_SUPPORTED:
        try:
            return _open_for_write_posix(
                root,
                target_path,
                exclusive=exclusive,
                create_directories=create_directories,
                expected_root_id=expected_root_id,
            )
        except PermissionError:
            # On POSIX platforms without O_PATH (e.g., macOS), opening a
            # search-only (0100/0300) directory with O_RDONLY raises EACCES.
            # Fall back to lstat/realpath + verify-before-truncate.
            if _HAS_O_PATH:
                raise
    return _open_for_write_fallback(
        root,
        target_path,
        exclusive=exclusive,
        create_directories=create_directories,
        expected_root_id=expected_root_id,
    )
