# Copyright 2017 Google Inc.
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

import base64
import gzip
import hashlib
import http.client
import io
import random
import zlib
from unittest import mock

import brotli
import pytest  # type: ignore
import requests
import urllib3

from google.cloud.storage._media import _helpers
from google.cloud.storage._media.requests import _request_helpers
from google.cloud.storage._media.requests import download as download_mod
from google.cloud.storage.exceptions import DataCorruption
from google.cloud.storage.retry import DEFAULT_RETRY

URL_PREFIX = "https://www.googleapis.com/download/storage/v1/b/{BUCKET}/o/"
EXAMPLE_URL = URL_PREFIX + "{OBJECT}?alt=media"
EXPECTED_TIMEOUT = (61, 60)


class TestDownload(object):
    def test__write_to_stream_no_hash_check(self):
        stream = io.BytesIO()
        download = download_mod.Download(EXAMPLE_URL, stream=stream)

        chunk1 = b"right now, "
        chunk2 = b"but a little later"
        response = _mock_response(chunks=[chunk1, chunk2], headers={})

        ret_val = download._write_to_stream(response)
        assert ret_val is None

        assert stream.getvalue() == chunk1 + chunk2
        assert download._bytes_downloaded == len(chunk1 + chunk2)

        # Check mocks.
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.iter_content.assert_called_once_with(
            chunk_size=_request_helpers._SINGLE_GET_CHUNK_SIZE, decode_unicode=False
        )

    def test__write_to_stream_empty_chunks(self):
        stream = io.BytesIO()
        download = download_mod.Download(EXAMPLE_URL, stream=stream)

        response = _mock_response(chunks=[], headers={})

        ret_val = download._write_to_stream(response)
        assert ret_val is None

        assert stream.getvalue() == b""
        assert download._bytes_downloaded == 0

        # Check mocks.
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.iter_content.assert_called_once_with(
            chunk_size=_request_helpers._SINGLE_GET_CHUNK_SIZE, decode_unicode=False
        )

    @pytest.mark.parametrize("checksum", ["auto", "md5", "crc32c", None])
    def test__write_to_stream_with_hash_check_success(self, checksum):
        stream = io.BytesIO()
        download = download_mod.Download(EXAMPLE_URL, stream=stream, checksum=checksum)

        chunk1 = b"first chunk, count starting at 0. "
        chunk2 = b"second chunk, or chunk 1, which is better? "
        chunk3 = b"ordinals and numerals and stuff."
        header_value = "crc32c=qmNCyg==,md5=fPAJHnnoi/+NadyNxT2c2w=="
        headers = {_helpers._HASH_HEADER: header_value}
        response = _mock_response(chunks=[chunk1, chunk2, chunk3], headers=headers)

        ret_val = download._write_to_stream(response)
        assert ret_val is None

        assert stream.getvalue() == chunk1 + chunk2 + chunk3
        assert download._bytes_downloaded == len(chunk1 + chunk2 + chunk3)
        assert download._checksum_object is not None

        # Check mocks.
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.iter_content.assert_called_once_with(
            chunk_size=_request_helpers._SINGLE_GET_CHUNK_SIZE, decode_unicode=False
        )

    @pytest.mark.parametrize("checksum", ["md5", "crc32c"])
    def test__write_to_stream_with_hash_check_fail(self, checksum):
        stream = io.BytesIO()
        download = download_mod.Download(EXAMPLE_URL, stream=stream, checksum=checksum)

        chunk1 = b"first chunk, count starting at 0. "
        chunk2 = b"second chunk, or chunk 1, which is better? "
        chunk3 = b"ordinals and numerals and stuff."
        bad_checksum = "d3JvbmcgbiBtYWRlIHVwIQ=="
        header_value = "crc32c={bad},md5={bad}".format(bad=bad_checksum)
        headers = {_helpers._HASH_HEADER: header_value}
        response = _mock_response(chunks=[chunk1, chunk2, chunk3], headers=headers)

        with pytest.raises(DataCorruption) as exc_info:
            download._write_to_stream(response)

        assert not download.finished

        error = exc_info.value
        assert error.response is response
        assert len(error.args) == 1
        if checksum == "md5":
            good_checksum = "fPAJHnnoi/+NadyNxT2c2w=="
        else:
            good_checksum = "qmNCyg=="
        msg = download_mod._CHECKSUM_MISMATCH.format(
            EXAMPLE_URL, bad_checksum, good_checksum, checksum_type=checksum.upper()
        )
        assert msg in error.args[0]
        assert (
            f"The download request read {download._bytes_downloaded} bytes of data."
            in error.args[0]
        )

        # Check mocks.
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.iter_content.assert_called_once_with(
            chunk_size=_request_helpers._SINGLE_GET_CHUNK_SIZE, decode_unicode=False
        )

    @pytest.mark.parametrize("checksum", ["md5", "crc32c"])
    def test__write_to_stream_no_checksum_validation_for_partial_response(
        self, checksum
    ):
        stream = io.BytesIO()
        download = download_mod.Download(EXAMPLE_URL, stream=stream, checksum=checksum)

        chunk1 = b"first chunk"
        response = _mock_response(
            status_code=http.client.PARTIAL_CONTENT, chunks=[chunk1]
        )

        # Make sure that the checksum is not validated.
        with mock.patch(
            "google.cloud.storage._media._helpers.prepare_checksum_digest",
            return_value=None,
        ) as prepare_checksum_digest:
            download._write_to_stream(response)
            assert not prepare_checksum_digest.called

        assert not download.finished

        # Check mocks.
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.iter_content.assert_called_once_with(
            chunk_size=_request_helpers._SINGLE_GET_CHUNK_SIZE, decode_unicode=False
        )

    def test__write_to_stream_with_invalid_checksum_type(self):
        BAD_CHECKSUM_TYPE = "badsum"

        stream = io.BytesIO()
        download = download_mod.Download(
            EXAMPLE_URL, stream=stream, checksum=BAD_CHECKSUM_TYPE
        )

        chunk1 = b"first chunk, count starting at 0. "
        chunk2 = b"second chunk, or chunk 1, which is better? "
        chunk3 = b"ordinals and numerals and stuff."
        bad_checksum = "d3JvbmcgbiBtYWRlIHVwIQ=="
        header_value = "crc32c={bad},md5={bad}".format(bad=bad_checksum)
        headers = {_helpers._HASH_HEADER: header_value}
        response = _mock_response(chunks=[chunk1, chunk2, chunk3], headers=headers)

        with pytest.raises(ValueError) as exc_info:
            download._write_to_stream(response)

        assert not download.finished

        error = exc_info.value
        assert error.args[0] == "checksum must be ``'md5'``, ``'crc32c'`` or ``None``"

    @pytest.mark.parametrize("checksum", ["md5", "crc32c"])
    def test__write_to_stream_incomplete_read(self, checksum):
        stream = io.BytesIO()
        download = download_mod.Download(EXAMPLE_URL, stream=stream, checksum=checksum)

        chunk1 = b"first chunk"
        mock_full_content_length = len(chunk1) + 123
        headers = {"x-goog-stored-content-length": mock_full_content_length}
        bad_checksum = "d3JvbmcgbiBtYWRlIHVwIQ=="
        header_value = "crc32c={bad},md5={bad}".format(bad=bad_checksum)
        headers[_helpers._HASH_HEADER] = header_value
        response = _mock_response(chunks=[chunk1], headers=headers)

        with pytest.raises(ConnectionError) as exc_info:
            download._write_to_stream(response)

        assert not download.finished
        error = exc_info.value
        assert (
            f"The download request read {download._bytes_downloaded} bytes of data."
            in error.args[0]
        )

    @pytest.mark.parametrize("checksum", ["auto", "md5", "crc32c", None])
    def test__write_to_stream_single_shot_download(self, checksum):
        stream = io.BytesIO()
        download = download_mod.Download(
            EXAMPLE_URL, stream=stream, checksum=checksum, single_shot_download=True
        )

        chunk1 = b"all at once!"
        response = _mock_response(chunks=[chunk1], headers={})
        ret_val = download._write_to_stream(response)

        assert ret_val is None
        assert stream.getvalue() == chunk1
        assert download._bytes_downloaded == len(chunk1)

        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.raw.read.assert_called_once_with(decode_content=True)

    def _consume_helper(
        self,
        stream=None,
        end=65536,
        headers=None,
        chunks=(),
        response_headers=None,
        checksum="md5",
        timeout=None,
    ):
        download = download_mod.Download(
            EXAMPLE_URL, stream=stream, end=end, headers=headers, checksum=checksum
        )
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_response(
            chunks=chunks, headers=response_headers
        )

        assert not download.finished

        if timeout is not None:
            ret_val = download.consume(transport, timeout=timeout)
        else:
            ret_val = download.consume(transport)

        assert ret_val is transport.request.return_value

        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT if timeout is None else timeout,
        }
        if chunks:
            assert stream is not None
            called_kwargs["stream"] = True

        transport.request.assert_called_once_with("GET", EXAMPLE_URL, **called_kwargs)

        range_bytes = "bytes={:d}-{:d}".format(0, end)
        assert download._headers["range"] == range_bytes
        assert download.finished

        return transport

    def test_consume(self):
        self._consume_helper()

    def test_consume_with_custom_timeout(self):
        self._consume_helper(timeout=14.7)

    @pytest.mark.parametrize("checksum", ["auto", "md5", "crc32c", None])
    def test_consume_with_stream(self, checksum):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        transport = self._consume_helper(
            stream=stream, chunks=chunks, checksum=checksum
        )

        assert stream.getvalue() == b"".join(chunks)

        # Check mocks.
        response = transport.request.return_value
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.iter_content.assert_called_once_with(
            chunk_size=_request_helpers._SINGLE_GET_CHUNK_SIZE, decode_unicode=False
        )

    @pytest.mark.parametrize("checksum", ["md5", "crc32c"])
    def test_consume_with_stream_hash_check_success(self, checksum):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        header_value = "crc32c=UNIQxg==,md5=JvS1wjMvfbCXgEGeaJJLDQ=="
        headers = {_helpers._HASH_HEADER: header_value}
        transport = self._consume_helper(
            stream=stream, chunks=chunks, response_headers=headers, checksum=checksum
        )

        assert stream.getvalue() == b"".join(chunks)

        # Check mocks.
        response = transport.request.return_value
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.iter_content.assert_called_once_with(
            chunk_size=_request_helpers._SINGLE_GET_CHUNK_SIZE, decode_unicode=False
        )

    @pytest.mark.parametrize("checksum", ["md5", "crc32c"])
    def test_consume_with_stream_hash_check_fail(self, checksum):
        stream = io.BytesIO()
        download = download_mod.Download(EXAMPLE_URL, stream=stream, checksum=checksum)

        chunks = (b"zero zero", b"niner tango")
        bad_checksum = "anVzdCBub3QgdGhpcyAxLA=="
        header_value = "crc32c={bad},md5={bad}".format(bad=bad_checksum)
        headers = {_helpers._HASH_HEADER: header_value}
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_response(chunks=chunks, headers=headers)

        assert not download.finished
        with pytest.raises(DataCorruption) as exc_info:
            download.consume(transport)

        assert stream.getvalue() == b"".join(chunks)
        assert download.finished
        assert download._headers == {}

        error = exc_info.value
        assert error.response is transport.request.return_value
        assert len(error.args) == 1
        if checksum == "md5":
            good_checksum = "1A/dxEpys717C6FH7FIWDw=="
        else:
            good_checksum = "GvNZlg=="
        msg = download_mod._CHECKSUM_MISMATCH.format(
            EXAMPLE_URL, bad_checksum, good_checksum, checksum_type=checksum.upper()
        )
        assert msg in error.args[0]
        assert (
            f"The download request read {download._bytes_downloaded} bytes of data."
            in error.args[0]
        )

        # Check mocks.
        transport.request.assert_called_once_with(
            "GET",
            EXAMPLE_URL,
            data=None,
            headers={},
            stream=True,
            timeout=EXPECTED_TIMEOUT,
        )

    def test_consume_with_headers(self):
        headers = {}  # Empty headers
        end = 16383
        self._consume_helper(end=end, headers=headers)
        range_bytes = "bytes={:d}-{:d}".format(0, end)
        # Make sure the headers have been modified.
        assert headers == {"range": range_bytes}

    def test_consume_gets_generation_from_url(self):
        GENERATION_VALUE = 1641590104888641
        url = EXAMPLE_URL + f"&generation={GENERATION_VALUE}"
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")

        download = download_mod.Download(
            url, stream=stream, end=65536, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_response(chunks=chunks, headers=None)

        assert not download.finished
        assert download._object_generation is None

        ret_val = download.consume(transport)

        assert download._object_generation == GENERATION_VALUE
        assert ret_val is transport.request.return_value
        assert stream.getvalue() == b"".join(chunks)

        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT,
            "stream": True,
        }
        transport.request.assert_called_once_with("GET", url, **called_kwargs)

    def test_consume_gets_generation_from_headers(self):
        GENERATION_VALUE = 1641590104888641
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")

        download = download_mod.Download(
            EXAMPLE_URL, stream=stream, end=65536, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])
        headers = {_helpers._GENERATION_HEADER: GENERATION_VALUE}
        transport.request.return_value = _mock_response(chunks=chunks, headers=headers)

        assert not download.finished
        assert download._object_generation is None

        ret_val = download.consume(transport)

        assert download._object_generation == GENERATION_VALUE
        assert ret_val is transport.request.return_value
        assert stream.getvalue() == b"".join(chunks)

        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT,
            "stream": True,
        }
        transport.request.assert_called_once_with("GET", EXAMPLE_URL, **called_kwargs)

    def test_consume_w_object_generation(self):
        GENERATION_VALUE = 1641590104888641
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        end = 65536

        download = download_mod.Download(
            EXAMPLE_URL, stream=stream, end=end, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_response(chunks=chunks, headers=None)

        assert download._object_generation is None

        # Mock a retry operation with object generation retrieved and bytes already downloaded in the stream
        download._object_generation = GENERATION_VALUE
        offset = 256
        download._bytes_downloaded = offset
        download.consume(transport)

        expected_url = EXAMPLE_URL + f"&generation={GENERATION_VALUE}"
        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT,
            "stream": True,
        }
        transport.request.assert_called_once_with("GET", expected_url, **called_kwargs)
        range_bytes = "bytes={:d}-{:d}".format(offset, end)
        assert download._headers["range"] == range_bytes

    def test_consume_w_bytes_downloaded(self):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        end = 65536

        download = download_mod.Download(
            EXAMPLE_URL, stream=stream, end=end, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_response(chunks=chunks, headers=None)

        assert download._bytes_downloaded == 0

        # Mock a retry operation with bytes already downloaded in the stream and checksum stored
        offset = 256
        download._bytes_downloaded = offset
        download._expected_checksum = None
        download._checksum_object = _helpers._DoNothingHash()
        download.consume(transport)

        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT,
            "stream": True,
        }
        transport.request.assert_called_once_with("GET", EXAMPLE_URL, **called_kwargs)
        range_bytes = "bytes={:d}-{:d}".format(offset, end)
        assert download._headers["range"] == range_bytes

    def test_consume_w_bytes_downloaded_range_read(self):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        start = 1024
        end = 65536

        download = download_mod.Download(
            EXAMPLE_URL,
            stream=stream,
            start=start,
            end=end,
            headers=None,
            checksum="md5",
        )
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_response(chunks=chunks, headers=None)

        assert download._bytes_downloaded == 0

        # Mock a retry operation with bytes already downloaded in the stream and checksum stored
        offset = 256
        download._bytes_downloaded = offset
        download._expected_checksum = None
        download._checksum_object = _helpers._DoNothingHash()
        download.consume(transport)

        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT,
            "stream": True,
        }
        transport.request.assert_called_once_with("GET", EXAMPLE_URL, **called_kwargs)
        range_bytes = "bytes={:d}-{:d}".format(offset + start, end)
        assert download._headers["range"] == range_bytes

    def test_consume_gzip_skips_bytes_downloaded(self):
        stream = io.BytesIO()
        stream.write(b"up down ch")
        chunks = (b"up down ", b"charlie ", b"brown")

        download = download_mod.Download(
            EXAMPLE_URL, stream=stream, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])

        # Mock a decompressive transcoding retry operation with bytes already downloaded in the stream
        headers = {_helpers._STORED_CONTENT_ENCODING_HEADER: "gzip"}
        transport.request.return_value = _mock_response(chunks=chunks, headers=headers)
        offset = 10
        download._bytes_downloaded = offset
        download._unpacked_crc = zlib.crc32(b"up down ch")
        download.consume(transport)

        assert stream.getvalue() == b"".join(chunks)
        assert download._bytes_downloaded == len(b"".join(chunks))

    def test_consume_gzip_reset_stream_error(self):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        end = 65536

        download = download_mod.Download(
            EXAMPLE_URL, stream=stream, end=end, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])

        # Mock a stream seek error while resuming a decompressive transcoding download
        stream.seek = mock.Mock(side_effect=OSError("mock stream seek error"))
        headers = {_helpers._STORED_CONTENT_ENCODING_HEADER: "gzip"}
        transport.request.return_value = _mock_response(chunks=chunks, headers=headers)
        offset = 16
        download._bytes_downloaded = offset
        with pytest.raises(Exception):
            download.consume(transport)


class TestRawDownload(object):
    def test__write_to_stream_no_hash_check(self):
        stream = io.BytesIO()
        download = download_mod.RawDownload(EXAMPLE_URL, stream=stream)

        chunk1 = b"right now, "
        chunk2 = b"but a little later"
        response = _mock_raw_response(chunks=[chunk1, chunk2], headers={})

        ret_val = download._write_to_stream(response)
        assert ret_val is None

        assert stream.getvalue() == chunk1 + chunk2
        assert download._bytes_downloaded == len(chunk1 + chunk2)

        # Check mocks.
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.raw.stream.assert_called_once_with(
            _request_helpers._SINGLE_GET_CHUNK_SIZE, decode_content=False
        )

    @pytest.mark.parametrize("checksum", ["auto", "md5", "crc32c", None])
    def test__write_to_stream_with_hash_check_success(self, checksum):
        stream = io.BytesIO()
        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, checksum=checksum
        )

        chunk1 = b"first chunk, count starting at 0. "
        chunk2 = b"second chunk, or chunk 1, which is better? "
        chunk3 = b"ordinals and numerals and stuff."
        header_value = "crc32c=qmNCyg==,md5=fPAJHnnoi/+NadyNxT2c2w=="
        headers = {_helpers._HASH_HEADER: header_value}
        response = _mock_raw_response(chunks=[chunk1, chunk2, chunk3], headers=headers)

        ret_val = download._write_to_stream(response)
        assert ret_val is None

        assert stream.getvalue() == chunk1 + chunk2 + chunk3
        assert download._bytes_downloaded == len(chunk1 + chunk2 + chunk3)
        assert download._checksum_object is not None

        # Check mocks.
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.raw.stream.assert_called_once_with(
            _request_helpers._SINGLE_GET_CHUNK_SIZE, decode_content=False
        )

    @pytest.mark.parametrize("checksum", ["md5", "crc32c"])
    def test__write_to_stream_with_hash_check_fail(self, checksum):
        stream = io.BytesIO()
        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, checksum=checksum
        )

        chunk1 = b"first chunk, count starting at 0. "
        chunk2 = b"second chunk, or chunk 1, which is better? "
        chunk3 = b"ordinals and numerals and stuff."
        bad_checksum = "d3JvbmcgbiBtYWRlIHVwIQ=="
        header_value = "crc32c={bad},md5={bad}".format(bad=bad_checksum)
        headers = {_helpers._HASH_HEADER: header_value}
        response = _mock_raw_response(chunks=[chunk1, chunk2, chunk3], headers=headers)

        with pytest.raises(DataCorruption) as exc_info:
            download._write_to_stream(response)

        assert not download.finished

        error = exc_info.value
        assert error.response is response
        assert len(error.args) == 1
        if checksum == "md5":
            good_checksum = "fPAJHnnoi/+NadyNxT2c2w=="
        else:
            good_checksum = "qmNCyg=="
        msg = download_mod._CHECKSUM_MISMATCH.format(
            EXAMPLE_URL, bad_checksum, good_checksum, checksum_type=checksum.upper()
        )
        assert msg in error.args[0]
        assert (
            f"The download request read {download._bytes_downloaded} bytes of data."
            in error.args[0]
        )

        # Check mocks.
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.raw.stream.assert_called_once_with(
            _request_helpers._SINGLE_GET_CHUNK_SIZE, decode_content=False
        )

    def test__write_to_stream_with_invalid_checksum_type(self):
        BAD_CHECKSUM_TYPE = "badsum"

        stream = io.BytesIO()
        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, checksum=BAD_CHECKSUM_TYPE
        )

        chunk1 = b"first chunk, count starting at 0. "
        chunk2 = b"second chunk, or chunk 1, which is better? "
        chunk3 = b"ordinals and numerals and stuff."
        bad_checksum = "d3JvbmcgbiBtYWRlIHVwIQ=="
        header_value = "crc32c={bad},md5={bad}".format(bad=bad_checksum)
        headers = {_helpers._HASH_HEADER: header_value}
        response = _mock_response(chunks=[chunk1, chunk2, chunk3], headers=headers)

        with pytest.raises(ValueError) as exc_info:
            download._write_to_stream(response)

        assert not download.finished

        error = exc_info.value
        assert error.args[0] == "checksum must be ``'md5'``, ``'crc32c'`` or ``None``"

    @pytest.mark.parametrize("checksum", ["md5", "crc32c"])
    def test__write_to_stream_incomplete_read(self, checksum):
        stream = io.BytesIO()
        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, checksum=checksum
        )

        chunk1 = b"first chunk"
        mock_full_content_length = len(chunk1) + 123
        headers = {"x-goog-stored-content-length": mock_full_content_length}
        bad_checksum = "d3JvbmcgbiBtYWRlIHVwIQ=="
        header_value = "crc32c={bad},md5={bad}".format(bad=bad_checksum)
        headers[_helpers._HASH_HEADER] = header_value
        response = _mock_raw_response(chunks=[chunk1], headers=headers)

        with pytest.raises(ConnectionError) as exc_info:
            download._write_to_stream(response)

        assert not download.finished
        error = exc_info.value
        assert (
            f"The download request read {download._bytes_downloaded} bytes of data."
            in error.args[0]
        )

    def test__write_to_stream_single_shot_download(self):
        stream = io.BytesIO()
        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, single_shot_download=True
        )

        chunk1 = b"all at once, raw!"
        response = _mock_raw_response(chunks=[chunk1], headers={})
        ret_val = download._write_to_stream(response)

        assert ret_val is None
        assert stream.getvalue() == chunk1
        assert download._bytes_downloaded == len(chunk1)

        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.raw.read.assert_called_once_with()

    def _consume_helper(
        self,
        stream=None,
        end=65536,
        headers=None,
        chunks=(),
        response_headers=None,
        checksum=None,
        timeout=None,
    ):
        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, end=end, headers=headers, checksum=checksum
        )
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_raw_response(
            chunks=chunks, headers=response_headers
        )

        assert not download.finished

        if timeout is not None:
            ret_val = download.consume(transport, timeout=timeout)
        else:
            ret_val = download.consume(transport)

        assert ret_val is transport.request.return_value

        if chunks:
            assert stream is not None
        transport.request.assert_called_once_with(
            "GET",
            EXAMPLE_URL,
            data=None,
            headers=download._headers,
            stream=True,
            timeout=EXPECTED_TIMEOUT if timeout is None else timeout,
        )

        range_bytes = "bytes={:d}-{:d}".format(0, end)
        assert download._headers["range"] == range_bytes
        assert download.finished

        return transport

    def test_consume(self):
        self._consume_helper()

    def test_consume_with_custom_timeout(self):
        self._consume_helper(timeout=14.7)

    @pytest.mark.parametrize("checksum", ["auto", "md5", "crc32c", None])
    def test_consume_with_stream(self, checksum):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        transport = self._consume_helper(
            stream=stream, chunks=chunks, checksum=checksum
        )

        assert stream.getvalue() == b"".join(chunks)

        # Check mocks.
        response = transport.request.return_value
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.raw.stream.assert_called_once_with(
            _request_helpers._SINGLE_GET_CHUNK_SIZE, decode_content=False
        )

    @pytest.mark.parametrize("checksum", ["md5", "crc32c"])
    def test_consume_with_stream_hash_check_success(self, checksum):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        header_value = "crc32c=UNIQxg==,md5=JvS1wjMvfbCXgEGeaJJLDQ=="
        headers = {_helpers._HASH_HEADER: header_value}
        transport = self._consume_helper(
            stream=stream, chunks=chunks, response_headers=headers, checksum=checksum
        )

        assert stream.getvalue() == b"".join(chunks)

        # Check mocks.
        response = transport.request.return_value
        response.__enter__.assert_called_once_with()
        response.__exit__.assert_called_once_with(None, None, None)
        response.raw.stream.assert_called_once_with(
            _request_helpers._SINGLE_GET_CHUNK_SIZE, decode_content=False
        )

    @pytest.mark.parametrize("checksum", ["md5", "crc32c"])
    def test_consume_with_stream_hash_check_fail(self, checksum):
        stream = io.BytesIO()
        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, checksum=checksum
        )

        chunks = (b"zero zero", b"niner tango")
        bad_checksum = "anVzdCBub3QgdGhpcyAxLA=="
        header_value = "crc32c={bad},md5={bad}".format(bad=bad_checksum)
        headers = {_helpers._HASH_HEADER: header_value}
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_raw_response(
            chunks=chunks, headers=headers
        )

        assert not download.finished
        with pytest.raises(DataCorruption) as exc_info:
            download.consume(transport)

        assert stream.getvalue() == b"".join(chunks)
        assert download.finished
        assert download._headers == {}

        error = exc_info.value
        assert error.response is transport.request.return_value
        assert len(error.args) == 1
        if checksum == "md5":
            good_checksum = "1A/dxEpys717C6FH7FIWDw=="
        else:
            good_checksum = "GvNZlg=="
        msg = download_mod._CHECKSUM_MISMATCH.format(
            EXAMPLE_URL, bad_checksum, good_checksum, checksum_type=checksum.upper()
        )
        assert msg in error.args[0]
        assert (
            f"The download request read {download._bytes_downloaded} bytes of data."
            in error.args[0]
        )

        # Check mocks.
        transport.request.assert_called_once_with(
            "GET",
            EXAMPLE_URL,
            data=None,
            headers={},
            stream=True,
            timeout=EXPECTED_TIMEOUT,
        )

    def test_consume_with_headers(self):
        headers = {}  # Empty headers
        end = 16383
        self._consume_helper(end=end, headers=headers)
        range_bytes = "bytes={:d}-{:d}".format(0, end)
        # Make sure the headers have been modified.
        assert headers == {"range": range_bytes}

    def test_consume_gets_generation_from_url(self):
        GENERATION_VALUE = 1641590104888641
        url = EXAMPLE_URL + f"&generation={GENERATION_VALUE}"
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")

        download = download_mod.RawDownload(
            url, stream=stream, end=65536, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_raw_response(chunks=chunks, headers=None)

        assert not download.finished
        assert download._object_generation is None

        ret_val = download.consume(transport)

        assert download._object_generation == GENERATION_VALUE
        assert ret_val is transport.request.return_value
        assert stream.getvalue() == b"".join(chunks)

        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT,
            "stream": True,
        }
        transport.request.assert_called_once_with("GET", url, **called_kwargs)

    def test_consume_gets_generation_from_headers(self):
        GENERATION_VALUE = 1641590104888641
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")

        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, end=65536, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])
        headers = {_helpers._GENERATION_HEADER: GENERATION_VALUE}
        transport.request.return_value = _mock_raw_response(
            chunks=chunks, headers=headers
        )

        assert not download.finished
        assert download._object_generation is None

        ret_val = download.consume(transport)

        assert download._object_generation == GENERATION_VALUE
        assert ret_val is transport.request.return_value
        assert stream.getvalue() == b"".join(chunks)

        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT,
            "stream": True,
        }
        transport.request.assert_called_once_with("GET", EXAMPLE_URL, **called_kwargs)

    def test_consume_w_object_generation(self):
        GENERATION_VALUE = 1641590104888641
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        end = 65536

        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, end=end, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_raw_response(chunks=chunks, headers=None)

        assert download._object_generation is None

        # Mock a retry operation with object generation retrieved and bytes already downloaded in the stream
        download._object_generation = GENERATION_VALUE
        offset = 256
        download._bytes_downloaded = offset
        download.consume(transport)

        expected_url = EXAMPLE_URL + f"&generation={GENERATION_VALUE}"
        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT,
            "stream": True,
        }
        transport.request.assert_called_once_with("GET", expected_url, **called_kwargs)
        range_bytes = "bytes={:d}-{:d}".format(offset, end)
        assert download._headers["range"] == range_bytes

    def test_consume_w_bytes_downloaded(self):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        end = 65536

        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, end=end, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_raw_response(chunks=chunks, headers=None)

        assert download._bytes_downloaded == 0

        # Mock a retry operation with bytes already downloaded in the stream and checksum stored
        offset = 256
        download._bytes_downloaded = offset
        download._expected_checksum = None
        download._checksum_object = _helpers._DoNothingHash()
        download.consume(transport)

        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT,
            "stream": True,
        }
        transport.request.assert_called_once_with("GET", EXAMPLE_URL, **called_kwargs)
        range_bytes = "bytes={:d}-{:d}".format(offset, end)
        assert download._headers["range"] == range_bytes

    def test_consume_w_bytes_downloaded_range_read(self):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        start = 1024
        end = 65536

        download = download_mod.RawDownload(
            EXAMPLE_URL,
            stream=stream,
            start=start,
            end=end,
            headers=None,
            checksum="md5",
        )
        transport = mock.Mock(spec=["request"])
        transport.request.return_value = _mock_raw_response(chunks=chunks, headers=None)

        assert download._bytes_downloaded == 0

        # Mock a retry operation with bytes already downloaded in the stream and checksum stored
        offset = 256
        download._bytes_downloaded = offset
        download._expected_checksum = None
        download._checksum_object = _helpers._DoNothingHash()
        download.consume(transport)

        called_kwargs = {
            "data": None,
            "headers": download._headers,
            "timeout": EXPECTED_TIMEOUT,
            "stream": True,
        }
        transport.request.assert_called_once_with("GET", EXAMPLE_URL, **called_kwargs)
        range_bytes = "bytes={:d}-{:d}".format(start + offset, end)
        assert download._headers["range"] == range_bytes

    def test_consume_gzip_reset_stream_w_bytes_downloaded(self):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        end = 65536

        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, end=end, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])

        # Mock a decompressive transcoding retry operation with bytes already downloaded in the stream
        headers = {_helpers._STORED_CONTENT_ENCODING_HEADER: "gzip"}
        transport.request.return_value = _mock_raw_response(
            chunks=chunks, headers=headers
        )
        offset = 16
        download._bytes_downloaded = offset
        download.consume(transport)

        assert stream.getvalue() == b"".join(chunks)
        assert download._bytes_downloaded == len(b"".join(chunks))

    def test_consume_gzip_reset_stream_error(self):
        stream = io.BytesIO()
        chunks = (b"up down ", b"charlie ", b"brown")
        end = 65536

        download = download_mod.RawDownload(
            EXAMPLE_URL, stream=stream, end=end, headers=None, checksum="md5"
        )
        transport = mock.Mock(spec=["request"])

        # Mock a stream seek error while resuming a decompressive transcoding download
        stream.seek = mock.Mock(side_effect=OSError("mock stream seek error"))
        headers = {_helpers._STORED_CONTENT_ENCODING_HEADER: "gzip"}
        transport.request.return_value = _mock_raw_response(
            chunks=chunks, headers=headers
        )
        offset = 16
        download._bytes_downloaded = offset
        with pytest.raises(Exception):
            download.consume(transport)


class TestChunkedDownload(object):
    @staticmethod
    def _response_content_range(start_byte, end_byte, total_bytes):
        return "bytes {:d}-{:d}/{:d}".format(start_byte, end_byte, total_bytes)

    def _response_headers(self, start_byte, end_byte, total_bytes):
        content_length = end_byte - start_byte + 1
        resp_range = self._response_content_range(start_byte, end_byte, total_bytes)
        return {
            "content-length": "{:d}".format(content_length),
            "content-range": resp_range,
        }

    def _mock_response(
        self, start_byte, end_byte, total_bytes, content=None, status_code=None
    ):
        response_headers = self._response_headers(start_byte, end_byte, total_bytes)
        return mock.Mock(
            content=content,
            headers=response_headers,
            status_code=status_code,
            spec=["content", "headers", "status_code"],
        )

    def test_consume_next_chunk_already_finished(self):
        download = download_mod.ChunkedDownload(EXAMPLE_URL, 512, None)
        download._finished = True
        with pytest.raises(ValueError):
            download.consume_next_chunk(None)

    def _mock_transport(self, start, chunk_size, total_bytes, content=b""):
        transport = mock.Mock(spec=["request"])
        assert len(content) == chunk_size
        transport.request.return_value = self._mock_response(
            start,
            start + chunk_size - 1,
            total_bytes,
            content=content,
            status_code=int(http.client.OK),
        )

        return transport

    def test_consume_next_chunk(self):
        start = 1536
        stream = io.BytesIO()
        data = b"Just one chunk."
        chunk_size = len(data)
        download = download_mod.ChunkedDownload(
            EXAMPLE_URL, chunk_size, stream, start=start
        )
        total_bytes = 16384
        transport = self._mock_transport(start, chunk_size, total_bytes, content=data)

        # Verify the internal state before consuming a chunk.
        assert not download.finished
        assert download.bytes_downloaded == 0
        assert download.total_bytes is None
        # Actually consume the chunk and check the output.
        ret_val = download.consume_next_chunk(transport)
        assert ret_val is transport.request.return_value
        range_bytes = "bytes={:d}-{:d}".format(start, start + chunk_size - 1)
        download_headers = {"range": range_bytes}
        transport.request.assert_called_once_with(
            "GET",
            EXAMPLE_URL,
            data=None,
            headers=download_headers,
            timeout=EXPECTED_TIMEOUT,
        )
        assert stream.getvalue() == data
        # Go back and check the internal state after consuming the chunk.
        assert not download.finished
        assert download.bytes_downloaded == chunk_size
        assert download.total_bytes == total_bytes

    def test_consume_next_chunk_with_custom_timeout(self):
        start = 1536
        stream = io.BytesIO()
        data = b"Just one chunk."
        chunk_size = len(data)
        download = download_mod.ChunkedDownload(
            EXAMPLE_URL, chunk_size, stream, start=start
        )
        total_bytes = 16384
        transport = self._mock_transport(start, chunk_size, total_bytes, content=data)

        # Actually consume the chunk and check the output.
        download.consume_next_chunk(transport, timeout=14.7)

        range_bytes = "bytes={:d}-{:d}".format(start, start + chunk_size - 1)
        download_headers = {"range": range_bytes}
        transport.request.assert_called_once_with(
            "GET",
            EXAMPLE_URL,
            data=None,
            headers=download_headers,
            timeout=14.7,
        )


class TestRawChunkedDownload(object):
    @staticmethod
    def _response_content_range(start_byte, end_byte, total_bytes):
        return "bytes {:d}-{:d}/{:d}".format(start_byte, end_byte, total_bytes)

    def _response_headers(self, start_byte, end_byte, total_bytes):
        content_length = end_byte - start_byte + 1
        resp_range = self._response_content_range(start_byte, end_byte, total_bytes)
        return {
            "content-length": "{:d}".format(content_length),
            "content-range": resp_range,
        }

    def _mock_response(
        self, start_byte, end_byte, total_bytes, content=None, status_code=None
    ):
        response_headers = self._response_headers(start_byte, end_byte, total_bytes)
        return mock.Mock(
            _content=content,
            headers=response_headers,
            status_code=status_code,
            spec=["_content", "headers", "status_code"],
        )

    def test_consume_next_chunk_already_finished(self):
        download = download_mod.RawChunkedDownload(EXAMPLE_URL, 512, None)
        download._finished = True
        with pytest.raises(ValueError):
            download.consume_next_chunk(None)

    def _mock_transport(self, start, chunk_size, total_bytes, content=b""):
        transport = mock.Mock(spec=["request"])
        assert len(content) == chunk_size
        transport.request.return_value = self._mock_response(
            start,
            start + chunk_size - 1,
            total_bytes,
            content=content,
            status_code=int(http.client.OK),
        )

        return transport

    def test_consume_next_chunk(self):
        start = 1536
        stream = io.BytesIO()
        data = b"Just one chunk."
        chunk_size = len(data)
        download = download_mod.RawChunkedDownload(
            EXAMPLE_URL, chunk_size, stream, start=start
        )
        total_bytes = 16384
        transport = self._mock_transport(start, chunk_size, total_bytes, content=data)

        # Verify the internal state before consuming a chunk.
        assert not download.finished
        assert download.bytes_downloaded == 0
        assert download.total_bytes is None
        # Actually consume the chunk and check the output.
        ret_val = download.consume_next_chunk(transport)
        assert ret_val is transport.request.return_value
        range_bytes = "bytes={:d}-{:d}".format(start, start + chunk_size - 1)
        download_headers = {"range": range_bytes}
        transport.request.assert_called_once_with(
            "GET",
            EXAMPLE_URL,
            data=None,
            headers=download_headers,
            stream=True,
            timeout=EXPECTED_TIMEOUT,
        )
        assert stream.getvalue() == data
        # Go back and check the internal state after consuming the chunk.
        assert not download.finished
        assert download.bytes_downloaded == chunk_size
        assert download.total_bytes == total_bytes

    def test_consume_next_chunk_with_custom_timeout(self):
        start = 1536
        stream = io.BytesIO()
        data = b"Just one chunk."
        chunk_size = len(data)
        download = download_mod.RawChunkedDownload(
            EXAMPLE_URL, chunk_size, stream, start=start
        )
        total_bytes = 16384
        transport = self._mock_transport(start, chunk_size, total_bytes, content=data)

        # Actually consume the chunk and check the output.
        download.consume_next_chunk(transport, timeout=14.7)

        range_bytes = "bytes={:d}-{:d}".format(start, start + chunk_size - 1)
        download_headers = {"range": range_bytes}
        transport.request.assert_called_once_with(
            "GET",
            EXAMPLE_URL,
            data=None,
            headers=download_headers,
            stream=True,
            timeout=14.7,
        )
        assert stream.getvalue() == data
        # Go back and check the internal state after consuming the chunk.
        assert not download.finished
        assert download.bytes_downloaded == chunk_size
        assert download.total_bytes == total_bytes


class _BrokenBody(io.BytesIO):
    """A response body whose connection breaks after the last byte."""

    def read(self, amt=None):
        data = super().read(amt)
        if amt is None or not data:
            raise ConnectionResetError()
        return data


def _make_transport(*responses):
    """A transport that sends the responses, and the headers and URL it was asked with.

    Each response is a tuple of status code, headers and body.
    """
    requested = []

    def request(method, url, headers=None, **kwargs):
        status_code, response_headers, body = responses[len(requested)]
        requested.append({**headers, "url": url})
        response = requests.Response()
        response.status_code = int(status_code)
        response.headers.update(response_headers)
        response.raw = urllib3.HTTPResponse(
            body, headers=response_headers, preload_content=False
        )
        return response

    return mock.Mock(request=request, spec=["request"]), requested


_CONTENT = random.Random(1).randbytes(200_000)
_FAST_RETRY = DEFAULT_RETRY.with_delay(initial=0.001).with_timeout(5)
_UNPACKED_HEADERS = {_helpers._STORED_CONTENT_ENCODING_HEADER: "gzip"}
_GZIP_HEADERS = {"content-encoding": "gzip", **_UNPACKED_HEADERS}


def _md5_header(data):
    return "md5=" + base64.b64encode(hashlib.md5(data).digest()).decode()


@pytest.mark.parametrize("single_shot_download", [False, True])
@pytest.mark.parametrize("received", [5000, 150_000])
@pytest.mark.parametrize(
    "encoding,compress", [("gzip", gzip.compress), ("br", brotli.compress)]
)
def test_consume_compressed_object_after_broken_connection(
    encoding, compress, received, single_shot_download
):
    stored = compress(_CONTENT)
    headers = {
        "content-encoding": encoding,
        _helpers._STORED_CONTENT_ENCODING_HEADER: encoding,
        _helpers._HASH_HEADER: _md5_header(stored),
    }
    transport, requested = _make_transport(
        (http.client.OK, headers, _BrokenBody(stored[:received])),
        (http.client.OK, headers, io.BytesIO(stored)),
    )
    stream = mock.Mock(spec=["write"])  # Can't seek.
    download = download_mod.Download(
        EXAMPLE_URL,
        stream=stream,
        checksum="md5",
        retry=_FAST_RETRY,
        single_shot_download=single_shot_download,
    )
    download.consume(transport)

    writes = [call.args[0] for call in stream.write.call_args_list]
    assert b"".join(writes) == _CONTENT
    assert len(requested) == 2
    assert "range" not in requested[1]


class _SimpleStream(io.BytesIO):
    """A stream like many wrappers: seek() only takes a position."""

    def seek(self, position):
        return super().seek(position)


def test_consume_transcoded_object_after_broken_connection():
    transport, requested = _make_transport(
        (http.client.OK, _UNPACKED_HEADERS, _BrokenBody(_CONTENT[:50_000])),
        (http.client.OK, _UNPACKED_HEADERS, io.BytesIO(_CONTENT)),
    )
    stream = _SimpleStream()
    download = download_mod.Download(
        EXAMPLE_URL, stream=stream, checksum=None, retry=_FAST_RETRY
    )
    download.consume(transport)

    assert stream.getvalue() == _CONTENT
    assert len(requested) == 2
    assert "range" not in requested[1]


@pytest.mark.parametrize(
    "download_class", [download_mod.Download, download_mod.RawDownload]
)
def test_consume_resumes_generation_of_first_bytes(download_class):
    # The object is overwritten between a drop before the first byte and the next.
    first = {_helpers._GENERATION_HEADER: "1"}
    second = {_helpers._GENERATION_HEADER: "2"}
    transport, requested = _make_transport(
        (http.client.OK, first, _BrokenBody()),
        (http.client.OK, second, _BrokenBody(_CONTENT[:131_072])),
        (http.client.PARTIAL_CONTENT, second, io.BytesIO(_CONTENT[131_072:])),
    )
    stream = io.BytesIO()
    download = download_class(EXAMPLE_URL, stream=stream, retry=_FAST_RETRY)
    download.consume(transport)

    assert stream.getvalue() == _CONTENT
    urls = [headers["url"] for headers in requested]
    assert "generation" not in urls[1]
    assert urls[2].endswith("&generation=2")


def test_consume_resumes_generation_of_later_response():
    # Only the first response has no generation header.
    second = {_helpers._GENERATION_HEADER: "2"}
    transport, requested = _make_transport(
        (http.client.OK, {}, _BrokenBody(_CONTENT[:65_536])),
        (http.client.PARTIAL_CONTENT, second, _BrokenBody(_CONTENT[65_536:131_072])),
        (http.client.PARTIAL_CONTENT, second, io.BytesIO(_CONTENT[131_072:])),
    )
    stream = io.BytesIO()
    download = download_mod.Download(EXAMPLE_URL, stream=stream, retry=_FAST_RETRY)
    download.consume(transport)

    assert stream.getvalue() == _CONTENT
    assert requested[2]["url"].endswith("&generation=2")


def test_consume_transcoded_object_twice_into_one_stream():
    transport, _ = _make_transport(
        (http.client.OK, _UNPACKED_HEADERS, _BrokenBody(_CONTENT[:50_000])),
        (http.client.OK, _UNPACKED_HEADERS, io.BytesIO(_CONTENT)),
    )
    stream = io.BytesIO()
    first = download_mod.Download(EXAMPLE_URL, stream=stream, retry=None)
    with pytest.raises(requests.exceptions.ChunkedEncodingError):
        first.consume(transport)
    second = download_mod.Download(EXAMPLE_URL, stream=stream, retry=None)
    second.consume(transport)

    assert stream.getvalue() == _CONTENT


def test_consume_range_into_stream_without_seek():
    stored = gzip.compress(_CONTENT)
    transport, _ = _make_transport(
        (http.client.PARTIAL_CONTENT, _GZIP_HEADERS, _BrokenBody(stored[:90_000])),
        (http.client.OK, _UNPACKED_HEADERS, io.BytesIO(_CONTENT)),
    )
    stream = mock.Mock(spec=["write"])  # Can't seek.
    download = download_mod.Download(
        EXAMPLE_URL,
        stream=stream,
        start=0,
        end=99_999,
        checksum=None,
        retry=_FAST_RETRY,
    )
    # The retry gets the whole object, unpacked, instead of the range.
    with pytest.raises(Exception, match="Incomplete download"):
        download.consume(transport)

    writes = [call.args[0] for call in stream.write.call_args_list]
    assert len(b"".join(writes)) <= 90_000


def test_consume_transcoded_range_after_broken_connection():
    headers = {**_UNPACKED_HEADERS, "content-range": "bytes 1000-99999/200000"}
    transport, requested = _make_transport(
        (http.client.PARTIAL_CONTENT, headers, _BrokenBody(_CONTENT[1000:90_000])),
        (http.client.PARTIAL_CONTENT, headers, io.BytesIO(_CONTENT[1000:100_000])),
    )
    stream = io.BytesIO()
    download = download_mod.Download(
        EXAMPLE_URL, stream=stream, start=1000, end=99_999, retry=_FAST_RETRY
    )
    download.consume(transport)

    assert stream.getvalue() == _CONTENT[1000:100_000]
    assert [headers["range"] for headers in requested] == ["bytes=1000-99999"] * 2


@pytest.mark.parametrize(
    "first,second",
    [
        (http.client.PARTIAL_CONTENT, http.client.OK),
        (http.client.OK, http.client.PARTIAL_CONTENT),
    ],
)
def test_consume_rejects_other_range_after_broken_connection(first, second):
    bodies = {
        http.client.PARTIAL_CONTENT: _CONTENT[1000:100_000],
        http.client.OK: _CONTENT,  # The range is ignored.
    }
    transport, requested = _make_transport(
        (first, _UNPACKED_HEADERS, _BrokenBody(bodies[first][:90_000])),
        (second, _UNPACKED_HEADERS, io.BytesIO(bodies[second])),
    )
    stream = io.BytesIO()
    download = download_mod.Download(
        EXAMPLE_URL,
        stream=stream,
        start=1000,
        end=99_999,
        checksum=None,
        retry=_FAST_RETRY,
    )
    with pytest.raises(DataCorruption, match="other bytes"):
        download.consume(transport)

    assert bodies[first].startswith(stream.getvalue())
    assert len(requested) == 2


@pytest.mark.parametrize("checksum", ["md5", None])
@pytest.mark.parametrize(
    "stored,headers",
    [
        (gzip.compress(_CONTENT[::-1]), _GZIP_HEADERS),  # Overwritten.
        (gzip.compress(_CONTENT[:1000]), _GZIP_HEADERS),  # Shorter than before.
        (gzip.compress(_CONTENT), {}),  # The encoding was removed.
    ],
)
def test_consume_rejects_other_bytes_after_broken_connection(stored, headers, checksum):
    # Without a generation header, the retry can get another object.
    first = gzip.compress(_CONTENT)
    transport, _ = _make_transport(
        (http.client.OK, _GZIP_HEADERS, _BrokenBody(first[:150_000])),
        (
            http.client.OK,
            {**headers, _helpers._HASH_HEADER: _md5_header(stored)},
            io.BytesIO(stored),
        ),
    )
    stream = io.BytesIO()
    download = download_mod.Download(
        EXAMPLE_URL, stream=stream, checksum=checksum, retry=_FAST_RETRY
    )
    with pytest.raises(DataCorruption, match="other bytes"):
        download.consume(transport)

    assert _CONTENT.startswith(stream.getvalue())


def test_consume_twice_compressed_object_after_broken_connection():
    stored = brotli.compress(gzip.compress(_CONTENT))
    headers = {"content-encoding": "GZIP , BR"}
    transport, requested = _make_transport(
        (http.client.OK, headers, _BrokenBody(stored[:150_000])),
        (http.client.OK, headers, io.BytesIO(stored)),
    )
    stream = io.BytesIO()
    download = download_mod.Download(EXAMPLE_URL, stream=stream, retry=_FAST_RETRY)
    download.consume(transport)

    assert stream.getvalue() == _CONTENT
    assert "range" not in requested[1]


def test_consume_unpacked_checksum_mismatch_is_not_retried():
    stored = zlib.compress(_CONTENT)  # Larger than the content.
    headers = {
        "content-encoding": "deflate",
        "x-goog-stored-content-length": str(len(stored)),
        _helpers._HASH_HEADER: _md5_header(b"other"),
    }
    transport, requested = _make_transport(
        (http.client.OK, headers, io.BytesIO(stored))
    )
    download = download_mod.Download(
        EXAMPLE_URL, stream=io.BytesIO(), checksum="md5", retry=_FAST_RETRY
    )
    with pytest.raises(DataCorruption):
        download.consume(transport)

    assert len(requested) == 1


@pytest.mark.parametrize(
    "status_code,start", [(http.client.OK, None), (http.client.PARTIAL_CONTENT, 1000)]
)
def test_raw_consume_continues_unpacked_object(status_code, start):
    content = _CONTENT[start:]
    transport, requested = _make_transport(
        (status_code, _UNPACKED_HEADERS, _BrokenBody(content[:50_000])),
        (http.client.PARTIAL_CONTENT, _UNPACKED_HEADERS, io.BytesIO(content[50_000:])),
    )
    stream = io.BytesIO()
    download = download_mod.RawDownload(
        EXAMPLE_URL, stream=stream, start=start, retry=_FAST_RETRY
    )
    download.consume(transport)

    assert stream.getvalue() == content
    assert requested[1]["range"] == "bytes={}-".format((start or 0) + 50_000)


@pytest.mark.parametrize("headers", [_GZIP_HEADERS, _UNPACKED_HEADERS])
def test_raw_consume_broken_after_last_byte(headers):
    transport, requested = _make_transport(
        (http.client.PARTIAL_CONTENT, headers, _BrokenBody(_CONTENT)),
        (http.client.REQUESTED_RANGE_NOT_SATISFIABLE, {}, io.BytesIO()),
    )
    download = download_mod.RawDownload(
        EXAMPLE_URL, stream=io.BytesIO(), start=0, retry=_FAST_RETRY
    )
    # Blob.open() would take the 416 for the end of the file.
    with pytest.raises(DataCorruption, match="other bytes"):
        download.consume(transport)

    assert requested[1]["range"] == "bytes=200000-"


_UNPACKED_HASH_HEADERS = {
    **_UNPACKED_HEADERS,
    _helpers._HASH_HEADER: _md5_header(gzip.compress(_CONTENT)),
}


@pytest.mark.parametrize(
    "first,status_code,second,start,end",
    [
        (_GZIP_HEADERS, http.client.PARTIAL_CONTENT, _UNPACKED_HEADERS, None, None),
        (_UNPACKED_HEADERS, http.client.PARTIAL_CONTENT, _GZIP_HEADERS, None, None),
        (_UNPACKED_HEADERS, http.client.OK, _GZIP_HEADERS, None, None),
        # The checksum is for the stored bytes.
        (
            _UNPACKED_HASH_HEADERS,
            http.client.PARTIAL_CONTENT,
            _UNPACKED_HEADERS,
            None,
            None,
        ),
        # The first response ignored the range.
        (_UNPACKED_HEADERS, http.client.PARTIAL_CONTENT, _UNPACKED_HEADERS, 1000, None),
        (_UNPACKED_HEADERS, http.client.PARTIAL_CONTENT, _UNPACKED_HEADERS, None, 4000),
    ],
)
def test_raw_consume_rejects_other_bytes_after_broken_connection(
    first, status_code, second, start, end
):
    transport, requested = _make_transport(
        (http.client.OK, first, _BrokenBody(_CONTENT[:50_000])),
        (status_code, second, io.BytesIO(_CONTENT[50_000:])),
    )
    stream = io.BytesIO()
    download = download_mod.RawDownload(
        EXAMPLE_URL,
        stream=stream,
        start=start,
        end=end,
        checksum="md5",
        retry=_FAST_RETRY,
    )
    with pytest.raises(DataCorruption, match="other bytes"):
        download.consume(transport)

    assert stream.getvalue() == _CONTENT[:50_000]
    assert len(requested) == 2


@pytest.mark.parametrize(
    "start,end,ranges",
    [
        (None, None, [None, "bytes=50000-", None]),
        (1000, 99_999, ["bytes=1000-99999", "bytes=51000-99999", "bytes=1000-99999"]),
    ],
)
def test_raw_consume_asks_for_everything_after_restart(start, end, ranges):
    # The server ignores the range, and the second response breaks right away.
    transport, requested = _make_transport(
        (http.client.OK, _UNPACKED_HEADERS, _BrokenBody(_CONTENT[:50_000])),
        (http.client.OK, _UNPACKED_HEADERS, _BrokenBody()),
        (http.client.OK, _UNPACKED_HEADERS, io.BytesIO(_CONTENT)),
    )
    stream = io.BytesIO()
    download = download_mod.RawDownload(
        EXAMPLE_URL, stream=stream, start=start, end=end, retry=_FAST_RETRY
    )
    download.consume(transport)

    assert stream.getvalue() == _CONTENT
    assert [headers.get("range") for headers in requested] == ranges


def test_raw_consume_accepts_requested_range_of_transcoded_object():
    transport = mock.Mock(spec=["request"])
    transport.request.return_value = _mock_raw_response(
        status_code=http.client.PARTIAL_CONTENT,
        chunks=[b"abc"],
        headers=_UNPACKED_HEADERS,
    )
    stream = io.BytesIO()
    download = download_mod.RawDownload(EXAMPLE_URL, stream=stream, start=1, end=3)
    download.consume(transport)

    assert stream.getvalue() == b"abc"


class Test__add_decoder(object):
    def test_non_gzipped(self):
        response_raw = mock.Mock(headers={}, spec=["headers"])
        md5_hash = download_mod._add_decoder(response_raw, mock.sentinel.md5_hash)

        assert md5_hash is mock.sentinel.md5_hash

    def test_gzipped(self):
        headers = {"content-encoding": "gzip"}
        response_raw = mock.Mock(headers=headers, spec=["headers", "_decoder"])
        md5_hash = download_mod._add_decoder(response_raw, mock.sentinel.md5_hash)

        assert md5_hash is not mock.sentinel.md5_hash
        assert isinstance(md5_hash, _helpers._DoNothingHash)
        assert isinstance(response_raw._decoder, download_mod._GzipDecoder)
        assert response_raw._decoder._checksum is mock.sentinel.md5_hash

    def test_brotli(self):
        headers = {"content-encoding": "br"}
        response_raw = mock.Mock(headers=headers, spec=["headers", "_decoder"])
        md5_hash = download_mod._add_decoder(response_raw, mock.sentinel.md5_hash)

        assert md5_hash is not mock.sentinel.md5_hash
        assert isinstance(md5_hash, _helpers._DoNothingHash)
        assert isinstance(response_raw._decoder, download_mod._BrotliDecoder)
        assert response_raw._decoder._checksum is mock.sentinel.md5_hash
        # Go ahead and exercise the flush method, added only for completion
        response_raw._decoder.flush()


class Test_GzipDecoder(object):
    def test_constructor(self):
        decoder = download_mod._GzipDecoder(mock.sentinel.md5_hash)
        assert decoder._checksum is mock.sentinel.md5_hash

    def test_decompress(self):
        md5_hash = mock.Mock(spec=["update"])
        decoder = download_mod._GzipDecoder(md5_hash)

        data = b"\x1f\x8b\x08\x08"
        result = decoder.decompress(data)

        assert result == b""
        md5_hash.update.assert_called_once_with(data)


class Test_BrotliDecoder(object):
    def test_constructor(self):
        decoder = download_mod._BrotliDecoder(mock.sentinel.md5_hash)
        assert decoder._checksum is mock.sentinel.md5_hash

    def test_decompress(self):
        md5_hash = mock.Mock(spec=["update"])
        decoder = download_mod._BrotliDecoder(md5_hash)

        data = b"\xc1\xf8I\xc0/\x83\xf3\xfa"
        result = decoder.decompress(data)

        assert result == b""
        md5_hash.update.assert_called_once_with(data)


def _mock_response(status_code=http.client.OK, chunks=None, headers=None):
    if headers is None:
        headers = {}

    if chunks is not None:
        mock_raw = mock.Mock(headers=headers, spec=["headers"])
        response = mock.MagicMock(
            headers=headers,
            status_code=int(status_code),
            raw=mock_raw,
            spec=[
                "__enter__",
                "__exit__",
                "iter_content",
                "status_code",
                "headers",
                "raw",
            ],
        )
        # i.e. context manager returns ``self``.
        response.__enter__.return_value = response
        response.__exit__.return_value = None
        response.iter_content.return_value = iter(chunks)
        response.raw.read = mock.Mock(
            side_effect=lambda *args, **kwargs: b"".join(chunks)
        )
        return response
    else:
        return mock.Mock(
            headers=headers,
            status_code=int(status_code),
            spec=["status_code", "headers"],
        )


def _mock_raw_response(status_code=http.client.OK, chunks=(), headers=None):
    if headers is None:
        headers = {}

    mock_raw = mock.Mock(headers=headers, spec=["stream"])
    mock_raw.stream.return_value = iter(chunks)
    mock_raw.read = mock.Mock(return_value=b"".join(chunks))
    response = mock.MagicMock(
        headers=headers,
        status_code=int(status_code),
        raw=mock_raw,
        spec=[
            "__enter__",
            "__exit__",
            "iter_content",
            "status_code",
            "headers",
            "raw",
        ],
    )
    # i.e. context manager returns ``self``.
    response.__enter__.return_value = response
    response.__exit__.return_value = None
    return response
