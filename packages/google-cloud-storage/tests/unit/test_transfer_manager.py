# Copyright 2022 Google LLC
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

import concurrent.futures
import gc
import os
import pickle
import tempfile
import threading
import time
import uuid
import warnings

import mock
import pytest
from google.api_core import exceptions
from google.auth.credentials import AnonymousCredentials

from google.cloud.storage import Blob, Client, transfer_manager
from google.cloud.storage.exceptions import DataCorruption
from google.cloud.storage.retry import DEFAULT_RETRY

BLOB_TOKEN_STRING = "blob token"
FAKE_CONTENT_TYPE = "text/fake"
UPLOAD_KWARGS = {"content-type": FAKE_CONTENT_TYPE}
FAKE_RESULT = "nothing to see here"
FAKE_ENCODING = "fake_gzip"
DOWNLOAD_KWARGS = {"accept-encoding": FAKE_ENCODING}
CHUNK_SIZE = 8
HOSTNAME = "https://example.com"
URL = "https://example.com/bucket/blob"
USER_AGENT = "agent"
EXPECTED_UPLOAD_KWARGS = {
    "command": "tm.upload_many",
    **UPLOAD_KWARGS,
}
EXPECTED_DOWNLOAD_KWARGS = {
    "command": "tm.download_many",
    **DOWNLOAD_KWARGS,
}


# Used in subprocesses only, so excluded from coverage
def _validate_blob_token_in_subprocess(
    maybe_pickled_blob, method_name, path_or_file, **kwargs
):  # pragma: NO COVER
    assert pickle.loads(maybe_pickled_blob) == BLOB_TOKEN_STRING
    assert "filename" in method_name
    assert path_or_file.startswith("file")
    assert kwargs == EXPECTED_UPLOAD_KWARGS or kwargs == EXPECTED_DOWNLOAD_KWARGS
    return FAKE_RESULT


def test_upload_many_with_filenames():
    FILE_BLOB_PAIRS = [
        ("file_a.txt", mock.Mock(spec=Blob)),
        ("file_b.txt", mock.Mock(spec=Blob)),
    ]
    expected_upload_kwargs = EXPECTED_UPLOAD_KWARGS.copy()
    expected_upload_kwargs["if_generation_match"] = 0

    for _, blob_mock in FILE_BLOB_PAIRS:
        blob_mock._handle_filename_and_upload.return_value = FAKE_RESULT

    results = transfer_manager.upload_many(
        FILE_BLOB_PAIRS,
        skip_if_exists=True,
        upload_kwargs=UPLOAD_KWARGS,
        worker_type=transfer_manager.THREAD,
    )
    for filename, mock_blob in FILE_BLOB_PAIRS:
        mock_blob._handle_filename_and_upload.assert_any_call(
            filename, **expected_upload_kwargs
        )
    for result in results:
        assert result == FAKE_RESULT


def test_upload_many_with_file_objs():
    FILE_BLOB_PAIRS = [
        (tempfile.TemporaryFile(), mock.Mock(spec=Blob)),
        (tempfile.TemporaryFile(), mock.Mock(spec=Blob)),
    ]
    expected_upload_kwargs = EXPECTED_UPLOAD_KWARGS.copy()
    expected_upload_kwargs["if_generation_match"] = 0

    for _, blob_mock in FILE_BLOB_PAIRS:
        blob_mock._prep_and_do_upload.return_value = FAKE_RESULT

    results = transfer_manager.upload_many(
        FILE_BLOB_PAIRS,
        skip_if_exists=True,
        upload_kwargs=UPLOAD_KWARGS,
        worker_type=transfer_manager.THREAD,
    )
    for file, mock_blob in FILE_BLOB_PAIRS:
        mock_blob._prep_and_do_upload.assert_any_call(file, **expected_upload_kwargs)
    for result in results:
        assert result == FAKE_RESULT


def test_upload_many_passes_concurrency_options():
    FILE_BLOB_PAIRS = [
        (tempfile.TemporaryFile(), mock.Mock(spec=Blob)),
        (tempfile.TemporaryFile(), mock.Mock(spec=Blob)),
    ]
    MAX_WORKERS = 7
    DEADLINE = 10
    with (
        mock.patch("concurrent.futures.ThreadPoolExecutor") as pool_patch,
        mock.patch("concurrent.futures.wait") as wait_patch,
    ):
        transfer_manager.upload_many(
            FILE_BLOB_PAIRS,
            deadline=DEADLINE,
            worker_type=transfer_manager.THREAD,
            max_workers=MAX_WORKERS,
        )
        pool_patch.assert_called_with(max_workers=MAX_WORKERS)
        wait_patch.assert_called_with(mock.ANY, timeout=DEADLINE, return_when=mock.ANY)


def test_threads_deprecation_with_upload():
    FILE_BLOB_PAIRS = [
        (tempfile.TemporaryFile(), mock.Mock(spec=Blob)),
        (tempfile.TemporaryFile(), mock.Mock(spec=Blob)),
    ]
    MAX_WORKERS = 7
    DEADLINE = 10
    with (
        mock.patch("concurrent.futures.ThreadPoolExecutor") as pool_patch,
        mock.patch("concurrent.futures.wait") as wait_patch,
    ):
        with pytest.warns():
            transfer_manager.upload_many(
                FILE_BLOB_PAIRS, deadline=DEADLINE, threads=MAX_WORKERS
            )
        pool_patch.assert_called_with(max_workers=MAX_WORKERS)
        wait_patch.assert_called_with(mock.ANY, timeout=DEADLINE, return_when=mock.ANY)


def test_threads_deprecation_conflict_with_upload():
    FILE_BLOB_PAIRS = [
        (tempfile.TemporaryFile(), mock.Mock(spec=Blob)),
        (tempfile.TemporaryFile(), mock.Mock(spec=Blob)),
    ]
    MAX_WORKERS = 7
    DEADLINE = 10
    with pytest.raises(ValueError):
        transfer_manager.upload_many(
            FILE_BLOB_PAIRS,
            deadline=DEADLINE,
            threads=5,
            worker_type=transfer_manager.THREAD,
            max_workers=MAX_WORKERS,
        )


def test_upload_many_suppresses_exceptions():
    FILE_BLOB_PAIRS = [
        ("file_a.txt", mock.Mock(spec=Blob)),
        ("file_b.txt", mock.Mock(spec=Blob)),
    ]
    for _, mock_blob in FILE_BLOB_PAIRS:
        mock_blob._handle_filename_and_upload.side_effect = ConnectionError()

    results = transfer_manager.upload_many(
        FILE_BLOB_PAIRS, worker_type=transfer_manager.THREAD
    )
    for result in results:
        assert isinstance(result, ConnectionError)


def test_upload_many_raises_exceptions():
    FILE_BLOB_PAIRS = [
        ("file_a.txt", mock.Mock(spec=Blob)),
        ("file_b.txt", mock.Mock(spec=Blob)),
    ]
    for _, mock_blob in FILE_BLOB_PAIRS:
        mock_blob._handle_filename_and_upload.side_effect = ConnectionError()

    with pytest.raises(ConnectionError):
        transfer_manager.upload_many(
            FILE_BLOB_PAIRS, raise_exception=True, worker_type=transfer_manager.THREAD
        )


def test_upload_many_suppresses_412_with_skip_if_exists():
    FILE_BLOB_PAIRS = [
        ("file_a.txt", mock.Mock(spec=Blob)),
        ("file_b.txt", mock.Mock(spec=Blob)),
    ]
    for _, mock_blob in FILE_BLOB_PAIRS:
        mock_blob._handle_filename_and_upload.side_effect = (
            exceptions.PreconditionFailed("412")
        )
    results = transfer_manager.upload_many(
        FILE_BLOB_PAIRS,
        skip_if_exists=True,
        raise_exception=True,
        worker_type=transfer_manager.THREAD,
    )
    for result in results:
        assert isinstance(result, exceptions.PreconditionFailed)


def test_upload_many_with_processes():
    # Mocks are not pickleable, so we send token strings over the wire.
    FILE_BLOB_PAIRS = [
        ("file_a.txt", BLOB_TOKEN_STRING),
        ("file_b.txt", BLOB_TOKEN_STRING),
    ]

    with mock.patch(
        "google.cloud.storage.transfer_manager._call_method_on_maybe_pickled_blob",
        new=_validate_blob_token_in_subprocess,
    ):
        results = transfer_manager.upload_many(
            FILE_BLOB_PAIRS,
            upload_kwargs=UPLOAD_KWARGS,
            worker_type=transfer_manager.PROCESS,
            raise_exception=True,
        )
    for result in results:
        assert result == FAKE_RESULT


def test_upload_many_with_processes_rejects_file_obj():
    # Mocks are not pickleable, so we send token strings over the wire.
    FILE_BLOB_PAIRS = [
        ("file_a.txt", BLOB_TOKEN_STRING),
        (tempfile.TemporaryFile(), BLOB_TOKEN_STRING),
    ]

    with mock.patch(
        "google.cloud.storage.transfer_manager._call_method_on_maybe_pickled_blob",
        new=_validate_blob_token_in_subprocess,
    ):
        with pytest.raises(ValueError):
            transfer_manager.upload_many(
                FILE_BLOB_PAIRS,
                upload_kwargs=UPLOAD_KWARGS,
                worker_type=transfer_manager.PROCESS,
            )


def test_download_many_with_filenames():
    BLOB_FILE_PAIRS = [
        (mock.Mock(spec=Blob), "file_a.txt"),
        (mock.Mock(spec=Blob), "file_b.txt"),
    ]

    for blob_mock, _ in BLOB_FILE_PAIRS:
        blob_mock._handle_filename_and_download.return_value = FAKE_RESULT

    results = transfer_manager.download_many(
        BLOB_FILE_PAIRS,
        download_kwargs=DOWNLOAD_KWARGS,
        worker_type=transfer_manager.THREAD,
    )
    for mock_blob, file in BLOB_FILE_PAIRS:
        mock_blob._handle_filename_and_download.assert_any_call(
            file, **EXPECTED_DOWNLOAD_KWARGS
        )
    for result in results:
        assert result == FAKE_RESULT


def test_download_many_with_skip_if_exists():
    with tempfile.NamedTemporaryFile() as tf:
        BLOB_FILE_PAIRS = [
            (mock.Mock(spec=Blob), "file_a.txt"),
            (mock.Mock(spec=Blob), tf.name),
        ]

        for blob_mock, _ in BLOB_FILE_PAIRS:
            blob_mock._handle_filename_and_download.return_value = FAKE_RESULT

        results = transfer_manager.download_many(
            BLOB_FILE_PAIRS,
            download_kwargs=DOWNLOAD_KWARGS,
            worker_type=transfer_manager.THREAD,
            skip_if_exists=True,
        )
        mock_blob, file = BLOB_FILE_PAIRS[0]
        mock_blob._handle_filename_and_download.assert_any_call(
            file, **EXPECTED_DOWNLOAD_KWARGS
        )
        mock_blob, _ = BLOB_FILE_PAIRS[1]
        mock_blob._handle_filename_and_download.assert_not_called()
        for result in results:
            assert result == FAKE_RESULT


def test_download_many_with_file_objs():
    BLOB_FILE_PAIRS = [
        (mock.Mock(spec=Blob), tempfile.TemporaryFile()),
        (mock.Mock(spec=Blob), tempfile.TemporaryFile()),
    ]

    for blob_mock, _ in BLOB_FILE_PAIRS:
        blob_mock._prep_and_do_download.return_value = FAKE_RESULT

    results = transfer_manager.download_many(
        BLOB_FILE_PAIRS,
        download_kwargs=DOWNLOAD_KWARGS,
        worker_type=transfer_manager.THREAD,
    )
    for mock_blob, file in BLOB_FILE_PAIRS:
        mock_blob._prep_and_do_download.assert_any_call(file, **DOWNLOAD_KWARGS)
    for result in results:
        assert result == FAKE_RESULT


def test_download_many_passes_concurrency_options():
    BLOB_FILE_PAIRS = [
        (mock.Mock(spec=Blob), tempfile.TemporaryFile()),
        (mock.Mock(spec=Blob), tempfile.TemporaryFile()),
    ]
    MAX_WORKERS = 7
    DEADLINE = 10
    with (
        mock.patch("concurrent.futures.ThreadPoolExecutor") as pool_patch,
        mock.patch("concurrent.futures.wait") as wait_patch,
    ):
        transfer_manager.download_many(
            BLOB_FILE_PAIRS,
            deadline=DEADLINE,
            worker_type=transfer_manager.THREAD,
            max_workers=MAX_WORKERS,
        )
        pool_patch.assert_called_with(max_workers=MAX_WORKERS)
        wait_patch.assert_called_with(mock.ANY, timeout=DEADLINE, return_when=mock.ANY)


def test_download_many_suppresses_exceptions():
    BLOB_FILE_PAIRS = [
        (mock.Mock(spec=Blob), "file_a.txt"),
        (mock.Mock(spec=Blob), "file_b.txt"),
    ]
    for mock_blob, _ in BLOB_FILE_PAIRS:
        mock_blob._handle_filename_and_download.side_effect = ConnectionError()

    results = transfer_manager.download_many(
        BLOB_FILE_PAIRS, worker_type=transfer_manager.THREAD
    )
    for result in results:
        assert isinstance(result, ConnectionError)


def test_download_many_raises_exceptions():
    BLOB_FILE_PAIRS = [
        (mock.Mock(spec=Blob), "file_a.txt"),
        (mock.Mock(spec=Blob), "file_b.txt"),
    ]
    for mock_blob, _ in BLOB_FILE_PAIRS:
        mock_blob._handle_filename_and_download.side_effect = ConnectionError()

    with pytest.raises(ConnectionError):
        transfer_manager.download_many(
            BLOB_FILE_PAIRS, raise_exception=True, worker_type=transfer_manager.THREAD
        )


def test_download_many_with_processes():
    # Mocks are not pickleable, so we send token strings over the wire.
    BLOB_FILE_PAIRS = [
        (BLOB_TOKEN_STRING, "file_a.txt"),
        (BLOB_TOKEN_STRING, "file_b.txt"),
    ]

    with mock.patch(
        "google.cloud.storage.transfer_manager._call_method_on_maybe_pickled_blob",
        new=_validate_blob_token_in_subprocess,
    ):
        results = transfer_manager.download_many(
            BLOB_FILE_PAIRS,
            download_kwargs=DOWNLOAD_KWARGS,
            worker_type=transfer_manager.PROCESS,
        )
    for result in results:
        assert result == FAKE_RESULT


def test_download_many_with_processes_rejects_file_obj():
    # Mocks are not pickleable, so we send token strings over the wire.
    BLOB_FILE_PAIRS = [
        (BLOB_TOKEN_STRING, "file_a.txt"),
        (BLOB_TOKEN_STRING, tempfile.TemporaryFile()),
    ]

    with mock.patch(
        "google.cloud.storage.transfer_manager._call_method_on_maybe_pickled_blob",
        new=_validate_blob_token_in_subprocess,
    ):
        with pytest.raises(ValueError):
            transfer_manager.download_many(
                BLOB_FILE_PAIRS,
                download_kwargs=DOWNLOAD_KWARGS,
                worker_type=transfer_manager.PROCESS,
            )


def test_upload_many_from_filenames():
    bucket = mock.Mock()

    FILENAMES = ["file_a.txt", "file_b.txt"]
    ROOT = "mypath/"
    PREFIX = "myprefix/"
    KEY_NAME = "keyname"
    BLOB_CONSTRUCTOR_KWARGS = {"kms_key_name": KEY_NAME}
    UPLOAD_KWARGS = {"content-type": "text/fake"}
    MAX_WORKERS = 7
    DEADLINE = 10
    WORKER_TYPE = transfer_manager.THREAD

    EXPECTED_FILE_BLOB_PAIRS = [
        (os.path.join(ROOT, filename), mock.ANY) for filename in FILENAMES
    ]

    with mock.patch(
        "google.cloud.storage.transfer_manager.upload_many"
    ) as mock_upload_many:
        transfer_manager.upload_many_from_filenames(
            bucket,
            FILENAMES,
            source_directory=ROOT,
            blob_name_prefix=PREFIX,
            skip_if_exists=True,
            blob_constructor_kwargs=BLOB_CONSTRUCTOR_KWARGS,
            upload_kwargs=UPLOAD_KWARGS,
            deadline=DEADLINE,
            raise_exception=True,
            worker_type=WORKER_TYPE,
            max_workers=MAX_WORKERS,
        )

    mock_upload_many.assert_called_once_with(
        EXPECTED_FILE_BLOB_PAIRS,
        skip_if_exists=True,
        upload_kwargs=UPLOAD_KWARGS,
        deadline=DEADLINE,
        raise_exception=True,
        worker_type=WORKER_TYPE,
        max_workers=MAX_WORKERS,
    )
    bucket.blob.assert_any_call(PREFIX + FILENAMES[0], **BLOB_CONSTRUCTOR_KWARGS)
    bucket.blob.assert_any_call(PREFIX + FILENAMES[1], **BLOB_CONSTRUCTOR_KWARGS)


def test_upload_many_from_filenames_minimal_args():
    bucket = mock.Mock()

    FILENAMES = ["file_a.txt", "file_b.txt"]

    EXPECTED_FILE_BLOB_PAIRS = [(filename, mock.ANY) for filename in FILENAMES]

    with mock.patch(
        "google.cloud.storage.transfer_manager.upload_many"
    ) as mock_upload_many:
        transfer_manager.upload_many_from_filenames(
            bucket,
            FILENAMES,
        )

    mock_upload_many.assert_called_once_with(
        EXPECTED_FILE_BLOB_PAIRS,
        skip_if_exists=False,
        upload_kwargs=None,
        deadline=None,
        raise_exception=False,
        worker_type=transfer_manager.PROCESS,
        max_workers=8,
    )
    bucket.blob.assert_any_call(FILENAMES[0])
    bucket.blob.assert_any_call(FILENAMES[1])


def test_upload_many_from_filenames_additional_properties():
    bucket = mock.Mock()
    blob = mock.Mock()
    bucket_blob = mock.Mock(return_value=blob)
    blob.cache_control = None
    bucket.blob = bucket_blob

    FILENAME = "file_a.txt"
    ADDITIONAL_BLOB_ATTRIBUTES = {"cache_control": "no-cache"}
    EXPECTED_FILE_BLOB_PAIRS = [(FILENAME, mock.ANY)]

    with mock.patch(
        "google.cloud.storage.transfer_manager.upload_many"
    ) as mock_upload_many:
        transfer_manager.upload_many_from_filenames(
            bucket, [FILENAME], additional_blob_attributes=ADDITIONAL_BLOB_ATTRIBUTES
        )

    mock_upload_many.assert_called_once_with(
        EXPECTED_FILE_BLOB_PAIRS,
        skip_if_exists=False,
        upload_kwargs=None,
        deadline=None,
        raise_exception=False,
        worker_type=transfer_manager.PROCESS,
        max_workers=8,
    )

    for attrib, value in ADDITIONAL_BLOB_ATTRIBUTES.items():
        assert getattr(blob, attrib) == value


def test__resolve_path_raises_invalid_path_error_on_windows():
    from google.cloud.storage.transfer_manager import InvalidPathError, _resolve_path

    with mock.patch("os.name", "nt"):
        with pytest.raises(InvalidPathError) as exc_info:
            _resolve_path("C:\\target", "C:\\target\\file.txt")
        assert "cannot be downloaded into" in str(exc_info.value)

    # Test that it DOES NOT raise on non-windows
    with mock.patch("os.name", "posix"):
        # Should not raise
        _resolve_path("/target", "C:\\target\\file.txt")


def test_download_many_to_path_raises_invalid_path_error():
    bucket = mock.Mock()

    BLOBNAMES = ["C:\\target\\file.txt"]
    PATH_ROOT = "mypath/"
    BLOB_NAME_PREFIX = "myprefix/"
    DOWNLOAD_KWARGS = {"accept-encoding": "fake-gzip"}
    MAX_WORKERS = 7
    DEADLINE = 10
    WORKER_TYPE = transfer_manager.THREAD

    with mock.patch("os.name", "nt"):
        import warnings

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            results = transfer_manager.download_many_to_path(
                bucket,
                BLOBNAMES,
                destination_directory=PATH_ROOT,
                blob_name_prefix=BLOB_NAME_PREFIX,
                download_kwargs=DOWNLOAD_KWARGS,
                deadline=DEADLINE,
                create_directories=False,
                raise_exception=True,
                max_workers=MAX_WORKERS,
                worker_type=WORKER_TYPE,
                skip_if_exists=True,
            )

    invalid_path_warnings = [
        warning
        for warning in w
        if str(warning.message).startswith("The blob ")
        and "will **NOT** be downloaded" in str(warning.message)
    ]

    assert len(invalid_path_warnings) == 1, (
        f"Expected 1 invalid path warning, found {len(invalid_path_warnings)}. All warnings: {[str(warning.message) for warning in w]}"
    )

    assert len(results) == 1
    assert isinstance(results[0], UserWarning)


def test_download_many_to_path():
    bucket = mock.Mock()

    BLOBNAMES = ["file_a.txt", "file_b.txt", "dir_a/file_c.txt"]
    PATH_ROOT = "mypath/"
    BLOB_NAME_PREFIX = "myprefix/"
    DOWNLOAD_KWARGS = {"accept-encoding": "fake-gzip"}
    MAX_WORKERS = 7
    DEADLINE = 10
    WORKER_TYPE = transfer_manager.THREAD

    EXPECTED_BLOB_FILE_PAIRS = [
        (mock.ANY, os.path.join(os.getcwd(), PATH_ROOT, blobname))
        for blobname in BLOBNAMES
    ]

    with mock.patch(
        "google.cloud.storage.transfer_manager.download_many",
        return_value=[FAKE_RESULT] * len(BLOBNAMES),
    ) as mock_download_many:
        results = transfer_manager.download_many_to_path(
            bucket,
            BLOBNAMES,
            destination_directory=PATH_ROOT,
            blob_name_prefix=BLOB_NAME_PREFIX,
            download_kwargs=DOWNLOAD_KWARGS,
            deadline=DEADLINE,
            create_directories=False,
            raise_exception=True,
            max_workers=MAX_WORKERS,
            worker_type=WORKER_TYPE,
            skip_if_exists=True,
        )

    mock_download_many.assert_called_once_with(
        EXPECTED_BLOB_FILE_PAIRS,
        download_kwargs=DOWNLOAD_KWARGS,
        deadline=DEADLINE,
        raise_exception=True,
        max_workers=MAX_WORKERS,
        worker_type=WORKER_TYPE,
        skip_if_exists=False,
    )
    assert results == [FAKE_RESULT] * len(BLOBNAMES)
    for blobname in BLOBNAMES:
        bucket.blob.assert_any_call(BLOB_NAME_PREFIX + blobname)


def test_download_many_to_path_with_skip_if_exists():
    bucket = mock.Mock()

    BLOBNAMES = ["file_a.txt", "file_b.txt", "dir_a/file_c.txt"]
    PATH_ROOT = "mypath/"
    BLOB_NAME_PREFIX = "myprefix/"
    DOWNLOAD_KWARGS = {"accept-encoding": "fake-gzip"}
    MAX_WORKERS = 7
    DEADLINE = 10
    WORKER_TYPE = transfer_manager.THREAD

    from google.cloud.storage.transfer_manager import _resolve_path

    existing_file = str(_resolve_path(PATH_ROOT, "file_a.txt"))

    def isfile_side_effect(path):
        return path == existing_file

    EXPECTED_BLOB_FILE_PAIRS = [
        (mock.ANY, str(_resolve_path(PATH_ROOT, "file_b.txt"))),
        (mock.ANY, str(_resolve_path(PATH_ROOT, "dir_a/file_c.txt"))),
    ]

    with mock.patch("os.path.isfile", side_effect=isfile_side_effect):
        with mock.patch(
            "google.cloud.storage.transfer_manager.download_many",
            return_value=[FAKE_RESULT, FAKE_RESULT],
        ) as mock_download_many:
            results = transfer_manager.download_many_to_path(
                bucket,
                BLOBNAMES,
                destination_directory=PATH_ROOT,
                blob_name_prefix=BLOB_NAME_PREFIX,
                download_kwargs=DOWNLOAD_KWARGS,
                deadline=DEADLINE,
                create_directories=False,
                raise_exception=True,
                max_workers=MAX_WORKERS,
                worker_type=WORKER_TYPE,
                skip_if_exists=True,
            )

    mock_download_many.assert_called_once_with(
        EXPECTED_BLOB_FILE_PAIRS,
        download_kwargs=DOWNLOAD_KWARGS,
        deadline=DEADLINE,
        raise_exception=True,
        max_workers=MAX_WORKERS,
        worker_type=WORKER_TYPE,
        skip_if_exists=False,
    )

    assert len(results) == 3
    assert isinstance(results[0], UserWarning)
    assert (
        str(results[0])
        == "The blob file_a.txt is skipped because destination file already exists"
    )
    assert results[1] == FAKE_RESULT
    assert results[2] == FAKE_RESULT


@pytest.mark.parametrize(
    "blobname",
    [
        "../../local/target",
        "../mypath",
        "../escape.txt",
        "go/four/levels/deep/../../../../../somefile1",
        "go/four/levels/deep/../some_dir/../../../../../invalid/path1",
    ],
)
def test_download_many_to_path_skips_download(blobname):
    bucket = mock.Mock()
    BLOBNAMES = [blobname]

    PATH_ROOT = "mypath/"
    BLOB_NAME_PREFIX = "myprefix/"
    DOWNLOAD_KWARGS = {"accept-encoding": "fake-gzip"}
    MAX_WORKERS = 7
    DEADLINE = 10
    WORKER_TYPE = transfer_manager.THREAD

    import warnings

    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        with mock.patch(
            "google.cloud.storage.transfer_manager.download_many",
            return_value=[],
        ) as mock_download_many:
            results = transfer_manager.download_many_to_path(
                bucket,
                BLOBNAMES,
                destination_directory=PATH_ROOT,
                blob_name_prefix=BLOB_NAME_PREFIX,
                download_kwargs=DOWNLOAD_KWARGS,
                deadline=DEADLINE,
                create_directories=False,
                raise_exception=True,
                max_workers=MAX_WORKERS,
                worker_type=WORKER_TYPE,
                skip_if_exists=True,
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

    mock_download_many.assert_called_once_with(
        [],
        download_kwargs=DOWNLOAD_KWARGS,
        deadline=DEADLINE,
        raise_exception=True,
        max_workers=MAX_WORKERS,
        worker_type=WORKER_TYPE,
        skip_if_exists=False,
    )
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
def test_download_many_to_path_downloads_within_dest_dir(blobname):
    bucket = mock.Mock()
    BLOBNAMES = [blobname]

    PATH_ROOT = "mypath/"
    BLOB_NAME_PREFIX = "myprefix/"
    DOWNLOAD_KWARGS = {"accept-encoding": "fake-gzip"}
    MAX_WORKERS = 7
    DEADLINE = 10
    WORKER_TYPE = transfer_manager.THREAD

    from google.cloud.storage.transfer_manager import _resolve_path

    EXPECTED_BLOB_FILE_PAIRS = [(mock.ANY, str(_resolve_path(PATH_ROOT, blobname)))]

    with mock.patch(
        "google.cloud.storage.transfer_manager.download_many",
        return_value=[FAKE_RESULT],
    ) as mock_download_many:
        results = transfer_manager.download_many_to_path(
            bucket,
            BLOBNAMES,
            destination_directory=PATH_ROOT,
            blob_name_prefix=BLOB_NAME_PREFIX,
            download_kwargs=DOWNLOAD_KWARGS,
            deadline=DEADLINE,
            create_directories=False,
            raise_exception=True,
            max_workers=MAX_WORKERS,
            worker_type=WORKER_TYPE,
            skip_if_exists=True,
        )

    mock_download_many.assert_called_once_with(
        EXPECTED_BLOB_FILE_PAIRS,
        download_kwargs=DOWNLOAD_KWARGS,
        deadline=DEADLINE,
        raise_exception=True,
        max_workers=MAX_WORKERS,
        worker_type=WORKER_TYPE,
        skip_if_exists=False,
    )
    assert results == [FAKE_RESULT]
    bucket.blob.assert_any_call(BLOB_NAME_PREFIX + blobname)


def test_download_many_to_path_creates_directories():
    bucket = mock.Mock()

    with tempfile.TemporaryDirectory() as tempdir:
        DIR_NAME = "dir_a/dir_b"
        BLOBNAMES = [
            "file_a.txt",
            "file_b.txt",
            os.path.join(DIR_NAME, "file_c.txt"),
        ]

        EXPECTED_BLOB_FILE_PAIRS = [
            (mock.ANY, os.path.join(tempdir, blobname)) for blobname in BLOBNAMES
        ]

        with mock.patch(
            "google.cloud.storage.transfer_manager.download_many"
        ) as mock_download_many:
            transfer_manager.download_many_to_path(
                bucket,
                BLOBNAMES,
                destination_directory=tempdir,
                create_directories=True,
                raise_exception=True,
            )

        mock_download_many.assert_called_once_with(
            EXPECTED_BLOB_FILE_PAIRS,
            download_kwargs=None,
            deadline=None,
            raise_exception=True,
            worker_type=transfer_manager.PROCESS,
            max_workers=8,
            skip_if_exists=False,
        )
        for blobname in BLOBNAMES:
            bucket.blob.assert_any_call(blobname)

        assert os.path.isdir(os.path.join(tempdir, DIR_NAME))


def test_download_chunks_concurrently():
    blob_mock = mock.Mock(spec=Blob)
    FILENAME = "file_a.txt"
    MULTIPLE = 4
    blob_mock.size = CHUNK_SIZE * MULTIPLE

    expected_download_kwargs = EXPECTED_DOWNLOAD_KWARGS.copy()
    expected_download_kwargs["command"] = "tm.download_sharded"
    expected_download_kwargs["checksum"] = None

    with mock.patch("google.cloud.storage.transfer_manager.open", mock.mock_open()):
        result = transfer_manager.download_chunks_concurrently(
            blob_mock,
            FILENAME,
            chunk_size=CHUNK_SIZE,
            download_kwargs=DOWNLOAD_KWARGS,
            worker_type=transfer_manager.THREAD,
            crc32c_checksum=False,
        )
    for x in range(MULTIPLE):
        blob_mock._prep_and_do_download.assert_any_call(
            mock.ANY,
            **expected_download_kwargs,
            start=x * CHUNK_SIZE,
            end=((x + 1) * CHUNK_SIZE) - 1,
        )
    assert blob_mock._prep_and_do_download.call_count == 4
    assert result is None


def test_download_chunks_concurrently_with_crc32c():
    blob_mock = mock.Mock(spec=Blob)
    FILENAME = "file_a.txt"
    MULTIPLE = 4
    BLOB_CHUNK = b"abcdefgh"
    BLOB_CONTENTS = BLOB_CHUNK * MULTIPLE
    blob_mock.size = len(BLOB_CONTENTS)
    blob_mock.crc32c = "eOVVVw=="

    def write_to_file(f, *args, **kwargs):
        f.write(BLOB_CHUNK)

    blob_mock._prep_and_do_download.side_effect = write_to_file

    with mock.patch("google.cloud.storage.transfer_manager.open", mock.mock_open()):
        transfer_manager.download_chunks_concurrently(
            blob_mock,
            FILENAME,
            chunk_size=CHUNK_SIZE,
            download_kwargs=DOWNLOAD_KWARGS,
            worker_type=transfer_manager.THREAD,
            crc32c_checksum=True,
        )


def test_download_chunks_concurrently_with_crc32c_failure():
    blob_mock = mock.Mock(spec=Blob)
    FILENAME = "file_a.txt"
    MULTIPLE = 4
    BLOB_CHUNK = b"abcdefgh"
    BLOB_CONTENTS = BLOB_CHUNK * MULTIPLE
    blob_mock.size = len(BLOB_CONTENTS)
    blob_mock.crc32c = "invalid"

    def write_to_file(f, *args, **kwargs):
        f.write(BLOB_CHUNK)

    blob_mock._prep_and_do_download.side_effect = write_to_file

    with mock.patch("google.cloud.storage.transfer_manager.open", mock.mock_open()):
        with pytest.raises(DataCorruption):
            transfer_manager.download_chunks_concurrently(
                blob_mock,
                FILENAME,
                chunk_size=CHUNK_SIZE,
                download_kwargs=DOWNLOAD_KWARGS,
                worker_type=transfer_manager.THREAD,
                crc32c_checksum=True,
            )


def test_download_chunks_concurrently_raises_on_invalid_kwargs():
    blob_mock = mock.Mock(spec=Blob)
    FILENAME = "file_a.txt"
    MULTIPLE = 4
    blob_mock.size = CHUNK_SIZE * MULTIPLE

    with mock.patch("google.cloud.storage.transfer_manager.open", mock.mock_open()):
        with pytest.raises(ValueError):
            transfer_manager.download_chunks_concurrently(
                blob_mock,
                FILENAME,
                chunk_size=CHUNK_SIZE,
                worker_type=transfer_manager.THREAD,
                download_kwargs={
                    "start": CHUNK_SIZE,
                },
            )
        with pytest.raises(ValueError):
            transfer_manager.download_chunks_concurrently(
                blob_mock,
                FILENAME,
                chunk_size=CHUNK_SIZE,
                worker_type=transfer_manager.THREAD,
                download_kwargs={
                    "end": (CHUNK_SIZE * (MULTIPLE - 1)) - 1,
                },
            )
        with pytest.raises(ValueError):
            transfer_manager.download_chunks_concurrently(
                blob_mock,
                FILENAME,
                chunk_size=CHUNK_SIZE,
                worker_type=transfer_manager.THREAD,
                download_kwargs={
                    "checksum": "crc32c",
                },
            )


def test_download_chunks_concurrently_passes_concurrency_options():
    blob_mock = mock.Mock(spec=Blob)
    FILENAME = "file_a.txt"
    MAX_WORKERS = 7
    DEADLINE = 10
    MULTIPLE = 4
    blob_mock.size = CHUNK_SIZE * MULTIPLE

    with (
        mock.patch("concurrent.futures.ThreadPoolExecutor") as pool_patch,
        mock.patch("concurrent.futures.wait") as wait_patch,
        mock.patch("google.cloud.storage.transfer_manager.open", mock.mock_open()),
    ):
        transfer_manager.download_chunks_concurrently(
            blob_mock,
            FILENAME,
            chunk_size=CHUNK_SIZE,
            deadline=DEADLINE,
            worker_type=transfer_manager.THREAD,
            max_workers=MAX_WORKERS,
            crc32c_checksum=False,
        )
        pool_patch.assert_called_with(max_workers=MAX_WORKERS)
        wait_patch.assert_called_with(mock.ANY, timeout=DEADLINE, return_when=mock.ANY)


def test_upload_chunks_concurrently():
    bucket = mock.Mock()
    bucket.name = "bucket"
    bucket.client = _PickleableMockClient(identify_as_client=True)
    transport = bucket.client._http
    bucket.user_project = None

    blob = Blob("blob", bucket)
    blob.content_type = FAKE_CONTENT_TYPE

    FILENAME = "file_a.txt"
    SIZE = 2048

    container_mock = mock.Mock()
    container_mock.upload_id = "abcd"
    part_mock = mock.Mock()
    ETAG = "efgh"
    part_mock.etag = ETAG

    with (
        mock.patch("os.path.getsize", return_value=SIZE),
        mock.patch(
            "google.cloud.storage.transfer_manager.XMLMPUContainer",
            return_value=container_mock,
        ),
        mock.patch(
            "google.cloud.storage.transfer_manager.XMLMPUPart", return_value=part_mock
        ),
    ):
        transfer_manager.upload_chunks_concurrently(
            FILENAME,
            blob,
            chunk_size=SIZE // 2,
            worker_type=transfer_manager.THREAD,
        )
        container_mock.initiate.assert_called_once_with(
            transport=transport, content_type=blob.content_type
        )
        container_mock.register_part.assert_any_call(1, ETAG)
        container_mock.register_part.assert_any_call(2, ETAG)
        container_mock.finalize.assert_called_once_with(bucket.client._http)

        part_mock.upload.assert_called_with(transport)


def test_upload_chunks_concurrently_quotes_urls():
    bucket = mock.Mock()
    bucket.name = "bucket"
    bucket.client = _PickleableMockClient(identify_as_client=True)
    transport = bucket.client._http
    bucket.user_project = None

    blob = Blob(b"../wrongbucket/blob", bucket)
    blob.content_type = FAKE_CONTENT_TYPE
    quoted_url = "https://example.com/bucket/..%2Fwrongbucket%2Fblob"

    FILENAME = "file_a.txt"
    SIZE = 2048

    container_mock = mock.Mock()
    container_mock.upload_id = "abcd"
    part_mock = mock.Mock()
    ETAG = "efgh"
    part_mock.etag = ETAG
    container_cls_mock = mock.Mock(return_value=container_mock)

    with (
        mock.patch("os.path.getsize", return_value=SIZE),
        mock.patch(
            "google.cloud.storage.transfer_manager.XMLMPUContainer",
            new=container_cls_mock,
        ),
        mock.patch(
            "google.cloud.storage.transfer_manager.XMLMPUPart", return_value=part_mock
        ),
    ):
        transfer_manager.upload_chunks_concurrently(
            FILENAME,
            blob,
            chunk_size=SIZE // 2,
            worker_type=transfer_manager.THREAD,
        )

        container_mock.initiate.assert_called_once_with(
            transport=transport, content_type=blob.content_type
        )
        container_mock.register_part.assert_any_call(1, ETAG)
        container_mock.register_part.assert_any_call(2, ETAG)
        container_mock.finalize.assert_called_once_with(bucket.client._http)

        container_cls_mock.assert_called_once_with(
            quoted_url, FILENAME, headers=mock.ANY, retry=DEFAULT_RETRY
        )

        part_mock.upload.assert_called_with(transport)


def test_upload_chunks_concurrently_passes_concurrency_options():
    bucket = mock.Mock()
    bucket.name = "bucket"
    bucket.client = _PickleableMockClient(identify_as_client=True)
    transport = bucket.client._http
    bucket.user_project = None

    blob = Blob("blob", bucket)

    FILENAME = "file_a.txt"
    SIZE = 2048

    container_mock = mock.Mock()
    container_mock.upload_id = "abcd"

    MAX_WORKERS = 7
    DEADLINE = 10

    with (
        mock.patch("os.path.getsize", return_value=SIZE),
        mock.patch(
            "google.cloud.storage.transfer_manager.XMLMPUContainer",
            return_value=container_mock,
        ),
        mock.patch("concurrent.futures.ThreadPoolExecutor") as pool_patch,
        mock.patch("concurrent.futures.wait") as wait_patch,
    ):
        try:
            transfer_manager.upload_chunks_concurrently(
                FILENAME,
                blob,
                chunk_size=SIZE // 2,
                worker_type=transfer_manager.THREAD,
                max_workers=MAX_WORKERS,
                deadline=DEADLINE,
                retry=None,
            )
        except ValueError:
            pass  # The futures don't actually work, so we expect this to abort.
            # Conveniently, that gives us a chance to test the auto-delete
            # exception handling feature.
        container_mock.cancel.assert_called_once_with(transport)

        pool_patch.assert_called_with(max_workers=MAX_WORKERS)
        wait_patch.assert_called_with(mock.ANY, timeout=DEADLINE, return_when=mock.ANY)


def test_upload_chunks_concurrently_with_metadata_and_encryption():
    import datetime

    from google.cloud._helpers import _RFC3339_MICROS

    from google.cloud.storage._helpers import _UTC

    now = datetime.datetime.now(_UTC)
    now_str = now.strftime(_RFC3339_MICROS)

    custom_metadata = {"key_a": "value_a", "key_b": "value_b"}
    encryption_key = "b23ff11bba187db8c37077e6af3b25b8"
    kms_key_name = "sample_key_name"
    custom_headers = {
        "x-goog-custom-audit-foo": "bar",
    }

    METADATA = {
        "cache_control": "private",
        "content_disposition": "inline",
        "content_language": "en-US",
        "custom_time": now,
        "metadata": custom_metadata,
        "storage_class": "NEARLINE",
    }

    bucket = mock.Mock()
    bucket.name = "bucket"
    bucket.client = _PickleableMockClient(
        identify_as_client=True, extra_headers=custom_headers
    )
    transport = bucket.client._http
    user_project = "my_project"
    bucket.user_project = user_project

    blob = Blob("blob", bucket, kms_key_name=kms_key_name)
    blob.content_type = FAKE_CONTENT_TYPE

    for key, value in METADATA.items():
        setattr(blob, key, value)
    blob.metadata = {**custom_metadata}
    blob.encryption_key = encryption_key

    FILENAME = "file_a.txt"
    SIZE = 2048

    container_mock = mock.Mock()
    container_mock.upload_id = "abcd"
    part_mock = mock.Mock()
    ETAG = "efgh"
    part_mock.etag = ETAG
    container_cls_mock = mock.Mock(return_value=container_mock)

    invocation_id = "b9f8cbb0-6456-420c-819d-3f4ee3c0c455"

    with (
        mock.patch("os.path.getsize", return_value=SIZE),
        mock.patch(
            "google.cloud.storage.transfer_manager.XMLMPUContainer",
            new=container_cls_mock,
        ),
        mock.patch(
            "google.cloud.storage.transfer_manager.XMLMPUPart", return_value=part_mock
        ),
        mock.patch(
            "google.cloud.storage._helpers._get_invocation_id",
            return_value="gccl-invocation-id/" + invocation_id,
        ),
    ):
        transfer_manager.upload_chunks_concurrently(
            FILENAME,
            blob,
            chunk_size=SIZE // 2,
            worker_type=transfer_manager.THREAD,
        )
        expected_headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip, deflate",
            "User-Agent": "agent",
            "x-goog-api-client": f"agent gccl-invocation-id/{invocation_id} gccl-gcs-cmd/tm.upload_sharded",
            "content-type": FAKE_CONTENT_TYPE,
            "x-upload-content-type": FAKE_CONTENT_TYPE,
            "X-Goog-Encryption-Algorithm": "AES256",
            "X-Goog-Encryption-Key": "YjIzZmYxMWJiYTE4N2RiOGMzNzA3N2U2YWYzYjI1Yjg=",
            "X-Goog-Encryption-Key-Sha256": "B25Y4hgVlNXDliAklsNz9ykLk7qvgqDrSbdds5iu8r4=",
            "Cache-Control": "private",
            "Content-Disposition": "inline",
            "Content-Language": "en-US",
            "x-goog-storage-class": "NEARLINE",
            "x-goog-custom-time": now_str,
            "x-goog-meta-key_a": "value_a",
            "x-goog-meta-key_b": "value_b",
            "x-goog-user-project": "my_project",
            "x-goog-encryption-kms-key-name": "sample_key_name",
            **custom_headers,
        }
        container_cls_mock.assert_called_once_with(
            URL, FILENAME, headers=expected_headers, retry=DEFAULT_RETRY
        )
        container_mock.initiate.assert_called_once_with(
            transport=transport, content_type=blob.content_type
        )
        container_mock.register_part.assert_any_call(1, ETAG)
        container_mock.register_part.assert_any_call(2, ETAG)
        container_mock.finalize.assert_called_once_with(transport)
        part_mock.upload.assert_called_with(blob.client._http)


class _PickleableMockBlob:
    def __init__(
        self,
        name="",
        size=None,
        generation=None,
        size_after_reload=None,
        generation_after_reload=None,
    ):
        self.name = name
        self.size = size
        self.generation = generation
        self._size_after_reload = size_after_reload
        self._generation_after_reload = generation_after_reload
        self.client = _PickleableMockClient()

    def reload(self):
        self.size = self._size_after_reload
        self.generation = self._generation_after_reload

    def _prep_and_do_download(self, *args, **kwargs):
        return "SUCCESS"


class _PickleableMockConnection:
    @staticmethod
    def get_api_base_url_for_mtls():
        return HOSTNAME

    user_agent = USER_AGENT


class _PickleableMockClient:
    def __init__(self, identify_as_client=False, extra_headers={}):
        self._http = "my_transport"  # used as an identifier for "called_with"
        self._connection = _PickleableMockConnection()
        self.identify_as_client = identify_as_client
        self._extra_headers = extra_headers

    @property
    def __class__(self):
        if self.identify_as_client:
            return Client
        else:
            return _PickleableMockClient


# Used in subprocesses only, so excluded from coverage
def _validate_blob_token_in_subprocess_for_chunk(
    maybe_pickled_blob, filename, **kwargs
):  # pragma: NO COVER
    blob = pickle.loads(maybe_pickled_blob)
    assert isinstance(blob, _PickleableMockBlob)
    assert filename.startswith("file")
    return FAKE_RESULT


def test_download_chunks_concurrently_with_processes():
    blob = _PickleableMockBlob(
        "file_a_blob", size_after_reload=24, generation_after_reload=100
    )
    FILENAME = "file_a.txt"

    with (
        mock.patch(
            "google.cloud.storage.transfer_manager._download_and_write_chunk_in_place",
            new=_validate_blob_token_in_subprocess_for_chunk,
        ),
        mock.patch("google.cloud.storage.transfer_manager.open", mock.mock_open()),
    ):
        result = transfer_manager.download_chunks_concurrently(
            blob,
            FILENAME,
            chunk_size=CHUNK_SIZE,
            download_kwargs=DOWNLOAD_KWARGS,
            worker_type=transfer_manager.PROCESS,
            crc32c_checksum=False,
        )
    assert result is None


def test__LazyClient():
    fake_cache = {}
    MOCK_ID = 9999
    with (
        mock.patch(
            "google.cloud.storage.transfer_manager._cached_clients", new=fake_cache
        ),
        mock.patch("google.cloud.storage.transfer_manager.Client"),
    ):
        lazyclient = transfer_manager._LazyClient(MOCK_ID)
        lazyclient_cached = transfer_manager._LazyClient(MOCK_ID)
        assert lazyclient is lazyclient_cached
        assert len(fake_cache) == 1


def test__pickle_client():
    # This test nominally has coverage, but doesn't assert that the essential
    # copyreg behavior in _pickle_client works. That behavior is checked with
    # Client objects in test__pickle_client_w_clients_that_share_an_id, and more
    # fully in the system tests.
    pkl = transfer_manager._pickle_client(FAKE_RESULT)
    assert pickle.loads(pkl) == FAKE_RESULT


def test__download_and_write_chunk_in_place():
    pickled_mock = pickle.dumps(_PickleableMockBlob())
    FILENAME = "file_a.txt"
    with mock.patch("google.cloud.storage.transfer_manager.open", mock.mock_open()):
        result = transfer_manager._download_and_write_chunk_in_place(
            pickled_mock, FILENAME, 0, 8, {}, False
        )
    assert result is not None


def test__upload_part():
    from google.cloud.storage.retry import DEFAULT_RETRY

    pickled_mock = pickle.dumps(_PickleableMockClient())
    FILENAME = "file_a.txt"
    UPLOAD_ID = "abcd"
    ETAG = "efgh"

    part = mock.Mock()
    part.etag = ETAG
    with mock.patch(
        "google.cloud.storage.transfer_manager.XMLMPUPart", return_value=part
    ):
        result = transfer_manager._upload_part(
            pickled_mock,
            URL,
            UPLOAD_ID,
            FILENAME,
            0,
            256,
            1,
            None,
            {"key", "value"},
            retry=DEFAULT_RETRY,
        )
        part.upload.assert_called_once()

        assert result == (1, ETAG)


def test__get_pool_class_and_requirements_error():
    with pytest.raises(ValueError):
        transfer_manager._get_pool_class_and_requirements("garbage")


def test__reduce_client():
    fake_cache = {}
    client = mock.Mock()
    custom_headers = {
        "x-goog-custom-audit-foo": "bar",
    }
    client._extra_headers = custom_headers
    client._enable_metrics = True
    client._enable_debug_metrics = True

    with (
        mock.patch(
            "google.cloud.storage.transfer_manager._cached_clients", new=fake_cache
        ),
        mock.patch("google.cloud.storage.transfer_manager.Client") as mock_client_cls,
    ):
        replicated_client, args = transfer_manager._reduce_client(client)
        assert replicated_client is not None
        assert custom_headers in args
        assert args[-2:] == (True, True)
        replicated_client(*args)
        mock_client_cls.assert_called_once_with(
            *args[1:6],
            extra_headers=custom_headers,
            enable_metrics=True,
            enable_debug_metrics=True,
        )

        # Verify compatibility when only enable_metrics is present (len(args) == 7 after id)
        fake_cache.clear()
        mock_client_cls.reset_mock()
        replicated_client(*args[:-1])
        mock_client_cls.assert_called_once_with(
            *args[1:6],
            extra_headers=custom_headers,
            enable_metrics=True,
        )

        # Verify compatibility when only extra_headers is present (len(args) == 6 after id)
        fake_cache.clear()
        mock_client_cls.reset_mock()
        replicated_client(*args[:-2])
        mock_client_cls.assert_called_once_with(
            *args[1:6],
            extra_headers=custom_headers,
        )


_CLIENT_ENVIRON = {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "false"}


def _cache_key_of_collected_client():
    """Returns the cache key of a Client that is collected before the return."""
    client = Client(project="project", credentials=AnonymousCredentials())
    key = transfer_manager._reduce_client(client)[1][0]
    # A Client is part of a reference cycle, so only gc.collect() frees it.
    del client
    gc.collect()
    return key


def test__reduce_client_w_clients_created_after_collected_clients():
    # A new Client often gets the address of a Client that was just collected.
    with mock.patch.dict("os.environ", _CLIENT_ENVIRON, clear=True):
        keys = [_cache_key_of_collected_client() for _ in range(20)]

    assert len(set(keys)) == len(keys)


def test__get_client_cache_key_is_dropped_with_the_client():
    with mock.patch.dict("os.environ", _CLIENT_ENVIRON, clear=True):
        client = Client(project="project", credentials=AnonymousCredentials())
    transfer_manager._get_client_cache_key(client)
    (key_ref,) = [
        ref for ref in transfer_manager._client_cache_keys.keyrefs() if ref() is client
    ]

    del client
    gc.collect()

    assert key_ref() is None
    assert key_ref not in transfer_manager._client_cache_keys.keyrefs()


def test__get_client_cache_key_w_concurrent_threads():
    with mock.patch.dict("os.environ", _CLIENT_ENVIRON, clear=True):
        client = Client(project="project", credentials=AnonymousCredentials())

    def slow_uuid4():
        # Keeps the first thread busy while the other threads ask for the key.
        time.sleep(0.05)
        return uuid.uuid4()

    with (
        mock.patch.object(transfer_manager, "uuid") as patched_uuid,
        concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor,
    ):
        patched_uuid.uuid4.side_effect = slow_uuid4
        keys = set(executor.map(transfer_manager._get_client_cache_key, [client] * 8))

    # One key is made for the Client, and every thread gets that key.
    patched_uuid.uuid4.assert_called_once_with()
    assert len(keys) == 1


def test__client_cache_keys_lock_is_reentrant():
    lock = transfer_manager._client_cache_keys_lock

    with lock:
        # A fork made by the thread that holds the lock takes it again.
        assert lock.acquire(blocking=False)
        lock.release()


def _another_thread_can_take(lock):
    """Returns whether a thread other than the calling one can take the lock."""

    def take_and_release():
        with lock:
            pass

    thread = threading.Thread(target=take_and_release, daemon=True)
    thread.start()
    thread.join(timeout=5)
    return not thread.is_alive()


@pytest.mark.skipif(not hasattr(os, "fork"), reason="requires os.fork")
def test__client_cache_keys_lock_is_free_after_a_fork():
    lock = transfer_manager._client_cache_keys_lock
    lock_is_held = threading.Event()

    def hold_lock():
        with lock:
            lock_is_held.set()
            # The fork below waits until this thread releases the lock.
            time.sleep(0.2)

    holder = threading.Thread(target=hold_lock)
    holder.start()
    lock_is_held.wait()
    with warnings.catch_warnings():
        # Python 3.12+ warns about forking a process that has threads.
        warnings.simplefilter("ignore", DeprecationWarning)
        pid = os.fork()
    if pid == 0:  # pragma: NO COVER - the child exits without saving coverage
        # The thread that held the lock does not exist in the child.
        try:
            os._exit(0 if _another_thread_can_take(lock) else 1)
        finally:
            os._exit(2)
    holder.join()
    _, status = os.waitpid(pid, 0)

    assert os.waitstatus_to_exitcode(status) == 0
    assert _another_thread_can_take(lock)


def test__pickle_client_w_clients_that_share_an_id():
    # `id` is patched in the module, so that `id(client)`, which was the cache
    # key before, is the same for both clients. They also share one credentials
    # object.
    credentials = AnonymousCredentials()
    with (
        mock.patch.dict("os.environ", _CLIENT_ENVIRON, clear=True),
        mock.patch.object(transfer_manager, "_cached_clients", new={}),
        mock.patch.object(transfer_manager, "id", create=True, return_value=1234),
    ):
        client_a = Client(project="project-a", credentials=credentials)
        client_b = Client(project="project-b", credentials=credentials)

        copy_of_a = pickle.loads(transfer_manager._pickle_client(client_a))
        copy_of_b = pickle.loads(transfer_manager._pickle_client(client_b))
        second_copy_of_a = pickle.loads(transfer_manager._pickle_client(client_a))

    # Each Client gets its own copy, and the copy of a Client is reused.
    assert copy_of_a.project == "project-a"
    assert copy_of_b.project == "project-b"
    assert second_copy_of_a is copy_of_a


def test__call_method_on_maybe_pickled_blob():
    blob = mock.Mock(spec=Blob)
    blob._prep_and_do_download.return_value = "SUCCESS"
    result = transfer_manager._call_method_on_maybe_pickled_blob(
        blob, "_prep_and_do_download"
    )
    assert result == "SUCCESS"

    pickled_blob = pickle.dumps(_PickleableMockBlob())
    result = transfer_manager._call_method_on_maybe_pickled_blob(
        pickled_blob, "_prep_and_do_download"
    )
    assert result == "SUCCESS"


def test__ChecksummingSparseFileWrapper():
    FILENAME = "file_a.txt"
    import google_crc32c

    with mock.patch(
        "google.cloud.storage.transfer_manager.open", mock.mock_open()
    ) as open_mock:
        # test no checksumming
        wrapper = transfer_manager._ChecksummingSparseFileWrapper(FILENAME, 0, False)
        wrapper.write(b"abcdefgh")
        handle = open_mock()
        handle.write.assert_called_with(b"abcdefgh")
        wrapper.write(b"ijklmnop")
        assert wrapper.crc is None
        handle.write.assert_called_with(b"ijklmnop")

    with mock.patch(
        "google.cloud.storage.transfer_manager.open", mock.mock_open()
    ) as open_mock:
        wrapper = transfer_manager._ChecksummingSparseFileWrapper(FILENAME, 0, True)
        wrapper.write(b"abcdefgh")
        handle = open_mock()
        handle.write.assert_called_with(b"abcdefgh")
        wrapper.write(b"ijklmnop")
        assert wrapper.crc == google_crc32c.value(b"abcdefghijklmnop")
        handle.write.assert_called_with(b"ijklmnop")


class _PickleableDownloadBlob(Blob):
    """Top-level picklable Blob subclass for THREAD and PROCESS containment tests."""

    def __init__(
        self,
        payload=b"downloaded-bytes",
        *,
        error=None,
        updated=None,
        on_write_callback=None,
    ):
        self._payload = payload
        self._error = error
        self._test_updated = updated
        self._on_write_callback = on_write_callback

    @property
    def updated(self):
        return self._test_updated

    def _prep_and_do_download(self, file_obj, *args, **kwargs):
        file_obj.write(self._payload)
        if self._on_write_callback is not None:
            self._on_write_callback()
        if self._error is not None:
            raise self._error


class _StubBucket:
    def __init__(self, blob_factory):
        self._blob_factory = blob_factory

    def blob(self, name):
        return self._blob_factory(name)


def _create_dir_link(target, link_path):
    """Create a directory symlink (or unprivileged NTFS junction on Windows)."""
    target_str, link_str = str(target), str(link_path)
    if os.name == "nt":  # pragma: NO COVER
        try:
            os.symlink(target_str, link_str, target_is_directory=True)
            return
        except OSError:
            import subprocess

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


@pytest.mark.parametrize("skip_if_exists", [False, True])
def test_download_many_to_path_toctou_window_a_makedirs_symlink(
    tmp_path, skip_if_exists
):
    """Cases C01, C03, C11 (go/py-sdk-tt-cases)."""
    import warnings

    dest = tmp_path / "dest"
    outside = tmp_path / "outside"
    dest.mkdir()
    outside.mkdir()
    sub_link = dest / "sub"

    real_resolve = transfer_manager._resolve_path

    def plant_symlink_after_resolve(target_dir, blob_path):
        resolved = real_resolve(target_dir, blob_path)
        _create_dir_link(outside, sub_link)
        return resolved

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"PAYLOAD"))

    try:
        with (
            mock.patch.object(
                transfer_manager,
                "_resolve_path",
                side_effect=plant_symlink_after_resolve,
            ),
            warnings.catch_warnings(record=True) as w,
        ):
            warnings.simplefilter("always")
            results = transfer_manager.download_many_to_path(
                bucket,
                ["sub/nested/evil.txt"],
                destination_directory=str(dest),
                create_directories=True,
                skip_if_exists=skip_if_exists,
                raise_exception=True,
                worker_type=transfer_manager.THREAD,
            )

        assert len(results) == 1
        assert isinstance(results[0], UserWarning)
        assert "will **NOT** be downloaded" in str(results[0])
        assert any("will **NOT** be downloaded" in str(item.message) for item in w)
        assert not (outside / "nested").exists()
        assert not (outside / "nested" / "evil.txt").exists()
    finally:
        _remove_link(sub_link)


@pytest.mark.parametrize("skip_if_exists", [False, True])
@pytest.mark.parametrize("create_directories", [False, True])
@pytest.mark.parametrize("raise_exception", [False, True])
def test_download_many_to_path_toctou_window_b_intermediate_symlink_thread(
    tmp_path, skip_if_exists, create_directories, raise_exception
):
    """Cases C01, C02, C11 (go/py-sdk-tt-cases)."""
    import shutil
    import warnings

    dest = tmp_path / "dest"
    outside = tmp_path / "outside"
    dest.mkdir()
    outside.mkdir()
    victim = outside / "file.txt"
    victim.write_bytes(b"ORIGINAL")
    sub = dest / "sub"

    real_download_many = transfer_manager.download_many

    def swap_dir_before_download_many(blob_file_pairs, *args, **kwargs):
        if sub.exists():
            shutil.rmtree(sub)
        _create_dir_link(outside, sub)
        return real_download_many(blob_file_pairs, *args, **kwargs)

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"OVERWRITTEN"))

    try:
        with (
            mock.patch.object(
                transfer_manager,
                "download_many",
                side_effect=swap_dir_before_download_many,
            ),
            warnings.catch_warnings(record=True) as w,
        ):
            warnings.simplefilter("always")
            results = transfer_manager.download_many_to_path(
                bucket,
                ["sub/file.txt"],
                destination_directory=str(dest),
                create_directories=create_directories,
                skip_if_exists=skip_if_exists,
                raise_exception=raise_exception,
                worker_type=transfer_manager.THREAD,
            )

        assert len(results) == 1
        assert isinstance(results[0], UserWarning)
        assert "will **NOT** be downloaded" in str(results[0])
        assert any("will **NOT** be downloaded" in str(item.message) for item in w)
        assert victim.read_bytes() == b"ORIGINAL"
    finally:
        _remove_link(sub)


@pytest.mark.parametrize(
    "skip_if_exists,create_directories,raise_exception",
    [
        (False, True, False),
        (False, False, True),
        (True, True, True),
        (True, False, False),
    ],
)
def test_download_many_to_path_toctou_window_b_intermediate_symlink_process(
    tmp_path, skip_if_exists, create_directories, raise_exception
):
    """Cases C01, C11, C14 (go/py-sdk-tt-cases)."""
    import shutil
    import warnings

    dest = tmp_path / "dest"
    outside = tmp_path / "outside"
    dest.mkdir()
    outside.mkdir()
    victim = outside / "file.txt"
    victim.write_bytes(b"ORIGINAL")
    sub = dest / "sub"

    real_download_many = transfer_manager.download_many

    def swap_dir_before_download_many(blob_file_pairs, *args, **kwargs):
        if sub.exists():
            shutil.rmtree(sub)
        _create_dir_link(outside, sub)
        return real_download_many(blob_file_pairs, *args, **kwargs)

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"OVERWRITTEN"))

    try:
        with (
            mock.patch.object(
                transfer_manager,
                "download_many",
                side_effect=swap_dir_before_download_many,
            ),
            warnings.catch_warnings(record=True) as w,
        ):
            warnings.simplefilter("always")
            results = transfer_manager.download_many_to_path(
                bucket,
                ["sub/file.txt"],
                destination_directory=str(dest),
                create_directories=create_directories,
                skip_if_exists=skip_if_exists,
                raise_exception=raise_exception,
                worker_type=transfer_manager.PROCESS,
            )

        assert len(results) == 1
        assert isinstance(results[0], UserWarning)
        assert "will **NOT** be downloaded" in str(results[0])
        assert any("will **NOT** be downloaded" in str(item.message) for item in w)
        assert victim.read_bytes() == b"ORIGINAL"
    finally:
        _remove_link(sub)


@pytest.mark.parametrize("skip_if_exists", [False, True])
@pytest.mark.parametrize("create_directories", [False, True])
@pytest.mark.parametrize("target_inside", [False, True])
@pytest.mark.parametrize("dangling", [False, True])
def test_download_many_to_path_toctou_window_b_leaf_symlink_thread(
    tmp_path, skip_if_exists, create_directories, target_inside, dangling
):
    """Cases C01, C02, C03, C04, C06, C07 (go/py-sdk-tt-cases)."""
    import warnings

    dest = tmp_path / "dest"
    outside = tmp_path / "outside"
    dest.mkdir()
    outside.mkdir()

    base = dest if target_inside else outside
    victim = base / "victim.txt"
    if not dangling:
        victim.write_bytes(b"ORIGINAL")

    probe = tmp_path / "probe_link"
    _create_file_symlink_or_skip(victim, probe)
    _remove_link(probe)

    real_download_many = transfer_manager.download_many

    def plant_leaf_symlink(blob_file_pairs, *args, **kwargs):
        os.symlink(str(victim), str(dest / "leaf.txt"))
        return real_download_many(blob_file_pairs, *args, **kwargs)

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"OVERWRITTEN"))

    with (
        mock.patch.object(
            transfer_manager, "download_many", side_effect=plant_leaf_symlink
        ),
        warnings.catch_warnings(record=True) as w,
    ):
        warnings.simplefilter("always")
        results = transfer_manager.download_many_to_path(
            bucket,
            ["leaf.txt"],
            destination_directory=str(dest),
            create_directories=create_directories,
            skip_if_exists=skip_if_exists,
            raise_exception=True,
            worker_type=transfer_manager.THREAD,
        )

    assert len(results) == 1
    assert isinstance(results[0], UserWarning)
    assert "will **NOT** be downloaded" in str(results[0])
    assert any("will **NOT** be downloaded" in str(item.message) for item in w)
    if dangling:
        assert not victim.exists()
    else:
        assert victim.read_bytes() == b"ORIGINAL"


@pytest.mark.parametrize(
    "skip_if_exists,create_directories,target_inside,dangling",
    [
        (False, True, False, False),  # Case C01 (go/py-sdk-tt-cases)
        (False, False, False, True),  # Case C02 (dangling, go/py-sdk-tt-cases)
        (True, True, False, False),  # Case C03 (go/py-sdk-tt-cases)
        (True, False, True, False),  # Case C04 (inside, go/py-sdk-tt-cases)
    ],
)
def test_download_many_to_path_toctou_window_b_leaf_symlink_process(
    tmp_path, skip_if_exists, create_directories, target_inside, dangling
):
    """Cases C01, C02, C03, C04, C14 (go/py-sdk-tt-cases)."""
    import warnings

    dest = tmp_path / "dest"
    outside = tmp_path / "outside"
    dest.mkdir()
    outside.mkdir()

    base = dest if target_inside else outside
    victim = base / "victim.txt"
    if not dangling:
        victim.write_bytes(b"ORIGINAL")

    probe = tmp_path / "probe_link"
    _create_file_symlink_or_skip(victim, probe)
    _remove_link(probe)

    real_download_many = transfer_manager.download_many

    def plant_leaf_symlink(blob_file_pairs, *args, **kwargs):
        os.symlink(str(victim), str(dest / "leaf.txt"))
        return real_download_many(blob_file_pairs, *args, **kwargs)

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"OVERWRITTEN"))

    with (
        mock.patch.object(
            transfer_manager, "download_many", side_effect=plant_leaf_symlink
        ),
        warnings.catch_warnings(record=True) as w,
    ):
        warnings.simplefilter("always")
        results = transfer_manager.download_many_to_path(
            bucket,
            ["leaf.txt"],
            destination_directory=str(dest),
            create_directories=create_directories,
            skip_if_exists=skip_if_exists,
            raise_exception=True,
            worker_type=transfer_manager.PROCESS,
        )

    assert len(results) == 1
    assert isinstance(results[0], UserWarning)
    assert "will **NOT** be downloaded" in str(results[0])
    assert any("will **NOT** be downloaded" in str(item.message) for item in w)
    if dangling:
        assert not victim.exists()
    else:
        assert victim.read_bytes() == b"ORIGINAL"


@pytest.mark.parametrize("swap_kind", ["symlink", "real_dir"])
def test_download_many_to_path_root_swap_on_iteration_zero_rejected(
    tmp_path, swap_kind
):
    """Case C08 (go/py-sdk-tt-cases): pinning root (st_dev, st_ino) rejects symlink AND real-dir swap."""
    import warnings

    dest = tmp_path / "dest"
    outside = tmp_path / "outside"
    dest.mkdir()
    outside.mkdir()

    real_resolve = transfer_manager._resolve_path
    swapped = {"done": False}

    def swap_root_during_first_resolve(target_dir, blob_path):
        resolved = real_resolve(target_dir, blob_path)
        if not swapped["done"]:
            swapped["done"] = True
            if swap_kind == "symlink":
                dest.rmdir()
                _create_dir_link(outside, dest)
            else:
                # Replace dest with a DIFFERENT real directory (no symlink involved)
                # so O_NOFOLLOW cannot catch it and (st_dev, st_ino) pinning is exercised.
                dest.rename(tmp_path / "dest_old")
                outside.rename(dest)
        return resolved

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"PAYLOAD"))

    try:
        with (
            mock.patch.object(
                transfer_manager,
                "_resolve_path",
                side_effect=swap_root_during_first_resolve,
            ),
            warnings.catch_warnings(record=True) as w,
        ):
            warnings.simplefilter("always")
            results = transfer_manager.download_many_to_path(
                bucket,
                ["first.txt", "second.txt"],
                destination_directory=str(dest),
                create_directories=True,
                raise_exception=True,
                worker_type=transfer_manager.THREAD,
            )

        assert len(results) == 2
        assert all(isinstance(r, UserWarning) for r in results)
        assert any("will **NOT** be downloaded" in str(item.message) for item in w)
        target_dir = outside if swap_kind == "symlink" else dest
        assert not (target_dir / "first.txt").exists()
        assert not (target_dir / "second.txt").exists()
    finally:
        if swap_kind == "symlink":
            _remove_link(dest)


@pytest.mark.parametrize(
    "worker_type", [transfer_manager.THREAD, transfer_manager.PROCESS]
)
def test_download_many_to_path_toctou_skip_if_exists_regular_file_race(
    tmp_path, worker_type
):
    """Cases C05, C14 (go/py-sdk-tt-cases)."""
    dest = tmp_path / "dest"
    dest.mkdir()

    real_download_many = transfer_manager.download_many

    def create_file_before_worker(blob_file_pairs, *args, **kwargs):
        (dest / "race.txt").write_bytes(b"EXISTING-CONTENT")
        return real_download_many(blob_file_pairs, *args, **kwargs)

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"NEW-CONTENT"))

    with mock.patch.object(
        transfer_manager, "download_many", side_effect=create_file_before_worker
    ):
        results = transfer_manager.download_many_to_path(
            bucket,
            ["race.txt"],
            destination_directory=str(dest),
            skip_if_exists=True,
            raise_exception=True,
            worker_type=worker_type,
        )

    assert len(results) == 1
    assert isinstance(results[0], UserWarning)
    assert (
        str(results[0])
        == "The blob race.txt is skipped because destination file already exists"
    )
    assert (dest / "race.txt").read_bytes() == b"EXISTING-CONTENT"


@pytest.mark.parametrize("raise_exception", [False, True])
def test_download_many_to_path_skip_if_exists_existing_directory_preserves_error(
    tmp_path, raise_exception
):
    """Case C13 (go/py-sdk-tt-cases)."""
    dest = tmp_path / "dest"
    (dest / "existing_dir").mkdir(parents=True)
    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"DATA"))
    expected_err = PermissionError if os.name == "nt" else IsADirectoryError

    if raise_exception:
        with pytest.raises(expected_err):
            transfer_manager.download_many_to_path(
                bucket,
                ["existing_dir"],
                destination_directory=str(dest),
                skip_if_exists=True,
                raise_exception=True,
                worker_type=transfer_manager.THREAD,
            )
    else:
        results = transfer_manager.download_many_to_path(
            bucket,
            ["existing_dir"],
            destination_directory=str(dest),
            skip_if_exists=True,
            raise_exception=False,
            worker_type=transfer_manager.THREAD,
        )
        assert len(results) == 1
        assert isinstance(results[0], expected_err)


@pytest.mark.parametrize(
    "exc_cls",
    [DataCorruption, exceptions.NotFound],
)
def test_download_many_to_path_post_open_cleanup_deletes_partial_and_safe_against_swap(
    tmp_path, exc_cls
):
    """Case C10 (go/py-sdk-tt-cases): cleanup deletes partial file and never follows swapped dirs."""
    dest = tmp_path / "dest"
    outside = tmp_path / "outside"
    dest.mkdir()
    outside.mkdir()

    err = (
        DataCorruption(None, "checksum mismatch")
        if exc_cls is DataCorruption
        else exceptions.NotFound("missing")
    )

    # 1. Plain no-swap failure: partial file MUST be deleted on both POSIX and Windows.
    plain_bucket = _StubBucket(
        lambda name: _PickleableDownloadBlob(b"PARTIAL", error=err)
    )
    plain_results = transfer_manager.download_many_to_path(
        plain_bucket,
        ["plain.txt"],
        destination_directory=str(dest),
        raise_exception=False,
        worker_type=transfer_manager.THREAD,
    )
    assert len(plain_results) == 1
    assert isinstance(plain_results[0], exc_cls)
    assert not (dest / "plain.txt").exists()

    if os.name == "nt":  # pragma: NO COVER
        # Windows locks open file ancestor directories against rename; handle-bound
        # SetFileInformationByHandle deletion is exercised above and in
        # test__path_containment.py.
        return

    # 2. Intermediate directory swap during download: rename dest/sub -> dest/sub_moved
    # and plant symlink dest/sub -> outside (which has outside/corrupt.txt).
    # Cleanup MUST spare outside/corrupt.txt AND delete dest/sub_moved/corrupt.txt via parent_fd!
    victim = outside / "corrupt.txt"
    victim.write_bytes(b"DO-NOT-DELETE")
    sub = dest / "sub"
    sub_moved = dest / "sub_moved"

    def swap_intermediate_dir():
        sub.rename(sub_moved)
        os.symlink(str(outside), str(sub))

    swap_bucket = _StubBucket(
        lambda name: _PickleableDownloadBlob(
            b"PARTIAL", error=err, on_write_callback=swap_intermediate_dir
        )
    )

    results = transfer_manager.download_many_to_path(
        swap_bucket,
        ["sub/corrupt.txt"],
        destination_directory=str(dest),
        create_directories=True,
        raise_exception=False,
        worker_type=transfer_manager.THREAD,
    )
    assert len(results) == 1
    assert isinstance(results[0], exc_cls)
    assert victim.exists()
    assert victim.read_bytes() == b"DO-NOT-DELETE"
    assert not (sub_moved / "corrupt.txt").exists()


def test_download_many_to_path_mtime_preserved_and_safe_against_swap(tmp_path):
    """Case C10 (go/py-sdk-tt-cases)."""
    import datetime

    dest = tmp_path / "dest"
    outside = tmp_path / "outside"
    dest.mkdir()
    outside.mkdir()
    victim = outside / "victim.txt"
    victim.write_bytes(b"KEEP")
    orig_mtime = victim.stat().st_mtime

    updated = datetime.datetime(2024, 1, 2, 3, 4, 5, tzinfo=datetime.timezone.utc)

    # Normal download sets mtime to blob.updated.
    normal_bucket = _StubBucket(
        lambda name: _PickleableDownloadBlob(b"OK", updated=updated)
    )
    results = transfer_manager.download_many_to_path(
        normal_bucket,
        ["ok.txt"],
        destination_directory=str(dest),
        worker_type=transfer_manager.THREAD,
    )
    assert results == [None]
    assert int((dest / "ok.txt").stat().st_mtime) == int(updated.timestamp())

    if os.name == "nt":  # pragma: NO COVER
        # Windows locks open handles against unlink; handle-bound SetFileTime
        # is exercised above and in test__path_containment.py.
        return

    # If attacker swaps leaf during download, outside victim mtime is untouched.
    swapped = dest / "swapped.txt"

    def swap_to_symlink():
        swapped.unlink()
        os.symlink(str(victim), str(swapped))

    swap_bucket = _StubBucket(
        lambda name: _PickleableDownloadBlob(
            b"OK", updated=updated, on_write_callback=swap_to_symlink
        )
    )
    results = transfer_manager.download_many_to_path(
        swap_bucket,
        ["swapped.txt"],
        destination_directory=str(dest),
        worker_type=transfer_manager.THREAD,
    )
    assert results == [None]
    assert victim.stat().st_mtime == orig_mtime


def test_download_many_to_path_symlink_loop_skipped_with_warning(tmp_path):
    """Case C15 (go/py-sdk-tt-cases)."""
    import warnings

    dest = tmp_path / "dest"
    dest.mkdir()
    _create_file_symlink_or_skip(dest / "b", dest / "a")
    _create_file_symlink_or_skip(dest / "a", dest / "b")

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"DATA"))
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        results = transfer_manager.download_many_to_path(
            bucket,
            ["a/file.txt"],
            destination_directory=str(dest),
            raise_exception=True,
            worker_type=transfer_manager.THREAD,
        )

    assert len(results) == 1
    assert isinstance(results[0], UserWarning)
    assert "will **NOT** be downloaded" in str(results[0])
    assert any("will **NOT** be downloaded" in str(item.message) for item in w)


def test_download_many_to_path_creates_nonexistent_destination_root(tmp_path):
    dest = tmp_path / "brand_new_root"
    assert not dest.exists()
    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"HELLO"))

    results = transfer_manager.download_many_to_path(
        bucket,
        ["sub/file.txt"],
        destination_directory=str(dest),
        create_directories=True,
        worker_type=transfer_manager.THREAD,
    )
    assert results == [None]
    assert (dest / "sub" / "file.txt").read_bytes() == b"HELLO"


def test_download_to_contained_path_edge_cases(tmp_path):
    from google.cloud.storage._path_containment import _ContainedPath

    dest = tmp_path / "dest"
    dest.mkdir()
    target = _ContainedPath(
        str(dest / "a.txt"),
        str(dest),
        blob_name="a.txt",
        exclusive=False,
        create_directories=False,
    )

    # Plain str (non-_ContainedPath) fails closed with TypeError.
    blob = _PickleableDownloadBlob(b"DATA")
    with pytest.raises(TypeError, match="Expected _ContainedPath"):
        transfer_manager._download_to_contained_path(blob, str(dest / "a.txt"))

    # Pickled blob input (PROCESS worker path) unpickles and downloads cleanly.
    import pickle

    assert (
        transfer_manager._download_to_contained_path(pickle.dumps(blob), target) is None
    )
    assert (dest / "a.txt").read_bytes() == b"DATA"

    # Non-exclusive FileExistsError is re-raised rather than converted to skip sentinel.
    with mock.patch.object(
        transfer_manager, "open_for_write_within", side_effect=FileExistsError
    ):
        with pytest.raises(FileExistsError):
            transfer_manager._download_to_contained_path(blob, target)

    # Non-numeric updated.timestamp() skips set_mtime cleanly.
    non_numeric_updated = mock.MagicMock()
    non_numeric_updated.timestamp.return_value = None
    blob_non_numeric = _PickleableDownloadBlob(b"DATA", updated=non_numeric_updated)
    assert (
        transfer_manager._download_to_contained_path(blob_non_numeric, target) is None
    )
    assert (dest / "a.txt").read_bytes() == b"DATA"


def test_download_many_to_path_regular_file_dir_collision_error_types(tmp_path):
    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"DATA"))

    # 1. Destination directory itself is a regular file (create_directories=True) -> FileExistsError.
    file_root = tmp_path / "notes.txt"
    file_root.write_bytes(b"not a dir")
    with pytest.raises(FileExistsError):
        transfer_manager.download_many_to_path(
            bucket,
            ["q1.csv"],
            destination_directory=str(file_root),
            create_directories=True,
            worker_type=transfer_manager.THREAD,
        )

    # 2. Immediate parent folder is a regular file (create_directories=True) -> FileExistsError.
    dest = tmp_path / "downloads"
    dest.mkdir()
    (dest / "reports").write_bytes(b"not a dir")
    with pytest.raises(FileExistsError):
        transfer_manager.download_many_to_path(
            bucket,
            ["reports/q1.csv"],
            destination_directory=str(dest),
            create_directories=True,
            worker_type=transfer_manager.THREAD,
        )

    # 3. Middle parent folder is a regular file (create_directories=True) -> NotADirectoryError.
    with pytest.raises(NotADirectoryError):
        transfer_manager.download_many_to_path(
            bucket,
            ["reports/2026/q1.csv"],
            destination_directory=str(dest),
            create_directories=True,
            worker_type=transfer_manager.THREAD,
        )

    # 4. create_directories=False preserves NotADirectoryError.
    results = transfer_manager.download_many_to_path(
        bucket,
        ["reports/q1.csv"],
        destination_directory=str(dest),
        create_directories=False,
        raise_exception=False,
        worker_type=transfer_manager.THREAD,
    )
    assert len(results) == 1
    assert isinstance(results[0], NotADirectoryError)


@pytest.mark.skipif(os.name == "nt", reason="POSIX chmod 0300/0100 test")
@pytest.mark.parametrize("simulate_no_o_path", [False, True])
@pytest.mark.parametrize("create_directories", [True, False])
def test_download_many_to_path_non_readable_search_only_dirs(
    tmp_path, monkeypatch, simulate_no_o_path, create_directories
):
    """Linux O_PATH succeeds on 0300/0100; without O_PATH fails closed (no fallback)."""
    from google.cloud.storage import _path_containment as pc

    if hasattr(os, "geteuid") and os.geteuid() == 0:  # pragma: NO COVER
        pytest.skip("root bypasses chmod 0300/0100")

    has_o_path = hasattr(os, "O_PATH") and not simulate_no_o_path
    if simulate_no_o_path:
        o_path_bit = getattr(os, "O_PATH", 0)
        monkeypatch.setattr(pc, "_DIR_FLAGS", pc._DIR_FLAGS & ~o_path_bit)

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"SEARCH-ONLY-OK"))

    # 1. Root with mode 0300 (-wx------).
    root_0300 = tmp_path / "root_0300"
    root_0300.mkdir()
    os.chmod(str(root_0300), 0o300)
    try:
        if has_o_path:
            results = transfer_manager.download_many_to_path(
                bucket,
                ["file.txt"],
                destination_directory=str(root_0300),
                create_directories=create_directories,
                raise_exception=False,
                worker_type=transfer_manager.THREAD,
            )
            assert results == [None]
            assert (root_0300 / "file.txt").read_bytes() == b"SEARCH-ONLY-OK"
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
                if create_directories:
                    with pytest.raises(PermissionError):
                        transfer_manager.download_many_to_path(
                            bucket,
                            ["file.txt"],
                            destination_directory=str(root_0300),
                            create_directories=True,
                            raise_exception=False,
                            worker_type=transfer_manager.THREAD,
                        )
                else:
                    results = transfer_manager.download_many_to_path(
                        bucket,
                        ["file.txt"],
                        destination_directory=str(root_0300),
                        create_directories=False,
                        raise_exception=False,
                        worker_type=transfer_manager.THREAD,
                    )
                    assert len(results) == 1
                    assert isinstance(results[0], PermissionError)
    finally:
        os.chmod(str(root_0300), 0o700)

    # 2. Intermediate dir with mode 0100 (--x------) and existing writable leaf (0700).
    root_0100 = tmp_path / "root_0100"
    mid = root_0100 / "mid"
    leaf = mid / "leaf"
    leaf.mkdir(parents=True)
    os.chmod(str(mid), 0o100)
    try:
        if has_o_path:
            results = transfer_manager.download_many_to_path(
                bucket,
                ["mid/leaf/nested.txt"],
                destination_directory=str(root_0100),
                create_directories=create_directories,
                raise_exception=False,
                worker_type=transfer_manager.THREAD,
            )
            assert results == [None]
            assert (leaf / "nested.txt").read_bytes() == b"SEARCH-ONLY-OK"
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
                if create_directories:
                    with pytest.raises(PermissionError):
                        transfer_manager.download_many_to_path(
                            bucket,
                            ["mid/leaf/nested.txt"],
                            destination_directory=str(root_0100),
                            create_directories=True,
                            raise_exception=False,
                            worker_type=transfer_manager.THREAD,
                        )
                else:
                    results = transfer_manager.download_many_to_path(
                        bucket,
                        ["mid/leaf/nested.txt"],
                        destination_directory=str(root_0100),
                        create_directories=False,
                        raise_exception=False,
                        worker_type=transfer_manager.THREAD,
                    )
                    assert len(results) == 1
                    assert isinstance(results[0], PermissionError)
    finally:
        os.chmod(str(mid), 0o700)


def test_download_many_to_path_skip_if_exists_inside_dir_symlink_precheck_warns(
    tmp_path,
):
    """Case C04 (go/py-sdk-tt-cases): inside-dir symlink emits unsafe-path warning, not already-exists."""
    import warnings

    dest = tmp_path / "dest"
    other = dest / "other"
    other.mkdir(parents=True)
    existing = other / "file.txt"
    existing.write_bytes(b"INSIDE-EXISTING")
    sub = dest / "sub"

    real_resolve = transfer_manager._resolve_path

    def plant_inside_symlink_after_resolve(target_dir, blob_path):
        resolved = real_resolve(target_dir, blob_path)
        _create_dir_link(other, sub)
        return resolved

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"OVERWRITTEN"))
    try:
        with (
            mock.patch.object(
                transfer_manager,
                "_resolve_path",
                side_effect=plant_inside_symlink_after_resolve,
            ),
            warnings.catch_warnings(record=True) as w,
        ):
            warnings.simplefilter("always")
            results = transfer_manager.download_many_to_path(
                bucket,
                ["sub/file.txt"],
                destination_directory=str(dest),
                create_directories=False,
                skip_if_exists=True,
                raise_exception=True,
                worker_type=transfer_manager.THREAD,
            )

        assert len(results) == 1
        assert isinstance(results[0], UserWarning)
        assert "will **NOT** be downloaded" in str(results[0])
        assert "already exists" not in str(results[0])
        assert any("will **NOT** be downloaded" in str(item.message) for item in w)
        assert existing.read_bytes() == b"INSIDE-EXISTING"
    finally:
        _remove_link(sub)


def test_download_many_to_path_nonexistent_root_symlink_race_skipped(tmp_path):
    """Raced symlink while creating a nonexistent destination root skips with warning."""
    import warnings

    outside = tmp_path / "outside"
    outside.mkdir()
    raced_parent = tmp_path / "raced_parent"
    dest = raced_parent / "dest"

    real_makedirs_root = transfer_manager.makedirs_root_safely

    def plant_link_before_root_create(root_str):
        _create_dir_link(outside, raced_parent)
        return real_makedirs_root(root_str)

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"PAYLOAD"))
    try:
        with (
            mock.patch.object(
                transfer_manager,
                "makedirs_root_safely",
                side_effect=plant_link_before_root_create,
            ),
            warnings.catch_warnings(record=True) as w,
        ):
            warnings.simplefilter("always")
            results = transfer_manager.download_many_to_path(
                bucket,
                ["file.txt"],
                destination_directory=str(dest),
                create_directories=True,
                raise_exception=True,
                worker_type=transfer_manager.THREAD,
            )

        assert len(results) == 1
        assert isinstance(results[0], UserWarning)
        assert "will **NOT** be downloaded" in str(results[0])
        assert any("will **NOT** be downloaded" in str(item.message) for item in w)
        assert not (outside / "dest").exists()
    finally:
        _remove_link(raced_parent)


def test_download_many_to_path_newly_created_root_swapped_with_real_dir_rejected(
    tmp_path,
):
    """Case C08 (go/py-sdk-tt-cases): newly created root identity is pinned (kills M21)."""
    import warnings

    dest = tmp_path / "brand_new_root"
    other_real = tmp_path / "other_real_dir"
    other_real.mkdir()
    assert not dest.exists()

    real_download_many = transfer_manager.download_many

    def swap_created_root_before_workers(blob_file_pairs, *args, **kwargs):
        # Swap the newly created root with a DIFFERENT real directory (no symlink)
        # before workers open target files; pinned root_id from makedirs_root_safely
        # must catch the swap!
        dest.rename(tmp_path / "brand_new_root_old")
        other_real.rename(dest)
        return real_download_many(blob_file_pairs, *args, **kwargs)

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"PAYLOAD"))
    with (
        mock.patch.object(
            transfer_manager,
            "download_many",
            side_effect=swap_created_root_before_workers,
        ),
        warnings.catch_warnings(record=True) as w,
    ):
        warnings.simplefilter("always")
        results = transfer_manager.download_many_to_path(
            bucket,
            ["first.txt", "second.txt"],
            destination_directory=str(dest),
            create_directories=True,
            raise_exception=True,
            worker_type=transfer_manager.THREAD,
        )

    assert len(results) == 2
    assert all(isinstance(r, UserWarning) for r in results)
    assert all("will **NOT** be downloaded" in str(r) for r in results)
    assert any("will **NOT** be downloaded" in str(item.message) for item in w)
    assert not (dest / "first.txt").exists()
    assert not (dest / "second.txt").exists()


@pytest.mark.parametrize(
    "worker_type", [transfer_manager.THREAD, transfer_manager.PROCESS]
)
@pytest.mark.parametrize(
    "blob_names",
    [
        ["missing.txt", "sub/evil.txt"],
        ["sub/evil.txt", "missing.txt"],
    ],
)
def test_download_many_to_path_toctou_warns_when_sibling_raises(
    tmp_path, worker_type, blob_names
):
    """Case C14 (go/py-sdk-tt-cases): worker skip still warns when a sibling raises."""
    import shutil
    import warnings

    dest = tmp_path / "dest"
    outside = tmp_path / "outside"
    dest.mkdir()
    outside.mkdir()
    victim = outside / "evil.txt"
    victim.write_bytes(b"ORIGINAL")
    sub = dest / "sub"

    real_download_many = transfer_manager.download_many

    def swap_before_workers(blob_file_pairs, *args, **kwargs):
        shutil.rmtree(sub)
        _create_dir_link(outside, sub)
        return real_download_many(blob_file_pairs, *args, **kwargs)

    def _make_blob(name):
        if name == "missing.txt":
            return _PickleableDownloadBlob(
                b"", error=exceptions.NotFound("missing blob")
            )
        return _PickleableDownloadBlob(b"OVERWRITTEN")

    bucket = _StubBucket(_make_blob)

    try:
        with (
            mock.patch.object(
                transfer_manager, "download_many", side_effect=swap_before_workers
            ),
            warnings.catch_warnings(record=True) as w,
            pytest.raises(exceptions.NotFound),
        ):
            warnings.simplefilter("always")
            transfer_manager.download_many_to_path(
                bucket,
                blob_names,
                destination_directory=str(dest),
                create_directories=True,
                raise_exception=True,
                worker_type=worker_type,
            )

        assert any("will **NOT** be downloaded" in str(item.message) for item in w)
        assert victim.read_bytes() == b"ORIGINAL"
    finally:
        _remove_link(sub)


def test_download_many_to_path_raises_first_exception_in_input_order(tmp_path):
    """Case C14 (go/py-sdk-tt-cases): raises the first exception in input order."""
    dest = tmp_path / "dest"
    dest.mkdir()

    def _make_blob(name):
        if name == "first.txt":
            return _PickleableDownloadBlob(
                b"", error=exceptions.Forbidden("first failure")
            )
        return _PickleableDownloadBlob(b"", error=exceptions.NotFound("second failure"))

    bucket = _StubBucket(_make_blob)

    with pytest.raises(exceptions.Forbidden, match="first failure"):
        transfer_manager.download_many_to_path(
            bucket,
            ["first.txt", "second.txt"],
            destination_directory=str(dest),
            raise_exception=True,
            worker_type=transfer_manager.THREAD,
        )


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="POSIX FIFOs only")
@pytest.mark.parametrize(
    "worker_type", [transfer_manager.THREAD, transfer_manager.PROCESS]
)
@pytest.mark.parametrize("raise_exception", [False, True])
def test_download_many_to_path_fifo_skipped_with_warning(
    tmp_path, worker_type, raise_exception
):
    """Case C09 (go/py-sdk-tt-cases): FIFO at leaf does not block and emits parent UserWarning."""
    import threading
    import warnings

    dest = tmp_path / "dest"
    dest.mkdir()
    fifo = dest / "pipe.txt"
    os.mkfifo(str(fifo))

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"PAYLOAD"))
    outcome = {}

    def _run():
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            outcome["results"] = transfer_manager.download_many_to_path(
                bucket,
                ["pipe.txt", "good.txt"],
                destination_directory=str(dest),
                raise_exception=raise_exception,
                worker_type=worker_type,
            )
            outcome["warnings"] = w

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    t.join(timeout=10.0)
    if t.is_alive():  # pragma: NO COVER
        # Unblock any worker stuck opening the FIFO so ProcessPoolExecutor teardown exits cleanly.
        try:
            unblock_fd = os.open(str(fifo), os.O_RDONLY | os.O_NONBLOCK)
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
    assert (dest / "good.txt").read_bytes() == b"PAYLOAD"


def test_download_many_to_path_symlinked_destination_directory_and_ancestor(tmp_path):
    """Case C16 (go/py-sdk-tt-cases): links at or above destination_directory succeed."""
    real_parent = tmp_path / "real_parent"
    real_dest = real_parent / "dest"
    real_dest.mkdir(parents=True)

    link_dest = tmp_path / "link_dest"
    link_parent = tmp_path / "link_parent"
    _create_dir_link(real_dest, link_dest)
    _create_dir_link(real_parent, link_parent)

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"SYMLINK-ROOT-OK"))
    try:
        # 1. destination_directory itself is a directory symlink/junction.
        res1 = transfer_manager.download_many_to_path(
            bucket,
            ["sub/a.txt"],
            destination_directory=str(link_dest),
            create_directories=True,
            raise_exception=True,
            worker_type=transfer_manager.THREAD,
        )
        assert res1 == [None]
        assert (real_dest / "sub" / "a.txt").read_bytes() == b"SYMLINK-ROOT-OK"

        # 2. destination_directory sits beneath a symlinked/junctioned ancestor.
        res2 = transfer_manager.download_many_to_path(
            bucket,
            ["sub/b.txt"],
            destination_directory=str(link_parent / "dest"),
            create_directories=True,
            raise_exception=True,
            worker_type=transfer_manager.THREAD,
        )
        assert res2 == [None]
        assert (real_dest / "sub" / "b.txt").read_bytes() == b"SYMLINK-ROOT-OK"
    finally:
        _remove_link(link_dest)
        _remove_link(link_parent)


def test_download_many_to_path_hard_link_leaf_treated_as_regular_file(tmp_path):
    """Hard links at the destination leaf are treated as regular files (go/py-sdk-tt-cases)."""
    dest = tmp_path / "dest"
    other = tmp_path / "other"
    dest.mkdir()
    other.mkdir()

    orig = other / "linked_target.txt"
    orig.write_bytes(b"OLD-HARDLINK")
    leaf = dest / "hardlink.txt"
    os.link(str(orig), str(leaf))

    bucket = _StubBucket(lambda name: _PickleableDownloadBlob(b"NEW-HARDLINK-CONTENT"))

    # 1. Default overwrite downloads normally and updates the hard-linked file.
    results = transfer_manager.download_many_to_path(
        bucket,
        ["hardlink.txt"],
        destination_directory=str(dest),
        raise_exception=True,
        worker_type=transfer_manager.THREAD,
    )
    assert results == [None]
    assert leaf.read_bytes() == b"NEW-HARDLINK-CONTENT"
    assert orig.read_bytes() == b"NEW-HARDLINK-CONTENT"

    # 2. skip_if_exists=True skips the existing hard link like any regular file.
    skip_results = transfer_manager.download_many_to_path(
        bucket,
        ["hardlink.txt"],
        destination_directory=str(dest),
        skip_if_exists=True,
        raise_exception=True,
        worker_type=transfer_manager.THREAD,
    )
    assert len(skip_results) == 1
    assert isinstance(skip_results[0], UserWarning)
    assert (
        str(skip_results[0])
        == "The blob hardlink.txt is skipped because destination file already exists"
    )
