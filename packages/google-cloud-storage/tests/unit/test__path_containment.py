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

import os
import pickle
import tempfile
import types
from pathlib import Path

import mock
import pytest

from google.cloud.storage import _path_containment
from google.cloud.storage._path_containment import (
    ContainedFile,
    _ContainedPath,
    makedirs_within,
    open_for_write_within,
    relative_parts_within,
)
from google.cloud.storage.exceptions import InvalidPathError

posix_only = pytest.mark.skipif(os.name == "nt", reason="POSIX-only test")
safe_open_only = pytest.mark.skipif(
    not _path_containment.SAFE_OPEN_SUPPORTED,
    reason="dir_fd / O_NOFOLLOW not supported",
)


@pytest.fixture
def root():
    with tempfile.TemporaryDirectory() as tempdir:
        base = Path(tempdir).resolve()
        dest = base / "dest"
        outside = base / "outside"
        dest.mkdir()
        outside.mkdir()
        yield types.SimpleNamespace(
            base=str(base), dest=str(dest), outside=str(outside)
        )


@pytest.fixture
def fallback():
    with mock.patch.object(_path_containment, "SAFE_OPEN_SUPPORTED", False):
        yield


def _write_outside(root, content=b"original"):
    path = os.path.join(root.outside, "target.txt")
    with open(path, "wb") as f:
        f.write(content)
    return path


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def _open_fds():
    return set(os.listdir("/proc/self/fd"))


have_proc_fd = pytest.mark.skipif(
    not os.path.isdir("/proc/self/fd"), reason="needs /proc/self/fd"
)


# _ContainedPath


def test_contained_path_is_str():
    path = _ContainedPath("/root/a/b.txt", "/root")
    assert isinstance(path, str)
    assert path == "/root/a/b.txt"
    assert hash(path) == hash("/root/a/b.txt")
    assert path.destination_root == "/root"


def test_contained_path_pickle_round_trip():
    path = _ContainedPath("/root/a/b.txt", Path("/root"))
    restored = pickle.loads(pickle.dumps(path))
    assert type(restored) is _ContainedPath
    assert restored == "/root/a/b.txt"
    assert restored.destination_root == "/root"


# relative_parts_within


def test_relative_parts_within_nested():
    assert relative_parts_within("/a/b", "/a/b/c/d.txt") == ("c", "d.txt")


@pytest.mark.parametrize(
    "path",
    [
        "/a/b",  # equal to root
        "/a/bc/file.txt",  # sibling sharing a prefix
        "/a/file.txt",  # outside
        "/a/b/../file.txt",  # lexical escape
    ],
)
def test_relative_parts_within_rejects(path):
    with pytest.raises(InvalidPathError):
        relative_parts_within("/a/b", path)


# open_for_write_within (POSIX descriptor-pinned implementation)


@posix_only
@safe_open_only
def test_open_for_write_within_creates_and_truncates(root):
    os.mkdir(os.path.join(root.dest, "sub"))
    path = os.path.join(root.dest, "sub", "file.txt")
    with open(path, "wb") as f:
        f.write(b"previous content")

    with open_for_write_within(root.dest, _ContainedPath(path, root.dest)) as cf:
        assert type(cf.file.name) is str
        assert cf.file.name == path
        cf.file.write(b"new")

    assert _read(path) == b"new"


@posix_only
@safe_open_only
def test_open_for_write_within_clears_nonblock(root):
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path) as cf:
        flags = _path_containment.fcntl.fcntl(
            cf.file.fileno(), _path_containment.fcntl.F_GETFL
        )
        assert not flags & os.O_NONBLOCK


@posix_only
@safe_open_only
def test_open_for_write_within_intermediate_symlink(root):
    outside_file = _write_outside(root)
    os.symlink(root.outside, os.path.join(root.dest, "sub"))

    with pytest.raises(InvalidPathError):
        open_for_write_within(root.dest, os.path.join(root.dest, "sub", "target.txt"))

    assert _read(outside_file) == b"original"


@posix_only
@safe_open_only
def test_open_for_write_within_leaf_symlink_to_existing_file(root):
    outside_file = _write_outside(root)
    leaf = os.path.join(root.dest, "target.txt")
    os.symlink(outside_file, leaf)

    with pytest.raises(InvalidPathError):
        open_for_write_within(root.dest, leaf)

    assert _read(outside_file) == b"original"


@posix_only
@safe_open_only
def test_open_for_write_within_dangling_leaf_symlink(root):
    outside_file = os.path.join(root.outside, "created.txt")
    leaf = os.path.join(root.dest, "target.txt")
    os.symlink(outside_file, leaf)

    with pytest.raises(InvalidPathError):
        open_for_write_within(root.dest, leaf)

    assert not os.path.lexists(outside_file)


@posix_only
@safe_open_only
@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="needs os.mkfifo")
def test_open_for_write_within_fifo_leaf_does_not_hang(root):
    leaf = os.path.join(root.dest, "fifo")
    os.mkfifo(leaf)

    with pytest.raises(InvalidPathError):
        open_for_write_within(root.dest, leaf)


@posix_only
@safe_open_only
def test_open_for_write_within_non_regular_after_open(root):
    leaf = os.path.join(root.dest, "file.txt")
    with mock.patch.object(_path_containment.stat, "S_ISREG", return_value=False):
        with pytest.raises(InvalidPathError):
            open_for_write_within(root.dest, leaf)


@posix_only
@safe_open_only
def test_open_for_write_within_regular_file_as_intermediate(root):
    with open(os.path.join(root.dest, "sub"), "wb"):
        pass

    with pytest.raises(NotADirectoryError):
        open_for_write_within(root.dest, os.path.join(root.dest, "sub", "file.txt"))


@posix_only
@safe_open_only
def test_open_for_write_within_missing_intermediate(root):
    with pytest.raises(FileNotFoundError):
        open_for_write_within(root.dest, os.path.join(root.dest, "missing", "file.txt"))


@posix_only
@safe_open_only
def test_open_for_write_within_leaf_is_directory(root):
    leaf = os.path.join(root.dest, "sub")
    os.mkdir(leaf)

    with pytest.raises(IsADirectoryError):
        open_for_write_within(root.dest, leaf)


@posix_only
@safe_open_only
def test_open_for_write_within_root_is_symlink(root):
    link = os.path.join(root.base, "link")
    os.symlink(root.outside, link)

    with pytest.raises(InvalidPathError):
        open_for_write_within(link, os.path.join(link, "target.txt"))

    assert os.listdir(root.outside) == []


@posix_only
@safe_open_only
def test_open_for_write_within_missing_root(root):
    missing = os.path.join(root.base, "missing")
    with pytest.raises(FileNotFoundError):
        open_for_write_within(missing, os.path.join(missing, "file.txt"))


@posix_only
@safe_open_only
def test_open_for_write_within_root_samestat_mismatch(root):
    with mock.patch.object(_path_containment.os.path, "samestat", return_value=False):
        with pytest.raises(InvalidPathError):
            open_for_write_within(root.dest, os.path.join(root.dest, "file.txt"))


@posix_only
@safe_open_only
def test_open_for_write_within_root_with_symlinked_ancestor(root):
    # The root is not canonical: an ancestor was swapped for a symlink.
    os.mkdir(os.path.join(root.outside, "sub"))
    link = os.path.join(root.base, "link")
    os.symlink(root.outside, link)
    fake_root = os.path.join(link, "sub")

    with pytest.raises(InvalidPathError):
        open_for_write_within(fake_root, os.path.join(fake_root, "file.txt"))


@posix_only
@safe_open_only
@have_proc_fd
def test_open_for_write_within_closes_fds(root):
    os.makedirs(os.path.join(root.dest, "a", "b"))
    os.symlink(root.outside, os.path.join(root.dest, "a", "b", "c"))
    before = _open_fds()

    with open_for_write_within(
        root.dest, os.path.join(root.dest, "a", "b", "file.txt")
    ) as cf:
        cf.file.write(b"data")
    for path, exc in [
        (os.path.join(root.dest, "a", "b", "c", "file.txt"), InvalidPathError),
        (os.path.join(root.dest, "a", "missing", "file.txt"), FileNotFoundError),
        (os.path.join(root.dest, "a", "b"), IsADirectoryError),
    ]:
        with pytest.raises(exc):
            open_for_write_within(root.dest, path)
    with mock.patch.object(_path_containment.stat, "S_ISREG", return_value=False):
        with pytest.raises(InvalidPathError):
            open_for_write_within(root.dest, os.path.join(root.dest, "x.txt"))

    assert _open_fds() == before


# ContainedFile (POSIX)


@posix_only
@safe_open_only
def test_contained_file_remove(root):
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path) as cf:
        cf.file.write(b"partial")
        cf.remove()
        assert cf.file.closed
    assert not os.path.lexists(path)


@posix_only
@safe_open_only
def test_contained_file_remove_already_gone(root):
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path) as cf:
        os.unlink(path)
        cf.remove()


@posix_only
@safe_open_only
def test_contained_file_remove_refuses_replaced_leaf(root):
    outside_file = _write_outside(root)
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path) as cf:
        os.unlink(path)
        os.symlink(outside_file, path)
        cf.remove()
    assert os.path.islink(path)
    assert _read(outside_file) == b"original"

    with open_for_write_within(root.dest, os.path.join(root.dest, "f2")) as cf:
        os.unlink(os.path.join(root.dest, "f2"))
        with open(os.path.join(root.dest, "f2"), "wb") as f:
            f.write(b"other")
        cf.remove()
    assert _read(os.path.join(root.dest, "f2")) == b"other"


@posix_only
@safe_open_only
def test_contained_file_set_mtime(root):
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path) as cf:
        cf.file.write(b"buffered data")
        cf.set_mtime(1234567890.0)
    assert os.stat(path).st_mtime == 1234567890.0
    assert _read(path) == b"buffered data"


@posix_only
@safe_open_only
def test_contained_file_close_is_idempotent(root):
    cf = open_for_write_within(root.dest, os.path.join(root.dest, "file.txt"))
    cf.close()
    cf.close()
    assert cf.file.closed


# makedirs_within (POSIX)


@posix_only
@safe_open_only
def test_makedirs_within_root_itself(root):
    makedirs_within(root.dest, root.dest)
    assert os.listdir(root.dest) == []


@posix_only
@safe_open_only
@have_proc_fd
def test_makedirs_within_creates_nested_and_is_idempotent(root):
    before = _open_fds()
    target = os.path.join(root.dest, "a", "b", "c")
    makedirs_within(root.dest, target)
    makedirs_within(root.dest, target)
    assert os.path.isdir(target)
    assert _open_fds() == before


@posix_only
@safe_open_only
@have_proc_fd
def test_makedirs_within_symlink_component(root):
    os.mkdir(os.path.join(root.dest, "a"))
    os.symlink(root.outside, os.path.join(root.dest, "a", "b"))
    before = _open_fds()

    with pytest.raises(InvalidPathError):
        makedirs_within(root.dest, os.path.join(root.dest, "a", "b", "c"))

    assert os.listdir(root.outside) == []
    assert _open_fds() == before


@posix_only
@safe_open_only
def test_makedirs_within_regular_file_component(root):
    with open(os.path.join(root.dest, "a"), "wb"):
        pass
    with pytest.raises(NotADirectoryError):
        makedirs_within(root.dest, os.path.join(root.dest, "a", "b"))


def test_makedirs_within_rejects_outside(root):
    with pytest.raises(InvalidPathError):
        makedirs_within(root.dest, root.outside)


# Fallback (no dir_fd / O_NOFOLLOW, e.g. Windows), exercised via monkeypatch.


def test_fallback_open_for_write_happy_path(root, fallback):
    os.mkdir(os.path.join(root.dest, "sub"))
    path = os.path.join(root.dest, "sub", "file.txt")
    with open(path, "wb") as f:
        f.write(b"previous content")

    with open_for_write_within(root.dest, _ContainedPath(path, root.dest)) as cf:
        assert type(cf.file.name) is str
        cf.file.write(b"new")
        cf.set_mtime(1234567890.0)

    assert _read(path) == b"new"
    assert os.stat(path).st_mtime == 1234567890.0


def test_fallback_open_for_write_new_file(root, fallback):
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path) as cf:
        cf.file.write(b"data")
    assert _read(path) == b"data"


@posix_only
def test_fallback_open_for_write_intermediate_symlink(root, fallback):
    outside_file = _write_outside(root)
    os.symlink(root.outside, os.path.join(root.dest, "sub"))

    with pytest.raises(InvalidPathError):
        open_for_write_within(root.dest, os.path.join(root.dest, "sub", "target.txt"))

    assert _read(outside_file) == b"original"


@posix_only
def test_fallback_open_for_write_leaf_symlink(root, fallback):
    outside_file = _write_outside(root)
    leaf = os.path.join(root.dest, "target.txt")
    os.symlink(outside_file, leaf)

    with pytest.raises(InvalidPathError):
        open_for_write_within(root.dest, leaf)

    assert _read(outside_file) == b"original"


def test_fallback_open_for_write_reparse_point(root, fallback):
    os.mkdir(os.path.join(root.dest, "sub"))
    junction = os.path.join(root.dest, "sub")
    real_lstat = os.lstat

    def fake_lstat(path, *args, **kwargs):
        st = real_lstat(path, *args, **kwargs)
        if os.fspath(path) == junction:
            return types.SimpleNamespace(
                st_mode=st.st_mode,
                st_ino=st.st_ino,
                st_dev=st.st_dev,
                st_reparse_tag=0xA0000003,
            )
        return st

    with mock.patch("os.lstat", side_effect=fake_lstat):
        with pytest.raises(InvalidPathError):
            open_for_write_within(root.dest, os.path.join(junction, "file.txt"))
    assert os.listdir(junction) == []


@posix_only
def test_fallback_open_for_write_parent_escapes_root(root, fallback):
    # Simulate a component that resolves outside the root even though no
    # component is reported as a link (e.g. an unrecognised reparse point).
    os.mkdir(os.path.join(root.dest, "sub"))
    with mock.patch("os.path.realpath", return_value=root.outside):
        with pytest.raises(InvalidPathError):
            open_for_write_within(root.dest, os.path.join(root.dest, "sub", "file.txt"))


def test_fallback_open_for_write_samestat_mismatch_no_truncation(root, fallback):
    path = os.path.join(root.dest, "file.txt")
    with open(path, "wb") as f:
        f.write(b"original")

    with mock.patch("os.path.samestat", return_value=False):
        with pytest.raises(InvalidPathError):
            open_for_write_within(root.dest, path)
    assert _read(path) == b"original"


def test_fallback_open_for_write_non_regular(root, fallback):
    path = os.path.join(root.dest, "file.txt")
    with open(path, "wb") as f:
        f.write(b"original")
    with mock.patch.object(_path_containment.stat, "S_ISREG", return_value=False):
        with pytest.raises(InvalidPathError):
            open_for_write_within(root.dest, path)
    assert _read(path) == b"original"


def test_fallback_remove(root, fallback):
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path) as cf:
        cf.file.write(b"partial")
        cf.remove()
    assert not os.path.lexists(path)


def test_fallback_remove_already_gone(root, fallback):
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path) as cf:
        cf.file.close()
        os.unlink(path)
        cf.remove()


@posix_only
def test_fallback_remove_refuses_replaced_leaf(root, fallback):
    outside_file = _write_outside(root)
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path) as cf:
        os.unlink(path)
        os.symlink(outside_file, path)
        cf.remove()
    assert os.path.islink(path)
    assert _read(outside_file) == b"original"


@posix_only
def test_fallback_set_mtime_refuses_replaced_leaf(root, fallback):
    outside_file = _write_outside(root)
    os.utime(outside_file, (1.0, 1.0))
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path) as cf:
        os.unlink(path)
        os.symlink(outside_file, path)
        with pytest.raises(InvalidPathError):
            cf.set_mtime(1234567890.0)
    assert os.stat(outside_file).st_mtime == 1.0


def test_fallback_makedirs_within(root, fallback):
    target = os.path.join(root.dest, "a", "b")
    makedirs_within(root.dest, target)
    makedirs_within(root.dest, target)
    makedirs_within(root.dest, root.dest)
    assert os.path.isdir(target)


@posix_only
def test_fallback_makedirs_within_symlink_component(root, fallback):
    os.symlink(root.outside, os.path.join(root.dest, "a"))
    with pytest.raises(InvalidPathError):
        makedirs_within(root.dest, os.path.join(root.dest, "a", "b"))
    assert os.listdir(root.outside) == []


def test_contained_file_close_without_parent_fd(root, fallback):
    cf = open_for_write_within(root.dest, os.path.join(root.dest, "file.txt"))
    assert isinstance(cf, ContainedFile)
    cf.close()
    cf.close()
    assert cf.file.closed


def test_safe_open_supported_flag_is_bool():
    assert isinstance(_path_containment.SAFE_OPEN_SUPPORTED, bool)


def test_contained_path_exclusive_pickle_roundtrip():
    p = _ContainedPath("/tmp/dest/file.txt", "/tmp/dest", exclusive=True)
    assert p.exclusive is True
    unpickled = pickle.loads(pickle.dumps(p))
    assert isinstance(unpickled, _ContainedPath)
    assert unpickled == "/tmp/dest/file.txt"
    assert unpickled.destination_root == "/tmp/dest"
    assert unpickled.exclusive is True


@safe_open_only
def test_open_for_write_within_exclusive_creates_new_and_skips_existing(root):
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path, exclusive=True) as cf:
        cf.file.write(b"first")
    assert _read(path) == b"first"

    with pytest.raises(FileExistsError):
        open_for_write_within(root.dest, path, exclusive=True)
    assert _read(path) == b"first"


@safe_open_only
def test_open_for_write_within_exclusive_rejects_leaf_symlink(root):
    outside_file = _write_outside(root)
    link = os.path.join(root.dest, "link.txt")
    os.symlink(outside_file, link)
    with pytest.raises(InvalidPathError):
        open_for_write_within(root.dest, link, exclusive=True)
    assert _read(outside_file) == b"original"


def test_fallback_open_for_write_exclusive(root, fallback):
    path = os.path.join(root.dest, "file.txt")
    with open_for_write_within(root.dest, path, exclusive=True) as cf:
        cf.file.write(b"first")
    assert _read(path) == b"first"

    with pytest.raises(FileExistsError):
        open_for_write_within(root.dest, path, exclusive=True)
    assert _read(path) == b"first"
