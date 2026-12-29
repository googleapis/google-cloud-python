# coding=utf-8
# Copyright 2022 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import tempfile

import pytest
from google.api_core import exceptions

from google.cloud.storage import transfer_manager
from google.cloud.storage._helpers import _base64_md5hash

DEADLINE = 30

encryption_key = "b23ff11bba187db8c37077e6af3b25b8"


def _check_blob_hash(blob, info):
    md5_hash = blob.md5_hash
    if not isinstance(md5_hash, bytes):
        md5_hash = md5_hash.encode("utf-8")

    assert md5_hash == info["hash"]


def test_upload_many(shared_bucket, file_data, blobs_to_delete):
    FILE_BLOB_PAIRS = [
        (file_data["simple"]["path"], shared_bucket.blob("simple1")),
        (file_data["simple"]["path"], shared_bucket.blob("simple2")),
    ]

    results = transfer_manager.upload_many(
        FILE_BLOB_PAIRS,
        worker_type=transfer_manager.PROCESS,
        deadline=DEADLINE,
    )
    assert results == [None, None]

    blobs = shared_bucket.list_blobs()
    for blob in blobs:
        if blob.name.startswith("simple"):
            blobs_to_delete.append(blob)
    assert len(blobs_to_delete) == 2


def test_upload_many_with_threads_and_file_objs(
    shared_bucket, file_data, blobs_to_delete
):
    FILE_BLOB_PAIRS = [
        (open(file_data["simple"]["path"], "rb"), shared_bucket.blob("simple1")),
        (open(file_data["simple"]["path"], "rb"), shared_bucket.blob("simple2")),
    ]

    results = transfer_manager.upload_many(
        FILE_BLOB_PAIRS,
        worker_type=transfer_manager.THREAD,
        deadline=DEADLINE,
    )
    assert results == [None, None]

    blobs = shared_bucket.list_blobs()
    for blob in blobs:
        if blob.name.startswith("simple"):
            blobs_to_delete.append(blob)
    assert len(blobs_to_delete) == 2


def test_upload_many_skip_if_exists(
    listable_bucket, listable_filenames, file_data, blobs_to_delete
):
    FILE_BLOB_PAIRS = [
        (file_data["logo"]["path"], listable_bucket.blob(listable_filenames[0])),
        (file_data["simple"]["path"], listable_bucket.blob("simple")),
    ]

    results = transfer_manager.upload_many(
        FILE_BLOB_PAIRS,
        skip_if_exists=True,
        raise_exception=True,
        deadline=DEADLINE,
    )
    assert isinstance(results[0], exceptions.PreconditionFailed)
    assert results[1] is None

    blobs = listable_bucket.list_blobs()
    for blob in blobs:
        if blob.name.startswith("simple"):
            blobs_to_delete.append(blob)
    assert len(blobs_to_delete) == 1


def test_upload_many_from_filenames_with_attributes(
    listable_bucket, listable_filenames, file_data, blobs_to_delete
):
    SOURCE_DIRECTORY, FILENAME = os.path.split(file_data["logo"]["path"])

    transfer_manager.upload_many_from_filenames(
        listable_bucket,
        [FILENAME],
        source_directory=SOURCE_DIRECTORY,
        additional_blob_attributes={"cache_control": "no-cache"},
        raise_exception=True,
    )

    blob = listable_bucket.blob(FILENAME)
    blob.reload()
    blobs_to_delete.append(blob)
    assert blob.cache_control == "no-cache"


@pytest.mark.parametrize(
    "blobname",
    [
        "../../local/target",  # skips download
        "../escape.txt",  # skips download
        "go/four/levels/deep/../../../../../somefile1",  # skips download
        "go/four/levels/deep/../some_dir/../../../../../invalid/path1",  # skips download
    ],
)
def test_download_many_to_path_skips_download(
    shared_bucket, file_data, blobs_to_delete, blobname
):
    """
    Test downloading blobs with traversal skipped
    """
    # Setup
    BLOBNAMES = [blobname]

    FILE_BLOB_PAIRS = [
        (
            file_data["simple"]["path"],
            shared_bucket.blob("folder_traversal/" + blob_name),
        )
        for blob_name in BLOBNAMES
    ]

    results = transfer_manager.upload_many(
        FILE_BLOB_PAIRS,
        skip_if_exists=True,
        deadline=DEADLINE,
    )
    for result in results:
        assert result is None

    blobs = list(shared_bucket.list_blobs(prefix="folder_traversal/"))
    blobs_to_delete.extend(blobs)

    # We expect 1 blob uploaded for this test parametrization
    assert len(list(b for b in blobs if b.name == "folder_traversal/" + blobname)) == 1

    # Actual Test
    with tempfile.TemporaryDirectory() as tempdir:
        import warnings

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            results = transfer_manager.download_many_to_path(
                shared_bucket,
                BLOBNAMES,
                destination_directory=tempdir,
                blob_name_prefix="folder_traversal/",
                deadline=DEADLINE,
                create_directories=True,
            )

        path_traversal_warnings = [
            warning
            for warning in w
            if str(warning.message).startswith("The blob ")
            and "will **NOT** be downloaded. The resolved destination_directory"
            in str(warning.message)
        ]
        assert len(path_traversal_warnings) == 1, "---".join(
            [str(warning.message) for warning in w]
        )

        # 1 total - 1 skipped = 1 result (containing Warning)
        assert len(results) == 1
        assert isinstance(results[0], UserWarning)


@pytest.mark.parametrize(
    "blobname",
    [
        "simple_blob",
        "data/file.txt",
        "data/../sibling.txt",
        "/etc/passwd",
        "/local/usr/a.txt",
        "dir/./file.txt",
        "go/four/levels/deep/../somefile2",
        "go/four/levels/deep/../some_dir/valid/path1",
        "go/four/levels/deep/../some_dir/../../../../valid/path2",
    ],
)
def test_download_many_to_path_downloads_within_dest_dir(
    shared_bucket, file_data, blobs_to_delete, blobname
):
    """
    Test downloading blobs with valid traversal
    """
    # Setup
    BLOBNAMES = [blobname]

    FILE_BLOB_PAIRS = [
        (
            file_data["simple"]["path"],
            shared_bucket.blob("folder_traversal/" + blob_name),
        )
        for blob_name in BLOBNAMES
    ]

    results = transfer_manager.upload_many(
        FILE_BLOB_PAIRS,
        skip_if_exists=True,
        deadline=DEADLINE,
    )
    for result in results:
        assert result is None

    blobs = list(shared_bucket.list_blobs(prefix="folder_traversal/"))
    blobs_to_delete.extend(blobs)

    assert len(list(b for b in blobs if b.name == "folder_traversal/" + blobname)) == 1

    # Actual Test
    with tempfile.TemporaryDirectory() as tempdir:
        results = transfer_manager.download_many_to_path(
            shared_bucket,
            BLOBNAMES,
            destination_directory=tempdir,
            blob_name_prefix="folder_traversal/",
            deadline=DEADLINE,
            create_directories=True,
        )

        assert len(results) == 1
        for result in results:
            assert result is None

        # Verify the file exists and contents match
        from pathlib import Path

        from google.cloud.storage.transfer_manager import _resolve_path

        expected_file_path = Path(_resolve_path(tempdir, blobname))
        assert expected_file_path.is_file()

        with open(file_data["simple"]["path"], "rb") as source_file:
            source_contents = source_file.read()

        with expected_file_path.open("rb") as downloaded_file:
            downloaded_contents = downloaded_file.read()

        assert downloaded_contents == source_contents


def test_download_many_to_path_mixed_results(shared_bucket, file_data, blobs_to_delete):
    """
    Test download_many_to_path with successful downloads, skip_if_exists skips, and path traversal skips.
    """
    PREFIX = "mixed_results/"
    BLOBNAMES = ["success1.txt", "success2.txt", "exists.txt", "../escape.txt"]

    FILE_BLOB_PAIRS = [
        (
            file_data["simple"]["path"],
            shared_bucket.blob(PREFIX + name),
        )
        for name in BLOBNAMES
    ]

    results = transfer_manager.upload_many(
        FILE_BLOB_PAIRS,
        skip_if_exists=True,
        deadline=DEADLINE,
    )
    for result in results:
        assert result is None

    blobs = list(shared_bucket.list_blobs(prefix=PREFIX))
    blobs_to_delete.extend(blobs)
    assert len(blobs) == 4

    # Actual Test
    with tempfile.TemporaryDirectory() as tempdir:
        existing_file_path = os.path.join(tempdir, "exists.txt")
        with open(existing_file_path, "w") as f:
            f.write("already here")

        import warnings

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            results = transfer_manager.download_many_to_path(
                shared_bucket,
                BLOBNAMES,
                destination_directory=tempdir,
                blob_name_prefix=PREFIX,
                deadline=DEADLINE,
                create_directories=True,
                skip_if_exists=True,
            )

        assert len(results) == 4

        path_traversal_warnings = [
            warning
            for warning in w
            if str(warning.message).startswith("The blob ")
            and "will **NOT** be downloaded. The resolved destination_directory"
            in str(warning.message)
        ]
        assert len(path_traversal_warnings) == 1, "---".join(
            [str(warning.message) for warning in w]
        )

        assert results[0] is None
        assert results[1] is None
        assert isinstance(results[2], UserWarning)
        assert "skipped because destination file already exists" in str(results[2])
        assert isinstance(results[3], UserWarning)
        assert "will **NOT** be downloaded" in str(results[3])

        assert os.path.exists(os.path.join(tempdir, "success1.txt"))
        assert os.path.exists(os.path.join(tempdir, "success2.txt"))

        with open(existing_file_path, "r") as f:
            assert f.read() == "already here"


def test_download_many(listable_bucket):
    blobs = list(listable_bucket.list_blobs())
    with tempfile.TemporaryDirectory() as tempdir:
        filenames = [
            os.path.join(tempdir, "file_a.txt"),
            os.path.join(tempdir, "file_b.txt"),
        ]
        BLOB_FILE_PAIRS = zip(blobs[:2], filenames)

        results = transfer_manager.download_many(
            BLOB_FILE_PAIRS,
            worker_type=transfer_manager.PROCESS,
            deadline=DEADLINE,
        )
        assert results == [None, None]
        for count, filename in enumerate(filenames):
            with open(filename, "rb") as fp:
                assert len(fp.read()) == blobs[count].size


def test_download_many_with_threads_and_file_objs(listable_bucket):
    blobs = list(listable_bucket.list_blobs())
    with tempfile.TemporaryFile() as file_a, tempfile.TemporaryFile() as file_b:
        tempfiles = [file_a, file_b]
        BLOB_FILE_PAIRS = zip(blobs[:2], tempfiles)

        results = transfer_manager.download_many(
            BLOB_FILE_PAIRS,
            worker_type=transfer_manager.THREAD,
            deadline=DEADLINE,
        )
        assert results == [None, None]
        for fp in tempfiles:
            assert fp.tell() != 0


def test_download_chunks_concurrently(shared_bucket, file_data):
    # Upload a big file
    source_file = file_data["big"]
    upload_blob = shared_bucket.blob("chunky_file")
    upload_blob.upload_from_filename(source_file["path"])
    upload_blob.reload()
    size = upload_blob.size
    chunk_size = size // 32

    # Get a fresh blob obj w/o metadata for testing purposes
    download_blob = shared_bucket.blob("chunky_file")

    with tempfile.TemporaryDirectory() as tempdir:
        full_filename = os.path.join(tempdir, "chunky_file_1")
        transfer_manager.download_chunks_concurrently(
            download_blob,
            full_filename,
            chunk_size=chunk_size,
            deadline=DEADLINE,
        )
        with open(full_filename, "rb") as file_obj:
            assert _base64_md5hash(file_obj) == source_file["hash"]

        # Now test for case where last chunk is exactly 1 byte.
        trailing_chunk_filename = os.path.join(tempdir, "chunky_file_2")
        transfer_manager.download_chunks_concurrently(
            download_blob,
            trailing_chunk_filename,
            chunk_size=size - 1,
            deadline=DEADLINE,
        )
        with open(trailing_chunk_filename, "rb") as file_obj:
            assert _base64_md5hash(file_obj) == source_file["hash"]

        # And for a case where there is only one chunk.
        trailing_chunk_filename = os.path.join(tempdir, "chunky_file_3")
        transfer_manager.download_chunks_concurrently(
            download_blob,
            trailing_chunk_filename,
            chunk_size=size,
            deadline=DEADLINE,
        )
        with open(trailing_chunk_filename, "rb") as file_obj:
            assert _base64_md5hash(file_obj) == source_file["hash"]

        # Also test threaded mode.
        threaded_filename = os.path.join(tempdir, "chunky_file_4")
        transfer_manager.download_chunks_concurrently(
            download_blob,
            threaded_filename,
            chunk_size=chunk_size,
            deadline=DEADLINE,
            worker_type=transfer_manager.THREAD,
        )
        with open(threaded_filename, "rb") as file_obj:
            assert _base64_md5hash(file_obj) == source_file["hash"]


def test_upload_chunks_concurrently(shared_bucket, file_data, blobs_to_delete):
    source_file = file_data["big"]
    filename = source_file["path"]
    blob_name = "mpu_file"
    upload_blob = shared_bucket.blob(blob_name)
    chunk_size = 5 * 1024 * 1024  # Minimum supported by XML MPU API
    assert os.path.getsize(filename) > chunk_size  # Won't make a good test otherwise

    blobs_to_delete.append(upload_blob)

    transfer_manager.upload_chunks_concurrently(
        filename, upload_blob, chunk_size=chunk_size, deadline=DEADLINE
    )

    with tempfile.NamedTemporaryFile() as tmp:
        download_blob = shared_bucket.blob(blob_name)
        download_blob.download_to_file(tmp)
        tmp.seek(0)

        with open(source_file["path"], "rb") as sf:
            source_contents = sf.read()
            temp_contents = tmp.read()
            assert source_contents == temp_contents

    # Also test threaded mode
    blob_name = "mpu_threaded"
    upload_blob = shared_bucket.blob(blob_name)
    chunk_size = 5 * 1024 * 1024  # Minimum supported by XML MPU API
    assert os.path.getsize(filename) > chunk_size  # Won't make a good test otherwise

    blobs_to_delete.append(upload_blob)

    transfer_manager.upload_chunks_concurrently(
        filename,
        upload_blob,
        chunk_size=chunk_size,
        deadline=DEADLINE,
        worker_type=transfer_manager.THREAD,
    )

    with tempfile.NamedTemporaryFile() as tmp:
        download_blob = shared_bucket.blob(blob_name)
        download_blob.download_to_file(tmp)
        tmp.seek(0)

        with open(source_file["path"], "rb") as sf:
            source_contents = sf.read()
            temp_contents = tmp.read()
            assert source_contents == temp_contents


def test_upload_chunks_concurrently_with_metadata(
    shared_bucket, file_data, blobs_to_delete
):
    from google.cloud.storage._helpers import _NOW, _UTC

    now = _NOW(_UTC)
    custom_metadata = {"key_a": "value_a", "key_b": "value_b"}

    METADATA = {
        "cache_control": "private",
        "content_disposition": "inline",
        "content_language": "en-US",
        "custom_time": now,
        "metadata": custom_metadata,
        "storage_class": "NEARLINE",
    }

    source_file = file_data["big"]
    filename = source_file["path"]
    blob_name = "mpu_file_with_metadata"
    upload_blob = shared_bucket.blob(blob_name)

    for key, value in METADATA.items():
        setattr(upload_blob, key, value)

    chunk_size = 5 * 1024 * 1024  # Minimum supported by XML MPU API
    assert os.path.getsize(filename) > chunk_size  # Won't make a good test otherwise

    transfer_manager.upload_chunks_concurrently(
        filename, upload_blob, chunk_size=chunk_size, deadline=DEADLINE
    )
    blobs_to_delete.append(upload_blob)

    with tempfile.NamedTemporaryFile() as tmp:
        download_blob = shared_bucket.get_blob(blob_name)

        for key, value in METADATA.items():
            assert getattr(download_blob, key) == value

        download_blob.download_to_file(tmp)
        tmp.seek(0)

        with open(source_file["path"], "rb") as sf:
            source_contents = sf.read()
            temp_contents = tmp.read()
            assert source_contents == temp_contents


def test_upload_chunks_concurrently_with_content_encoding(
    shared_bucket, file_data, blobs_to_delete
):
    import gzip

    METADATA = {
        "content_encoding": "gzip",
    }

    source_file = file_data["big"]
    filename = source_file["path"]
    blob_name = "mpu_file_encoded"
    upload_blob = shared_bucket.blob(blob_name)

    for key, value in METADATA.items():
        setattr(upload_blob, key, value)

    chunk_size = 5 * 1024 * 1024  # Minimum supported by XML MPU API

    with tempfile.NamedTemporaryFile() as tmp_gzip:
        with open(filename, "rb") as f:
            compressed_bytes = gzip.compress(f.read())

        tmp_gzip.write(compressed_bytes)
        tmp_gzip.seek(0)
        transfer_manager.upload_chunks_concurrently(
            tmp_gzip.name, upload_blob, chunk_size=chunk_size, deadline=DEADLINE
        )
        blobs_to_delete.append(upload_blob)

    with tempfile.NamedTemporaryFile() as tmp:
        download_blob = shared_bucket.get_blob(blob_name)

        for key, value in METADATA.items():
            assert getattr(download_blob, key) == value

        download_blob.download_to_file(tmp)
        tmp.seek(0)

        with open(source_file["path"], "rb") as sf:
            source_contents = sf.read()
            temp_contents = tmp.read()
            assert source_contents == temp_contents


def test_upload_chunks_concurrently_with_encryption_key(
    shared_bucket, file_data, blobs_to_delete
):
    source_file = file_data["big"]
    filename = source_file["path"]
    blob_name = "mpu_file_encrypted"
    upload_blob = shared_bucket.blob(blob_name, encryption_key=encryption_key)

    chunk_size = 5 * 1024 * 1024  # Minimum supported by XML MPU API
    assert os.path.getsize(filename) > chunk_size  # Won't make a good test otherwise

    transfer_manager.upload_chunks_concurrently(
        filename, upload_blob, chunk_size=chunk_size, deadline=DEADLINE
    )
    blobs_to_delete.append(upload_blob)

    with tempfile.NamedTemporaryFile() as tmp:
        download_blob = shared_bucket.get_blob(blob_name, encryption_key=encryption_key)

        download_blob.download_to_file(tmp)
        tmp.seek(0)

        with open(source_file["path"], "rb") as sf:
            source_contents = sf.read()
            temp_contents = tmp.read()
            assert source_contents == temp_contents

    with tempfile.NamedTemporaryFile() as tmp:
        keyless_blob = shared_bucket.get_blob(blob_name)

        with pytest.raises(exceptions.BadRequest):
            keyless_blob.download_to_file(tmp)


def test_upload_chunks_concurrently_with_kms(
    kms_bucket, file_data, blobs_to_delete, kms_key_name
):
    source_file = file_data["big"]
    filename = source_file["path"]
    blob_name = "mpu_file_kms"
    blob = kms_bucket.blob(blob_name, kms_key_name=kms_key_name)

    chunk_size = 5 * 1024 * 1024  # Minimum supported by XML MPU API
    assert os.path.getsize(filename) > chunk_size  # Won't make a good test otherwise

    transfer_manager.upload_chunks_concurrently(
        filename, blob, chunk_size=chunk_size, deadline=DEADLINE
    )
    blobs_to_delete.append(blob)
    blob.reload()
    assert blob.kms_key_name.startswith(kms_key_name)

    with tempfile.NamedTemporaryFile() as tmp:
        blob.download_to_file(tmp)
        tmp.seek(0)

        with open(source_file["path"], "rb") as sf:
            source_contents = sf.read()
            temp_contents = tmp.read()
            assert source_contents == temp_contents


def test_upload_chunks_concurrently_with_quoted_blob_names(
    shared_bucket, file_data, blobs_to_delete
):
    source_file = file_data["big"]
    filename = source_file["path"]
    blob_name = "../example_bucket/mpu_file"
    upload_blob = shared_bucket.blob(blob_name)
    chunk_size = 5 * 1024 * 1024  # Minimum supported by XML MPU API
    assert os.path.getsize(filename) > chunk_size  # Won't make a good test otherwise

    blobs_to_delete.append(upload_blob)

    # If the blob name is not quoted/encoded at all, this will result in a 403.
    transfer_manager.upload_chunks_concurrently(
        filename, upload_blob, chunk_size=chunk_size, deadline=DEADLINE
    )

    with tempfile.NamedTemporaryFile() as tmp:
        # If the blob name is not quoted correctly, this will result in a 404.
        download_blob = shared_bucket.blob(blob_name)
        download_blob.download_to_file(tmp)
        tmp.seek(0)

        with open(source_file["path"], "rb") as sf:
            source_contents = sf.read()
            temp_contents = tmp.read()
            assert source_contents == temp_contents

    # Test emoji names are not mangled.
    blob_name = "\U0001f681"  # Helicopter emoji
    upload_blob = shared_bucket.blob(blob_name)
    chunk_size = 5 * 1024 * 1024  # Minimum supported by XML MPU API
    assert os.path.getsize(filename) > chunk_size  # Won't make a good test otherwise

    blobs_to_delete.append(upload_blob)

    transfer_manager.upload_chunks_concurrently(
        filename,
        upload_blob,
        chunk_size=chunk_size,
        deadline=DEADLINE,
        worker_type=transfer_manager.THREAD,
    )

    with tempfile.NamedTemporaryFile() as tmp:
        download_blob = shared_bucket.blob(blob_name)
        download_blob.download_to_file(tmp)
        tmp.seek(0)

        with open(source_file["path"], "rb") as sf:
            source_contents = sf.read()
            temp_contents = tmp.read()
            assert source_contents == temp_contents


def _create_dir_link(target, link_path):
    """Create a directory symlink (or unprivileged NTFS junction on Windows)."""
    if os.name == "nt":
        try:
            os.symlink(target, link_path, target_is_directory=True)
            return
        except OSError:
            import subprocess

            subprocess.run(
                ["cmd", "/c", "mklink", "/J", link_path, target],
                check=True,
                capture_output=True,
            )
            return
    os.symlink(target, link_path)


def _remove_dir_link(link_path):
    """Remove a directory symlink or Windows NTFS junction without touching its target."""
    if not os.path.lexists(link_path):
        return
    if os.name == "nt":
        try:
            os.rmdir(link_path)
            return
        except OSError:
            pass
    try:
        os.unlink(link_path)
    except OSError:
        pass


def _create_file_symlink_or_skip(target, link_path):
    try:
        os.symlink(target, link_path)
    except OSError as err:
        if os.name == "nt" and getattr(err, "winerror", None) == 1314:
            pytest.skip("Windows file symlink privilege not held")
        raise


def _upload_toctou_fixtures(shared_bucket, file_data, blobs_to_delete, blob_names):
    import uuid

    prefix = f"toctou_{uuid.uuid4().hex}/"
    pairs = [
        (file_data["simple"]["path"], shared_bucket.blob(prefix + name))
        for name in blob_names
    ]
    upload_results = transfer_manager.upload_many(
        pairs,
        worker_type=transfer_manager.THREAD,
        deadline=DEADLINE,
        raise_exception=True,
    )
    assert upload_results == [None] * len(blob_names)
    for _, blob in pairs:
        blobs_to_delete.append(blob)
    return prefix


def test_download_many_to_path_toctou_window_a_dir_symlink(
    shared_bucket, file_data, blobs_to_delete
):
    """Cases C01, C11, C16 (go/py-sdk-tt-cases)."""
    import warnings
    from unittest import mock

    blob_names = ["sub/nested/evil.txt", "good.txt"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    with open(file_data["simple"]["path"], "rb") as sf:
        expected_bytes = sf.read()

    with tempfile.TemporaryDirectory() as root_tmp:
        dest = os.path.join(root_tmp, "dest")
        outside = os.path.join(root_tmp, "outside")
        os.makedirs(dest)
        os.makedirs(outside)

        sub_link = os.path.join(dest, "sub")
        real_resolve = transfer_manager._resolve_path

        def plant_dir_link_after_resolve(target_dir, blob_path):
            resolved = real_resolve(target_dir, blob_path)
            if blob_path == "sub/nested/evil.txt" and not os.path.lexists(sub_link):
                _create_dir_link(outside, sub_link)
            return resolved

        try:
            with (
                mock.patch.object(
                    transfer_manager,
                    "_resolve_path",
                    side_effect=plant_dir_link_after_resolve,
                ),
                warnings.catch_warnings(record=True) as w,
            ):
                warnings.simplefilter("always")
                results = transfer_manager.download_many_to_path(
                    shared_bucket,
                    blob_names,
                    destination_directory=dest,
                    blob_name_prefix=prefix,
                    create_directories=True,
                    raise_exception=True,
                    worker_type=transfer_manager.THREAD,
                    deadline=DEADLINE,
                )

            assert len(results) == 2
            assert isinstance(results[0], UserWarning)
            assert "will **NOT** be downloaded" in str(results[0])
            assert results[1] is None
            assert any("will **NOT** be downloaded" in str(item.message) for item in w)
            assert not os.path.exists(os.path.join(outside, "nested"))
            with open(os.path.join(dest, "good.txt"), "rb") as f:
                assert f.read() == expected_bytes
        finally:
            _remove_dir_link(sub_link)


@pytest.mark.parametrize(
    "worker_type", [transfer_manager.THREAD, transfer_manager.PROCESS]
)
@pytest.mark.parametrize("raise_exception", [False, True])
def test_download_many_to_path_toctou_window_b_dir_symlink(
    shared_bucket, file_data, blobs_to_delete, worker_type, raise_exception
):
    """Cases C01, C11, C14, C16 (go/py-sdk-tt-cases)."""
    import shutil
    import warnings
    from unittest import mock

    blob_names = ["sub/evil.txt", "good.txt"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    with open(file_data["simple"]["path"], "rb") as sf:
        expected_bytes = sf.read()

    with tempfile.TemporaryDirectory() as root_tmp:
        dest = os.path.join(root_tmp, "dest")
        outside = os.path.join(root_tmp, "outside")
        os.makedirs(dest)
        os.makedirs(outside)
        victim = os.path.join(outside, "evil.txt")
        with open(victim, "wb") as f:
            f.write(b"ORIGINAL-OUTSIDE")

        sub = os.path.join(dest, "sub")
        real_download_many = transfer_manager.download_many

        def swap_subdir_before_workers(blob_file_pairs, *args, **kwargs):
            if os.path.isdir(sub):
                shutil.rmtree(sub)
            _create_dir_link(outside, sub)
            return real_download_many(blob_file_pairs, *args, **kwargs)

        try:
            with (
                mock.patch.object(
                    transfer_manager,
                    "download_many",
                    side_effect=swap_subdir_before_workers,
                ),
                warnings.catch_warnings(record=True) as w,
            ):
                warnings.simplefilter("always")
                results = transfer_manager.download_many_to_path(
                    shared_bucket,
                    blob_names,
                    destination_directory=dest,
                    blob_name_prefix=prefix,
                    create_directories=True,
                    raise_exception=raise_exception,
                    worker_type=worker_type,
                    deadline=DEADLINE,
                )

            assert len(results) == 2
            assert isinstance(results[0], UserWarning)
            assert "will **NOT** be downloaded" in str(results[0])
            assert results[1] is None
            assert any("will **NOT** be downloaded" in str(item.message) for item in w)
            with open(victim, "rb") as f:
                assert f.read() == b"ORIGINAL-OUTSIDE"
            with open(os.path.join(dest, "good.txt"), "rb") as f:
                assert f.read() == expected_bytes
        finally:
            _remove_dir_link(sub)


@pytest.mark.parametrize(
    "skip_if_exists,create_directories,target_inside,dangling",
    [
        (False, True, False, False),  # Case C01 (existing outside, go/py-sdk-tt-cases)
        (False, True, False, True),  # Case C01 (dangling outside, go/py-sdk-tt-cases)
        (False, False, False, False),  # Case C02 (existing outside, go/py-sdk-tt-cases)
        (True, True, False, False),  # Case C03 (existing outside, go/py-sdk-tt-cases)
        (True, True, False, True),  # Case C03 (dangling outside, go/py-sdk-tt-cases)
        (True, False, True, False),  # Case C04 (existing inside, go/py-sdk-tt-cases)
        (True, False, True, True),  # Case C04 (dangling inside, go/py-sdk-tt-cases)
    ],
)
def test_download_many_to_path_toctou_window_b_leaf_symlink(
    shared_bucket,
    file_data,
    blobs_to_delete,
    skip_if_exists,
    create_directories,
    target_inside,
    dangling,
):
    """Cases C01, C02, C03, C04, C14, C16 (go/py-sdk-tt-cases)."""
    import warnings
    from unittest import mock

    # Verify file symlink capability before uploading fixtures to GCS so
    # unprivileged Windows hosts skip cleanly without wasted RPCs.
    with tempfile.TemporaryDirectory() as probe_tmp:
        probe_target = os.path.join(probe_tmp, "target.txt")
        with open(probe_target, "wb") as f:
            f.write(b"x")
        probe_link = os.path.join(probe_tmp, "probe_link")
        _create_file_symlink_or_skip(probe_target, probe_link)
        os.unlink(probe_link)

    blob_names = ["leaf.txt", "good.txt"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    with open(file_data["simple"]["path"], "rb") as sf:
        expected_bytes = sf.read()

    with tempfile.TemporaryDirectory() as root_tmp:
        dest = os.path.join(root_tmp, "dest")
        outside = os.path.join(root_tmp, "outside")
        os.makedirs(dest)
        os.makedirs(outside)

        base = dest if target_inside else outside
        victim = os.path.join(base, "victim.txt")
        if not dangling:
            with open(victim, "wb") as f:
                f.write(b"ORIGINAL-VICTIM")

        real_download_many = transfer_manager.download_many

        def plant_leaf_symlink(blob_file_pairs, *args, **kwargs):
            os.symlink(victim, os.path.join(dest, "leaf.txt"))
            return real_download_many(blob_file_pairs, *args, **kwargs)

        with (
            mock.patch.object(
                transfer_manager, "download_many", side_effect=plant_leaf_symlink
            ),
            warnings.catch_warnings(record=True) as w,
        ):
            warnings.simplefilter("always")
            results = transfer_manager.download_many_to_path(
                shared_bucket,
                blob_names,
                destination_directory=dest,
                blob_name_prefix=prefix,
                create_directories=create_directories,
                skip_if_exists=skip_if_exists,
                raise_exception=True,
                worker_type=transfer_manager.PROCESS,
                deadline=DEADLINE,
            )

        assert len(results) == 2
        assert isinstance(results[0], UserWarning)
        assert "will **NOT** be downloaded" in str(results[0])
        assert results[1] is None
        assert any("will **NOT** be downloaded" in str(item.message) for item in w)
        if dangling:
            assert not os.path.exists(victim)
        else:
            with open(victim, "rb") as f:
                assert f.read() == b"ORIGINAL-VICTIM"
        with open(os.path.join(dest, "good.txt"), "rb") as f:
            assert f.read() == expected_bytes


@pytest.mark.parametrize(
    "worker_type", [transfer_manager.THREAD, transfer_manager.PROCESS]
)
def test_download_many_to_path_toctou_skip_if_exists_regular_file_race(
    shared_bucket, file_data, blobs_to_delete, worker_type
):
    """Cases C05, C14 (go/py-sdk-tt-cases)."""
    from unittest import mock

    blob_names = ["race.txt", "good.txt"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    with open(file_data["simple"]["path"], "rb") as sf:
        expected_bytes = sf.read()

    with tempfile.TemporaryDirectory() as dest:
        real_download_many = transfer_manager.download_many

        def create_file_before_workers(blob_file_pairs, *args, **kwargs):
            with open(os.path.join(dest, "race.txt"), "wb") as f:
                f.write(b"EXISTING-KEEP")
            return real_download_many(blob_file_pairs, *args, **kwargs)

        with mock.patch.object(
            transfer_manager, "download_many", side_effect=create_file_before_workers
        ):
            results = transfer_manager.download_many_to_path(
                shared_bucket,
                blob_names,
                destination_directory=dest,
                blob_name_prefix=prefix,
                skip_if_exists=True,
                raise_exception=True,
                worker_type=worker_type,
                deadline=DEADLINE,
            )

        assert len(results) == 2
        assert isinstance(results[0], UserWarning)
        assert (
            str(results[0])
            == "The blob race.txt is skipped because destination file already exists"
        )
        assert results[1] is None
        with open(os.path.join(dest, "race.txt"), "rb") as f:
            assert f.read() == b"EXISTING-KEEP"
        with open(os.path.join(dest, "good.txt"), "rb") as f:
            assert f.read() == expected_bytes


def test_download_many_to_path_toctou_post_open_not_found_cleanup(
    shared_bucket, file_data, blobs_to_delete
):
    """Case C10 (go/py-sdk-tt-cases)."""
    from unittest import mock

    from google.cloud.storage.blob import Blob

    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, ["good.txt"]
    )
    blob_names = ["sub/missing.txt", "plain_missing.txt", "good.txt"]

    with open(file_data["simple"]["path"], "rb") as sf:
        expected_bytes = sf.read()

    with tempfile.TemporaryDirectory() as root_tmp:
        dest = os.path.join(root_tmp, "dest")
        outside = os.path.join(root_tmp, "outside")
        os.makedirs(dest)
        os.makedirs(outside)

        victim = os.path.join(outside, "missing.txt")
        with open(victim, "wb") as f:
            f.write(b"ORIGINAL-OUTSIDE")

        sub_dir = os.path.join(dest, "sub")
        sub_moved = os.path.join(dest, "sub_moved")
        real_prep = Blob._prep_and_do_download

        def swap_dir_before_not_found(self, file_obj, *args, **kwargs):
            try:
                return real_prep(self, file_obj, *args, **kwargs)
            except exceptions.NotFound:
                # On POSIX, rename the intermediate directory and plant an outside
                # symlink while the file handle is still open so cleanup must use
                # pinned parent_fd instead of unlinking by path.
                if os.name != "nt" and self.name == prefix + "sub/missing.txt":
                    os.rename(sub_dir, sub_moved)
                    os.symlink(outside, sub_dir)
                raise

        with mock.patch.object(
            Blob,
            "_prep_and_do_download",
            autospec=True,
            side_effect=swap_dir_before_not_found,
        ):
            results = transfer_manager.download_many_to_path(
                shared_bucket,
                blob_names,
                destination_directory=dest,
                blob_name_prefix=prefix,
                create_directories=True,
                raise_exception=False,
                worker_type=transfer_manager.THREAD,
                deadline=DEADLINE,
            )

        assert len(results) == 3
        assert isinstance(results[0], exceptions.NotFound)
        assert isinstance(results[1], exceptions.NotFound)
        assert results[2] is None
        # Outside file must never be deleted during 404 cleanup.
        with open(victim, "rb") as f:
            assert f.read() == b"ORIGINAL-OUTSIDE"
        # Plain missing partial file must be cleaned up on both POSIX and Windows.
        assert not os.path.exists(os.path.join(dest, "plain_missing.txt"))
        if os.name != "nt":
            assert os.path.islink(sub_dir)
            # Original partial file inside the moved dir WAS deleted via parent_fd.
            assert not os.path.exists(os.path.join(sub_moved, "missing.txt"))
        else:
            assert not os.path.exists(os.path.join(sub_dir, "missing.txt"))
        with open(os.path.join(dest, "good.txt"), "rb") as f:
            assert f.read() == expected_bytes


def test_download_many_to_path_toctou_post_open_mtime(
    shared_bucket, file_data, blobs_to_delete
):
    """Case C10 (go/py-sdk-tt-cases)."""
    from unittest import mock

    from google.cloud.storage.blob import Blob

    blob_names = ["swapped.txt", "good.txt"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    # Read real GCS 'updated' metadata for the uploaded blobs.
    real_updated = {}
    for name in blob_names:
        remote_blob = shared_bucket.get_blob(prefix + name)
        assert remote_blob is not None and remote_blob.updated is not None
        real_updated[prefix + name] = remote_blob._properties["updated"]
    expected_good_mtime = shared_bucket.get_blob(
        prefix + "good.txt"
    ).updated.timestamp()

    with open(file_data["simple"]["path"], "rb") as sf:
        expected_bytes = sf.read()

    with tempfile.TemporaryDirectory() as root_tmp:
        dest = os.path.join(root_tmp, "dest")
        outside = os.path.join(root_tmp, "outside")
        os.makedirs(dest)
        os.makedirs(outside)

        victim = os.path.join(outside, "victim.txt")
        with open(victim, "wb") as f:
            f.write(b"ORIGINAL-OUTSIDE")
        old_mtime = 1_000_000_000.0
        os.utime(victim, (old_mtime, old_mtime))

        swapped_path = os.path.join(dest, "swapped.txt")
        real_prep = Blob._prep_and_do_download

        def populate_updated_and_swap(self, file_obj, *args, **kwargs):
            result = real_prep(self, file_obj, *args, **kwargs)
            if self.name in real_updated:
                self._properties["updated"] = real_updated[self.name]
            # On POSIX, swap the path to an outside symlink after write and
            # before set_mtime() runs so utime must stay pinned to the fd.
            if os.name != "nt" and self.name == prefix + "swapped.txt":
                os.unlink(swapped_path)
                os.symlink(victim, swapped_path)
            return result

        with mock.patch.object(
            Blob,
            "_prep_and_do_download",
            autospec=True,
            side_effect=populate_updated_and_swap,
        ):
            results = transfer_manager.download_many_to_path(
                shared_bucket,
                blob_names,
                destination_directory=dest,
                blob_name_prefix=prefix,
                raise_exception=True,
                worker_type=transfer_manager.THREAD,
                deadline=DEADLINE,
            )

        assert results == [None, None]
        # Outside file's mtime must remain completely untouched.
        assert os.stat(victim).st_mtime == pytest.approx(old_mtime, abs=2.0)
        # When blob.updated is populated, the downloaded file preserves that
        # GCS updated timestamp on the opened descriptor/handle.
        good_path = os.path.join(dest, "good.txt")
        assert os.stat(good_path).st_mtime == pytest.approx(
            expected_good_mtime, abs=2.0
        )
        with open(good_path, "rb") as f:
            assert f.read() == expected_bytes


def test_download_many_to_path_regular_file_dir_collision_error_types(
    shared_bucket, file_data, blobs_to_delete
):
    blob_names = ["q1.csv", "reports/q1.csv", "reports/2026/q1.csv"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    with tempfile.TemporaryDirectory() as root_tmp:
        # 1. Destination directory itself is a regular file (create_directories=True)
        # -> FileExistsError (matches os.makedirs on main).
        file_root = os.path.join(root_tmp, "notes.txt")
        with open(file_root, "wb") as f:
            f.write(b"NOT-A-DIR")

        with pytest.raises(FileExistsError):
            transfer_manager.download_many_to_path(
                shared_bucket,
                ["q1.csv"],
                destination_directory=file_root,
                blob_name_prefix=prefix,
                create_directories=True,
                worker_type=transfer_manager.THREAD,
                deadline=DEADLINE,
            )
        with open(file_root, "rb") as f:
            assert f.read() == b"NOT-A-DIR"

        # 2. Immediate parent folder is a regular file (create_directories=True)
        # -> FileExistsError (matches os.makedirs on main).
        dest = os.path.join(root_tmp, "downloads")
        os.makedirs(dest)
        blocker = os.path.join(dest, "reports")
        with open(blocker, "wb") as f:
            f.write(b"NOT-A-DIR")

        with pytest.raises(FileExistsError):
            transfer_manager.download_many_to_path(
                shared_bucket,
                ["reports/q1.csv"],
                destination_directory=dest,
                blob_name_prefix=prefix,
                create_directories=True,
                worker_type=transfer_manager.THREAD,
                deadline=DEADLINE,
            )

        # 3. Earlier intermediate folder is a regular file (create_directories=True)
        # -> NotADirectoryError (matches os.makedirs on main).
        with pytest.raises(NotADirectoryError):
            transfer_manager.download_many_to_path(
                shared_bucket,
                ["reports/2026/q1.csv"],
                destination_directory=dest,
                blob_name_prefix=prefix,
                create_directories=True,
                worker_type=transfer_manager.THREAD,
                deadline=DEADLINE,
            )

        # 4. create_directories=False preserves NotADirectoryError.
        results = transfer_manager.download_many_to_path(
            shared_bucket,
            ["reports/q1.csv"],
            destination_directory=dest,
            blob_name_prefix=prefix,
            create_directories=False,
            raise_exception=False,
            worker_type=transfer_manager.THREAD,
            deadline=DEADLINE,
        )
        assert len(results) == 1
        assert isinstance(results[0], NotADirectoryError)
        with open(blocker, "rb") as f:
            assert f.read() == b"NOT-A-DIR"


@pytest.mark.skipif(os.name == "nt", reason="POSIX chmod 0300/0100 test")
@pytest.mark.parametrize("simulate_no_o_path", [False, True])
def test_download_many_to_path_non_readable_search_only_dirs(
    shared_bucket, file_data, blobs_to_delete, simulate_no_o_path
):
    from unittest import mock

    from google.cloud.storage import _path_containment as pc

    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("root bypasses chmod 0300/0100")

    blob_names = ["file.txt", "mid/leaf/nested.txt"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    with open(file_data["simple"]["path"], "rb") as sf:
        expected_bytes = sf.read()

    has_o_path = hasattr(os, "O_PATH") and not simulate_no_o_path
    o_path_bit = getattr(os, "O_PATH", 0)
    dir_flags = pc._DIR_FLAGS & ~o_path_bit if simulate_no_o_path else pc._DIR_FLAGS

    with (
        mock.patch.object(pc, "_DIR_FLAGS", dir_flags),
        tempfile.TemporaryDirectory() as root_tmp,
    ):
        # 1. Root with mode 0300 (-wx------).
        root_0300 = os.path.join(root_tmp, "root_0300")
        os.makedirs(root_0300)
        os.chmod(root_0300, 0o300)
        try:
            if has_o_path:
                for create_dirs in (True, False):
                    results = transfer_manager.download_many_to_path(
                        shared_bucket,
                        ["file.txt"],
                        destination_directory=root_0300,
                        blob_name_prefix=prefix,
                        create_directories=create_dirs,
                        raise_exception=False,
                        worker_type=transfer_manager.THREAD,
                        deadline=DEADLINE,
                    )
                    assert results == [None]
                    with open(os.path.join(root_0300, "file.txt"), "rb") as f:
                        assert f.read() == expected_bytes
            else:
                with (
                    mock.patch.object(
                        pc,
                        "_walk_fallback",
                        side_effect=AssertionError("must not downgrade"),
                    ),
                    mock.patch.object(
                        pc,
                        "_open_for_write_fallback",
                        side_effect=AssertionError("must not downgrade"),
                    ),
                ):
                    with pytest.raises(PermissionError):
                        transfer_manager.download_many_to_path(
                            shared_bucket,
                            ["file.txt"],
                            destination_directory=root_0300,
                            blob_name_prefix=prefix,
                            create_directories=True,
                            raise_exception=False,
                            worker_type=transfer_manager.THREAD,
                            deadline=DEADLINE,
                        )
                    results = transfer_manager.download_many_to_path(
                        shared_bucket,
                        ["file.txt"],
                        destination_directory=root_0300,
                        blob_name_prefix=prefix,
                        create_directories=False,
                        raise_exception=False,
                        worker_type=transfer_manager.THREAD,
                        deadline=DEADLINE,
                    )
                    assert len(results) == 1
                    assert isinstance(results[0], PermissionError)
        finally:
            os.chmod(root_0300, 0o700)

        # 2. Intermediate dir with mode 0100 (--x------) and writable leaf (0700).
        root_0100 = os.path.join(root_tmp, "root_0100")
        mid = os.path.join(root_0100, "mid")
        leaf = os.path.join(mid, "leaf")
        os.makedirs(leaf)
        os.chmod(mid, 0o100)
        try:
            if has_o_path:
                for create_dirs in (True, False):
                    results = transfer_manager.download_many_to_path(
                        shared_bucket,
                        ["mid/leaf/nested.txt"],
                        destination_directory=root_0100,
                        blob_name_prefix=prefix,
                        create_directories=create_dirs,
                        raise_exception=False,
                        worker_type=transfer_manager.THREAD,
                        deadline=DEADLINE,
                    )
                    assert results == [None]
                    with open(os.path.join(leaf, "nested.txt"), "rb") as f:
                        assert f.read() == expected_bytes
            else:
                with (
                    mock.patch.object(
                        pc,
                        "_walk_fallback",
                        side_effect=AssertionError("must not downgrade"),
                    ),
                    mock.patch.object(
                        pc,
                        "_open_for_write_fallback",
                        side_effect=AssertionError("must not downgrade"),
                    ),
                ):
                    with pytest.raises(PermissionError):
                        transfer_manager.download_many_to_path(
                            shared_bucket,
                            ["mid/leaf/nested.txt"],
                            destination_directory=root_0100,
                            blob_name_prefix=prefix,
                            create_directories=True,
                            raise_exception=False,
                            worker_type=transfer_manager.THREAD,
                            deadline=DEADLINE,
                        )
                    results = transfer_manager.download_many_to_path(
                        shared_bucket,
                        ["mid/leaf/nested.txt"],
                        destination_directory=root_0100,
                        blob_name_prefix=prefix,
                        create_directories=False,
                        raise_exception=False,
                        worker_type=transfer_manager.THREAD,
                        deadline=DEADLINE,
                    )
                    assert len(results) == 1
                    assert isinstance(results[0], PermissionError)
        finally:
            os.chmod(mid, 0o700)


@pytest.mark.parametrize(
    "worker_type", [transfer_manager.THREAD, transfer_manager.PROCESS]
)
def test_download_many_to_path_toctou_warns_even_when_sibling_raises(
    shared_bucket, file_data, blobs_to_delete, worker_type
):
    """Case C14 (go/py-sdk-tt-cases): worker symlink skip warns even when a sibling raises."""
    import shutil
    import warnings
    from unittest import mock

    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, ["sub/evil.txt"]
    )
    # Put failing sibling first to exercise first_failed_future deferral.
    blob_names = ["missing.txt", "sub/evil.txt"]

    with tempfile.TemporaryDirectory() as root_tmp:
        dest = os.path.join(root_tmp, "dest")
        outside = os.path.join(root_tmp, "outside")
        os.makedirs(dest)
        os.makedirs(outside)
        victim = os.path.join(outside, "evil.txt")
        with open(victim, "wb") as f:
            f.write(b"ORIGINAL-OUTSIDE")

        sub = os.path.join(dest, "sub")
        real_download_many = transfer_manager.download_many

        def swap_subdir_before_workers(blob_file_pairs, *args, **kwargs):
            if os.path.isdir(sub):
                shutil.rmtree(sub)
            _create_dir_link(outside, sub)
            return real_download_many(blob_file_pairs, *args, **kwargs)

        try:
            with (
                mock.patch.object(
                    transfer_manager,
                    "download_many",
                    side_effect=swap_subdir_before_workers,
                ),
                warnings.catch_warnings(record=True) as w,
                pytest.raises(exceptions.NotFound),
            ):
                warnings.simplefilter("always")
                transfer_manager.download_many_to_path(
                    shared_bucket,
                    blob_names,
                    destination_directory=dest,
                    blob_name_prefix=prefix,
                    create_directories=True,
                    raise_exception=True,
                    worker_type=worker_type,
                    deadline=DEADLINE,
                )

            assert any("will **NOT** be downloaded" in str(item.message) for item in w)
            with open(victim, "rb") as f:
                assert f.read() == b"ORIGINAL-OUTSIDE"
        finally:
            _remove_dir_link(sub)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="POSIX FIFOs only")
@pytest.mark.parametrize(
    "worker_type", [transfer_manager.THREAD, transfer_manager.PROCESS]
)
def test_download_many_to_path_toctou_fifo(
    shared_bucket, file_data, blobs_to_delete, worker_type
):
    """Case C09 (go/py-sdk-tt-cases): FIFO at leaf does not block and emits parent UserWarning."""
    import threading
    import warnings

    blob_names = ["pipe.txt", "good.txt"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    with open(file_data["simple"]["path"], "rb") as sf:
        expected_bytes = sf.read()

    with tempfile.TemporaryDirectory() as dest:
        fifo_path = os.path.join(dest, "pipe.txt")
        os.mkfifo(fifo_path)
        outcome = {}

        def _run():
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always")
                outcome["results"] = transfer_manager.download_many_to_path(
                    shared_bucket,
                    blob_names,
                    destination_directory=dest,
                    blob_name_prefix=prefix,
                    raise_exception=True,
                    worker_type=worker_type,
                    deadline=DEADLINE,
                )
                outcome["warnings"] = w

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        t.join(timeout=DEADLINE)
        if t.is_alive():
            try:
                unblock_fd = os.open(fifo_path, os.O_RDONLY | os.O_NONBLOCK)
                os.close(unblock_fd)
            except OSError:
                pass
            t.join(timeout=2.0)
            pytest.fail("download_many_to_path blocked on FIFO")

        results = outcome["results"]
        w = outcome["warnings"]
        assert len(results) == 2
        assert isinstance(results[0], UserWarning)
        assert "will **NOT** be downloaded" in str(results[0])
        assert results[1] is None
        assert any("will **NOT** be downloaded" in str(item.message) for item in w)
        with open(os.path.join(dest, "good.txt"), "rb") as f:
            assert f.read() == expected_bytes


def test_download_many_to_path_symlinked_destination_root_and_ancestor(
    shared_bucket, file_data, blobs_to_delete
):
    """Case C16 (go/py-sdk-tt-cases): links at or above destination_directory succeed."""
    blob_names = ["sub/a.txt", "sub/b.txt"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    with open(file_data["simple"]["path"], "rb") as sf:
        expected_bytes = sf.read()

    with tempfile.TemporaryDirectory() as root_tmp:
        real_parent = os.path.join(root_tmp, "real_parent")
        real_dest = os.path.join(real_parent, "dest")
        os.makedirs(real_dest)

        link_dest = os.path.join(root_tmp, "link_dest")
        link_parent = os.path.join(root_tmp, "link_parent")
        _create_dir_link(real_dest, link_dest)
        _create_dir_link(real_parent, link_parent)

        try:
            # 1. destination_directory itself is a directory symlink/junction.
            res1 = transfer_manager.download_many_to_path(
                shared_bucket,
                ["sub/a.txt"],
                destination_directory=link_dest,
                blob_name_prefix=prefix,
                create_directories=True,
                raise_exception=True,
                worker_type=transfer_manager.THREAD,
                deadline=DEADLINE,
            )
            assert res1 == [None]
            with open(os.path.join(real_dest, "sub", "a.txt"), "rb") as f:
                assert f.read() == expected_bytes

            # 2. destination_directory sits beneath a symlinked/junctioned ancestor.
            res2 = transfer_manager.download_many_to_path(
                shared_bucket,
                ["sub/b.txt"],
                destination_directory=os.path.join(link_parent, "dest"),
                blob_name_prefix=prefix,
                create_directories=True,
                raise_exception=True,
                worker_type=transfer_manager.PROCESS,
                deadline=DEADLINE,
            )
            assert res2 == [None]
            with open(os.path.join(real_dest, "sub", "b.txt"), "rb") as f:
                assert f.read() == expected_bytes
        finally:
            _remove_dir_link(link_dest)
            _remove_dir_link(link_parent)


def test_download_many_to_path_hard_link_leaf_treated_as_regular_file(
    shared_bucket, file_data, blobs_to_delete
):
    """Hard links at the destination leaf download normally as regular files (go/py-sdk-tt-cases)."""
    blob_names = ["hardlink.txt"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    with open(file_data["simple"]["path"], "rb") as sf:
        expected_bytes = sf.read()

    with tempfile.TemporaryDirectory() as root_tmp:
        dest = os.path.join(root_tmp, "dest")
        other = os.path.join(root_tmp, "other")
        os.makedirs(dest)
        os.makedirs(other)

        orig = os.path.join(other, "linked_target.txt")
        with open(orig, "wb") as f:
            f.write(b"OLD-HARDLINK")
        leaf = os.path.join(dest, "hardlink.txt")
        os.link(orig, leaf)

        results = transfer_manager.download_many_to_path(
            shared_bucket,
            blob_names,
            destination_directory=dest,
            blob_name_prefix=prefix,
            raise_exception=True,
            worker_type=transfer_manager.THREAD,
            deadline=DEADLINE,
        )
        assert results == [None]
        with open(leaf, "rb") as f:
            assert f.read() == expected_bytes
        with open(orig, "rb") as f:
            assert f.read() == expected_bytes


def test_download_many_to_path_toctou_root_replaced_rejected(
    shared_bucket, file_data, blobs_to_delete
):
    """Case C08 (go/py-sdk-tt-cases): root swapped with link/junction or another real dir is rejected."""
    import warnings
    from unittest import mock

    blob_names = ["file.txt"]
    prefix = _upload_toctou_fixtures(
        shared_bucket, file_data, blobs_to_delete, blob_names
    )

    with tempfile.TemporaryDirectory() as root_tmp:
        # 1. Root replaced with a directory symlink (POSIX) or NTFS junction (Windows).
        dest_link = os.path.join(root_tmp, "dest_link")
        outside = os.path.join(root_tmp, "outside")
        os.makedirs(dest_link)
        os.makedirs(outside)
        victim = os.path.join(outside, "file.txt")
        with open(victim, "wb") as f:
            f.write(b"ORIGINAL-OUTSIDE")

        real_download_many = transfer_manager.download_many

        def swap_root_to_link(blob_file_pairs, *args, **kwargs):
            os.rmdir(dest_link)
            if os.name == "nt":
                import _winapi

                _winapi.CreateJunction(outside, dest_link)
            else:
                os.symlink(outside, dest_link)
            return real_download_many(blob_file_pairs, *args, **kwargs)

        try:
            with (
                mock.patch.object(
                    transfer_manager, "download_many", side_effect=swap_root_to_link
                ),
                warnings.catch_warnings(record=True) as w1,
            ):
                warnings.simplefilter("always")
                res1 = transfer_manager.download_many_to_path(
                    shared_bucket,
                    blob_names,
                    destination_directory=dest_link,
                    blob_name_prefix=prefix,
                    create_directories=False,
                    raise_exception=True,
                    worker_type=transfer_manager.THREAD,
                    deadline=DEADLINE,
                )

            assert len(res1) == 1
            assert isinstance(res1[0], UserWarning)
            res1_msg = str(res1[0]).lower()
            assert "will **not** be downloaded" in res1_msg
            assert any(
                tok in res1_msg
                for tok in ("symbolic link", "reparse", "replaced", "escapes")
            )
            assert any("will **NOT** be downloaded" in str(item.message) for item in w1)
            with open(victim, "rb") as f:
                assert f.read() == b"ORIGINAL-OUTSIDE"
        finally:
            _remove_dir_link(dest_link)

        # 2. Root replaced with another real directory (inode / file-index mismatch).
        dest_real = os.path.join(root_tmp, "dest_real")
        dest_old = os.path.join(root_tmp, "dest_old")
        other_real = os.path.join(root_tmp, "other_real")
        os.makedirs(dest_real)
        os.makedirs(other_real)

        def swap_root_to_other_real(blob_file_pairs, *args, **kwargs):
            os.rename(dest_real, dest_old)
            os.rename(other_real, dest_real)
            return real_download_many(blob_file_pairs, *args, **kwargs)

        with (
            mock.patch.object(
                transfer_manager, "download_many", side_effect=swap_root_to_other_real
            ),
            warnings.catch_warnings(record=True) as w2,
        ):
            warnings.simplefilter("always")
            res2 = transfer_manager.download_many_to_path(
                shared_bucket,
                blob_names,
                destination_directory=dest_real,
                blob_name_prefix=prefix,
                create_directories=False,
                raise_exception=True,
                worker_type=transfer_manager.THREAD,
                deadline=DEADLINE,
            )

        assert len(res2) == 1
        assert isinstance(res2[0], UserWarning)
        res2_msg = str(res2[0]).lower()
        assert "will **not** be downloaded" in res2_msg
        assert "replaced" in res2_msg
        assert any("will **NOT** be downloaded" in str(item.message) for item in w2)
        assert not os.path.exists(os.path.join(dest_real, "file.txt"))
