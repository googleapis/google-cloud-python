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

import errno
import os
import pickle
import stat
import subprocess
import types

import mock
import pytest

from google.cloud.storage import _path_containment as pc
from google.cloud.storage.exceptions import InvalidPathError


def _open_fd_count():
    if os.path.isdir("/proc/self/fd"):
        return len(os.listdir("/proc/self/fd"))
    return None  # pragma: NO COVER


def _create_dir_link(target, link_path):
    """Create a directory symlink (or unprivileged NTFS junction on Windows)."""
    target_str, link_str = str(target), str(link_path)
    if os.name == "nt":  # pragma: NO COVER
        try:
            os.symlink(target_str, link_str, target_is_directory=True)
            return
        except OSError:
            subprocess.run(
                ["cmd", "/c", "mklink", "/J", link_str, target_str],
                check=True,
                capture_output=True,
            )
            return
    os.symlink(target_str, link_str)


def _remove_link(link_path):
    """Remove a symlink or Windows NTFS junction without touching its target."""
    link_str = str(link_path)
    if not os.path.lexists(link_str):  # pragma: NO COVER
        return
    if os.name == "nt":  # pragma: NO COVER
        try:
            os.rmdir(link_str)
            return
        except OSError:
            pass
    try:
        os.unlink(link_str)
    except OSError:  # pragma: NO COVER
        pass


def _create_file_symlink_or_skip(target, link_path):
    try:
        os.symlink(str(target), str(link_path))
    except OSError as err:  # pragma: NO COVER
        if os.name == "nt" and getattr(err, "winerror", None) == 1314:
            pytest.skip("Windows file symlink privilege not held")
        raise


@pytest.fixture(params=[True, False], ids=["posix", "fallback"])
def containment_mode(request, monkeypatch):
    if request.param and not pc.SAFE_OPEN_SUPPORTED:  # pragma: NO COVER
        pytest.skip("POSIX dir_fd safe open not supported on this platform")
    monkeypatch.setattr(pc, "SAFE_OPEN_SUPPORTED", request.param)
    return request.param


def test_contained_path_str_equality_and_pickling():
    cp = pc._ContainedPath(
        "/tmp/dest/sub/file.txt",
        "/tmp/dest",
        root_id=(1, 2),
        blob_name="sub/file.txt",
        exclusive=True,
        create_directories=True,
    )
    assert isinstance(cp, str)
    assert cp == "/tmp/dest/sub/file.txt"
    assert hash(cp) == hash("/tmp/dest/sub/file.txt")

    roundtrip = pickle.loads(pickle.dumps(cp))
    assert isinstance(roundtrip, pc._ContainedPath)
    assert roundtrip == "/tmp/dest/sub/file.txt"
    assert roundtrip.destination_root == "/tmp/dest"
    assert roundtrip.root_id == (1, 2)
    assert roundtrip.blob_name == "sub/file.txt"
    assert roundtrip.exclusive is True
    assert roundtrip.create_directories is True


def test_skip_sentinels_picklable():
    inv = pickle.loads(pickle.dumps(pc._SkippedInvalidPath("bad path")))
    assert isinstance(inv, pc._SkippedInvalidPath)
    assert inv.message == "bad path"

    ex = pickle.loads(pickle.dumps(pc._SkippedFileExists("exists")))
    assert isinstance(ex, pc._SkippedFileExists)
    assert ex.message == "exists"


def test_is_unsafe_reparse_point_tags():
    """Case C11 (go/py-sdk-tt-cases)."""

    def _fake_stat(mode, tag=0):
        return types.SimpleNamespace(st_mode=mode, st_reparse_tag=tag)

    # Regular file without reparse tag -> safe
    assert pc._is_unsafe_reparse_point(_fake_stat(stat.S_IFREG | 0o644, 0)) is False
    # POSIX symlink -> unsafe
    assert pc._is_unsafe_reparse_point(_fake_stat(stat.S_IFLNK | 0o777, 0)) is True
    # Windows symlink (0xA000000C) -> unsafe
    assert (
        pc._is_unsafe_reparse_point(_fake_stat(stat.S_IFDIR | 0o755, 0xA000000C))
        is True
    )
    # Windows NTFS junction / mount point (0xA0000003) -> unsafe
    assert (
        pc._is_unsafe_reparse_point(_fake_stat(stat.S_IFDIR | 0o755, 0xA0000003))
        is True
    )
    # Benign Windows reparse points: OneDrive Cloud Files (0x9000001A),
    # WOF compression (0x80000017), Dedup (0x80000013) -> safe
    assert (
        pc._is_unsafe_reparse_point(_fake_stat(stat.S_IFREG | 0o644, 0x9000001A))
        is False
    )
    assert (
        pc._is_unsafe_reparse_point(_fake_stat(stat.S_IFREG | 0o644, 0x80000017))
        is False
    )
    assert (
        pc._is_unsafe_reparse_point(_fake_stat(stat.S_IFREG | 0o644, 0x80000013))
        is False
    )


def test_makedirs_and_open_happy_path(tmp_path, containment_mode):
    root = tmp_path / "dest"
    root.mkdir()
    root_id = pc.get_root_identity(str(root))
    target = root / "a" / "b" / "file.txt"

    pc.makedirs_within(str(root), str(target.parent), expected_root_id=root_id)
    assert target.parent.is_dir()

    with pc.open_for_write_within(
        str(root), str(target), expected_root_id=root_id
    ) as cf:
        cf.file.write(b"hello world")
        cf.set_mtime(1700000000.0)

    assert target.read_bytes() == b"hello world"
    assert int(target.stat().st_mtime) == 1700000000


def test_open_and_makedirs_with_relative_root(tmp_path, monkeypatch, containment_mode):
    """Case C16 (go/py-sdk-tt-cases)."""
    real_tmp = os.path.realpath(str(tmp_path))
    monkeypatch.chdir(real_tmp)
    os.mkdir("rel_dest")
    pc.makedirs_within("rel_dest", os.path.join("rel_dest", "sub"))
    target = os.path.join("rel_dest", "sub", "file.txt")
    with pc.open_for_write_within("rel_dest", target) as cf:
        cf.file.write(b"relative-ok")
    assert open(target, "rb").read() == b"relative-ok"


def test_open_overwrites_existing_when_not_exclusive(tmp_path, containment_mode):
    root = tmp_path / "dest"
    root.mkdir()
    target = root / "file.txt"
    target.write_bytes(b"longer previous contents")

    with pc.open_for_write_within(str(root), str(target), exclusive=False) as cf:
        cf.file.write(b"short")

    assert target.read_bytes() == b"short"


def test_makedirs_rejects_intermediate_dir_link(tmp_path, containment_mode):
    """Cases C01, C11 (go/py-sdk-tt-cases)."""
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    sub_link = root / "sub"
    _create_dir_link(outside, sub_link)
    try:
        with pytest.raises(InvalidPathError):
            pc.makedirs_within(str(root), str(sub_link / "nested"))

        assert not (outside / "nested").exists()
    finally:
        _remove_link(sub_link)


def test_open_rejects_intermediate_dir_link_outside_and_inside(
    tmp_path, containment_mode
):
    """Cases C01, C02, C06, C11 (go/py-sdk-tt-cases)."""
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    inside_real = root / "real"
    root.mkdir()
    outside.mkdir()
    inside_real.mkdir()

    link_out = root / "link_out"
    link_in = root / "link_in"
    _create_dir_link(outside, link_out)
    _create_dir_link(inside_real, link_in)
    try:
        for link_dir in (link_out, link_in):
            with pytest.raises(InvalidPathError):
                pc.open_for_write_within(str(root), str(link_dir / "file.txt"))

        assert not (outside / "file.txt").exists()
        assert not (inside_real / "file.txt").exists()
    finally:
        _remove_link(link_out)
        _remove_link(link_in)


@pytest.mark.parametrize("exclusive", [False, True])
@pytest.mark.parametrize("dangling", [False, True])
@pytest.mark.parametrize("target_inside", [False, True])
def test_open_rejects_leaf_symlink(
    tmp_path, containment_mode, exclusive, dangling, target_inside
):
    """Cases C01, C02, C03, C04, C06, C07 (go/py-sdk-tt-cases)."""
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()

    base = root if target_inside else outside
    real_target = base / "victim.txt"
    if not dangling:
        real_target.write_bytes(b"ORIGINAL")

    leaf = root / "leaf.txt"
    _create_file_symlink_or_skip(real_target, leaf)

    with pytest.raises(InvalidPathError):
        pc.open_for_write_within(str(root), str(leaf), exclusive=exclusive)

    if dangling:
        assert not real_target.exists()
    else:
        assert real_target.read_bytes() == b"ORIGINAL"


def test_open_exclusive_existing_regular_file_raises_file_exists(
    tmp_path, containment_mode
):
    """Case C05 (go/py-sdk-tt-cases)."""
    root = tmp_path / "dest"
    root.mkdir()
    target = root / "existing.txt"
    target.write_bytes(b"keep-me")

    with pytest.raises(FileExistsError):
        pc.open_for_write_within(str(root), str(target), exclusive=True)

    assert target.read_bytes() == b"keep-me"


@pytest.mark.parametrize("exclusive", [False, True])
def test_open_existing_directory_at_leaf_preserves_os_error(
    tmp_path, containment_mode, exclusive
):
    """Case C13 (go/py-sdk-tt-cases)."""
    root = tmp_path / "dest"
    root.mkdir()
    leaf_dir = root / "folder"
    leaf_dir.mkdir()

    expected_err = PermissionError if os.name == "nt" else IsADirectoryError
    with pytest.raises(expected_err):
        pc.open_for_write_within(str(root), str(leaf_dir), exclusive=exclusive)


def test_open_create_directories_false_missing_parent_raises_file_not_found(
    tmp_path, containment_mode
):
    root = tmp_path / "dest"
    root.mkdir()
    with pytest.raises(FileNotFoundError):
        pc.open_for_write_within(
            str(root), str(root / "missing" / "file.txt"), create_directories=False
        )


def test_open_create_directories_true_creates_missing_parent(
    tmp_path, containment_mode
):
    root = tmp_path / "dest"
    root.mkdir()
    target = root / "new_a" / "new_b" / "file.txt"
    with pc.open_for_write_within(
        str(root), str(target), create_directories=True
    ) as cf:
        cf.file.write(b"created")
    assert target.read_bytes() == b"created"


def test_open_intermediate_regular_file_raises_not_a_directory(
    tmp_path, containment_mode
):
    root = tmp_path / "dest"
    root.mkdir()
    (root / "blocker").write_bytes(b"not-a-dir")
    with pytest.raises(NotADirectoryError):
        pc.open_for_write_within(
            str(root), str(root / "blocker" / "child.txt"), create_directories=True
        )


def test_root_identity_swap_detected(tmp_path, containment_mode):
    """Case C08 (go/py-sdk-tt-cases)."""
    root = tmp_path / "dest"
    other = tmp_path / "other"
    root.mkdir()
    other.mkdir()
    root_id = pc.get_root_identity(str(root))
    assert root_id is not None

    # Swap root directory with a different directory after validation.
    root.rename(tmp_path / "dest_old")
    other.rename(root)

    with pytest.raises(InvalidPathError):
        pc.open_for_write_within(
            str(root), str(root / "file.txt"), expected_root_id=root_id
        )
    assert not (root / "file.txt").exists()


def test_root_replaced_with_dir_link_detected(tmp_path, containment_mode):
    """Case C08 (go/py-sdk-tt-cases)."""
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    root_id = pc.get_root_identity(str(root))

    root.rmdir()
    _create_dir_link(outside, root)
    try:
        with pytest.raises(InvalidPathError):
            pc.open_for_write_within(
                str(root), str(root / "file.txt"), expected_root_id=root_id
            )
        assert not (outside / "file.txt").exists()
    finally:
        _remove_link(root)


def test_root_ancestor_dir_link_detected_even_without_root_id(
    tmp_path, containment_mode
):
    """Case C08 (go/py-sdk-tt-cases)."""
    outside = tmp_path / "outside"
    (outside / "dest").mkdir(parents=True)
    parent_link = tmp_path / "parent_link"
    _create_dir_link(outside, parent_link)
    try:
        swapped_root = parent_link / "dest"
        with pytest.raises(InvalidPathError):
            pc.open_for_write_within(
                str(swapped_root),
                str(swapped_root / "file.txt"),
                expected_root_id=None,
            )
        assert not (outside / "dest" / "file.txt").exists()
    finally:
        _remove_link(parent_link)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="POSIX FIFOs only")
@pytest.mark.parametrize("exclusive", [False, True])
def test_open_rejects_fifo_without_blocking(tmp_path, containment_mode, exclusive):
    """Case C09 (go/py-sdk-tt-cases)."""
    import threading

    root = tmp_path / "dest"
    root.mkdir()
    fifo = root / "pipe"
    os.mkfifo(str(fifo))

    outcome = {}

    def _run():
        try:
            pc.open_for_write_within(str(root), str(fifo), exclusive=exclusive)
        except BaseException as err:
            outcome["error"] = err

    worker = threading.Thread(target=_run, daemon=True)
    worker.start()
    worker.join(timeout=5.0)
    if worker.is_alive():  # pragma: NO COVER
        pytest.fail("open_for_write_within blocked indefinitely on FIFO")
    assert isinstance(outcome.get("error"), InvalidPathError)


@pytest.mark.skipif(os.name == "nt", reason="POSIX chmod 0555 test")
def test_readonly_parent_dir_preserves_permission_error_and_allows_existing_subdir(
    tmp_path, containment_mode
):
    """Case C12 (go/py-sdk-tt-cases)."""
    if hasattr(os, "geteuid") and os.geteuid() == 0:  # pragma: NO COVER
        pytest.skip("root bypasses chmod 0555")

    root = tmp_path / "dest"
    existing_sub = root / "sub"
    existing_sub.mkdir(parents=True)

    # Make root read-only (0555) while sub stays writable (0755).
    os.chmod(str(root), 0o555)
    try:
        # Open-first traversal must still succeed through read-only root into writable sub.
        target = existing_sub / "ok.txt"
        with pc.open_for_write_within(
            str(root), str(target), create_directories=True
        ) as cf:
            cf.file.write(b"works")
        assert target.read_bytes() == b"works"

        # Creating a NEW subdir directly under read-only root preserves PermissionError.
        with pytest.raises(PermissionError):
            pc.makedirs_within(str(root), str(root / "new_sub"))
    finally:
        os.chmod(str(root), 0o755)


def test_contained_file_remove_deletes_only_matching_inode(tmp_path, containment_mode):
    """Case C10 (go/py-sdk-tt-cases)."""
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    victim = outside / "victim.txt"
    victim.write_bytes(b"do-not-delete")

    # 1. Normal remove deletes the opened file.
    f1 = root / "corrupt.txt"
    with pc.open_for_write_within(str(root), str(f1)) as cf:
        cf.file.write(b"partial")
        cf.remove()
    assert not f1.exists()

    # 2. If leaf is swapped to a symlink before remove(), victim is untouched.
    f2 = root / "swapped.txt"
    with pc.open_for_write_within(str(root), str(f2)) as cf:
        cf.file.write(b"partial")
        if os.name == "nt":  # pragma: NO COVER
            # Windows cannot unlink an open file handle; close first to test
            # post-close verification in remove().
            cf.file.close()
        f2.unlink()
        _create_file_symlink_or_skip(victim, f2)
        cf.remove()
    assert victim.exists()
    assert victim.read_bytes() == b"do-not-delete"
    assert os.path.islink(str(f2))


def test_contained_file_set_mtime_does_not_touch_swapped_symlink(
    tmp_path, containment_mode
):
    """Case C10 (go/py-sdk-tt-cases)."""
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    victim = outside / "victim.txt"
    victim.write_bytes(b"untouched")
    orig_mtime = victim.stat().st_mtime

    f1 = root / "data.txt"
    with pc.open_for_write_within(str(root), str(f1)) as cf:
        cf.file.write(b"hello")
        if os.name == "nt":  # pragma: NO COVER
            cf.file.close()
        f1.unlink()
        _create_file_symlink_or_skip(victim, f1)
        cf.set_mtime(1600000000.0)

    assert victim.stat().st_mtime == orig_mtime


def test_target_outside_root_and_root_itself_rejected(tmp_path, containment_mode):
    root = tmp_path / "dest"
    root.mkdir()

    with pytest.raises(InvalidPathError):
        pc.open_for_write_within(str(root), str(tmp_path / "escape.txt"))

    with pytest.raises(InvalidPathError):
        pc.open_for_write_within(str(root), str(root))

    with pytest.raises(InvalidPathError):
        pc.makedirs_within(str(root), str(tmp_path / "escape_dir"))


def test_no_file_descriptor_leaks(tmp_path):
    before = _open_fd_count()
    if before is None:  # pragma: NO COVER
        pytest.skip("/proc/self/fd not available")

    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    bad_link = root / "bad"
    _create_dir_link(outside, bad_link)
    try:
        for _ in range(10):
            with pc.open_for_write_within(
                str(root), str(root / "ok" / "f.txt"), create_directories=True
            ) as cf:
                cf.file.write(b"abc")
                cf.set_mtime(1700000000.0)
            with pytest.raises(InvalidPathError):
                pc.open_for_write_within(str(root), str(bad_link / "f.txt"))

        after = _open_fd_count()
        assert after == before
    finally:
        _remove_link(bad_link)


def test_fallback_permission_error_on_dir_link_classified_as_invalid_path(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    leaf = root / "link.txt"

    def racing_open(path, flags, mode=0o777):
        # Simulate Windows raising EACCES after attacker plants a dir link
        # between pre-open lstat and os.open.
        _create_dir_link(outside, leaf)
        raise PermissionError(errno.EACCES, "Access denied", path)

    try:
        with mock.patch.object(os, "open", side_effect=racing_open):
            with pytest.raises(InvalidPathError):
                pc.open_for_write_within(str(root), str(leaf))
    finally:
        _remove_link(leaf)


def test_fallback_file_exists_race_branches(tmp_path, monkeypatch):
    """Cover exclusive=True FileExistsError races in fallback mode (link, dir, file)."""
    monkeypatch.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()

    # 1. FileExistsError when attacker planted a dir link / junction.
    leaf_link = root / "race_link"

    def race_link_open(path, flags, mode=0o777):
        _create_dir_link(outside, leaf_link)
        raise FileExistsError(errno.EEXIST, "File exists", path)

    try:
        with mock.patch.object(os, "open", side_effect=race_link_open):
            with pytest.raises(InvalidPathError):
                pc.open_for_write_within(str(root), str(leaf_link), exclusive=True)
    finally:
        _remove_link(leaf_link)

    # 2. FileExistsError when attacker created a real directory.
    leaf_dir = root / "race_dir"

    def race_dir_open(path, flags, mode=0o777):
        leaf_dir.mkdir()
        raise FileExistsError(errno.EEXIST, "File exists", path)

    expected_dir_err = PermissionError if os.name == "nt" else IsADirectoryError
    with mock.patch.object(os, "open", side_effect=race_dir_open):
        with pytest.raises(expected_dir_err):
            pc.open_for_write_within(str(root), str(leaf_dir), exclusive=True)

    # 3. FileExistsError when another writer created a regular file.
    leaf_file = root / "race_file"

    def race_file_open(path, flags, mode=0o777):
        leaf_file.write_bytes(b"existing")
        raise FileExistsError(errno.EEXIST, "File exists", path)

    with mock.patch.object(os, "open", side_effect=race_file_open):
        with pytest.raises(FileExistsError):
            pc.open_for_write_within(str(root), str(leaf_file), exclusive=True)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="POSIX FIFOs only")
def test_open_rejects_fifo_with_active_reader_without_writing(tmp_path):
    """Even when a FIFO has a reader (so O_NONBLOCK open succeeds), S_ISREG rejects it."""
    if not pc.SAFE_OPEN_SUPPORTED:  # pragma: NO COVER
        pytest.skip("POSIX safe open only")
    root = tmp_path / "dest"
    root.mkdir()
    fifo = root / "active_pipe"
    os.mkfifo(str(fifo))

    reader_fd = os.open(str(fifo), os.O_RDONLY | os.O_NONBLOCK)
    try:
        with pytest.raises(InvalidPathError):
            pc.open_for_write_within(str(root), str(fifo), exclusive=False)
    finally:
        os.close(reader_fd)


def test_get_root_identity_edge_cases(tmp_path):
    missing = tmp_path / "does_not_exist"
    assert pc.get_root_identity(str(missing)) is None

    regular_file = tmp_path / "file.txt"
    regular_file.write_bytes(b"x")
    assert pc.get_root_identity(str(regular_file)) is None

    real_dir = tmp_path / "real"
    real_dir.mkdir()
    link = tmp_path / "link"
    _create_dir_link(real_dir, link)
    try:
        assert pc.get_root_identity(str(link)) is None
    finally:
        _remove_link(link)


def test_fallback_post_open_swap_detected_before_truncate(tmp_path, monkeypatch):
    """If leaf is swapped after os.open in fallback mode, original file is NOT truncated."""
    monkeypatch.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    victim = outside / "victim.txt"
    victim.write_bytes(b"KEEP-INTACT")

    leaf = root / "race.txt"
    real_open = os.open

    if os.name == "nt":  # pragma: NO COVER
        # On Windows an open file handle cannot be unlinked; simulate a
        # post-open swap via lstat returning a mismatched/reparse stat.
        real_lstat = os.lstat
        opened = {"done": False}

        def tracking_open(path, flags, mode=0o777):
            fd = real_open(path, flags, mode)
            opened["done"] = True
            return fd

        def swapped_lstat(path):
            if opened["done"] and os.path.normcase(str(path)) == os.path.normcase(
                str(leaf)
            ):
                return types.SimpleNamespace(
                    st_mode=stat.S_IFLNK | 0o777,
                    st_reparse_tag=0xA000000C,
                    st_dev=0,
                    st_ino=0,
                )
            return real_lstat(path)

        with (
            mock.patch.object(os, "open", side_effect=tracking_open),
            mock.patch.object(os, "lstat", side_effect=swapped_lstat),
        ):
            with pytest.raises(InvalidPathError):
                pc.open_for_write_within(str(root), str(leaf))
    else:

        def open_and_swap(path, flags, mode=0o777):
            fd = real_open(path, flags, mode)
            os.unlink(path)
            os.symlink(str(victim), path)
            return fd

        with mock.patch.object(os, "open", side_effect=open_and_swap):
            with pytest.raises(InvalidPathError):
                pc.open_for_write_within(str(root), str(leaf))

    assert victim.read_bytes() == b"KEEP-INTACT"


def test_open_exclusive_creates_new_file(tmp_path, containment_mode):
    root = tmp_path / "dest"
    root.mkdir()
    target = root / "brand_new.txt"
    with pc.open_for_write_within(str(root), str(target), exclusive=True) as cf:
        cf.file.write(b"fresh")
    assert target.read_bytes() == b"fresh"


def test_helper_predicates_and_edge_cases(tmp_path):
    missing = tmp_path / "missing"
    assert pc._is_symlink_path(str(missing)) is False

    root = tmp_path / "dest"
    root.mkdir()
    reg = root / "reg.txt"
    reg.write_bytes(b"ok")

    if pc.SAFE_OPEN_SUPPORTED:
        dir_fd = os.open(str(root), pc._DIR_FLAGS)
        try:
            assert pc._is_symlink_at("missing", dir_fd) is False
            assert pc._is_non_regular_at("reg.txt", dir_fd) is False
            assert pc._is_non_regular_at("missing", dir_fd) is False
            sub = root / "sub"
            sub.mkdir()
            assert pc._is_non_regular_at("sub", dir_fd) is True
        finally:
            os.close(dir_fd)

    # get_root_identity returns None when filesystem reports st_ino == 0.
    zero_ino_stat = types.SimpleNamespace(
        st_mode=stat.S_IFDIR | 0o755, st_dev=1, st_ino=0
    )
    with mock.patch.object(os, "lstat", return_value=zero_ino_stat):
        assert pc.get_root_identity(str(root)) is None

    # _relative_parts rejects invalid components defensively.
    fake_rel = types.SimpleNamespace(parts=("a", "..", "b"))
    fake_path = mock.MagicMock()
    fake_path.relative_to.return_value = fake_rel
    with mock.patch.object(pc, "Path", return_value=fake_path):
        with pytest.raises(InvalidPathError):
            pc._relative_parts(str(root), str(root / "a"))


def test_open_root_posix_error_and_swap_branches(tmp_path):
    if not pc.SAFE_OPEN_SUPPORTED:  # pragma: NO COVER
        pytest.skip("POSIX safe open only")

    # Non-symlink OSError (e.g. FileNotFoundError) propagates.
    with pytest.raises(FileNotFoundError):
        pc._open_root_posix(str(tmp_path / "no_such_root"))

    # Root swapped between os.open and os.lstat raises InvalidPathError.
    root = tmp_path / "dest"
    root.mkdir()
    mismatched_stat = types.SimpleNamespace(
        st_mode=stat.S_IFDIR | 0o755, st_dev=999999, st_ino=999999
    )
    with mock.patch.object(os, "lstat", return_value=mismatched_stat):
        with pytest.raises(InvalidPathError):
            pc._open_root_posix(str(root))


def test_walk_posix_retry_races(tmp_path):
    if not pc.SAFE_OPEN_SUPPORTED:  # pragma: NO COVER
        pytest.skip("POSIX safe open only")

    root = tmp_path / "dest"
    root.mkdir()

    # 1. Concurrent mkdir FileExistsError race succeeds on retry.
    real_mkdir = os.mkdir

    def racing_mkdir(path, mode=0o777, *, dir_fd=None):
        real_mkdir(path, mode, dir_fd=dir_fd)
        raise FileExistsError(errno.EEXIST, "exists", path)

    with mock.patch.object(os, "mkdir", side_effect=racing_mkdir):
        pc.makedirs_within(str(root), str(root / "raced_sub"))
    assert (root / "raced_sub").is_dir()

    # 2. Exhausted retry loop (directory repeatedly deleted) raises InvalidPathError.
    root_fd = pc._open_root_posix(str(root))
    with (
        mock.patch.object(os, "open", side_effect=FileNotFoundError),
        mock.patch.object(os, "mkdir", return_value=None),
    ):
        with pytest.raises(InvalidPathError):
            pc._walk_posix(root_fd, ("vanishing",), create=True)


def test_posix_open_eopnotsupp_and_file_exists_stat_error(tmp_path):
    if not pc.SAFE_OPEN_SUPPORTED:  # pragma: NO COVER
        pytest.skip("POSIX safe open only")

    root = tmp_path / "dest"
    root.mkdir()
    sub_dir = root / "adir"
    sub_dir.mkdir()

    # EOPNOTSUPP on a non-regular file is classified as InvalidPathError.
    real_open = os.open

    def eopnotsupp_on_leaf(path, flags, mode=0o777, *, dir_fd=None):
        if dir_fd is not None and path == "adir":
            raise OSError(errno.EOPNOTSUPP, "Operation not supported")
        return real_open(path, flags, mode, dir_fd=dir_fd)

    if hasattr(errno, "EOPNOTSUPP"):
        with mock.patch.object(os, "open", side_effect=eopnotsupp_on_leaf):
            with pytest.raises(InvalidPathError):
                pc._open_for_write_posix(
                    str(root),
                    str(sub_dir),
                    exclusive=False,
                    create_directories=False,
                    expected_root_id=None,
                )

    # FileExistsError followed by os.stat OSError re-raises original FileExistsError.
    def eexist_on_leaf(path, flags, mode=0o777, *, dir_fd=None):
        if dir_fd is not None and path == "gone.txt":
            raise FileExistsError(errno.EEXIST, "exists", path)
        return real_open(path, flags, mode, dir_fd=dir_fd)

    with mock.patch.object(os, "open", side_effect=eexist_on_leaf):
        with pytest.raises(FileExistsError):
            pc._open_for_write_posix(
                str(root),
                str(root / "gone.txt"),
                exclusive=True,
                create_directories=False,
                expected_root_id=None,
            )


def test_fallback_root_and_walk_edge_cases(tmp_path, monkeypatch):
    monkeypatch.setattr(pc, "SAFE_OPEN_SUPPORTED", False)

    # Non-directory root raises NotADirectoryError.
    not_a_dir = tmp_path / "file.txt"
    not_a_dir.write_bytes(b"x")
    with pytest.raises(NotADirectoryError):
        pc._verify_fallback_root(str(not_a_dir))

    # Windows (os.name == "nt") ancestor reparse-point verification.
    root = tmp_path / "dest"
    root.mkdir()
    real_lstat = os.lstat

    with (
        mock.patch.object(os, "name", "nt"),
        mock.patch.object(pc, "Path", type(tmp_path)),
    ):
        # Clean ancestors succeed.
        assert pc._verify_fallback_root(str(root)) == type(tmp_path)(
            os.path.realpath(str(root))
        )

        # Ancestor with name-surrogate reparse tag raises InvalidPathError.
        def reparse_parent_lstat(path):
            if str(path) == str(tmp_path):
                return types.SimpleNamespace(
                    st_mode=stat.S_IFDIR | 0o755,
                    st_reparse_tag=0xA0000003,
                    st_dev=1,
                    st_ino=1,
                )
            return real_lstat(path)

        with (
            mock.patch.object(os, "lstat", side_effect=reparse_parent_lstat),
            mock.patch.object(os.path, "ismount", return_value=False),
        ):
            with pytest.raises(InvalidPathError):
                pc._verify_fallback_root(str(root))

        # _raise_dir_error on Windows raises PermissionError.
        with pytest.raises(PermissionError):
            pc._raise_dir_error(str(root / "d"))

    # _walk_fallback concurrent mkdir FileExistsError race succeeds.
    real_mkdir = os.mkdir

    def racing_mkdir(path, mode=0o777):
        real_mkdir(path, mode)
        raise FileExistsError(errno.EEXIST, "exists", path)

    with mock.patch.object(os, "mkdir", side_effect=racing_mkdir):
        pc.makedirs_within(str(root), str(root / "raced_fb"))
    assert (root / "raced_fb").is_dir()

    # _walk_fallback rejects directory whose realpath escapes root.
    real_realpath = os.path.realpath

    def escaping_realpath(p):
        if str(p).endswith("raced_fb"):
            return str(tmp_path / "escaped")
        return real_realpath(p)

    with mock.patch.object(os.path, "realpath", side_effect=escaping_realpath):
        with pytest.raises(InvalidPathError):
            pc._walk_fallback(str(root), ("raced_fb",), create=False)


def test_fallback_verify_leaf_and_contained_file_edge_cases(tmp_path, monkeypatch):
    root = tmp_path / "dest"
    root.mkdir()

    # _fallback_verify_leaf returns False when target is missing or replaced.
    f1 = root / "f1.txt"
    f1.write_bytes(b"a")
    st1 = os.lstat(f1)
    f1.unlink()
    assert pc._fallback_verify_leaf(str(root), str(f1), st1) is False

    f2 = root / "f1.txt"
    f2.write_bytes(b"different")
    # Force a different stat to simulate replaced inode.
    fake_old_stat = types.SimpleNamespace(st_dev=st1.st_dev, st_ino=st1.st_ino + 999999)
    assert pc._fallback_verify_leaf(str(root), str(f2), fake_old_stat) is False

    # ContainedFile.set_mtime & remove when already closed or racing FileNotFoundError.
    monkeypatch.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
    f3 = root / "f3.txt"
    with pc.open_for_write_within(str(root), str(f3)) as cf:
        cf.file.write(b"hi")
        cf.file.close()
        with mock.patch.object(os, "utime", side_effect=FileNotFoundError):
            cf.set_mtime(1700000000.0)
        with mock.patch.object(os, "unlink", side_effect=FileNotFoundError):
            cf.remove()

    # POSIX ContainedFile.remove when file was already deleted before stat / before unlink.
    if pc.os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"):
        monkeypatch.setattr(pc, "SAFE_OPEN_SUPPORTED", True)
        f4 = root / "f4.txt"
        with pc.open_for_write_within(str(root), str(f4)) as cf:
            cf.file.write(b"hi")
            f4.unlink()
            cf.remove()  # os.stat raises FileNotFoundError -> no error

        f5 = root / "f5.txt"
        with pc.open_for_write_within(str(root), str(f5)) as cf:
            cf.file.write(b"hi")
            with mock.patch.object(os, "unlink", side_effect=FileNotFoundError):
                cf.remove()  # os.unlink raises FileNotFoundError -> no error


def test_fallback_open_remaining_race_branches(tmp_path, monkeypatch):
    monkeypatch.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
    root = tmp_path / "dest"
    root.mkdir()

    # 1. FileExistsError when follow-up lstat raises OSError -> re-raises FileExistsError.
    with mock.patch.object(
        os, "open", side_effect=FileExistsError(errno.EEXIST, "exists")
    ):
        with pytest.raises(FileExistsError):
            pc.open_for_write_within(str(root), str(root / "vanished"), exclusive=True)

    # 2. FileExistsError when raced target is a non-regular file (FIFO/socket).
    non_reg = types.SimpleNamespace(
        st_mode=stat.S_IFIFO | 0o644, st_dev=1, st_ino=1, st_reparse_tag=0
    )
    real_lstat = os.lstat
    calls = {"n": 0}

    def lstat_then_fifo(path):
        if str(path).endswith("raced_fifo"):
            calls["n"] += 1
            if calls["n"] == 1:
                raise FileNotFoundError
            return non_reg
        return real_lstat(path)

    with (
        mock.patch.object(os, "lstat", side_effect=lstat_then_fifo),
        mock.patch.object(
            os, "open", side_effect=FileExistsError(errno.EEXIST, "exists")
        ),
    ):
        with pytest.raises(InvalidPathError):
            pc.open_for_write_within(
                str(root), str(root / "raced_fifo"), exclusive=True
            )

    # 3. Non-symlink OSError from os.open re-raises.
    with mock.patch.object(
        os, "open", side_effect=PermissionError(errno.EACCES, "denied")
    ):
        with pytest.raises(PermissionError):
            pc.open_for_write_within(str(root), str(root / "perm.txt"))

    # 4. Post-open fstat is non-regular -> InvalidPathError.
    with mock.patch.object(os, "fstat", return_value=non_reg):
        with pytest.raises(InvalidPathError):
            pc.open_for_write_within(str(root), str(root / "nonreg_fd.txt"))

    # 5. Post-open lstat raises FileNotFoundError -> InvalidPathError.
    real_open = os.open
    real_lstat = os.lstat
    opened = {"done": False}

    def mark_opened(path, flags, mode=0o777):
        fd = real_open(path, flags, mode)
        opened["done"] = True
        return fd

    def missing_after_open(path):
        if opened["done"] and str(path).endswith("unlinked.txt"):
            raise FileNotFoundError(errno.ENOENT, "unlinked", str(path))
        return real_lstat(path)

    with (
        mock.patch.object(os, "open", side_effect=mark_opened),
        mock.patch.object(os, "lstat", side_effect=missing_after_open),
    ):
        with pytest.raises(InvalidPathError):
            pc.open_for_write_within(str(root), str(root / "unlinked.txt"))

    # 6. Post-open realpath escapes root -> InvalidPathError.
    real_realpath = os.path.realpath

    def escaping_leaf_realpath(p):
        if str(p).endswith("escaped_leaf.txt"):
            return str(tmp_path / "outside.txt")
        return real_realpath(p)

    with mock.patch.object(os.path, "realpath", side_effect=escaping_leaf_realpath):
        with pytest.raises(InvalidPathError):
            pc.open_for_write_within(str(root), str(root / "escaped_leaf.txt"))


def test_makedirs_within_regular_file_error_types(tmp_path, containment_mode):
    # 1. Valid root with parts == () succeeds cleanly.
    root = tmp_path / "dest"
    root.mkdir()
    pc.makedirs_within(str(root), str(root))

    # 2. Destination root itself is a regular file (parts == ()) -> FileExistsError.
    file_root = tmp_path / "notes.txt"
    file_root.write_bytes(b"not a dir")
    with pytest.raises(FileExistsError):
        pc.makedirs_within(str(file_root), str(file_root))

    # 3. Destination root is a regular file with nested subdir -> NotADirectoryError.
    with pytest.raises(NotADirectoryError):
        pc.makedirs_within(str(file_root), str(file_root / "sub"))

    # 4. Final directory component is a regular file -> FileExistsError.
    blocker = root / "reports"
    blocker.write_bytes(b"not a dir")
    with pytest.raises(FileExistsError):
        pc.makedirs_within(str(root), str(blocker))

    # 5. Earlier intermediate component is a regular file -> NotADirectoryError.
    with pytest.raises(NotADirectoryError):
        pc.makedirs_within(str(root), str(blocker / "2026"))


@pytest.mark.skipif(os.name == "nt", reason="POSIX chmod 0300/0100 test")
@pytest.mark.parametrize("simulate_no_o_path", [False, True])
def test_non_readable_search_only_dirs(tmp_path, monkeypatch, simulate_no_o_path):
    if hasattr(os, "geteuid") and os.geteuid() == 0:  # pragma: NO COVER
        pytest.skip("root bypasses chmod 0300/0100")

    if simulate_no_o_path:
        monkeypatch.setattr(pc, "_HAS_O_PATH", False)
        o_path_bit = getattr(os, "O_PATH", 0)
        monkeypatch.setattr(pc, "_DIR_FLAGS", pc._DIR_FLAGS & ~o_path_bit)

    # 1. Root with mode 0300 (-wx------): makedirs_within & open_for_write_within work.
    root_0300 = tmp_path / "root_0300"
    root_0300.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    os.chmod(str(root_0300), 0o300)
    try:
        root_id = pc.get_root_identity(str(root_0300))
        pc.makedirs_within(str(root_0300), str(root_0300), expected_root_id=root_id)
        pc.makedirs_within(
            str(root_0300), str(root_0300 / "sub"), expected_root_id=root_id
        )
        target = root_0300 / "sub" / "file.txt"
        with pc.open_for_write_within(
            str(root_0300), str(target), expected_root_id=root_id
        ) as cf:
            cf.file.write(b"ok-0300")
        assert target.read_bytes() == b"ok-0300"

        # Symlink inside 0300 root is still rejected.
        evil_link = root_0300 / "evil_sub"
        os.symlink(str(outside), str(evil_link))
        with pytest.raises(InvalidPathError):
            pc.open_for_write_within(
                str(root_0300),
                str(evil_link / "escaped.txt"),
                expected_root_id=root_id,
            )
        assert not (outside / "escaped.txt").exists()
    finally:
        os.chmod(str(root_0300), 0o700)

    # 2. Intermediate dir with mode 0100 (--x------) + existing writable leaf (0700).
    root_0100 = tmp_path / "root_0100"
    mid = root_0100 / "mid"
    leaf_dir = mid / "leaf"
    leaf_dir.mkdir(parents=True)
    os.chmod(str(mid), 0o100)
    try:
        root_id = pc.get_root_identity(str(root_0100))
        pc.makedirs_within(str(root_0100), str(leaf_dir), expected_root_id=root_id)
        target = leaf_dir / "nested.txt"
        with pc.open_for_write_within(
            str(root_0100), str(target), expected_root_id=root_id
        ) as cf:
            cf.file.write(b"ok-0100")
        assert target.read_bytes() == b"ok-0100"
    finally:
        os.chmod(str(mid), 0o700)

    # 3. Genuine PermissionError (0555 root) still propagates in both modes.
    ro_root = tmp_path / "ro_root"
    ro_root.mkdir()
    os.chmod(str(ro_root), 0o555)
    try:
        with pytest.raises(PermissionError):
            pc.makedirs_within(str(ro_root), str(ro_root / "new_sub"))
        with pytest.raises(PermissionError):
            pc.open_for_write_within(str(ro_root), str(ro_root / "denied.txt"))
    finally:
        os.chmod(str(ro_root), 0o755)


def test_windows_volume_mount_point_at_or_above_root_allowed_while_junction_rejected(
    tmp_path, monkeypatch
):
    """Cases C11, C16 (go/py-sdk-tt-cases): allow Windows volume mounts at/above root, reject junctions."""
    mount_dir = tmp_path / "mnt_vol"
    root = mount_dir / "dest"
    root.mkdir(parents=True)
    sub = root / "sub_mount"
    sub.mkdir()

    real_lstat = os.lstat

    def _stat_with_mount_tag(path, *args, **kwargs):
        st = real_lstat(path, *args, **kwargs)
        p = os.path.abspath(str(path))
        if p in (
            os.path.abspath(str(mount_dir)),
            os.path.abspath(str(sub)),
        ):
            return types.SimpleNamespace(
                st_mode=st.st_mode,
                st_dev=st.st_dev,
                st_ino=st.st_ino,
                st_reparse_tag=0xA0000003,  # IO_REPARSE_TAG_MOUNT_POINT
            )
        return st

    def _capture_exc(fn):
        try:
            fn()
        except BaseException as err:
            return err
        return None  # pragma: NO COVER

    target = root / "ok_dir" / "file.txt"
    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")
        mp.setattr(pc.os, "lstat", _stat_with_mount_tag)

        # 1. Ancestor folder is a real Windows mounted volume (ismount == True) -> ALLOWED.
        mp.setattr(
            pc.os.path,
            "ismount",
            lambda p: os.path.abspath(str(p)) == os.path.abspath(str(mount_dir)),
        )
        root_id = pc.get_root_identity(str(root))
        pc.makedirs_within(str(root), str(root / "ok_dir"), expected_root_id=root_id)
        with pc.open_for_write_within(
            str(root), str(target), expected_root_id=root_id
        ) as cf:
            cf.file.write(b"mounted-vol-ok")

        # 2. Root itself is a real Windows mounted volume (ismount == True) -> ALLOWED.
        mount_root_id = pc.get_root_identity(str(mount_dir))
        pc.makedirs_within(str(mount_dir), str(mount_dir))

        # 3. Subdirectory BENEATH root with 0xA0000003 is ALWAYS REJECTED (even if ismount == True).
        mp.setattr(pc.os.path, "ismount", lambda p: True)
        sub_mount_err = _capture_exc(
            lambda: pc.open_for_write_within(str(root), str(sub / "escaped.txt"))
        )

        # 4. Ancestor folder with 0xA0000003 and ismount == False (directory junction) -> REJECTED.
        mp.setattr(pc.os.path, "ismount", lambda p: False)
        junction_root_id = pc.get_root_identity(str(mount_dir))
        junction_ancestor_err = _capture_exc(
            lambda: pc.open_for_write_within(str(root), str(root / "blocked.txt"))
        )
        junction_root_err = _capture_exc(
            lambda: pc.open_for_write_within(
                str(mount_dir), str(mount_dir / "blocked.txt")
            )
        )

        # 5. OSError from os.path.ismount inside get_root_identity returns None cleanly.
        def _raise_oserror(_path):
            raise OSError("ismount failed")

        mp.setattr(pc.os.path, "ismount", _raise_oserror)
        ismount_err_root_id = pc.get_root_identity(str(mount_dir))

    # Run all assertions after monkeypatch.context() restores os.name on POSIX.
    assert root_id is not None
    assert target.read_bytes() == b"mounted-vol-ok"
    assert mount_root_id is not None
    assert isinstance(sub_mount_err, InvalidPathError)
    assert junction_root_id is None
    assert isinstance(junction_ancestor_err, InvalidPathError)
    assert isinstance(junction_root_err, InvalidPathError)
    assert ismount_err_root_id is None
