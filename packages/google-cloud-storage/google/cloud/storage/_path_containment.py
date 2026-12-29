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

"""Path-containment helpers for TOCTOU-safe downloads in ``transfer_manager``.

Platform containment models:

* **POSIX (``SAFE_OPEN_SUPPORTED``):** Descriptor-pinned traversal using
  ``dir_fd``, ``O_NOFOLLOW``, ``O_DIRECTORY``, ``O_NONBLOCK``, and
  descriptor-bound ``os.utime(fd)`` / ``os.unlink(..., dir_fd=parent_fd)``.
  POSIX platforms never downgrade to path-based fallback on ``PermissionError``;
  platforms without ``O_PATH`` (such as macOS) therefore require read permission
  on traversed directories to remain fail-closed.
* **Windows (``os.name == "nt"``):** The destination root is pinned once with
  ``CreateFileW`` (``FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT``,
  excluding ``FILE_SHARE_DELETE`` whenever traverse access is granted) and
  verified on that open handle for directory/non-surrogate attributes (with
  on-handle ``DeviceIoControl(FSCTL_GET_REPARSE_POINT)`` verification for
  mounted volume roots) and ``FileIdInfo`` / ``GetFileInformationByHandle``
  volume/file-index identity before opening the leaf. Leaf files are opened via
  Win32 ``CreateFileW`` (``OPEN_ALWAYS`` / ``CREATE_NEW``, never
  ``CREATE_ALWAYS``) and verified on the open handle via ``GetFileType``,
  ``GetFileInformationByHandleEx`` (``FileAttributeTagInfo``, falling back to
  ``FileBasicInfo`` on filesystems such as FAT32/exFAT/SMB that do not support
  tag queries), and exact canonical equality of
  ``GetFinalPathNameByHandleW(FILE_NAME_NORMALIZED | VOLUME_NAME_NT)`` against
  the pinned root handle before truncating with ``SetEndOfFile``. Escaping
  files created by the open are deleted on the open handle via
  ``SetFileInformationByHandle`` before closing. Post-open ``set_mtime``
  (``SetFileTime``) and ``remove``
  (``SetFileInformationByHandle(FileDispositionInfo)`` before close) operate
  strictly on the open OS handle. Directory creation (``os.mkdir``) uses
  check-then-verify with best-effort ``os.rmdir`` cleanup on verification
  failure.
* **Generic fallback (best-effort):** Only reached on non-Windows platforms
  lacking POSIX ``dir_fd`` safe-open support. Performs component-by-component
  ``os.lstat``/exact canonical ``os.path.realpath`` traversal and ``os.open``
  (without ``O_TRUNC``, using ``O_NOFOLLOW`` and ``O_NONBLOCK`` when available)
  with ``fstat``/``lstat``/``samestat``/exact canonical path verification
  before ``os.ftruncate``. Because it is path-based rather than
  descriptor-pinned, this fallback is best-effort and can still be raced under
  concurrent filesystem swaps.

Scope note:
    Hard links at the leaf (``st_nlink > 1``) are intentionally out of scope;
    rejecting them would break legitimate hard-linked files and existing
    download behavior treats them as regular files.
"""

import errno
import importlib
import math
import os
import re
import stat
import struct
import sys
import threading
import types
import warnings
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
_IO_REPARSE_TAG_MOUNT_POINT = 0xA0000003

# Win32 constants for handle-based Windows containment.
_GENERIC_WRITE = 0x40000000
_DELETE = 0x00010000
_FILE_TRAVERSE = 0x00000020
_FILE_READ_ATTRIBUTES = 0x00000080
_FILE_SHARE_READ_WRITE = 0x00000001 | 0x00000002
_FILE_SHARE_ALL = _FILE_SHARE_READ_WRITE | 0x00000004
_CREATE_NEW = 1
_OPEN_EXISTING = 3
_OPEN_ALWAYS = 4
_FILE_ATTRIBUTE_DIRECTORY = 0x00000010
_FILE_ATTRIBUTE_NORMAL = 0x00000080
_FILE_ATTRIBUTE_REPARSE_POINT = 0x00000400
_FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
_FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
_FILE_TYPE_DISK = 1
_FILE_NAME_NORMALIZED = 0x0
_VOLUME_NAME_NT = 0x2
_WIN_FINAL_PATH_FLAGS = _FILE_NAME_NORMALIZED | _VOLUME_NAME_NT
_FILE_BASIC_INFO_CLASS = 0
_FILE_DISPOSITION_INFO_CLASS = 4
_FILE_ATTRIBUTE_TAG_INFO_CLASS = 9
_FILE_ID_INFO_CLASS = 18
_FSCTL_GET_REPARSE_POINT = 0x000900A8
_MAXIMUM_REPARSE_DATA_BUFFER_SIZE = 16384
_ERROR_INVALID_FUNCTION = 1
_ERROR_FILE_NOT_FOUND = 2
_ERROR_PATH_NOT_FOUND = 3
_ERROR_ACCESS_DENIED = 5
_ERROR_SHARING_VIOLATION = 32
_ERROR_NOT_SUPPORTED = 50
_ERROR_FILE_EXISTS = 80
_ERROR_INVALID_PARAMETER = 87
_ERROR_ALREADY_EXISTS = 183
_ERROR_CANT_RESOLVE_FILENAME = 1921
_TAG_INFO_UNSUPPORTED_ERRORS = (
    _ERROR_INVALID_FUNCTION,
    _ERROR_NOT_SUPPORTED,
    _ERROR_INVALID_PARAMETER,
)
_WIN_EPOCH_OFFSET_SECS = 11644473600
_INVALID_HANDLE_VALUE = (1 << (struct.calcsize("P") * 8)) - 1
_WIN_VOLUME_GUID_RE = re.compile(
    r"^\\\?\?\\Volume\{[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\}\\\Z"
)

_WIN32_INIT_LOCK = threading.RLock()
_WIN32_TYPES = None
_WIN32_KERNEL32 = None

_DIR_FD_FUNCS = (os.open, os.stat, os.mkdir, os.unlink)
_REQUIRED_POSIX_FLAGS = ("O_NOFOLLOW", "O_DIRECTORY", "O_NONBLOCK")
SAFE_OPEN_SUPPORTED = all(
    (
        all(fn in os.supports_dir_fd for fn in _DIR_FD_FUNCS),
        os.utime in os.supports_fd,
        all(hasattr(os, flag) for flag in _REQUIRED_POSIX_FLAGS),
        fcntl is not None,
    )
)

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


def _get_win32_types():
    """Lazily import ``ctypes`` and construct Win32 structure types on demand."""
    global _WIN32_TYPES
    with _WIN32_INIT_LOCK:
        if _WIN32_TYPES is None:
            import ctypes as ctypes_mod

            class _FILETIME(ctypes_mod.Structure):
                _fields_ = [
                    ("dwLowDateTime", ctypes_mod.c_uint32),
                    ("dwHighDateTime", ctypes_mod.c_uint32),
                ]

            class _FILE_BASIC_INFO(ctypes_mod.Structure):
                _fields_ = [
                    ("CreationTime", ctypes_mod.c_int64),
                    ("LastAccessTime", ctypes_mod.c_int64),
                    ("LastWriteTime", ctypes_mod.c_int64),
                    ("ChangeTime", ctypes_mod.c_int64),
                    ("FileAttributes", ctypes_mod.c_uint32),
                    ("_Reserved", ctypes_mod.c_uint32),
                ]

            class _FILE_DISPOSITION_INFO(ctypes_mod.Structure):
                _fields_ = [("DeleteFile", ctypes_mod.c_ubyte)]

            class _FILE_ATTRIBUTE_TAG_INFO(ctypes_mod.Structure):
                _fields_ = [
                    ("FileAttributes", ctypes_mod.c_uint32),
                    ("ReparseTag", ctypes_mod.c_uint32),
                ]

            class _BY_HANDLE_FILE_INFORMATION(ctypes_mod.Structure):
                _fields_ = [
                    ("dwFileAttributes", ctypes_mod.c_uint32),
                    ("ftCreationTime", _FILETIME),
                    ("ftLastAccessTime", _FILETIME),
                    ("ftLastWriteTime", _FILETIME),
                    ("dwVolumeSerialNumber", ctypes_mod.c_uint32),
                    ("nFileSizeHigh", ctypes_mod.c_uint32),
                    ("nFileSizeLow", ctypes_mod.c_uint32),
                    ("nNumberOfLinks", ctypes_mod.c_uint32),
                    ("nFileIndexHigh", ctypes_mod.c_uint32),
                    ("nFileIndexLow", ctypes_mod.c_uint32),
                ]

            class _FILE_ID_INFO(ctypes_mod.Structure):
                _fields_ = [
                    ("VolumeSerialNumber", ctypes_mod.c_uint64),
                    ("FileIdLow", ctypes_mod.c_uint64),
                    ("FileIdHigh", ctypes_mod.c_uint64),
                ]

            _WIN32_TYPES = types.SimpleNamespace(
                ctypes=ctypes_mod,
                FILETIME=_FILETIME,
                FILE_BASIC_INFO=_FILE_BASIC_INFO,
                FILE_DISPOSITION_INFO=_FILE_DISPOSITION_INFO,
                FILE_ATTRIBUTE_TAG_INFO=_FILE_ATTRIBUTE_TAG_INFO,
                BY_HANDLE_FILE_INFORMATION=_BY_HANDLE_FILE_INFORMATION,
                FILE_ID_INFO=_FILE_ID_INFO,
            )
    return _WIN32_TYPES


def _get_win32_kernel32():
    global _WIN32_KERNEL32
    with _WIN32_INIT_LOCK:
        if _WIN32_KERNEL32 is None:
            ctypes_mod = _get_win32_types().ctypes
            win_dll = getattr(ctypes_mod, "WinDLL")
            k32 = win_dll("kernel32", use_last_error=True)
            k32.CreateFileW.argtypes = [
                ctypes_mod.c_wchar_p,
                ctypes_mod.c_uint32,
                ctypes_mod.c_uint32,
                ctypes_mod.c_void_p,
                ctypes_mod.c_uint32,
                ctypes_mod.c_uint32,
                ctypes_mod.c_void_p,
            ]
            k32.CreateFileW.restype = ctypes_mod.c_void_p
            k32.CloseHandle.argtypes = [ctypes_mod.c_void_p]
            k32.CloseHandle.restype = ctypes_mod.c_int
            k32.DeviceIoControl.argtypes = [
                ctypes_mod.c_void_p,
                ctypes_mod.c_uint32,
                ctypes_mod.c_void_p,
                ctypes_mod.c_uint32,
                ctypes_mod.c_void_p,
                ctypes_mod.c_uint32,
                ctypes_mod.c_void_p,
                ctypes_mod.c_void_p,
            ]
            k32.DeviceIoControl.restype = ctypes_mod.c_int
            k32.GetFileType.argtypes = [ctypes_mod.c_void_p]
            k32.GetFileType.restype = ctypes_mod.c_uint32
            k32.GetFinalPathNameByHandleW.argtypes = [
                ctypes_mod.c_void_p,
                ctypes_mod.c_wchar_p,
                ctypes_mod.c_uint32,
                ctypes_mod.c_uint32,
            ]
            k32.GetFinalPathNameByHandleW.restype = ctypes_mod.c_uint32
            k32.GetFileInformationByHandle.argtypes = [
                ctypes_mod.c_void_p,
                ctypes_mod.c_void_p,
            ]
            k32.GetFileInformationByHandle.restype = ctypes_mod.c_int
            k32.GetFileInformationByHandleEx.argtypes = [
                ctypes_mod.c_void_p,
                ctypes_mod.c_int,
                ctypes_mod.c_void_p,
                ctypes_mod.c_uint32,
            ]
            k32.GetFileInformationByHandleEx.restype = ctypes_mod.c_int
            k32.SetFileInformationByHandle.argtypes = [
                ctypes_mod.c_void_p,
                ctypes_mod.c_int,
                ctypes_mod.c_void_p,
                ctypes_mod.c_uint32,
            ]
            k32.SetFileInformationByHandle.restype = ctypes_mod.c_int
            k32.SetEndOfFile.argtypes = [ctypes_mod.c_void_p]
            k32.SetEndOfFile.restype = ctypes_mod.c_int
            k32.SetFileTime.argtypes = [
                ctypes_mod.c_void_p,
                ctypes_mod.c_void_p,
                ctypes_mod.c_void_p,
                ctypes_mod.c_void_p,
            ]
            k32.SetFileTime.restype = ctypes_mod.c_int
            _WIN32_KERNEL32 = k32
    return _WIN32_KERNEL32


def _get_msvcrt():  # pragma: NO COVER
    return importlib.import_module("msvcrt")


def _win_get_last_error():  # pragma: NO COVER
    ctypes_mod = _get_win32_types().ctypes
    return getattr(ctypes_mod, "get_last_error")()


def _win_set_last_error(code):  # pragma: NO COVER
    ctypes_mod = _get_win32_types().ctypes
    getattr(ctypes_mod, "set_last_error")(code)


def _win_os_error(err_code, path=None):
    ctypes_mod = _get_win32_types().ctypes
    win_error = getattr(ctypes_mod, "WinError", None)
    if win_error is not None:  # pragma: NO COVER
        err = win_error(err_code)
        if path is not None:
            err.filename = path
        return err
    if err_code in (_ERROR_FILE_NOT_FOUND, _ERROR_PATH_NOT_FOUND):
        return FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), path)
    if err_code == _ERROR_ACCESS_DENIED:
        return PermissionError(errno.EACCES, os.strerror(errno.EACCES), path)
    if err_code in (_ERROR_FILE_EXISTS, _ERROR_ALREADY_EXISTS):
        return FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), path)
    return OSError(err_code, f"Win32 error {err_code}", path)


def _normalize_win_final_path(path_str):
    """Normalize a Win32 ``GetFinalPathNameByHandleW`` path for exact comparison."""
    return path_str.replace("/", "\\").rstrip("\\").lower()


def _join_win_final_path(root_final, parts):
    """Join ``parts`` onto a Win32 ``GetFinalPathNameByHandleW`` root path."""
    base = root_final.replace("/", "\\").rstrip("\\")
    return base + "\\" + "\\".join(parts)


def _win_get_final_path(kernel32, handle):
    ctypes_mod = _get_win32_types().ctypes
    buf_size = 512
    for _ in range(3):
        buf = ctypes_mod.create_unicode_buffer(buf_size)
        _win_set_last_error(0)
        ret = kernel32.GetFinalPathNameByHandleW(
            handle, buf, buf_size, _WIN_FINAL_PATH_FLAGS
        )
        if ret == 0:
            raise _win_os_error(_win_get_last_error())
        if ret < buf_size:
            return buf.value
        buf_size = ret + 1
    raise InvalidPathError("Unable to determine canonical path for open handle.")


def _win_query_handle_attrs(kernel32, handle, path_str):
    """Return ``(file_attributes, is_unsafe_reparse)`` for an open Win32 handle."""
    win_types = _get_win32_types()
    ctypes_mod = win_types.ctypes
    tag_info = win_types.FILE_ATTRIBUTE_TAG_INFO()
    _win_set_last_error(0)
    ok = kernel32.GetFileInformationByHandleEx(
        handle,
        _FILE_ATTRIBUTE_TAG_INFO_CLASS,
        ctypes_mod.byref(tag_info),
        ctypes_mod.sizeof(tag_info),
    )
    if ok:
        attrs = tag_info.FileAttributes
        is_reparse = bool(attrs & _FILE_ATTRIBUTE_REPARSE_POINT)
        is_surrogate = bool(tag_info.ReparseTag & _IO_REPARSE_TAG_NAME_SURROGATE)
        return attrs, is_reparse and is_surrogate

    err_code = _win_get_last_error()
    if err_code not in _TAG_INFO_UNSUPPORTED_ERRORS:
        raise _win_os_error(err_code, path_str)

    # Filesystems such as FAT32, exFAT, and some SMB shares do not support
    # FileAttributeTagInfo; fall back to FileBasicInfo and fail closed on any
    # reparse point.
    basic_info = win_types.FILE_BASIC_INFO()
    _win_set_last_error(0)
    ok_basic = kernel32.GetFileInformationByHandleEx(
        handle,
        _FILE_BASIC_INFO_CLASS,
        ctypes_mod.byref(basic_info),
        ctypes_mod.sizeof(basic_info),
    )
    if not ok_basic:
        raise _win_os_error(_win_get_last_error(), path_str)
    attrs = basic_info.FileAttributes
    return attrs, bool(attrs & _FILE_ATTRIBUTE_REPARSE_POINT)


def _win_verify_handle_attributes(kernel32, handle, leaf, target_str):
    attrs, is_unsafe_reparse = _win_query_handle_attrs(kernel32, handle, target_str)
    if attrs & _FILE_ATTRIBUTE_DIRECTORY:
        raise InvalidPathError(f"Target {leaf!r} is not a regular file.")
    if is_unsafe_reparse:
        raise InvalidPathError(f"Target {leaf!r} is a symbolic link or reparse point.")


def _win_get_handle_file_id(kernel32, handle, path_str):
    """Return ``(st_dev, st_ino)`` for an open Win32 handle, or ``None`` if unavailable."""
    win_types = _get_win32_types()
    ctypes_mod = win_types.ctypes
    if sys.version_info >= (3, 12):
        id_info = win_types.FILE_ID_INFO()
        _win_set_last_error(0)
        ok_id = kernel32.GetFileInformationByHandleEx(
            handle,
            _FILE_ID_INFO_CLASS,
            ctypes_mod.byref(id_info),
            ctypes_mod.sizeof(id_info),
        )
        if ok_id:
            file_id = (id_info.FileIdHigh << 64) | id_info.FileIdLow
            if file_id != 0:
                return (id_info.VolumeSerialNumber, file_id)
        else:
            err_code = _win_get_last_error()
            if err_code not in _TAG_INFO_UNSUPPORTED_ERRORS:
                raise _win_os_error(err_code, path_str)

    by_handle = win_types.BY_HANDLE_FILE_INFORMATION()
    _win_set_last_error(0)
    ok = kernel32.GetFileInformationByHandle(handle, ctypes_mod.byref(by_handle))
    if not ok:
        raise _win_os_error(_win_get_last_error(), path_str)
    file_index = (by_handle.nFileIndexHigh << 32) | by_handle.nFileIndexLow
    if file_index == 0:
        return None
    return (by_handle.dwVolumeSerialNumber, file_index)


def _win_get_volume_mount_target(kernel32, handle):
    """Return ``\\\\?\\Volume{...}\\`` if ``handle`` is a volume mount point, else ``None``."""
    win_types = _get_win32_types()
    ctypes_mod = win_types.ctypes
    buf = ctypes_mod.create_string_buffer(_MAXIMUM_REPARSE_DATA_BUFFER_SIZE)
    bytes_returned = ctypes_mod.c_uint32(0)
    _win_set_last_error(0)
    ok = kernel32.DeviceIoControl(
        handle,
        _FSCTL_GET_REPARSE_POINT,
        None,
        0,
        buf,
        _MAXIMUM_REPARSE_DATA_BUFFER_SIZE,
        ctypes_mod.byref(bytes_returned),
        None,
    )
    if not ok or bytes_returned.value < 16:
        return None
    reparse_tag, _, _, sub_off, sub_len = struct.unpack_from("<IHHHH", buf.raw, 0)
    if reparse_tag != _IO_REPARSE_TAG_MOUNT_POINT:
        return None
    end = 16 + sub_off + sub_len
    if sub_len == 0 or sub_len % 2 != 0 or end > bytes_returned.value:
        return None
    sub_name = buf.raw[16 + sub_off : end].decode("utf-16-le", errors="replace")
    if _WIN_VOLUME_GUID_RE.match(sub_name):
        return "\\\\?\\" + sub_name[4:]
    return None


def _win_get_volume_final_path(kernel32, volume_path):
    """Resolve the NT canonical root path of a mounted volume GUID path."""
    _win_set_last_error(0)
    vol_handle = kernel32.CreateFileW(
        volume_path,
        _FILE_READ_ATTRIBUTES,
        _FILE_SHARE_ALL,
        None,
        _OPEN_EXISTING,
        _FILE_FLAG_BACKUP_SEMANTICS,
        None,
    )
    if vol_handle in (None, _INVALID_HANDLE_VALUE):
        raise _win_os_error(_win_get_last_error(), volume_path)
    try:
        return _win_get_final_path(kernel32, vol_handle)
    finally:
        kernel32.CloseHandle(vol_handle)


def _win_verify_root_handle(kernel32, root_handle, root_str, *, expected_root_id=None):
    attrs, is_unsafe_reparse = _win_query_handle_attrs(kernel32, root_handle, root_str)
    volume_path = None
    if is_unsafe_reparse:
        volume_path = _win_get_volume_mount_target(kernel32, root_handle)
        if volume_path is None:
            raise InvalidPathError(
                f"Destination root {root_str!r} is a symbolic link or reparse point."
            )
    if not (attrs & _FILE_ATTRIBUTE_DIRECTORY):
        raise NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), root_str)
    id_verified = False
    if expected_root_id is not None:
        actual_id = _win_get_handle_file_id(kernel32, root_handle, root_str)
        if actual_id is not None:
            if actual_id != expected_root_id:
                raise InvalidPathError(
                    f"Destination root {root_str!r} was replaced after validation."
                )
            id_verified = True
    return volume_path, id_verified


def _win_open_pinned_root(kernel32, root, *, expected_root_id=None):
    """Pin ``root`` via a single Win32 handle without following reparse points.

    Excludes ``FILE_SHARE_DELETE`` whenever traverse access is granted so the
    destination root cannot be renamed or replaced while pinned. Retries with
    ``_FILE_READ_ATTRIBUTES`` and ``_FILE_SHARE_ALL`` only on
    ``ERROR_ACCESS_DENIED`` (ACLs omitting ``FILE_TRAVERSE``) and fails closed
    on ``ERROR_SHARING_VIOLATION``.
    """
    root_str = str(root)
    dir_flags = _FILE_FLAG_BACKUP_SEMANTICS | _FILE_FLAG_OPEN_REPARSE_POINT
    _win_set_last_error(0)
    root_handle = kernel32.CreateFileW(
        root_str,
        _FILE_READ_ATTRIBUTES | _FILE_TRAVERSE,
        _FILE_SHARE_READ_WRITE,
        None,
        _OPEN_EXISTING,
        dir_flags,
        None,
    )
    if root_handle in (None, _INVALID_HANDLE_VALUE):
        err_code = _win_get_last_error()
        if err_code == _ERROR_ACCESS_DENIED:
            _win_set_last_error(0)
            root_handle = kernel32.CreateFileW(
                root_str,
                _FILE_READ_ATTRIBUTES,
                _FILE_SHARE_ALL,
                None,
                _OPEN_EXISTING,
                dir_flags,
                None,
            )
            err_code = _win_get_last_error()
        if root_handle in (None, _INVALID_HANDLE_VALUE):
            raise _win_os_error(err_code, root_str)
    try:
        volume_path, id_verified = _win_verify_root_handle(
            kernel32, root_handle, root_str, expected_root_id=expected_root_id
        )
        root_handle_final = _win_get_final_path(kernel32, root_handle)
        leaf_root_final = (
            _win_get_volume_final_path(kernel32, volume_path)
            if volume_path is not None
            else root_handle_final
        )
    except BaseException:
        kernel32.CloseHandle(root_handle)
        raise
    return root_handle, root_handle_final, leaf_root_final, id_verified


def _win_mark_handle_for_delete(kernel32, handle):
    win_types = _get_win32_types()
    ctypes_mod = win_types.ctypes
    info = win_types.FILE_DISPOSITION_INFO(1)
    _win_set_last_error(0)
    return bool(
        kernel32.SetFileInformationByHandle(
            handle,
            _FILE_DISPOSITION_INFO_CLASS,
            ctypes_mod.byref(info),
            ctypes_mod.sizeof(info),
        )
    )


def _win_mark_fd_for_delete(fd):
    msvcrt_mod = _get_msvcrt()
    kernel32 = _get_win32_kernel32()
    handle = msvcrt_mod.get_osfhandle(fd)
    return _win_mark_handle_for_delete(kernel32, handle)


def _win_set_file_mtime(fd, mtime):
    win_types = _get_win32_types()
    ctypes_mod = win_types.ctypes
    sec = int(math.floor(mtime))
    frac_ticks = round((mtime - sec) * 10_000_000)
    ticks = (sec + _WIN_EPOCH_OFFSET_SECS) * 10_000_000 + frac_ticks
    if ticks < 1:
        ticks = 1
    ft = win_types.FILETIME(ticks & 0xFFFFFFFF, (ticks >> 32) & 0xFFFFFFFF)
    ft_ptr = ctypes_mod.byref(ft)
    msvcrt_mod = _get_msvcrt()
    kernel32 = _get_win32_kernel32()
    handle = msvcrt_mod.get_osfhandle(fd)
    _win_set_last_error(0)
    ok = kernel32.SetFileTime(handle, None, ft_ptr, ft_ptr)
    if not ok:
        raise _win_os_error(_win_get_last_error())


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


def _is_regular_file_path(path):
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if _is_unsafe_reparse_point(st):
        return False
    return stat.S_ISREG(st.st_mode)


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
        if _is_unsafe_reparse_point(st):
            if not _is_windows_volume_mount(root_str):
                return None
    except OSError:
        return None
    if not stat.S_ISDIR(st.st_mode):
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


def _norm_canonical_path(path):
    """Normalize case and trailing path separators for exact canonical comparison."""
    return os.path.normcase(os.path.normpath(str(path)))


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
        for ancestor in (cur, *cur.parents)[:-1]:
            anc_st = os.lstat(ancestor)
            if _is_unsafe_reparse_point(anc_st):
                if not os.path.ismount(str(ancestor)):
                    raise InvalidPathError(
                        f"Destination root {root_str!r} contains a symbolic link or reparse point."
                    )
    elif _norm_canonical_path(os.path.realpath(root_str)) != _norm_canonical_path(
        abs_root
    ):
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
    """Component-by-component directory walk for Windows/fallback platforms.

    Enforces exact canonical path equality on every traversed directory. On
    Windows, Win32 strips trailing dots and spaces when creating new
    directories (e.g. ``dir.`` or ``dir `` resolves to ``dir``), so newly
    created directories with trailing dots/spaces fail the exact canonical
    check, are cleaned up via best-effort ``os.rmdir``, and raise
    ``InvalidPathError`` to prevent silent name aliasing.
    """
    try:
        root_real = _verify_fallback_root(root, expected_root_id=expected_root_id)
    except NotADirectoryError as err:
        if file_exists_on_final and not parts and os.path.lexists(str(root)):
            # Done to keep the return error type the same as os.makedirs(..., exist_ok=True)
            # and not introduce a breaking change.
            raise FileExistsError(
                errno.EEXIST, os.strerror(errno.EEXIST), str(root)
            ) from err
        raise
    cur = Path(root)
    last_idx = len(parts) - 1
    root_real_str = str(root_real)
    for idx, part in enumerate(parts):
        parent_dir = cur
        parent_expected = (
            os.path.join(root_real_str, *parts[:idx]) if idx > 0 else root_real_str
        )
        cur = cur / part
        expected_cur = os.path.join(root_real_str, *parts[: idx + 1])
        created_dir = False
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            if not create:
                raise
            parent_st = os.lstat(parent_dir)
            allow_mount = idx == 0 and _is_windows_volume_mount(str(parent_dir))
            if _is_unsafe_reparse_point(parent_st) and not allow_mount:
                raise InvalidPathError(
                    f"Parent directory {str(parent_dir)!r} is a symbolic link or reparse point."
                )
            real_parent = _norm_canonical_path(os.path.realpath(parent_dir))
            if real_parent != _norm_canonical_path(parent_expected):
                raise InvalidPathError(
                    f"Parent directory {str(parent_dir)!r} escapes destination root {str(root)!r}."
                )
            try:
                os.mkdir(cur)
                created_dir = True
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
        real_cur = _norm_canonical_path(os.path.realpath(cur))
        if real_cur != _norm_canonical_path(expected_cur):
            if created_dir:
                try:
                    cur_st = os.lstat(cur)
                    is_dir = stat.S_ISDIR(cur_st.st_mode)
                    is_same = os.path.samestat(cur_st, st)
                    if is_dir and is_same:
                        os.rmdir(cur)
                except OSError:
                    pass
            raise InvalidPathError(
                f"Directory {str(cur)!r} escapes destination root {str(root)!r}."
            )
    return root_real


def _verify_fallback_canonical_target(root, target_str, parts, expected_root_id):
    """Verify ``target_str`` resolves to the exact canonical path under ``root``."""
    root_real = _verify_fallback_root(root, expected_root_id=expected_root_id)
    expected_target = os.path.join(str(root_real), *parts)
    real_target = _norm_canonical_path(os.path.realpath(target_str))
    if real_target != _norm_canonical_path(expected_target):
        raise InvalidPathError(
            f"Target {target_str!r} escapes destination root {str(root)!r}."
        )


def _fallback_verify_leaf(root, target_path, expected_stat, expected_root_id=None):
    """Verify ``target_path`` still points to ``expected_stat`` inside ``root``."""
    try:
        parts = _relative_parts(root, target_path)
        root_real = _verify_fallback_root(root, expected_root_id=expected_root_id)
        lst = os.lstat(target_path)
    except (OSError, InvalidPathError):
        return False
    if _is_unsafe_reparse_point(lst) or not stat.S_ISREG(lst.st_mode):
        return False
    if not os.path.samestat(lst, expected_stat):
        return False
    expected_target = os.path.join(str(root_real), *parts)
    real_target = _norm_canonical_path(os.path.realpath(target_path))
    return real_target == _norm_canonical_path(expected_target)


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
        win_handle_bound=False,
    ):
        self.file = file_obj
        self._leaf = leaf
        self._parent_fd = parent_fd
        self._stat = stat_result
        self._root = str(root)
        self._target_path = str(target_path)
        self._expected_root_id = expected_root_id
        self._win_handle_bound = win_handle_bound

    def set_mtime(self, mtime):
        """Safely set file mtime without following swapped paths."""
        if self._parent_fd is not None:
            self.file.flush()
            os.utime(self.file.fileno(), (mtime, mtime))
            return
        if self._win_handle_bound:
            if not self.file.closed:
                self.file.flush()
                _win_set_file_mtime(self.file.fileno(), mtime)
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
        if self._win_handle_bound:
            if not self.file.closed:
                try:
                    deleted = _win_mark_fd_for_delete(self.file.fileno())
                finally:
                    self.file.close()
                if not deleted:
                    warnings.warn(
                        f"Unable to remove partial destination file {self._target_path!r}.",
                        UserWarning,
                        stacklevel=2,
                    )
            return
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
            if os.path.lexists(str(root)):
                # Done to keep the return error type the same as
                # os.makedirs(..., exist_ok=True) and not introduce a breaking change.
                raise FileExistsError(
                    errno.EEXIST, os.strerror(errno.EEXIST), str(directory)
                ) from err
            raise
        try:
            fst = os.fstat(root_fd)
        finally:
            os.close(root_fd)
        return (fst.st_dev, fst.st_ino) if fst.st_ino != 0 else None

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
    try:
        fst = os.fstat(final_fd)
    finally:
        os.close(final_fd)
    return (fst.st_dev, fst.st_ino) if fst.st_ino != 0 else None


def makedirs_within(root, directory, *, expected_root_id=None):
    """Create ``directory`` beneath ``root`` without following symlinks/junctions.

    On POSIX platforms supporting ``dir_fd`` safe open, traversal is strictly
    descriptor-pinned and never downgrades to path-based fallback. Platforms
    without ``O_PATH`` (such as macOS) therefore require read permission on
    traversed directories and fail closed with ``PermissionError`` otherwise.
    On Windows, directory creation uses check-then-verify ``os.mkdir`` with
    exact canonical path equality and best-effort ``os.rmdir`` cleanup on
    failure; newly created directory components normalized by Win32 (such as
    trailing dots or spaces) intentionally raise ``InvalidPathError``.
    """
    parts = _relative_parts(root, directory)
    if SAFE_OPEN_SUPPORTED:
        _makedirs_posix(root, directory, parts, expected_root_id=expected_root_id)
        return
    _walk_fallback(
        root,
        parts,
        create=True,
        expected_root_id=expected_root_id,
        file_exists_on_final=True,
    )


def makedirs_root_safely(root):
    """Create a nonexistent canonical ``root`` pinned to its deepest existing ancestor.

    Expects ``root`` to already be canonical (e.g., from ``os.path.realpath``).
    Finds the deepest existing ancestor without resolving newly raced symlinks,
    then delegates to ``makedirs_within``/``_makedirs_posix`` so any raced
    symlink/junction along the created path fails closed with ``InvalidPathError``.
    Returns the pinned ``(st_dev, st_ino)`` root identity (or ``None``).
    """
    abs_root = Path(os.path.abspath(str(root)))
    cur = abs_root
    missing_parts = []
    while not os.path.lexists(str(cur)):
        parent = cur.parent
        if parent == cur:  # pragma: NO COVER
            break
        missing_parts.append(cur.name)
        cur = parent

    if not missing_parts:
        return get_root_identity(str(abs_root))

    ancestor_str = str(cur)
    ancestor_id = get_root_identity(ancestor_str)
    parts = _relative_parts(ancestor_str, str(abs_root))
    if SAFE_OPEN_SUPPORTED:
        return _makedirs_posix(
            ancestor_str, str(abs_root), parts, expected_root_id=ancestor_id
        )
    _walk_fallback(
        ancestor_str,
        parts,
        create=True,
        expected_root_id=ancestor_id,
        file_exists_on_final=True,
    )
    return get_root_identity(str(abs_root))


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


def _open_for_write_windows(
    root, target_path, *, exclusive, create_directories, expected_root_id
):
    """Open ``target_path`` on Windows using handle-bound Win32 verification.

    Pins ``root`` once with ``FILE_FLAG_BACKUP_SEMANTICS |
    FILE_FLAG_OPEN_REPARSE_POINT`` across the leaf open and verifies the open
    leaf handle's ``GetFinalPathNameByHandleW`` canonical path against the exact
    expected path beneath the pinned root handle. Because Win32 strips trailing
    dots and spaces on newly created filenames (e.g. ``report.`` or
    ``report `` creates ``report``), such targets intentionally fail the exact
    comparison, delete the newly created file on the open handle, and raise
    ``InvalidPathError`` instead of silently aliasing or colliding on disk.

    The destination handle is opened with ``DELETE`` access to support
    handle-bound cleanup on path-escape or download failure; consequently,
    concurrent readers that do not pass ``FILE_SHARE_DELETE`` (such as Python's
    built-in ``open()``) cannot open the destination file while the download is
    in flight.
    """
    parts = _relative_parts(root, target_path)
    if not parts:
        raise InvalidPathError(
            f"Target path {str(target_path)!r} resolves to destination root."
        )
    parent_parts, leaf = parts[:-1], parts[-1]
    _walk_fallback(
        root,
        parent_parts,
        create=create_directories,
        expected_root_id=expected_root_id,
    )
    target_str = str(target_path)

    # Reject pre-existing symlinks/junctions/dirs/special files before CreateFileW.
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

    kernel32 = _get_win32_kernel32()
    msvcrt_mod = _get_msvcrt()
    root_handle, root_final_before, leaf_root_final, root_id_verified = (
        _win_open_pinned_root(kernel32, root, expected_root_id=expected_root_id)
    )
    try:
        disposition = _CREATE_NEW if exclusive else _OPEN_ALWAYS
        _win_set_last_error(0)
        handle = kernel32.CreateFileW(
            target_str,
            _GENERIC_WRITE | _FILE_READ_ATTRIBUTES | _DELETE,
            _FILE_SHARE_ALL,
            None,
            disposition,
            _FILE_ATTRIBUTE_NORMAL,
            None,
        )
        last_err = _win_get_last_error()
        if handle in (None, _INVALID_HANDLE_VALUE) and not exclusive:
            retry_no_delete = last_err == _ERROR_SHARING_VIOLATION
            if not retry_no_delete and last_err == _ERROR_ACCESS_DENIED:
                retry_no_delete = _is_regular_file_path(target_str)
            if retry_no_delete:
                disposition = _OPEN_EXISTING
                _win_set_last_error(0)
                handle = kernel32.CreateFileW(
                    target_str,
                    _GENERIC_WRITE | _FILE_READ_ATTRIBUTES,
                    _FILE_SHARE_ALL,
                    None,
                    disposition,
                    _FILE_ATTRIBUTE_NORMAL,
                    None,
                )
                last_err = _win_get_last_error()

        if handle in (None, _INVALID_HANDLE_VALUE):
            if exclusive and last_err == _ERROR_FILE_EXISTS:
                try:
                    lst = os.lstat(target_str)
                except OSError as err:
                    raise _win_os_error(last_err, target_str) from err
                if _is_unsafe_reparse_point(lst):
                    raise InvalidPathError(
                        f"Target {leaf!r} is a symbolic link or reparse point."
                    )
                _verify_fallback_canonical_target(
                    root, target_str, parts, expected_root_id
                )
                if stat.S_ISDIR(lst.st_mode):
                    _raise_dir_error(target_str)
                if stat.S_ISREG(lst.st_mode):
                    raise FileExistsError(
                        errno.EEXIST, os.strerror(errno.EEXIST), target_str
                    )
                raise InvalidPathError(f"Target {leaf!r} is not a regular file.")
            is_cant_resolve = last_err == _ERROR_CANT_RESOLVE_FILENAME
            if is_cant_resolve or _is_symlink_path(target_str):
                raise InvalidPathError(
                    f"Target {leaf!r} is a symbolic link or reparse point."
                )
            raise _win_os_error(last_err, target_str)

        created_new = (
            disposition != _OPEN_EXISTING and last_err != _ERROR_ALREADY_EXISTS
        )
        should_delete_on_error = False
        fd = None
        try:
            file_type = kernel32.GetFileType(handle)
            if file_type != _FILE_TYPE_DISK:
                raise InvalidPathError(f"Target {leaf!r} is not a regular file.")
            should_delete_on_error = created_new

            _win_verify_handle_attributes(kernel32, handle, leaf, target_str)

            leaf_final = _win_get_final_path(kernel32, handle)
            expected_final = _join_win_final_path(leaf_root_final, parts)
            norm_leaf = _normalize_win_final_path(leaf_final)
            norm_expected = _normalize_win_final_path(expected_final)
            if norm_leaf != norm_expected:
                raise InvalidPathError(
                    f"Target {target_str!r} escapes destination root {str(root)!r}."
                )

            root_final_after = _win_get_final_path(kernel32, root_handle)
            norm_before = _normalize_win_final_path(root_final_before)
            norm_after = _normalize_win_final_path(root_final_after)
            if norm_before != norm_after:
                raise InvalidPathError(
                    f"Destination root {str(root)!r} changed during open."
                )

            if not root_id_verified:
                _verify_fallback_root(root, expected_root_id=expected_root_id)

            if not exclusive:
                _win_set_last_error(0)
                if not kernel32.SetEndOfFile(handle):
                    raise _win_os_error(_win_get_last_error(), target_str)

            o_binary = getattr(os, "O_BINARY", 0)
            o_noinherit = getattr(os, "O_NOINHERIT", 0)
            fd = msvcrt_mod.open_osfhandle(handle, os.O_WRONLY | o_binary | o_noinherit)
            handle = None  # Ownership transferred to fd.
            fst = os.fstat(fd)
            file_obj = os.fdopen(fd, "wb")
        except BaseException:
            if fd is not None:
                os.close(fd)
            else:
                try:
                    if should_delete_on_error:
                        _win_mark_handle_for_delete(kernel32, handle)
                finally:
                    kernel32.CloseHandle(handle)
            raise
    finally:
        kernel32.CloseHandle(root_handle)

    return ContainedFile(
        file_obj,
        leaf=leaf,
        parent_fd=None,
        stat_result=fst,
        root=root,
        target_path=target_str,
        expected_root_id=expected_root_id,
        win_handle_bound=True,
    )


def _open_for_write_fallback(
    root, target_path, *, exclusive, create_directories, expected_root_id
):
    """Best-effort path-based fallback for non-Windows platforms without ``dir_fd``.

    Only reached on non-Windows platforms lacking POSIX ``dir_fd`` safe-open
    support. Uses ``O_NOFOLLOW`` and ``O_NONBLOCK`` when available plus pre-
    and post-open canonical path checks, but remains best-effort and can still
    be raced under concurrent filesystem swaps.
    """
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
    # O_CREAT cannot follow a dangling leaf symlink.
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

    o_nonblock = getattr(os, "O_NONBLOCK", 0) if fcntl is not None else 0
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | getattr(os, "O_NOFOLLOW", 0)
        | o_nonblock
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
        _verify_fallback_canonical_target(root, target_str, parts, expected_root_id)
        if stat.S_ISDIR(lst.st_mode):
            _raise_dir_error(target_str, cause=err)
        if stat.S_ISREG(lst.st_mode):
            raise
        raise InvalidPathError(f"Target {leaf!r} is not a regular file.") from err
    except OSError as err:
        is_loop_or_nxio = err.errno in (errno.ELOOP, errno.ENXIO)
        if is_loop_or_nxio or _is_symlink_path(target_str):
            raise InvalidPathError(
                f"Target {leaf!r} is a symbolic link or non-regular file."
            ) from err
        raise

    try:
        fst = os.fstat(file_fd)
        if not stat.S_ISREG(fst.st_mode):
            raise InvalidPathError(f"Target {leaf!r} is not a regular file.")
        if o_nonblock:
            cur_flags = fcntl.fcntl(file_fd, fcntl.F_GETFL)
            fcntl.fcntl(file_fd, fcntl.F_SETFL, cur_flags & ~o_nonblock)
        try:
            lst = os.lstat(target_str)
        except FileNotFoundError as err:
            raise InvalidPathError(f"Target {leaf!r} changed during open.") from err
        if _is_unsafe_reparse_point(lst) or not os.path.samestat(fst, lst):
            raise InvalidPathError(f"Target {leaf!r} changed during open.")
        _verify_fallback_canonical_target(root, target_str, parts, expected_root_id)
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
    """Open ``target_path`` for binary writing safely contained within ``root``.

    On POSIX platforms supporting ``dir_fd`` safe open, traversal is strictly
    descriptor-pinned and never downgrades to path-based fallback. Platforms
    without ``O_PATH`` (such as macOS) therefore require read permission on
    traversed directories and fail closed with ``PermissionError`` otherwise.
    On Windows, leaf opening and post-open operations are handle-bound via
    Win32 APIs and require exact canonical path equality; newly created
    components normalized by Win32 (such as trailing dots or spaces)
    intentionally fail closed with ``InvalidPathError`` and are cleaned up.
    Windows handles are also opened with ``DELETE`` access to support
    handle-bound cleanup on escape or download failure, so concurrent readers
    that do not pass ``FILE_SHARE_DELETE`` (such as Python's built-in
    ``open()``) cannot open the destination file while the download is in
    flight.
    """
    if SAFE_OPEN_SUPPORTED:
        return _open_for_write_posix(
            root,
            target_path,
            exclusive=exclusive,
            create_directories=create_directories,
            expected_root_id=expected_root_id,
        )
    if os.name == "nt":
        return _open_for_write_windows(
            root,
            target_path,
            exclusive=exclusive,
            create_directories=create_directories,
            expected_root_id=expected_root_id,
        )
    return _open_for_write_fallback(
        root,
        target_path,
        exclusive=exclusive,
        create_directories=create_directories,
        expected_root_id=expected_root_id,
    )
