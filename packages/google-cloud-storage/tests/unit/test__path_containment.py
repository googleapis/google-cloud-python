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
import shutil
import stat
import struct
import subprocess
import sys
import types
import warnings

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
        try:
            unblock_fd = os.open(str(fifo), os.O_RDONLY | os.O_NONBLOCK)
            os.close(unblock_fd)
        except OSError:
            pass
        worker.join(timeout=2.0)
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
            # Windows locks open handles against unlink; closing first verifies
            # a closed handle-bound ContainedFile is a safe no-op.
            cf.file.close()
        f2.unlink()
        _create_file_symlink_or_skip(victim, f2)
        cf.remove()
    assert victim.exists()
    assert victim.read_bytes() == b"do-not-delete"
    assert os.path.islink(str(f2))

    # 3. If leaf is replaced in-place with a DIFFERENT regular file before remove(),
    # samestat check preserves the replacement regular file (kills M18).
    if os.name != "nt":  # pragma: NO BRANCH
        f3 = root / "replaced_reg.txt"
        with pc.open_for_write_within(str(root), str(f3)) as cf:
            cf.file.write(b"partial")
            f3.unlink()
            f3.write_bytes(b"REPLACEMENT-REGULAR")
            cf.remove()
        assert f3.exists()
        assert f3.read_bytes() == b"REPLACEMENT-REGULAR"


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
            # Windows locks open handles against unlink; closing first verifies
            # a closed handle-bound ContainedFile is a safe no-op.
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


def test_fallback_permission_error_on_dir_link_classified_as_invalid_path(tmp_path):
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    leaf = root / "link.txt"

    def racing_open(path, flags, mode=0o777):
        # Simulate raising EACCES after attacker plants a dir link
        # between pre-open lstat and os.open.
        _create_dir_link(outside, leaf)
        raise PermissionError(errno.EACCES, "Access denied", path)

    try:
        with mock.patch.object(os, "open", side_effect=racing_open):
            with pytest.raises(InvalidPathError):
                pc._open_for_write_fallback(
                    str(root),
                    str(leaf),
                    exclusive=False,
                    create_directories=False,
                    expected_root_id=None,
                )
    finally:
        _remove_link(leaf)


def test_fallback_file_exists_race_branches(tmp_path):
    """Cover exclusive=True FileExistsError races in fallback mode (link, dir, file)."""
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
                pc._open_for_write_fallback(
                    str(root),
                    str(leaf_link),
                    exclusive=True,
                    create_directories=False,
                    expected_root_id=None,
                )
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
            pc._open_for_write_fallback(
                str(root),
                str(leaf_dir),
                exclusive=True,
                create_directories=False,
                expected_root_id=None,
            )

    # 3. FileExistsError when another writer created a regular file.
    leaf_file = root / "race_file"

    def race_file_open(path, flags, mode=0o777):
        leaf_file.write_bytes(b"existing")
        raise FileExistsError(errno.EEXIST, "File exists", path)

    with mock.patch.object(os, "open", side_effect=race_file_open):
        with pytest.raises(FileExistsError):
            pc._open_for_write_fallback(
                str(root),
                str(leaf_file),
                exclusive=True,
                create_directories=False,
                expected_root_id=None,
            )

    # 4. FileExistsError when raced intermediate symlink points to existing outside file ->
    # must raise InvalidPathError (NOT FileExistsError).
    sub_dir = root / "sub_race"
    sub_dir.mkdir()
    outside_existing = outside / "existing.txt"
    outside_existing.write_bytes(b"OUTSIDE-EXISTING")

    def race_interm_symlink_open(path, flags, mode=0o777):
        sub_dir.rename(root / "sub_race_moved")
        _create_dir_link(outside, sub_dir)
        raise FileExistsError(errno.EEXIST, "File exists", path)

    try:
        with mock.patch.object(os, "open", side_effect=race_interm_symlink_open):
            with pytest.raises(InvalidPathError):
                pc._open_for_write_fallback(
                    str(root),
                    str(sub_dir / "existing.txt"),
                    exclusive=True,
                    create_directories=False,
                    expected_root_id=None,
                )
    finally:
        _remove_link(sub_dir)
        (root / "sub_race_moved").rename(sub_dir)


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


def test_fallback_post_open_swap_detected_before_truncate(tmp_path):
    """Swapping parent/leaf BEFORE os.open must NOT truncate the outside or inside target."""
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    sub = root / "sub"
    inside_other = root / "other"
    sub.mkdir(parents=True)
    inside_other.mkdir(parents=True)
    outside.mkdir()

    outside_victim = outside / "race.txt"
    outside_victim.write_bytes(b"KEEP-INTACT")
    inside_victim = inside_other / "inside.txt"
    inside_victim.write_bytes(b"INSIDE-KEEP")

    real_open = os.open

    # 1. Parent dir swapped to outside BEFORE real_open executes: real_open
    # actually opens outside/race.txt, proving O_TRUNC is NOT passed and
    # ftruncate does NOT run before verification!
    leaf_out = sub / "race.txt"

    def swap_parent_outside_before_open(path, flags, mode=0o777):
        sub.rename(root / "sub_moved_out")
        _create_dir_link(outside, sub)
        return real_open(path, flags, mode)

    try:
        with mock.patch.object(os, "open", side_effect=swap_parent_outside_before_open):
            with pytest.raises(InvalidPathError):
                pc._open_for_write_fallback(
                    str(root),
                    str(leaf_out),
                    exclusive=False,
                    create_directories=False,
                    expected_root_id=None,
                )
        assert outside_victim.read_bytes() == b"KEEP-INTACT"
    finally:
        _remove_link(sub)
        (root / "sub_moved_out").rename(sub)

    # 2. Parent dir swapped to another dir INSIDE root BEFORE real_open executes:
    # exact canonical path check rejects inside redirect (Cases C04/C06).
    leaf_in = sub / "inside.txt"

    def swap_parent_inside_before_open(path, flags, mode=0o777):
        sub.rename(root / "sub_moved_in")
        _create_dir_link(inside_other, sub)
        return real_open(path, flags, mode)

    try:
        with mock.patch.object(os, "open", side_effect=swap_parent_inside_before_open):
            with pytest.raises(InvalidPathError):
                pc._open_for_write_fallback(
                    str(root),
                    str(leaf_in),
                    exclusive=False,
                    create_directories=False,
                    expected_root_id=None,
                )
        assert inside_victim.read_bytes() == b"INSIDE-KEEP"
    finally:
        _remove_link(sub)
        (root / "sub_moved_in").rename(sub)

    # 3. Inode replaced in-place with another regular file at the EXACT in-root
    # path: realpath still matches expected path, so ONLY samestat catches it.
    if os.name != "nt":  # pragma: NO BRANCH
        leaf_same = root / "in_place.txt"

        def open_and_replace_regular(path, flags, mode=0o777):
            fd = real_open(path, flags, mode)
            os.unlink(path)
            with open(path, "wb") as replacement:
                replacement.write(b"REPLACEMENT")
            return fd

        with mock.patch.object(os, "open", side_effect=open_and_replace_regular):
            with pytest.raises(InvalidPathError):
                pc._open_for_write_fallback(
                    str(root),
                    str(leaf_same),
                    exclusive=False,
                    create_directories=False,
                    expected_root_id=None,
                )
        assert leaf_same.read_bytes() == b"REPLACEMENT"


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

    if pc.SAFE_OPEN_SUPPORTED:  # pragma: NO BRANCH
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

    if hasattr(errno, "EOPNOTSUPP"):  # pragma: NO BRANCH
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

    def _capture_exc(fn):
        try:
            return fn(), None
        except BaseException as err:
            return None, err

    with (
        mock.patch.object(os, "name", "nt"),
        mock.patch.object(pc, "Path", type(tmp_path)),
    ):
        # Clean ancestors succeed.
        clean_res, clean_err = _capture_exc(lambda: pc._verify_fallback_root(str(root)))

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
            _, reparse_err = _capture_exc(lambda: pc._verify_fallback_root(str(root)))

        # _raise_dir_error on Windows raises PermissionError.
        _, dir_err = _capture_exc(lambda: pc._raise_dir_error(str(root / "d")))

    assert clean_err is None
    assert clean_res == type(tmp_path)(os.path.realpath(str(root)))
    assert isinstance(reparse_err, InvalidPathError)
    assert isinstance(dir_err, PermissionError)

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
    f3 = root / "f3.txt"
    with pc._open_for_write_fallback(
        str(root),
        str(f3),
        exclusive=False,
        create_directories=False,
        expected_root_id=None,
    ) as cf:
        cf.file.write(b"hi")
        cf.file.close()
        with mock.patch.object(os, "utime", side_effect=FileNotFoundError):
            cf.set_mtime(1700000000.0)
        with mock.patch.object(os, "unlink", side_effect=FileNotFoundError):
            cf.remove()

    # POSIX ContainedFile.remove when file was already deleted before stat / before unlink.
    has_dir_fd = pc.os.open in os.supports_dir_fd
    if has_dir_fd and hasattr(os, "O_NOFOLLOW"):  # pragma: NO BRANCH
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


def test_fallback_open_remaining_race_branches(tmp_path):
    root = tmp_path / "dest"
    root.mkdir()

    # 0. Target resolving to root itself raises InvalidPathError.
    with pytest.raises(InvalidPathError):
        pc._open_for_write_fallback(
            str(root),
            str(root),
            exclusive=False,
            create_directories=False,
            expected_root_id=None,
        )

    # 1. FileExistsError when follow-up lstat raises OSError -> re-raises FileExistsError.
    with mock.patch.object(
        os, "open", side_effect=FileExistsError(errno.EEXIST, "exists")
    ):
        with pytest.raises(FileExistsError):
            pc._open_for_write_fallback(
                str(root),
                str(root / "vanished"),
                exclusive=True,
                create_directories=False,
                expected_root_id=None,
            )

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
            pc._open_for_write_fallback(
                str(root),
                str(root / "raced_fifo"),
                exclusive=True,
                create_directories=False,
                expected_root_id=None,
            )

    # 3. Non-symlink OSError from os.open re-raises.
    with mock.patch.object(
        os, "open", side_effect=PermissionError(errno.EACCES, "denied")
    ):
        with pytest.raises(PermissionError):
            pc._open_for_write_fallback(
                str(root),
                str(root / "perm.txt"),
                exclusive=False,
                create_directories=False,
                expected_root_id=None,
            )

    # 4. Post-open fstat is non-regular -> InvalidPathError.
    with mock.patch.object(os, "fstat", return_value=non_reg):
        with pytest.raises(InvalidPathError):
            pc._open_for_write_fallback(
                str(root),
                str(root / "nonreg_fd.txt"),
                exclusive=False,
                create_directories=False,
                expected_root_id=None,
            )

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
            pc._open_for_write_fallback(
                str(root),
                str(root / "unlinked.txt"),
                exclusive=False,
                create_directories=False,
                expected_root_id=None,
            )

    # 6. Post-open realpath escapes root -> InvalidPathError.
    real_realpath = os.path.realpath

    def escaping_leaf_realpath(p):
        if str(p).endswith("escaped_leaf.txt"):
            return str(tmp_path / "outside.txt")
        return real_realpath(p)

    with mock.patch.object(os.path, "realpath", side_effect=escaping_leaf_realpath):
        with pytest.raises(InvalidPathError):
            pc._open_for_write_fallback(
                str(root),
                str(root / "escaped_leaf.txt"),
                exclusive=False,
                create_directories=False,
                expected_root_id=None,
            )

    # 7. Pre-existing non-regular file (FIFO/device) rejected before os.open.
    with mock.patch.object(
        os,
        "lstat",
        side_effect=lambda p: non_reg if str(p).endswith("pre_fifo") else real_lstat(p),
    ):
        with pytest.raises(InvalidPathError):
            pc._open_for_write_fallback(
                str(root),
                str(root / "pre_fifo"),
                exclusive=False,
                create_directories=False,
                expected_root_id=None,
            )

    # 8. Pre-existing symlink and directory rejected before os.open.
    sub_dir = root / "pre_dir"
    sub_dir.mkdir()
    expected_dir_err = PermissionError if os.name == "nt" else IsADirectoryError
    with pytest.raises(expected_dir_err):
        pc._open_for_write_fallback(
            str(root),
            str(sub_dir),
            exclusive=False,
            create_directories=False,
            expected_root_id=None,
        )
    pre_link = root / "pre_link"
    _create_dir_link(tmp_path, pre_link)
    try:
        with pytest.raises(InvalidPathError):
            pc._open_for_write_fallback(
                str(root),
                str(pre_link),
                exclusive=False,
                create_directories=False,
                expected_root_id=None,
            )
    finally:
        _remove_link(pre_link)

    # 9. Fallback without fcntl (o_nonblock == 0 branch) opens regular file cleanly.
    with mock.patch.object(pc, "fcntl", None):
        f_no_fcntl = root / "no_fcntl.txt"
        with pc._open_for_write_fallback(
            str(root),
            str(f_no_fcntl),
            exclusive=False,
            create_directories=False,
            expected_root_id=None,
        ) as cf_nf:
            cf_nf.file.write(b"no-fcntl-ok")
        assert f_no_fcntl.read_bytes() == b"no-fcntl-ok"

    # 10. ELOOP / ENXIO from os.open (raced leaf symlink or FIFO) -> InvalidPathError.
    with mock.patch.object(
        os, "open", side_effect=OSError(errno.ELOOP, "Too many symbolic links")
    ):
        with pytest.raises(InvalidPathError):
            pc._open_for_write_fallback(
                str(root),
                str(root / "eloop_leaf.txt"),
                exclusive=False,
                create_directories=False,
                expected_root_id=None,
            )
    with mock.patch.object(
        os, "open", side_effect=OSError(errno.ENXIO, "No such device or address")
    ):
        with pytest.raises(InvalidPathError):
            pc._open_for_write_fallback(
                str(root),
                str(root / "enxio_fifo"),
                exclusive=False,
                create_directories=False,
                expected_root_id=None,
            )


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

    # 2b. Ancestor of root is a regular file with parts == () -> never FileExistsError.
    expected_anc_err = (
        (FileNotFoundError, NotADirectoryError)
        if os.name == "nt"
        else NotADirectoryError
    )
    with pytest.raises(expected_anc_err):
        pc.makedirs_within(str(file_root / "child"), str(file_root / "child"))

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
    """Linux O_PATH succeeds on 0300/0100; without O_PATH fails closed (no fallback)."""
    if hasattr(os, "geteuid") and os.geteuid() == 0:  # pragma: NO COVER
        pytest.skip("root bypasses chmod 0300/0100")

    has_o_path = hasattr(os, "O_PATH") and not simulate_no_o_path
    if simulate_no_o_path:
        o_path_bit = getattr(os, "O_PATH", 0)
        monkeypatch.setattr(pc, "_DIR_FLAGS", pc._DIR_FLAGS & ~o_path_bit)

    # 1. Root with mode 0300 (-wx------).
    root_0300 = tmp_path / "root_0300"
    root_0300.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    os.chmod(str(root_0300), 0o300)
    try:
        root_id = pc.get_root_identity(str(root_0300))
        if has_o_path:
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
        else:
            # Must fail closed with PermissionError and NEVER downgrade to fallback!
            with (
                mock.patch.object(
                    pc,
                    "_walk_fallback",
                    side_effect=AssertionError("must not downgrade to _walk_fallback"),
                ),
                mock.patch.object(
                    pc,
                    "_open_for_write_fallback",
                    side_effect=AssertionError(
                        "must not downgrade to _open_for_write_fallback"
                    ),
                ),
            ):
                with pytest.raises(PermissionError):
                    pc.makedirs_within(
                        str(root_0300), str(root_0300 / "sub"), expected_root_id=root_id
                    )
                with pytest.raises(PermissionError):
                    pc.open_for_write_within(
                        str(root_0300),
                        str(root_0300 / "file.txt"),
                        expected_root_id=root_id,
                    )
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
        target = leaf_dir / "nested.txt"
        if has_o_path:
            pc.makedirs_within(str(root_0100), str(leaf_dir), expected_root_id=root_id)
            with pc.open_for_write_within(
                str(root_0100), str(target), expected_root_id=root_id
            ) as cf:
                cf.file.write(b"ok-0100")
            assert target.read_bytes() == b"ok-0100"
        else:
            with (
                mock.patch.object(
                    pc,
                    "_walk_fallback",
                    side_effect=AssertionError("must not downgrade to _walk_fallback"),
                ),
                mock.patch.object(
                    pc,
                    "_open_for_write_fallback",
                    side_effect=AssertionError(
                        "must not downgrade to _open_for_write_fallback"
                    ),
                ),
            ):
                with pytest.raises(PermissionError):
                    pc.makedirs_within(
                        str(root_0100), str(leaf_dir), expected_root_id=root_id
                    )
                with pytest.raises(PermissionError):
                    pc.open_for_write_within(
                        str(root_0100), str(target), expected_root_id=root_id
                    )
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


class _FakeWinFileProxy:
    """File proxy simulating Win32 close-then-delete and deferred mtime on all OSes."""

    def __init__(self, file_obj, env, handle):
        self._file = file_obj
        self._env = env
        self._handle = handle

    @property
    def closed(self):
        return self._file.closed

    def write(self, data):
        return self._file.write(data)

    def flush(self):
        return self._file.flush()

    def fileno(self):
        return self._file.fileno()

    def close(self):
        if self._file.closed:  # pragma: NO COVER
            return
        self._file.close()
        info = self._env.handles.pop(self._handle, None)
        if info is not None:  # pragma: NO BRANCH
            if info["delete_on_close"]:
                os.unlink(info["real_path"])
                self._env.deleted_paths.append(info["real_path"])
            elif info["pending_mtime"] is not None:  # pragma: NO COVER
                mtime = info["pending_mtime"]
                os.utime(info["real_path"], (mtime, mtime))


def _make_reparse_data_buffer(tag, substitute_name, print_name=""):
    """Build a raw Win32 ``REPARSE_DATA_BUFFER`` for a mount point / symlink."""
    sub_bytes = substitute_name.encode("utf-16-le")
    print_bytes = print_name.encode("utf-16-le")
    sub_off = 0
    sub_len = len(sub_bytes)
    print_off = sub_len + 2
    print_len = len(print_bytes)
    payload = sub_bytes + b"\x00\x00" + print_bytes + b"\x00\x00"
    reparse_data_len = 8 + len(payload)
    header = struct.pack(
        "<IHHHHHH",
        tag,
        reparse_data_len,
        0,
        sub_off,
        sub_len,
        print_off,
        print_len,
    )
    return header + payload


class _FakeWin32Env:
    """In-process Win32 kernel32 + msvcrt simulator backed by real temp files/fds."""

    def __init__(self):
        self._ctypes = pytest.importorskip("ctypes")
        self.last_error = 0
        self.next_handle = 0x1000
        self.handles = {}
        self.fd_to_handle = {}
        self.create_calls = []
        self.final_path_flags = []
        self.disposition_values = []
        self.set_info_calls = 0
        self.closed_handles = []
        self.deleted_paths = []
        self.truncated_handles = []
        self.mtime_calls = []
        self.open_osfhandle_flags = []
        # Optional test hooks:
        self.before_create_file = None
        self.override_file_type = None
        self.override_tag_info = None
        self.override_dir_tag_info = None
        self.fail_tag_info_err = None
        self.override_basic_info_attrs = None
        self.fail_basic_info = False
        self.fail_by_handle_info = False
        self.fail_file_id_info_err = None
        self.override_root_dev = None
        self.override_root_ino = None
        self.override_root_file_id = None
        self.override_root_file_index = None
        self.reparse_buffer_bytes = None
        self.volume_final_paths = {}
        self.override_final_path = None
        self.force_small_final_path_count = 0
        self.fail_final_path = False
        self.fail_set_eof = False
        self.fail_set_file_time = False
        self.override_dir_final_paths = []

    def _to_win_final(self, path_str):
        real = os.path.realpath(path_str)
        cleaned = real.replace("/", "\\").lstrip("\\")
        return "\\Device\\HarddiskVolume3\\" + cleaned

    def CreateFileW(self, path, access, share, security, disposition, flags, template):
        self.create_calls.append((path, access, share, disposition, flags))
        if self.before_create_file is not None:
            hook_res = self.before_create_file(path, access, disposition, flags)
            if hook_res is not None:
                self.last_error = hook_res
                return pc._INVALID_HANDLE_VALUE

        is_dir_open = bool(flags & pc._FILE_FLAG_BACKUP_SEMANTICS)
        if is_dir_open:
            if path.startswith("\\\\?\\Volume{"):
                vol_final = self.volume_final_paths.get(path)
                if vol_final is None:
                    self.last_error = pc._ERROR_PATH_NOT_FOUND
                    return pc._INVALID_HANDLE_VALUE
                h = self.next_handle
                self.next_handle += 4
                self.handles[h] = {
                    "fd": None,
                    "orig_path": path,
                    "access": access,
                    "final_path": vol_final,
                    "is_dir": True,
                    "is_virtual": True,
                    "file_attrs": pc._FILE_ATTRIBUTE_DIRECTORY,
                    "reparse_tag": 0,
                    "st_dev": 0,
                    "st_ino": 0,
                    "real_st_dev": 0,
                    "real_st_ino": 0,
                    "delete_on_close": False,
                    "pending_mtime": None,
                    "real_path": path,
                }
                self.last_error = 0
                return h

            open_reparse = bool(flags & pc._FILE_FLAG_OPEN_REPARSE_POINT)
            try:
                lst = os.lstat(path)
            except OSError:  # pragma: NO COVER
                self.last_error = pc._ERROR_FILE_NOT_FOUND
                return pc._INVALID_HANDLE_VALUE
            is_symlink = stat.S_ISLNK(lst.st_mode)
            reparse_tag = (
                pc._IO_REPARSE_TAG_MOUNT_POINT
                if is_symlink
                else getattr(lst, "st_reparse_tag", 0)
            )
            is_reparse = open_reparse and (is_symlink or reparse_tag != 0)
            if is_reparse:
                file_attrs = (
                    pc._FILE_ATTRIBUTE_DIRECTORY | pc._FILE_ATTRIBUTE_REPARSE_POINT
                )
            else:
                file_attrs = pc._FILE_ATTRIBUTE_DIRECTORY
                reparse_tag = 0
            st_dev = (
                self.override_root_dev
                if self.override_root_dev is not None
                else lst.st_dev
            )
            st_ino = (
                self.override_root_ino
                if self.override_root_ino is not None
                else lst.st_ino
            )
            h = self.next_handle
            self.next_handle += 4
            self.handles[h] = {
                "fd": None,
                "orig_path": path,
                "access": access,
                "final_path": self._to_win_final(path),
                "is_dir": True,
                "is_virtual": False,
                "file_attrs": file_attrs,
                "reparse_tag": reparse_tag,
                "st_dev": st_dev,
                "st_ino": st_ino,
                "real_st_dev": lst.st_dev,
                "real_st_ino": lst.st_ino,
                "delete_on_close": False,
                "pending_mtime": None,
                "real_path": os.path.realpath(path),
            }
            self.last_error = 0
            return h

        existed = os.path.exists(path)
        open_flags = os.O_WRONLY | getattr(os, "O_BINARY", 0)
        if disposition == pc._OPEN_EXISTING:
            if not existed:  # pragma: NO COVER
                self.last_error = pc._ERROR_FILE_NOT_FOUND
                return pc._INVALID_HANDLE_VALUE
        else:
            open_flags |= os.O_CREAT
            if disposition == pc._CREATE_NEW:
                open_flags |= os.O_EXCL
        try:
            fd = os.open(path, open_flags, 0o666)
        except FileExistsError:
            self.last_error = pc._ERROR_FILE_EXISTS
            return pc._INVALID_HANDLE_VALUE

        if disposition == pc._OPEN_EXISTING:
            self.last_error = 0
        else:
            self.last_error = pc._ERROR_ALREADY_EXISTS if existed else 0
        h = self.next_handle
        self.next_handle += 4
        real_p = os.path.realpath(path)
        fst = os.fstat(fd)
        self.handles[h] = {
            "fd": fd,
            "orig_path": path,
            "access": access,
            "final_path": self._to_win_final(real_p),
            "is_dir": False,
            "is_virtual": False,
            "file_attrs": pc._FILE_ATTRIBUTE_NORMAL,
            "reparse_tag": 0,
            "st_dev": fst.st_dev,
            "st_ino": fst.st_ino,
            "real_st_dev": fst.st_dev,
            "real_st_ino": fst.st_ino,
            "delete_on_close": False,
            "pending_mtime": None,
            "real_path": real_p,
        }
        return h

    def CloseHandle(self, handle):
        info = self.handles.pop(handle)
        self.closed_handles.append(handle)
        if info["fd"] is not None:
            os.close(info["fd"])
        if info["delete_on_close"]:
            os.unlink(info["real_path"])
            self.deleted_paths.append(info["real_path"])
        return 1

    def DeviceIoControl(
        self,
        handle,
        ioctl_code,
        in_buf,
        in_size,
        out_buf,
        out_size,
        bytes_returned_ptr,
        overlapped,
    ):
        assert ioctl_code == pc._FSCTL_GET_REPARSE_POINT
        if self.reparse_buffer_bytes is None:
            self.last_error = pc._ERROR_ACCESS_DENIED
            return 0
        raw = self.reparse_buffer_bytes
        self._ctypes.memmove(out_buf, raw, len(raw))
        out_len = self._ctypes.cast(
            bytes_returned_ptr, self._ctypes.POINTER(self._ctypes.c_uint32)
        )
        out_len.contents.value = len(raw)
        return 1

    def GetFileType(self, handle):
        if self.override_file_type is not None:
            return self.override_file_type
        return pc._FILE_TYPE_DISK

    def GetFileInformationByHandle(self, handle, buf_ptr):
        info = self.handles[handle]
        if self.fail_by_handle_info:
            self.last_error = pc._ERROR_ACCESS_DENIED
            return 0
        win_types = pc._get_win32_types()
        by_handle = self._ctypes.cast(
            buf_ptr, self._ctypes.POINTER(win_types.BY_HANDLE_FILE_INFORMATION)
        ).contents
        by_handle.dwFileAttributes = info["file_attrs"]
        by_handle.dwVolumeSerialNumber = info["st_dev"] & 0xFFFFFFFF
        file_idx = (
            self.override_root_file_index
            if self.override_root_file_index is not None
            else info["st_ino"]
        )
        by_handle.nFileIndexHigh = (file_idx >> 32) & 0xFFFFFFFF
        by_handle.nFileIndexLow = file_idx & 0xFFFFFFFF
        return 1

    def GetFileInformationByHandleEx(self, handle, info_class, buf_ptr, buf_size):
        info = self.handles[handle]
        win_types = pc._get_win32_types()
        if not (info["access"] & pc._FILE_READ_ATTRIBUTES):  # pragma: NO COVER
            self.last_error = pc._ERROR_ACCESS_DENIED
            return 0
        if info_class == pc._FILE_ID_INFO_CLASS:
            if self.fail_file_id_info_err is not None:
                self.last_error = self.fail_file_id_info_err
                return 0
            id_info = self._ctypes.cast(
                buf_ptr, self._ctypes.POINTER(win_types.FILE_ID_INFO)
            ).contents
            id_info.VolumeSerialNumber = info["st_dev"] & 0xFFFFFFFFFFFFFFFF
            file_id = (
                self.override_root_file_id
                if self.override_root_file_id is not None
                else info["st_ino"]
            )
            id_info.FileIdLow = file_id & 0xFFFFFFFFFFFFFFFF
            id_info.FileIdHigh = (file_id >> 64) & 0xFFFFFFFFFFFFFFFF
            return 1
        if info_class == pc._FILE_ATTRIBUTE_TAG_INFO_CLASS:
            if not info["is_dir"] and self.fail_tag_info_err is not None:
                self.last_error = self.fail_tag_info_err
                return 0
            tag_info = self._ctypes.cast(
                buf_ptr, self._ctypes.POINTER(win_types.FILE_ATTRIBUTE_TAG_INFO)
            ).contents
            if info["is_dir"] and self.override_dir_tag_info is not None:
                attrs, tag = self.override_dir_tag_info
                tag_info.FileAttributes = attrs
                tag_info.ReparseTag = tag
            elif not info["is_dir"] and self.override_tag_info is not None:
                attrs, tag = self.override_tag_info
                tag_info.FileAttributes = attrs
                tag_info.ReparseTag = tag
            else:
                tag_info.FileAttributes = info["file_attrs"]
                tag_info.ReparseTag = info["reparse_tag"]
            return 1
        if info_class == pc._FILE_BASIC_INFO_CLASS:
            if not info["is_dir"] and self.fail_basic_info:
                self.last_error = pc._ERROR_ACCESS_DENIED
                return 0
            basic_info = self._ctypes.cast(
                buf_ptr, self._ctypes.POINTER(win_types.FILE_BASIC_INFO)
            ).contents
            basic_info.FileAttributes = (
                self.override_basic_info_attrs
                if (not info["is_dir"] and self.override_basic_info_attrs is not None)
                else info["file_attrs"]
            )
            return 1
        self.last_error = pc._ERROR_INVALID_PARAMETER  # pragma: NO COVER
        return 0  # pragma: NO COVER

    def GetFinalPathNameByHandleW(self, handle, buf, buf_size, flags):
        self.final_path_flags.append(flags)
        info = self.handles[handle]
        if not (info["access"] & pc._FILE_READ_ATTRIBUTES):  # pragma: NO COVER
            self.last_error = pc._ERROR_ACCESS_DENIED
            return 0
        if self.fail_final_path:
            self.last_error = pc._ERROR_ACCESS_DENIED
            return 0
        if info["is_dir"]:
            if info["is_virtual"]:
                value = info["final_path"]
            elif self.override_dir_final_paths:
                value = self.override_dir_final_paths[0]
            else:
                try:
                    cur_st = os.lstat(info["orig_path"])
                    same = (cur_st.st_dev, cur_st.st_ino) == (
                        info["real_st_dev"],
                        info["real_st_ino"],
                    )
                except OSError:  # pragma: NO COVER
                    same = False
                value = info["final_path"] if same else info["final_path"] + "_renamed"
        else:
            value = (
                self.override_final_path
                if self.override_final_path is not None
                else info["final_path"]
            )
        if self.force_small_final_path_count > 0:
            self.force_small_final_path_count -= 1
            return max(buf_size + 16, len(value) + 1)
        if len(value) >= buf_size:  # pragma: NO COVER
            return len(value) + 1
        if info["is_dir"] and not info["is_virtual"] and self.override_dir_final_paths:
            self.override_dir_final_paths.pop(0)
        buf.value = value
        return len(value)

    def SetEndOfFile(self, handle):
        info = self.handles[handle]
        if not (info["access"] & pc._GENERIC_WRITE):  # pragma: NO COVER
            self.last_error = pc._ERROR_ACCESS_DENIED
            return 0
        if self.fail_set_eof:
            self.last_error = pc._ERROR_ACCESS_DENIED
            return 0
        os.ftruncate(info["fd"], 0)
        self.truncated_handles.append(handle)
        return 1

    def SetFileInformationByHandle(self, handle, info_class, buf_ptr, buf_size):
        self.set_info_calls += 1
        info = self.handles[handle]
        if not (info["access"] & pc._DELETE):
            self.last_error = pc._ERROR_ACCESS_DENIED
            return 0
        win_types = pc._get_win32_types()
        disp = self._ctypes.cast(
            buf_ptr, self._ctypes.POINTER(win_types.FILE_DISPOSITION_INFO)
        ).contents
        self.disposition_values.append(disp.DeleteFile)
        info["delete_on_close"] = bool(disp.DeleteFile)
        return 1

    def SetFileTime(self, handle, created, accessed_ptr, written_ptr):
        info = self.handles[handle]
        if not (info["access"] & pc._GENERIC_WRITE):  # pragma: NO COVER
            self.last_error = pc._ERROR_ACCESS_DENIED
            return 0
        if self.fail_set_file_time:
            self.last_error = pc._ERROR_ACCESS_DENIED
            return 0
        win_types = pc._get_win32_types()
        ft = self._ctypes.cast(
            written_ptr, self._ctypes.POINTER(win_types.FILETIME)
        ).contents
        ticks = (ft.dwHighDateTime << 32) | ft.dwLowDateTime
        mtime = (ticks / 10_000_000.0) - pc._WIN_EPOCH_OFFSET_SECS
        self.mtime_calls.append((handle, ticks, accessed_ptr is not None))
        if os.utime in os.supports_fd:
            os.utime(info["fd"], (mtime, mtime))
        else:  # pragma: NO COVER
            info["pending_mtime"] = mtime
        return 1

    def open_osfhandle(self, handle, flags):
        self.open_osfhandle_flags.append(flags)
        info = self.handles[handle]
        fd = info["fd"]
        self.fd_to_handle[fd] = handle
        return fd

    def get_osfhandle(self, fd):
        return self.fd_to_handle[fd]

    def get_last_error(self):
        return self.last_error

    def set_last_error(self, code):
        self.last_error = code

    def patch(self, mp):
        real_fdopen = os.fdopen

        def _wrapped_fdopen(fd, mode="rb", *args, **kwargs):
            file_obj = real_fdopen(fd, mode, *args, **kwargs)
            handle = self.fd_to_handle.get(fd)
            if handle is not None:
                return _FakeWinFileProxy(file_obj, self, handle)
            return file_obj  # pragma: NO COVER

        mp.setattr(pc, "_get_win32_kernel32", lambda: self)
        mp.setattr(pc, "_get_msvcrt", lambda: self)
        mp.setattr(pc, "_win_get_last_error", self.get_last_error)
        mp.setattr(pc, "_win_set_last_error", self.set_last_error)
        mp.setattr(pc.os, "fdopen", _wrapped_fdopen)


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
        if os.name != "nt":  # pragma: NO BRANCH
            fake_win = _FakeWin32Env()
            fake_win.patch(mp)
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


def test_walk_fallback_mkdir_parent_swap_and_cleanup(tmp_path):
    """Cover _walk_fallback pre-mkdir parent checks and post-mkdir rmdir cleanup."""
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    sub = root / "sub"
    sub.mkdir(parents=True)
    outside.mkdir()

    # 1. Parent becomes symlink right before os.mkdir -> rejected BEFORE os.mkdir.
    real_lstat = os.lstat
    swapped = {"done": False}

    def swap_parent_on_child_miss(path):
        p = str(path)
        if p.endswith("nested") and not swapped["done"]:
            swapped["done"] = True
            sub.rename(root / "sub_orig")
            _create_dir_link(outside, sub)
        return real_lstat(path)

    try:
        with mock.patch.object(os, "lstat", side_effect=swap_parent_on_child_miss):
            with pytest.raises(InvalidPathError):
                pc._walk_fallback(str(root), ("sub", "nested"), create=True)
        assert not (outside / "nested").exists()
    finally:
        _remove_link(sub)
        (root / "sub_orig").rename(sub)

    # 2. Parent realpath mismatch right before os.mkdir (e.g. ancestor symlinked) -> rejected.
    real_realpath = os.path.realpath
    sub_realpath_calls = {"n": 0}

    def fake_parent_realpath(path):
        if str(path) == str(sub):
            sub_realpath_calls["n"] += 1
            if sub_realpath_calls["n"] >= 2:
                return str(outside)
        return real_realpath(path)

    with mock.patch.object(os.path, "realpath", side_effect=fake_parent_realpath):
        with pytest.raises(InvalidPathError):
            pc._walk_fallback(str(root), ("sub", "nested2"), create=True)
    assert not (sub / "nested2").exists()

    # 3. Parent swapped INSIDE wrapped os.mkdir so mkdir creates outside/raced_dir ->
    # post-mkdir check detects escape AND cleans up outside/raced_dir via os.rmdir!
    real_mkdir = os.mkdir

    def swap_and_mkdir(path, mode=0o777):
        sub.rename(root / "sub_orig2")
        _create_dir_link(outside, sub)
        return real_mkdir(path, mode)

    try:
        with mock.patch.object(os, "mkdir", side_effect=swap_and_mkdir):
            with pytest.raises(InvalidPathError):
                pc._walk_fallback(str(root), ("sub", "raced_dir"), create=True)
        assert not (outside / "raced_dir").exists()
    finally:
        _remove_link(sub)
        (root / "sub_orig2").rename(sub)

    # 4. Cleanup rmdir OSError does not mask InvalidPathError.
    def swap_and_mkdir_rmdir_fail(path, mode=0o777):
        sub.rename(root / "sub_orig3")
        _create_dir_link(outside, sub)
        return real_mkdir(path, mode)

    try:
        with (
            mock.patch.object(os, "mkdir", side_effect=swap_and_mkdir_rmdir_fail),
            mock.patch.object(os, "rmdir", side_effect=OSError("busy")),
        ):
            with pytest.raises(InvalidPathError):
                pc._walk_fallback(str(root), ("sub", "raced_dir2"), create=True)
    finally:
        _remove_link(sub)
        (root / "sub_orig3").rename(sub)
        shutil.rmtree(outside / "raced_dir2")

    # 5. Second-swap guard before os.rmdir: if cur is replaced with a different dir
    # between os.mkdir and cleanup os.rmdir, samestat rejects and does NOT delete it!
    unrelated = tmp_path / "unrelated_dir"
    unrelated.mkdir()
    real_realpath = os.path.realpath

    def swap_mkdir_second_time(path, mode=0o777):
        sub.rename(root / "sub_orig4")
        _create_dir_link(outside, sub)
        return real_mkdir(path, mode)

    def swap_before_cleanup(path):
        res = real_realpath(path)
        is_target = str(path).endswith("raced_dir3")
        not_moved = not os.path.exists(str(outside / "raced_dir3_old"))
        if is_target and not_moved:
            (outside / "raced_dir3").rename(outside / "raced_dir3_old")
            unrelated.rename(outside / "raced_dir3")
        return res

    try:
        with (
            mock.patch.object(os, "mkdir", side_effect=swap_mkdir_second_time),
            mock.patch.object(os.path, "realpath", side_effect=swap_before_cleanup),
        ):
            with pytest.raises(InvalidPathError):
                pc._walk_fallback(str(root), ("sub", "raced_dir3"), create=True)
        # Unrelated directory placed at raced_dir3 MUST survive because samestat failed!
        assert (outside / "raced_dir3").is_dir()
    finally:
        _remove_link(sub)
        (root / "sub_orig4").rename(sub)


def test_makedirs_root_safely_cases(tmp_path, containment_mode):
    """Cover makedirs_root_safely for nested roots, existing roots, files, and symlink races."""
    base = pc.Path(os.path.realpath(str(tmp_path)))

    # 1. Nested nonexistent root created safely and returns pinned (st_dev, st_ino).
    new_root = base / "a" / "b" / "dest"
    created_id = pc.makedirs_root_safely(str(new_root))
    assert new_root.is_dir()
    assert created_id == pc.get_root_identity(str(new_root))
    assert created_id is not None

    # 2. Existing root is a clean no-op and returns its identity.
    existing_id = pc.makedirs_root_safely(str(new_root))
    assert existing_id == created_id

    # 3. Regular file ancestor preserves NotADirectoryError.
    blocker = base / "blocker.txt"
    blocker.write_bytes(b"file")
    with pytest.raises(NotADirectoryError):
        pc.makedirs_root_safely(str(blocker / "child_root"))

    # 4. Racing symlink planted at an existing ancestor before makedirs_root_safely
    # fails closed with InvalidPathError and creates NOTHING in outside.
    outside = base / "outside"
    outside.mkdir()
    raced_parent = base / "raced_parent"
    _create_dir_link(outside, raced_parent)
    try:
        with pytest.raises(InvalidPathError):
            pc.makedirs_root_safely(str(raced_parent / "dest"))
        assert not (outside / "dest").exists()
    finally:
        _remove_link(raced_parent)


def test_windows_handle_based_containment_and_races(tmp_path, monkeypatch):
    """Comprehensive Windows handle-based tests covering all 4 Comment #7 issues + NT paths."""
    root = tmp_path / "dest"
    sub = root / "sub"
    inside_other = root / "other"
    outside = tmp_path / "outside"
    sub.mkdir(parents=True)
    inside_other.mkdir(parents=True)
    outside.mkdir()

    def _capture(fn):
        try:
            return fn(), None
        except BaseException as err:
            return None, err

    # 0. Verify NT device path helpers (drive-letterless mounts, SMB/UNC, volume root).
    for nt_root in (
        r"\Device\HarddiskVolume4\downloads",
        r"\Device\Mup\server\share\downloads",
        "\\Device\\HarddiskVolume3\\",
    ):
        joined = pc._join_win_final_path(nt_root, ("sub", "file.txt"))
        expected = nt_root.rstrip("\\") + r"\sub\file.txt"
        assert pc._normalize_win_final_path(joined) == pc._normalize_win_final_path(
            expected
        )

    # 1. Happy path: create, overwrite (SetEndOfFile), exclusive, set_mtime, remove,
    # NT volume-mount & SMB paths, sharing-violation retry, write-only ACL retry.
    f_write = sub / "hello.txt"
    f_write.write_bytes(b"longer-old-content")
    f_excl = sub / "exclusive.txt"
    f_del = sub / "to_delete.txt"
    f_shared = sub / "shared.txt"
    f_shared.write_bytes(b"old-shared")
    f_ro_acl = sub / "no_delete_acl.txt"
    f_ro_acl.write_bytes(b"old-acl")

    env = _FakeWin32Env()
    patched_noinherit = getattr(os, "O_NOINHERIT", 0x80)
    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")
        if not hasattr(os, "O_NOINHERIT"):  # pragma: NO BRANCH
            mp.setattr(pc.os, "O_NOINHERIT", patched_noinherit, raising=False)
        env.patch(mp)

        with pc.open_for_write_within(str(root), str(f_write)) as cf:
            cf.file.write(b"short")
            cf.set_mtime(1700000000.123456)
            # Negative timestamp clamps cleanly to 1 tick (never 0).
            cf.set_mtime(-1e12)
            cf.set_mtime(1700000000.0)
        # Already-closed set_mtime / remove are safe no-ops on handle-bound Windows files.
        cf.set_mtime(1600000000.0)
        cf.remove()

        with pc.open_for_write_within(str(root), str(f_excl), exclusive=True) as cf2:
            cf2.file.write(b"brand-new")

        with pc.open_for_write_within(str(root), str(f_del)) as cf3:
            cf3.file.write(b"partial")
            cf3.remove()
            f_del_closed_after_remove = cf3.file.closed
            f_del_exists_after_remove = f_del.exists()

        # Benign reparse point (OneDrive 0x9000001A) on handle is ALLOWED.
        env.override_tag_info = (pc._FILE_ATTRIBUTE_REPARSE_POINT, 0x9000001A)
        with pc.open_for_write_within(str(root), str(sub / "onedrive.txt")) as cf4:
            cf4.file.write(b"cloud-ok")
        env.override_tag_info = None

        # Buffer growth retry in GetFinalPathNameByHandleW succeeds cleanly.
        env.force_small_final_path_count = 1
        with pc.open_for_write_within(str(root), str(sub / "longpath.txt")) as cf5:
            cf5.file.write(b"grown-ok")

        # Drive-letterless volume mount (\Device\HarddiskVolume4\downloads) & SMB
        # (\Device\Mup\server\share\downloads) & volume root (\Device\HarddiskVolume3\).
        for idx, nt_base in enumerate(
            (
                r"\Device\HarddiskVolume4\downloads",
                r"\Device\Mup\server\share\downloads",
                "\\Device\\HarddiskVolume3\\",
            )
        ):
            name = f"nt_path_{idx}.txt"
            env.override_dir_final_paths = [nt_base, nt_base]
            env.override_final_path = nt_base.rstrip("\\") + f"\\sub\\{name}"
            with pc.open_for_write_within(str(root), str(sub / name)) as cf_nt:
                cf_nt.file.write(b"nt-ok")
        env.override_dir_final_paths = []
        env.override_final_path = None

        # ERROR_SHARING_VIOLATION (32) when opening existing file with _DELETE retries
        # via OPEN_EXISTING without _DELETE; remove() emits UserWarning naming the file.
        env.before_create_file = lambda p, access, disp, f: (
            pc._ERROR_SHARING_VIOLATION
            if (not (f & pc._FILE_FLAG_BACKUP_SEMANTICS) and (access & pc._DELETE))
            else None
        )
        with warnings.catch_warnings(record=True) as shared_remove_warnings:
            warnings.simplefilter("always")
            with pc.open_for_write_within(str(root), str(f_shared)) as cf_sh:
                cf_sh.file.write(b"new-shared")
                cf_sh.remove()

        # Write-only ACL (ERROR_ACCESS_DENIED on existing regular file with _DELETE)
        # retries via OPEN_EXISTING without _DELETE.
        env.before_create_file = lambda p, access, disp, f: (
            pc._ERROR_ACCESS_DENIED
            if (not (f & pc._FILE_FLAG_BACKUP_SEMANTICS) and (access & pc._DELETE))
            else None
        )
        with pc.open_for_write_within(str(root), str(f_ro_acl)) as cf_acl:
            cf_acl.file.write(b"new-acl")
        env.before_create_file = None

    assert f_write.read_bytes() == b"short"
    assert int(f_write.stat().st_mtime) == 1700000000
    assert f_excl.read_bytes() == b"brand-new"
    assert f_del_closed_after_remove is True
    assert f_del_exists_after_remove is False
    assert not f_del.exists()
    assert (sub / "onedrive.txt").read_bytes() == b"cloud-ok"
    assert (sub / "longpath.txt").read_bytes() == b"grown-ok"
    for idx in range(3):
        assert (sub / f"nt_path_{idx}.txt").read_bytes() == b"nt-ok"
    assert f_shared.read_bytes() == b"new-shared"
    assert len(shared_remove_warnings) == 1
    assert issubclass(shared_remove_warnings[0].category, UserWarning)
    assert "Unable to remove partial destination file" in str(
        shared_remove_warnings[0].message
    )
    assert repr(str(f_shared)) in str(shared_remove_warnings[0].message)
    assert f_ro_acl.read_bytes() == b"new-acl"
    assert len(env.truncated_handles) >= 3
    leaf_shares = [
        share
        for _, _, share, _, flags in env.create_calls
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS)
    ]
    dir_shares = [
        share
        for _, _, share, _, flags in env.create_calls
        if flags & pc._FILE_FLAG_BACKUP_SEMANTICS
    ]
    assert all(share == pc._FILE_SHARE_ALL for share in leaf_shares)
    assert all(share == pc._FILE_SHARE_READ_WRITE for share in dir_shares)
    # Kills M26: assert exact FILE_NAME_NORMALIZED | VOLUME_NAME_NT == 0x2.
    assert all(flag == 0x2 for flag in env.final_path_flags)
    # Kills M33: _DELETE-free file retries must use disposition == _OPEN_EXISTING.
    retry_calls = [
        (access, disp)
        for _, access, _, disp, flags in env.create_calls
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS) and not (access & pc._DELETE)
    ]
    assert len(retry_calls) == 2
    assert all(disp == pc._OPEN_EXISTING for _, disp in retry_calls)
    # Kills M27: open_osfhandle flags must include O_NOINHERIT.
    expected_osf_flags = os.O_WRONLY | getattr(os, "O_BINARY", 0) | patched_noinherit
    assert all(flag == expected_osf_flags for flag in env.open_osfhandle_flags)
    assert env.disposition_values == [1]
    # Kills M43: exact 100-ns FILETIME ticks (no float64 microsecond rounding loss).
    assert env.mtime_calls[0][1] == 133444736001234560
    assert all(ticks >= 1 and has_atime for _, ticks, has_atime in env.mtime_calls)

    # 2. Issue #1 (two-swap outside write): sub swapped to outside before CreateFileW,
    # restored before post-open check -> GetFinalPathNameByHandleW catches outside handle!
    outside_victim = outside / "two_swap.txt"
    outside_victim.write_bytes(b"KEEP-TWO-SWAP")
    env2 = _FakeWin32Env()
    swapped_two = {"done": False}

    def two_swap_hook(path, access, disposition, flags):
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS) and not swapped_two["done"]:
            swapped_two["done"] = True
            sub.rename(root / "sub_bak")
            _create_dir_link(outside, sub)
        return None

    real_create = env2.CreateFileW

    def two_swap_create(path, access, share, security, disposition, flags, template):
        h = real_create(path, access, share, security, disposition, flags, template)
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS) and swapped_two["done"]:
            _remove_link(sub)
            (root / "sub_bak").rename(sub)
        return h

    env2.before_create_file = two_swap_hook
    env2.CreateFileW = two_swap_create

    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")
        env2.patch(mp)
        _, err_two_swap = _capture(
            lambda: pc.open_for_write_within(str(root), str(sub / "two_swap.txt"))
        )

    assert isinstance(err_two_swap, InvalidPathError)
    assert outside_victim.read_bytes() == b"KEEP-TWO-SWAP"
    assert env2.truncated_handles == []
    assert env2.deleted_paths == []  # Pre-existing outside file must NOT be deleted!

    # 3. Issue #3 (0-byte file cleanup on escape): dangling outside file created by
    # CreateFileW (created_new=True) is deleted on the open handle before CloseHandle!
    outside_new = outside / "brand_new_escape.txt"
    assert not outside_new.exists()
    env3 = _FakeWin32Env()

    def escape_new_create(path, access, share, security, disposition, flags, template):
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS):
            sub.rename(root / "sub_bak3")
            _create_dir_link(outside, sub)
        h = _FakeWin32Env.CreateFileW(
            env3, path, access, share, security, disposition, flags, template
        )
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS):
            _remove_link(sub)
            (root / "sub_bak3").rename(sub)
        return h

    env3.CreateFileW = escape_new_create

    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")
        env3.patch(mp)
        _, err_new_escape = _capture(
            lambda: pc.open_for_write_within(
                str(root), str(sub / "brand_new_escape.txt")
            )
        )

    assert isinstance(err_new_escape, InvalidPathError)
    assert not outside_new.exists()
    assert len(env3.deleted_paths) == 1

    # 4. Issue #2 (one-swap inside redirect C04/C06): REAL sub -> inside_other swap
    # right before CreateFileW opens inside_victim (created_new=False), proving exact
    # canonical equality rejects it AND inside_victim is neither truncated nor deleted!
    inside_victim = inside_other / "inside_target.txt"
    inside_victim.write_bytes(b"KEEP-INSIDE")
    env4 = _FakeWin32Env()

    def inside_swap_create(path, access, share, security, disposition, flags, template):
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS):
            sub.rename(root / "sub_bak4")
            _create_dir_link(inside_other, sub)
        h = _FakeWin32Env.CreateFileW(
            env4, path, access, share, security, disposition, flags, template
        )
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS):
            _remove_link(sub)
            (root / "sub_bak4").rename(sub)
        return h

    env4.CreateFileW = inside_swap_create

    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")
        env4.patch(mp)
        _, err_inside_redirect = _capture(
            lambda: pc.open_for_write_within(str(root), str(sub / "inside_target.txt"))
        )

    assert isinstance(err_inside_redirect, InvalidPathError)
    assert inside_victim.read_bytes() == b"KEEP-INSIDE"
    assert env4.truncated_handles == []
    assert env4.deleted_paths == []

    # 5. M14: Swap root to a different REAL directory between pinned root open and
    # CreateFileW with expected_root_id set -> pinned root handle detects rename via
    # GetFinalPathNameByHandleW and rejects!
    root_m14 = tmp_path / "dest_m14"
    other_real_m14 = tmp_path / "other_real_m14"
    root_m14.mkdir()
    other_real_m14.mkdir()
    root_m14_id = pc.get_root_identity(str(root_m14))
    env5 = _FakeWin32Env()
    swapped_m14 = {"done": False}

    def swap_real_root_hook(path, access, disposition, flags):
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS) and not swapped_m14["done"]:
            swapped_m14["done"] = True
            root_m14.rename(tmp_path / "dest_m14_old")
            other_real_m14.rename(root_m14)
        return None

    env5.before_create_file = swap_real_root_hook
    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")
        env5.patch(mp)
        _, err_m14 = _capture(
            lambda: pc.open_for_write_within(
                str(root_m14),
                str(root_m14 / "escape.txt"),
                expected_root_id=root_m14_id,
            )
        )

    assert isinstance(err_m14, InvalidPathError)
    assert not (root_m14 / "escape.txt").exists()

    # 6. M34: Escape after _OPEN_EXISTING retry (last_err == 0) must keep created_new == False
    # so SetFileInformationByHandle is NEVER called on the pre-existing file!
    retry_escape_victim = outside / "retry_escape.txt"
    retry_escape_victim.write_bytes(b"KEEP-RETRY-ESCAPE")
    env6 = _FakeWin32Env()

    def retry_then_escape(path, access, disposition, flags):
        if flags & pc._FILE_FLAG_BACKUP_SEMANTICS:
            return None
        if access & pc._DELETE:
            return pc._ERROR_SHARING_VIOLATION
        sub.rename(root / "sub_bak6")
        _create_dir_link(outside, sub)
        return None

    real_create6 = env6.CreateFileW

    def retry_escape_create(
        path, access, share, security, disposition, flags, template
    ):
        h = real_create6(path, access, share, security, disposition, flags, template)
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS) and not (access & pc._DELETE):
            _remove_link(sub)
            (root / "sub_bak6").rename(sub)
        return h

    env6.before_create_file = retry_then_escape
    env6.CreateFileW = retry_escape_create

    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")
        env6.patch(mp)
        _, err_m34 = _capture(
            lambda: pc.open_for_write_within(str(root), str(sub / "retry_escape.txt"))
        )

    assert isinstance(err_m34, InvalidPathError)
    assert retry_escape_victim.read_bytes() == b"KEEP-RETRY-ESCAPE"
    assert env6.set_info_calls == 0


def test_windows_handle_based_error_and_edge_branches(tmp_path, monkeypatch):
    """Cover every remaining Win32 error, handle-attribute, FAT32 fallback, and cleanup branch."""
    root = tmp_path / "dest"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()

    def _capture(fn):
        try:
            return fn(), None
        except BaseException as err:
            return None, err

    # Cover _win_os_error mappings and _is_regular_file_path edge cases directly.
    assert isinstance(
        pc._win_os_error(pc._ERROR_FILE_NOT_FOUND, "a"), FileNotFoundError
    )
    assert isinstance(
        pc._win_os_error(pc._ERROR_PATH_NOT_FOUND, "a"), FileNotFoundError
    )
    assert isinstance(pc._win_os_error(pc._ERROR_ACCESS_DENIED, "a"), PermissionError)
    assert isinstance(pc._win_os_error(pc._ERROR_FILE_EXISTS, "a"), FileExistsError)
    assert isinstance(pc._win_os_error(9999, "a"), OSError)
    assert pc._is_regular_file_path(str(root / "does_not_exist")) is False
    # Kills M44: S_IFREG with Windows symlink reparse tag must return False.
    reparse_reg = types.SimpleNamespace(
        st_mode=stat.S_IFREG | 0o644, st_reparse_tag=0xA000000C
    )
    with mock.patch.object(os, "lstat", return_value=reparse_reg):
        assert pc._is_regular_file_path(str(root / "win_sym.txt")) is False

    real_lstat = os.lstat
    non_reg = types.SimpleNamespace(
        st_mode=stat.S_IFIFO | 0o644, st_dev=1, st_ino=1, st_reparse_tag=0
    )

    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")

        # 1. Target equals root -> InvalidPathError.
        env = _FakeWin32Env()
        env.patch(mp)
        _, err_root = _capture(lambda: pc.open_for_write_within(str(root), str(root)))

        # 2. Pre-existing symlink, dir, non-regular rejected before CreateFileW.
        pre_dir = root / "pre_dir"
        pre_dir.mkdir()
        _, err_pre_dir = _capture(
            lambda: pc.open_for_write_within(str(root), str(pre_dir))
        )
        pre_link = root / "pre_link"
        _create_dir_link(outside, pre_link)
        _, err_pre_link = _capture(
            lambda: pc.open_for_write_within(str(root), str(pre_link))
        )
        _remove_link(pre_link)

        with mock.patch.object(
            os,
            "lstat",
            side_effect=lambda p: (
                non_reg if str(p).endswith("pre_dev") else real_lstat(p)
            ),
        ):
            _, err_pre_dev = _capture(
                lambda: pc.open_for_write_within(str(root), str(root / "pre_dev"))
            )

        # 3. Dir open failure in _win_get_dir_final_path.
        env.before_create_file = lambda p, a, d, f: (
            pc._ERROR_ACCESS_DENIED if (f & pc._FILE_FLAG_BACKUP_SEMANTICS) else None
        )
        _, err_dir_open = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "a.txt"))
        )
        env.before_create_file = None

        # 4. CreateFileW ERROR_FILE_EXISTS branches (lstat fail, symlink, dir, reg, non-reg,
        # and raced intermediate symlink to existing outside file -> InvalidPathError).
        env.before_create_file = lambda p, a, d, f: (
            None if (f & pc._FILE_FLAG_BACKUP_SEMANTICS) else pc._ERROR_FILE_EXISTS
        )
        _, err_ex_missing = _capture(
            lambda: pc.open_for_write_within(
                str(root), str(root / "ex_missing.txt"), exclusive=True
            )
        )

        race_link = root / "ex_link"
        env.before_create_file = lambda p, a, d, f: (
            None
            if (f & pc._FILE_FLAG_BACKUP_SEMANTICS)
            else (_create_dir_link(outside, race_link) or pc._ERROR_FILE_EXISTS)
        )
        _, err_ex_link = _capture(
            lambda: pc.open_for_write_within(str(root), str(race_link), exclusive=True)
        )
        _remove_link(race_link)

        race_dir = root / "ex_dir"
        env.before_create_file = lambda p, a, d, f: (
            None
            if (f & pc._FILE_FLAG_BACKUP_SEMANTICS)
            else (race_dir.mkdir() or pc._ERROR_FILE_EXISTS)
        )
        _, err_ex_dir = _capture(
            lambda: pc.open_for_write_within(str(root), str(race_dir), exclusive=True)
        )

        race_reg = root / "ex_reg.txt"
        env.before_create_file = lambda p, a, d, f: (
            None
            if (f & pc._FILE_FLAG_BACKUP_SEMANTICS)
            else (race_reg.write_bytes(b"x") and None or pc._ERROR_FILE_EXISTS)
        )
        _, err_ex_reg = _capture(
            lambda: pc.open_for_write_within(str(root), str(race_reg), exclusive=True)
        )

        # Raced intermediate symlink to existing outside regular file on exclusive=True.
        sub_ex = root / "sub_ex"
        sub_ex.mkdir()
        (outside / "ex_outside.txt").write_bytes(b"KEEP")

        def race_interm_win_exists(p, a, d, f):
            if f & pc._FILE_FLAG_BACKUP_SEMANTICS:
                return None
            sub_ex.rename(root / "sub_ex_moved")
            _create_dir_link(outside, sub_ex)
            return pc._ERROR_FILE_EXISTS

        env.before_create_file = race_interm_win_exists
        _, err_ex_interm = _capture(
            lambda: pc.open_for_write_within(
                str(root), str(sub_ex / "ex_outside.txt"), exclusive=True
            )
        )
        _remove_link(sub_ex)
        (root / "sub_ex_moved").rename(sub_ex)

        calls = {"n": 0}

        def lstat_fifo_second(path):
            if str(path).endswith("ex_fifo"):
                calls["n"] += 1
                if calls["n"] == 1:
                    raise FileNotFoundError
                return non_reg
            return real_lstat(path)

        env.before_create_file = lambda p, a, d, f: (
            None if (f & pc._FILE_FLAG_BACKUP_SEMANTICS) else pc._ERROR_FILE_EXISTS
        )
        with mock.patch.object(os, "lstat", side_effect=lstat_fifo_second):
            _, err_ex_fifo = _capture(
                lambda: pc.open_for_write_within(
                    str(root), str(root / "ex_fifo"), exclusive=True
                )
            )

        # 5. CreateFileW non-exclusive EACCES on raced symlink, ERROR_CANT_RESOLVE_FILENAME
        # (1921), and plain EACCES on nonexistent file (no retry).
        race_link2 = root / "acc_link"
        env.before_create_file = lambda p, a, d, f: (
            None
            if (f & pc._FILE_FLAG_BACKUP_SEMANTICS)
            else (_create_dir_link(outside, race_link2) or pc._ERROR_ACCESS_DENIED)
        )
        _, err_acc_link = _capture(
            lambda: pc.open_for_write_within(str(root), str(race_link2))
        )
        _remove_link(race_link2)

        env.before_create_file = lambda p, a, d, f: (
            None
            if (f & pc._FILE_FLAG_BACKUP_SEMANTICS)
            else pc._ERROR_CANT_RESOLVE_FILENAME
        )
        _, err_cant_resolve = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "loop.txt"))
        )

        env.before_create_file = lambda p, a, d, f: (
            None if (f & pc._FILE_FLAG_BACKUP_SEMANTICS) else pc._ERROR_ACCESS_DENIED
        )
        _, err_acc_plain = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "acc_plain.txt"))
        )
        env.before_create_file = None

        # 6. Non-disk device (GetFileType != FILE_TYPE_DISK) -> InvalidPathError, no delete.
        env.override_file_type = 2  # FILE_TYPE_CHAR
        _, err_char = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "dev_char.txt"))
        )
        env.override_file_type = None

        # 7. GetFileInformationByHandleEx failure, directory attr, surrogate reparse tag,
        # AND FAT32/exFAT/SMB fallback to FileBasicInfo (regular allowed, dir/reparse/err rejected).
        env.fail_tag_info_err = pc._ERROR_ACCESS_DENIED
        _, err_tag_fail = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "tag_fail.txt"))
        )
        env.fail_tag_info_err = None

        env.override_tag_info = (pc._FILE_ATTRIBUTE_DIRECTORY, 0)
        _, err_tag_dir = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "tag_dir.txt"))
        )

        env.override_tag_info = (
            pc._FILE_ATTRIBUTE_REPARSE_POINT,
            0xA000000C,
        )
        _, err_tag_sym = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "tag_sym.txt"))
        )
        env.override_tag_info = None

        # FileBasicInfo fallback when FileAttributeTagInfo returns ERROR_INVALID_FUNCTION.
        env.fail_tag_info_err = pc._ERROR_INVALID_FUNCTION
        with pc.open_for_write_within(str(root), str(root / "fat32_ok.txt")) as cf_fat:
            cf_fat.file.write(b"fat32-ok")

        env.override_basic_info_attrs = pc._FILE_ATTRIBUTE_DIRECTORY
        _, err_basic_dir = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "basic_dir.txt"))
        )

        env.override_basic_info_attrs = pc._FILE_ATTRIBUTE_REPARSE_POINT
        _, err_basic_reparse = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "basic_rp.txt"))
        )
        env.override_basic_info_attrs = None

        env.fail_basic_info = True
        _, err_basic_fail = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "basic_fail.txt"))
        )
        env.fail_basic_info = False
        env.fail_tag_info_err = None

        # 8. GetFinalPathNameByHandleW failure (ret == 0) and retry exhaustion.
        env.fail_final_path = True
        _, err_fp_fail = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "fp_fail.txt"))
        )
        env.fail_final_path = False

        env.force_small_final_path_count = 10
        _, err_fp_exhaust = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "fp_exhaust.txt"))
        )
        env.force_small_final_path_count = 0

        # 9. Root changed between root_final_before and root_final_after.
        env.override_dir_final_paths = [
            env._to_win_final(str(root)),
            env._to_win_final(str(outside)),
        ]
        _, err_root_changed = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "root_chg.txt"))
        )
        env.override_dir_final_paths = []

        # 10. SetEndOfFile failure raises PermissionError.
        env.fail_set_eof = True
        _, err_eof = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "eof_fail.txt"))
        )
        env.fail_set_eof = False

        # 11. os.fdopen failure after open_osfhandle closes fd cleanly (not handle).
        with mock.patch.object(os, "fdopen", side_effect=OSError("fdopen failed")):
            _, err_fdopen = _capture(
                lambda: pc.open_for_write_within(str(root), str(root / "fdopen.txt"))
            )

        # 12. SetFileTime failure raises PermissionError.
        env.fail_set_file_time = True
        with pc.open_for_write_within(str(root), str(root / "mtime_fail.txt")) as cf_m:
            _, err_mtime = _capture(lambda: cf_m.set_mtime(1700000000.0))
        env.fail_set_file_time = False

    assert isinstance(err_root, InvalidPathError)
    assert isinstance(err_pre_dir, PermissionError)
    assert isinstance(err_pre_link, InvalidPathError)
    assert isinstance(err_pre_dev, InvalidPathError)
    assert isinstance(err_dir_open, PermissionError)
    assert isinstance(err_ex_missing, FileExistsError)
    assert isinstance(err_ex_link, InvalidPathError)
    assert isinstance(err_ex_dir, PermissionError)
    assert isinstance(err_ex_reg, FileExistsError)
    assert isinstance(err_ex_interm, InvalidPathError)
    assert isinstance(err_ex_fifo, InvalidPathError)
    assert isinstance(err_acc_link, InvalidPathError)
    assert isinstance(err_cant_resolve, InvalidPathError)
    assert isinstance(err_acc_plain, PermissionError)
    assert isinstance(err_char, InvalidPathError)
    assert isinstance(err_tag_fail, PermissionError)
    assert isinstance(err_tag_dir, InvalidPathError)
    assert isinstance(err_tag_sym, InvalidPathError)
    assert (root / "fat32_ok.txt").read_bytes() == b"fat32-ok"
    assert isinstance(err_basic_dir, InvalidPathError)
    assert isinstance(err_basic_reparse, InvalidPathError)
    assert isinstance(err_basic_fail, PermissionError)
    assert isinstance(err_fp_fail, PermissionError)
    assert isinstance(err_fp_exhaust, InvalidPathError)
    assert isinstance(err_root_changed, InvalidPathError)
    assert isinstance(err_eof, PermissionError)
    assert isinstance(err_fdopen, OSError)
    assert isinstance(err_mtime, PermissionError)


def test_lazy_ctypes_import_succeeds_without_ctypes():
    """Importing _path_containment and transfer_manager must not require ctypes."""
    code = (
        "import sys; "
        "sys.modules['ctypes'] = None; "
        "sys.modules['_ctypes'] = None; "
        "from google.cloud.storage import _path_containment, transfer_manager; "
        "assert sys.modules['ctypes'] is None; "
        "assert sys.modules['_ctypes'] is None"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr


def test_win32_constants_and_kernel32_bindings(monkeypatch):
    """Verify exact Win32 numeric constants, struct sizes, and kernel32 bindings."""
    ctypes = pytest.importorskip("ctypes")
    assert pc._GENERIC_WRITE == 0x40000000
    assert pc._DELETE == 0x00010000
    assert pc._FILE_TRAVERSE == 0x20
    assert pc._FILE_READ_ATTRIBUTES == 0x00000080
    assert pc._FILE_SHARE_READ_WRITE == 0x3
    assert pc._FILE_SHARE_ALL == 0x7
    assert pc._CREATE_NEW == 1
    assert pc._OPEN_EXISTING == 3
    assert pc._OPEN_ALWAYS == 4
    assert pc._FILE_ATTRIBUTE_DIRECTORY == 0x10
    assert pc._FILE_ATTRIBUTE_NORMAL == 0x80
    assert pc._FILE_ATTRIBUTE_REPARSE_POINT == 0x400
    assert pc._FILE_FLAG_BACKUP_SEMANTICS == 0x02000000
    assert pc._FILE_FLAG_OPEN_REPARSE_POINT == 0x00200000
    assert pc._FILE_TYPE_DISK == 1
    assert pc._FILE_NAME_NORMALIZED == 0x0
    assert pc._VOLUME_NAME_NT == 0x2
    assert pc._WIN_FINAL_PATH_FLAGS == 0x2
    assert pc._FILE_BASIC_INFO_CLASS == 0
    assert pc._FILE_DISPOSITION_INFO_CLASS == 4
    assert pc._FILE_ATTRIBUTE_TAG_INFO_CLASS == 9
    assert pc._FILE_ID_INFO_CLASS == 18
    assert pc._FSCTL_GET_REPARSE_POINT == 0x000900A8
    assert pc._MAXIMUM_REPARSE_DATA_BUFFER_SIZE == 16384
    assert pc._IO_REPARSE_TAG_NAME_SURROGATE == 0x20000000
    assert pc._IO_REPARSE_TAG_MOUNT_POINT == 0xA0000003
    assert pc._ERROR_INVALID_FUNCTION == 1
    assert pc._ERROR_FILE_NOT_FOUND == 2
    assert pc._ERROR_PATH_NOT_FOUND == 3
    assert pc._ERROR_ACCESS_DENIED == 5
    assert pc._ERROR_SHARING_VIOLATION == 32
    assert pc._ERROR_NOT_SUPPORTED == 50
    assert pc._ERROR_FILE_EXISTS == 80
    assert pc._ERROR_INVALID_PARAMETER == 87
    assert pc._ERROR_ALREADY_EXISTS == 183
    assert pc._ERROR_CANT_RESOLVE_FILENAME == 1921
    assert pc._INVALID_HANDLE_VALUE == ctypes.c_void_p(-1).value

    # Exercise cold + cached _get_win32_types() and verify ALL Win32 struct sizes.
    monkeypatch.setattr(pc, "_WIN32_TYPES", None)
    win_types = pc._get_win32_types()
    assert pc._get_win32_types() is win_types
    assert ctypes.sizeof(win_types.FILETIME) == 8
    assert ctypes.sizeof(win_types.FILE_BASIC_INFO) == 40
    assert ctypes.sizeof(win_types.FILE_DISPOSITION_INFO) == 1
    assert ctypes.sizeof(win_types.FILE_ATTRIBUTE_TAG_INFO) == 8
    assert ctypes.sizeof(win_types.BY_HANDLE_FILE_INFORMATION) == 52
    assert ctypes.sizeof(win_types.FILE_ID_INFO) == 24

    # Exercise cold + cached _get_win32_kernel32() via mocked ctypes.WinDLL.
    dll_calls = []
    fake_k32 = types.SimpleNamespace(
        CreateFileW=types.SimpleNamespace(),
        CloseHandle=types.SimpleNamespace(),
        DeviceIoControl=types.SimpleNamespace(),
        GetFileType=types.SimpleNamespace(),
        GetFinalPathNameByHandleW=types.SimpleNamespace(),
        GetFileInformationByHandle=types.SimpleNamespace(),
        GetFileInformationByHandleEx=types.SimpleNamespace(),
        SetFileInformationByHandle=types.SimpleNamespace(),
        SetEndOfFile=types.SimpleNamespace(),
        SetFileTime=types.SimpleNamespace(),
    )

    def _fake_win_dll(name, use_last_error=False):
        dll_calls.append((name, use_last_error))
        return fake_k32

    monkeypatch.setattr(pc, "_WIN32_KERNEL32", None)
    monkeypatch.setattr(ctypes, "WinDLL", _fake_win_dll, raising=False)
    k32 = pc._get_win32_kernel32()
    assert pc._get_win32_kernel32() is k32
    assert dll_calls == [("kernel32", True)]

    assert k32.CreateFileW.restype is ctypes.c_void_p
    assert k32.CreateFileW.restype is not ctypes.c_int
    assert k32.CreateFileW.argtypes == [
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
    ]
    assert k32.CloseHandle.restype is ctypes.c_int
    assert k32.CloseHandle.argtypes == [ctypes.c_void_p]
    assert k32.DeviceIoControl.restype is ctypes.c_int
    assert k32.DeviceIoControl.argtypes == [
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_void_p,
    ]
    assert k32.GetFileType.restype is ctypes.c_uint32
    assert k32.GetFileType.argtypes == [ctypes.c_void_p]
    assert k32.GetFinalPathNameByHandleW.restype is ctypes.c_uint32
    assert k32.GetFinalPathNameByHandleW.argtypes == [
        ctypes.c_void_p,
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
    ]
    assert k32.GetFileInformationByHandle.restype is ctypes.c_int
    assert k32.GetFileInformationByHandle.argtypes == [
        ctypes.c_void_p,
        ctypes.c_void_p,
    ]
    assert k32.GetFileInformationByHandleEx.restype is ctypes.c_int
    assert k32.GetFileInformationByHandleEx.argtypes == [
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_uint32,
    ]
    assert k32.SetFileInformationByHandle.restype is ctypes.c_int
    assert k32.SetFileInformationByHandle.argtypes == [
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_uint32,
    ]
    assert k32.SetEndOfFile.restype is ctypes.c_int
    assert k32.SetEndOfFile.argtypes == [ctypes.c_void_p]
    assert k32.SetFileTime.restype is ctypes.c_int
    assert k32.SetFileTime.argtypes == [
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
    ]


@pytest.mark.skipif(os.name != "nt", reason="Requires Windows NTFS")
def test_windows_real_ntfs_junction_swap_rejected(tmp_path):  # pragma: NO COVER
    """Verify real Windows kernel32 rejects NTFS junction swaps beneath root."""
    import _winapi

    root = tmp_path / "dest"
    sub = root / "sub"
    outside = tmp_path / "outside"
    sub.mkdir(parents=True)
    outside.mkdir()

    victim = outside / "victim.txt"
    victim.write_bytes(b"KEEP-REAL-NTFS")
    new_escape = outside / "new_escape.txt"
    root_id = pc.get_root_identity(str(root))
    assert root_id is not None

    # 0. Happy path with expected_root_id succeeds on real NTFS (verifies FileIdInfo).
    ok_file = sub / "ok.txt"
    with pc.open_for_write_within(
        str(root), str(ok_file), expected_root_id=root_id
    ) as cf:
        cf.file.write(b"happy-path-ntfs")
    assert ok_file.read_bytes() == b"happy-path-ntfs"

    # 1. Pre-existing junction beneath root is rejected.
    sub_bak = root / "sub_bak"
    try:
        sub.rename(sub_bak)
        _winapi.CreateJunction(str(outside), str(sub))
        with pytest.raises(InvalidPathError, match="symbolic link or reparse point"):
            pc.open_for_write_within(
                str(root), str(sub / "victim.txt"), expected_root_id=root_id
            )
        assert victim.read_bytes() == b"KEEP-REAL-NTFS"
    finally:
        if sub_bak.exists():
            if os.path.lexists(str(sub)):
                os.rmdir(str(sub))
            sub_bak.rename(sub)

    # 2. Mid-open NTFS junction swap after _walk_fallback: real kernel32 catches
    # both existing-file escape (no truncation) and new-file escape (deleted on handle).
    real_walk = pc._walk_fallback
    for target_name in ("victim.txt", "new_escape.txt"):
        swapped = {"done": False}

        def _walk_then_junction(r, parts, **kwargs):
            res = real_walk(r, parts, **kwargs)
            if not swapped["done"]:
                swapped["done"] = True
                sub.rename(sub_bak)
                _winapi.CreateJunction(str(outside), str(sub))
            return res

        try:
            with mock.patch.object(
                pc, "_walk_fallback", side_effect=_walk_then_junction
            ):
                with pytest.raises(InvalidPathError, match="escapes destination root"):
                    pc.open_for_write_within(
                        str(root), str(sub / target_name), expected_root_id=root_id
                    )
        finally:
            if sub_bak.exists():
                if os.path.lexists(str(sub)):
                    os.rmdir(str(sub))
                sub_bak.rename(sub)

    assert victim.read_bytes() == b"KEEP-REAL-NTFS"
    assert not new_escape.exists()


def test_windows_three_swap_root_junction_attack_and_pinned_root_branches(
    tmp_path, monkeypatch
):
    """Single pinned root handle defeats 3-swap root junction attack and verifies root identity."""
    root = tmp_path / "dest"
    outside = tmp_path / "outside"
    other_real = tmp_path / "other_real"
    root.mkdir()
    outside.mkdir()
    other_real.mkdir()
    victim = outside / "victim.txt"
    victim.write_bytes(b"KEEP-3-SWAP")

    def _capture(fn):
        try:
            return fn(), None
        except BaseException as err:
            return None, err

    # 1. Three-swap root junction attack:
    # - _walk_fallback sees real dir `root`
    # - Before pinned CreateFileW(root, OPEN_REPARSE_POINT): swap `root` -> junction to `outside`
    # - Pinned CreateFileW opens the junction itself without following -> rejected immediately!
    env = _FakeWin32Env()
    env.reparse_buffer_bytes = _make_reparse_data_buffer(
        pc._IO_REPARSE_TAG_MOUNT_POINT, r"\??\C:\outside"
    )
    root_bak = tmp_path / "dest_bak"

    def _swap_root_to_junction(path, access, disposition, flags):
        root.rename(root_bak)
        _create_dir_link(outside, root)
        return None

    env.before_create_file = _swap_root_to_junction
    try:
        with monkeypatch.context() as mp:
            mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
            mp.setattr(pc, "Path", type(tmp_path))
            mp.setattr(pc.os, "name", "nt")
            env.patch(mp)
            _, err_3swap = _capture(
                lambda: pc.open_for_write_within(str(root), str(root / "victim.txt"))
            )
    finally:
        _remove_link(root)
        root_bak.rename(root)

    assert isinstance(err_3swap, InvalidPathError)
    assert victim.read_bytes() == b"KEEP-3-SWAP"
    # Pinned root open MUST include FILE_FLAG_OPEN_REPARSE_POINT and close the handle cleanly.
    dir_calls = [
        flags
        for _, _, _, _, flags in env.create_calls
        if flags & pc._FILE_FLAG_BACKUP_SEMANTICS
    ]
    assert len(dir_calls) == 1
    assert dir_calls[0] & pc._FILE_FLAG_OPEN_REPARSE_POINT
    assert env.handles == {}

    # 2. Cover remaining _win_open_pinned_root / _win_verify_root_handle /
    # _win_get_volume_mount_target branches:
    root_id = pc.get_root_identity(str(root))
    env2 = _FakeWin32Env()
    vol_guid = r"Volume{11111111-2222-3333-4444-555555555555}\\"[:-1]
    vol_nt_sub = "\\??\\" + vol_guid
    vol_win_path = "\\\\?\\" + vol_guid
    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")
        env2.patch(mp)

        # (a) Swap root to other_real right before pinned CreateFileW(root) -> id mismatch.
        def _swap_to_other_real(path, access, disposition, flags):
            root.rename(root_bak)
            other_real.rename(root)
            return None

        env2.before_create_file = _swap_to_other_real
        _, err_id_mismatch = _capture(
            lambda: pc.open_for_write_within(
                str(root), str(root / "a.txt"), expected_root_id=root_id
            )
        )
        env2.before_create_file = None
        root.rename(other_real)
        root_bak.rename(root)

        # (b) Root attrs without FILE_ATTRIBUTE_DIRECTORY -> NotADirectoryError.
        env2.override_dir_tag_info = (pc._FILE_ATTRIBUTE_NORMAL, 0)
        _, err_root_not_dir = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "b.txt"))
        )
        env2.override_dir_tag_info = None

        # (c) FileIdInfo unsupported + GetFileInformationByHandle returns 0 -> PermissionError.
        env2.fail_file_id_info_err = pc._ERROR_NOT_SUPPORTED
        env2.fail_by_handle_info = True
        _, err_by_handle_fail = _capture(
            lambda: pc.open_for_write_within(
                str(root), str(root / "c.txt"), expected_root_id=root_id
            )
        )
        env2.fail_by_handle_info = False

        # (d) file_index == 0 -> skips identity comparison, re-runs _verify_fallback_root, succeeds.
        env2.override_root_file_index = 0
        with pc.open_for_write_within(
            str(root), str(root / "zero_idx.txt"), expected_root_id=root_id
        ) as cf_zero:
            cf_zero.file.write(b"zero-idx-ok")
        env2.override_root_file_index = None
        env2.fail_file_id_info_err = None

        # (e) Genuine volume mount point at root: host root_handle resolves to
        # \Device\HarddiskVolume3\mnt\data while mounted volume GUID resolves to
        # \Device\HarddiskVolume4\ and leaf resolves to \Device\HarddiskVolume4\vol_ok.txt!
        env2.override_dir_tag_info = (
            pc._FILE_ATTRIBUTE_DIRECTORY | pc._FILE_ATTRIBUTE_REPARSE_POINT,
            pc._IO_REPARSE_TAG_MOUNT_POINT,
        )
        env2.reparse_buffer_bytes = _make_reparse_data_buffer(
            pc._IO_REPARSE_TAG_MOUNT_POINT, vol_nt_sub
        )
        env2.volume_final_paths = {vol_win_path: "\\Device\\HarddiskVolume4\\"}
        env2.override_dir_final_paths = [
            "\\Device\\HarddiskVolume3\\mnt\\data",
            "\\Device\\HarddiskVolume3\\mnt\\data",
        ]
        env2.override_final_path = "\\Device\\HarddiskVolume4\\vol_ok.txt"
        with pc.open_for_write_within(str(root), str(root / "vol_ok.txt")) as cf_vol:
            cf_vol.file.write(b"vol-root-ok")
        env2.override_final_path = None
        env2.override_dir_final_paths = []

        # (f) Volume mount target CreateFileW failure raises FileNotFoundError.
        env2.volume_final_paths = {}
        _, err_vol_open_fail = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "vol_fail.txt"))
        )

        # (g) DeviceIoControl failure, short buffer, wrong reparse tag, malformed sub_len.
        env2.reparse_buffer_bytes = None
        _, err_ioctl_fail = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "rp1.txt"))
        )
        env2.reparse_buffer_bytes = b"\x00" * 8
        _, err_ioctl_short = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "rp2.txt"))
        )
        env2.reparse_buffer_bytes = _make_reparse_data_buffer(0xA000000C, vol_nt_sub)
        _, err_ioctl_symtag = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "rp3.txt"))
        )
        env2.reparse_buffer_bytes = struct.pack(
            "<IHHHHHH", pc._IO_REPARSE_TAG_MOUNT_POINT, 8, 0, 0, 0, 0, 0
        )
        _, err_ioctl_empty = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "rp4.txt"))
        )
        # Crafted unpaired UTF-16 surrogate and embedded NUL bytes fail closed cleanly.
        bad_surrogate_payload = b"\x00\xd8" + b"\x00\x00"
        env2.reparse_buffer_bytes = (
            struct.pack(
                "<IHHHHHH",
                pc._IO_REPARSE_TAG_MOUNT_POINT,
                8 + len(bad_surrogate_payload),
                0,
                0,
                2,
                2,
                0,
            )
            + bad_surrogate_payload
        )
        _, err_ioctl_surrogate = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "rp5.txt"))
        )
        env2.reparse_buffer_bytes = _make_reparse_data_buffer(
            pc._IO_REPARSE_TAG_MOUNT_POINT, vol_nt_sub + "\x00"
        )
        _, err_ioctl_nul = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "rp6.txt"))
        )
        env2.override_dir_tag_info = None
        env2.reparse_buffer_bytes = None

        # (h) Root handle ERROR_ACCESS_DENIED on _FILE_TRAVERSE retries with
        # _FILE_SHARE_ALL, whereas ERROR_SHARING_VIOLATION fails closed with NO retry.
        env2.before_create_file = lambda p, a, d, f: (
            pc._ERROR_ACCESS_DENIED
            if (f & pc._FILE_FLAG_BACKUP_SEMANTICS) and (a & pc._FILE_TRAVERSE)
            else None
        )
        with pc.open_for_write_within(str(root), str(root / "acl_retry.txt")) as cf_r:
            cf_r.file.write(b"acl-retry-ok")

        calls_before_sharing = len(env2.create_calls)
        env2.before_create_file = lambda p, a, d, f: (
            pc._ERROR_SHARING_VIOLATION
            if (f & pc._FILE_FLAG_BACKUP_SEMANTICS)
            else None  # pragma: NO COVER
        )
        _, err_root_sharing = _capture(
            lambda: pc.open_for_write_within(str(root), str(root / "sharing.txt"))
        )
        sharing_create_attempts = len(env2.create_calls) - calls_before_sharing
        env2.before_create_file = None

    assert isinstance(err_id_mismatch, InvalidPathError)
    assert isinstance(err_root_not_dir, NotADirectoryError)
    assert isinstance(err_by_handle_fail, PermissionError)
    assert (root / "zero_idx.txt").read_bytes() == b"zero-idx-ok"
    assert (root / "vol_ok.txt").read_bytes() == b"vol-root-ok"
    assert isinstance(err_vol_open_fail, FileNotFoundError)
    assert isinstance(err_ioctl_fail, InvalidPathError)
    assert isinstance(err_ioctl_short, InvalidPathError)
    assert isinstance(err_ioctl_symtag, InvalidPathError)
    assert isinstance(err_ioctl_empty, InvalidPathError)
    assert isinstance(err_ioctl_surrogate, InvalidPathError)
    assert isinstance(err_ioctl_nul, InvalidPathError)
    assert (root / "acl_retry.txt").read_bytes() == b"acl-retry-ok"
    assert isinstance(err_root_sharing, OSError)
    assert sharing_create_attempts == 1
    assert env2.handles == {}


def test_windows_file_id_info_64bit_dev_128bit_ino_and_fallbacks(tmp_path, monkeypatch):
    """Verify Python 3.12+ FileIdInfo (>32-bit st_dev, >64-bit st_ino) and <3.12 fallback."""
    root = tmp_path / "dest"
    root.mkdir()
    big_dev = (1 << 40) | 0xDEADBEEF
    big_ino = (1 << 80) | (1 << 40) | 0xCAFEBABE
    real_lstat = os.lstat

    def _big_id_lstat(path, *args, **kwargs):
        st = real_lstat(path, *args, **kwargs)
        if os.path.abspath(str(path)) == os.path.abspath(str(root)):
            return types.SimpleNamespace(
                st_mode=st.st_mode,
                st_dev=big_dev,
                st_ino=big_ino,
                st_reparse_tag=0,
            )
        return st

    def _capture(fn):
        try:
            return fn(), None
        except BaseException as err:
            return None, err

    env = _FakeWin32Env()
    env.override_root_dev = big_dev
    env.override_root_ino = big_ino
    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")
        mp.setattr(pc.os, "lstat", _big_id_lstat)
        env.patch(mp)

        # 1. Python 3.12+ exact 64-bit st_dev + 128-bit st_ino match via FileIdInfo.
        mp.setattr(sys, "version_info", (3, 12, 0))
        with pc.open_for_write_within(
            str(root), str(root / "big_id.txt"), expected_root_id=(big_dev, big_ino)
        ) as cf1:
            cf1.file.write(b"big-id-ok")

        # 2. FileIdInfo returns file_id == 0 -> falls back to BY_HANDLE_FILE_INFORMATION.
        env.override_root_dev = big_dev & 0xFFFFFFFF
        env.override_root_ino = big_ino & 0xFFFFFFFFFFFFFFFF
        env.override_root_file_id = 0
        small_id = (env.override_root_dev, env.override_root_ino)

        def _small_id_lstat(path, *args, **kwargs):
            st = real_lstat(path, *args, **kwargs)
            if os.path.abspath(str(path)) == os.path.abspath(str(root)):
                return types.SimpleNamespace(
                    st_mode=st.st_mode,
                    st_dev=small_id[0],
                    st_ino=small_id[1],
                    st_reparse_tag=0,
                )
            return st

        mp.setattr(pc.os, "lstat", _small_id_lstat)
        with pc.open_for_write_within(
            str(root), str(root / "zero_fid.txt"), expected_root_id=small_id
        ) as cf2:
            cf2.file.write(b"zero-fid-ok")
        env.override_root_file_id = None

        # 3. FileIdInfo unexpected error -> raises PermissionError.
        env.fail_file_id_info_err = pc._ERROR_ACCESS_DENIED
        _, err_fid_access = _capture(
            lambda: pc.open_for_write_within(
                str(root), str(root / "fid_err.txt"), expected_root_id=small_id
            )
        )
        env.fail_file_id_info_err = None

        # 4. Python < 3.12 uses BY_HANDLE_FILE_INFORMATION directly.
        mp.setattr(sys, "version_info", (3, 11, 9))
        with pc.open_for_write_within(
            str(root), str(root / "py311.txt"), expected_root_id=small_id
        ) as cf3:
            cf3.file.write(b"py311-ok")

    assert (root / "big_id.txt").read_bytes() == b"big-id-ok"
    assert (root / "zero_fid.txt").read_bytes() == b"zero-fid-ok"
    assert isinstance(err_fid_access, PermissionError)
    assert (root / "py311.txt").read_bytes() == b"py311-ok"


def test_windows_exclusive_passes_create_new_disposition(tmp_path, monkeypatch):
    """Fake-Windows exclusive=True must pass _CREATE_NEW for both new and existing files."""
    root = tmp_path / "dest"
    root.mkdir()
    existing = root / "existing.txt"
    existing.write_bytes(b"KEEP-EXISTING")

    env = _FakeWin32Env()
    with monkeypatch.context() as mp:
        mp.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
        mp.setattr(pc, "Path", type(tmp_path))
        mp.setattr(pc.os, "name", "nt")
        env.patch(mp)

        # 1. Brand-new file with exclusive=True.
        with pc.open_for_write_within(
            str(root), str(root / "brand_new.txt"), exclusive=True
        ) as cf:
            cf.file.write(b"fresh")

        # 2. Existing regular file with exclusive=True must raise FileExistsError.
        existing_err = None
        try:
            pc.open_for_write_within(str(root), str(existing), exclusive=True)
        except FileExistsError as err:
            existing_err = err

    file_dispositions = [
        disp
        for _, _, _, disp, flags in env.create_calls
        if not (flags & pc._FILE_FLAG_BACKUP_SEMANTICS)
    ]
    assert file_dispositions == [pc._CREATE_NEW, pc._CREATE_NEW]
    assert isinstance(existing_err, FileExistsError)
    assert (root / "brand_new.txt").read_bytes() == b"fresh"
    assert existing.read_bytes() == b"KEEP-EXISTING"


def test_walk_fallback_rejects_intermediate_dir_resolving_to_other_dir_inside_root(
    tmp_path,
):
    """_walk_fallback exact canonical check rejects redirects to another dir inside root."""
    root = tmp_path / "dest"
    sub = root / "sub"
    other_dir = root / "other_dir"
    sub.mkdir(parents=True)
    other_dir.mkdir(parents=True)

    real_realpath = os.path.realpath

    def _redirect_inside_root(p):
        if str(p) == str(sub):
            return str(other_dir)
        return real_realpath(p)

    with mock.patch.object(os.path, "realpath", side_effect=_redirect_inside_root):
        with pytest.raises(InvalidPathError):
            pc._walk_fallback(str(root), ("sub",), create=False)


def test_makedirs_root_safely_rejects_swapped_ancestor_dir(tmp_path, containment_mode):
    """makedirs_root_safely pins ancestor_id so swapping the deepest ancestor fails closed."""
    base = pc.Path(os.path.realpath(str(tmp_path)))
    ancestor = base / "ancestor"
    other_real = base / "other_real"
    ancestor.mkdir()
    other_real.mkdir()

    new_root = ancestor / "nested" / "dest"
    real_rel_parts = pc._relative_parts

    def _swap_ancestor_after_id_capture(root_arg, target_arg):
        ancestor.rename(base / "ancestor_old")
        other_real.rename(ancestor)
        return real_rel_parts(root_arg, target_arg)

    with mock.patch.object(
        pc, "_relative_parts", side_effect=_swap_ancestor_after_id_capture
    ):
        with pytest.raises(InvalidPathError):
            pc.makedirs_root_safely(str(new_root))

    assert not (ancestor / "nested").exists()


def test_open_hard_link_leaf_treated_as_regular_file(tmp_path, containment_mode):
    """Hard links at the leaf are intentionally treated as regular files."""
    root = tmp_path / "dest"
    other = tmp_path / "other"
    root.mkdir()
    other.mkdir()
    orig = other / "linked.txt"
    orig.write_bytes(b"OLD")
    leaf = root / "hardlink.txt"
    os.link(str(orig), str(leaf))

    with pc.open_for_write_within(str(root), str(leaf)) as cf:
        cf.file.write(b"UPDATED")

    assert leaf.read_bytes() == b"UPDATED"
    assert orig.read_bytes() == b"UPDATED"


def test_walk_fallback_trailing_sep_on_mount_point_root(tmp_path, monkeypatch):
    """Trailing separator from os.path.realpath on a Windows folder mount must not fail."""
    root = tmp_path / "vol_mount"
    root.mkdir()
    real_realpath = os.path.realpath

    def _realpath_with_trailing_sep(path):
        res = real_realpath(path)
        if os.path.abspath(str(path)) == os.path.abspath(str(root)):
            return res + os.sep
        return res

    monkeypatch.setattr(pc, "SAFE_OPEN_SUPPORTED", False)
    with mock.patch.object(
        os.path, "realpath", side_effect=_realpath_with_trailing_sep
    ):
        pc.makedirs_within(str(root), str(root / "nested_in_root"))
        target = root / "nested_in_root" / "file.txt"
        with pc.open_for_write_within(str(root), str(target)) as cf:
            cf.file.write(b"mount-ok")

    assert (root / "nested_in_root").is_dir()
    assert target.read_bytes() == b"mount-ok"
