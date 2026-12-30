# coding=utf-8

# Copyright 2021 Google LLC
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

import gzip
import io
import random
import string
import tracemalloc
import unittest
import zlib

import brotli
import mock
import requests
import urllib3
from google.api_core.exceptions import (
    RequestRangeNotSatisfiable,
    ServiceUnavailable,
)

from google.cloud.storage.fileio import CHUNK_SIZE_MULTIPLE
from google.cloud.storage.retry import (
    DEFAULT_RETRY,
    DEFAULT_RETRY_IF_GENERATION_SPECIFIED,
)

TEST_TEXT_DATA = string.ascii_lowercase + "\n" + string.ascii_uppercase + "\n"
TEST_BINARY_DATA = TEST_TEXT_DATA.encode("utf-8")
TEST_MULTIBYTE_TEXT_DATA = "あいうえおかきくけこさしすせそたちつてと"
PLAIN_CONTENT_TYPE = "text/plain"


class _BlobReaderBase:
    @staticmethod
    def _make_blob_reader(*args, **kwargs):
        from google.cloud.storage.fileio import BlobReader

        return BlobReader(*args, **kwargs)


class _BlobWriterBase:
    @staticmethod
    def _make_blob_writer(*args, **kwargs):
        from google.cloud.storage.fileio import BlobWriter

        return BlobWriter(*args, **kwargs)


class TestBlobReaderBinary(unittest.TestCase, _BlobReaderBase):
    def test_attributes(self):
        blob = mock.Mock()
        blob.chunk_size = 256
        reader = self._make_blob_reader(blob)
        self.assertTrue(reader.seekable())
        self.assertTrue(reader.readable())
        self.assertFalse(reader.writable())
        self.assertEqual(reader._chunk_size, 256)
        self.assertEqual(reader._retry, DEFAULT_RETRY)

    def test_attributes_explict(self):
        blob = mock.Mock()
        blob.chunk_size = 256
        reader = self._make_blob_reader(blob, chunk_size=1024, retry=None)
        self.assertEqual(reader._chunk_size, 1024)
        self.assertIsNone(reader._retry)

    def test_read(self):
        blob = mock.Mock()

        def read_from_fake_data(start=0, end=None, **_):
            return TEST_BINARY_DATA[start:end]

        blob.download_as_bytes = mock.Mock(side_effect=read_from_fake_data)
        download_kwargs = {"if_metageneration_match": 1}
        reader = self._make_blob_reader(blob, chunk_size=8, **download_kwargs)

        # Read and trigger the first download of chunk_size.
        self.assertEqual(reader.read(1), TEST_BINARY_DATA[0:1])
        blob.download_as_bytes.assert_called_once_with(
            start=0,
            end=8,
            checksum=None,
            retry=DEFAULT_RETRY,
            raw_download=True,
            **download_kwargs,
        )

        # Read from buffered data only.
        self.assertEqual(reader.read(3), TEST_BINARY_DATA[1:4])
        blob.download_as_bytes.assert_called_once()

        # Read remaining buffer plus an additional chunk read.
        self.assertEqual(reader.read(8), TEST_BINARY_DATA[4:12])
        self.assertEqual(reader._pos, 12)
        self.assertEqual(blob.download_as_bytes.call_count, 2)
        blob.download_as_bytes.assert_called_with(
            start=8,
            end=16,
            checksum=None,
            retry=DEFAULT_RETRY,
            raw_download=True,
            **download_kwargs,
        )

        # Read a larger amount, requiring a download larger than chunk_size.
        self.assertEqual(reader.read(16), TEST_BINARY_DATA[12:28])
        self.assertEqual(reader._pos, 28)
        self.assertEqual(blob.download_as_bytes.call_count, 3)
        blob.download_as_bytes.assert_called_with(
            start=16,
            end=28,
            checksum=None,
            retry=DEFAULT_RETRY,
            raw_download=True,
            **download_kwargs,
        )

        # Read all remaining data.
        self.assertEqual(reader.read(), TEST_BINARY_DATA[28:])
        self.assertEqual(blob.download_as_bytes.call_count, 4)
        blob.download_as_bytes.assert_called_with(
            start=28,
            end=None,
            checksum=None,
            retry=DEFAULT_RETRY,
            raw_download=True,
            **download_kwargs,
        )

        reader.close()

    def test_read_with_raw_download(self):
        blob = mock.Mock()

        def read_from_fake_data(start=0, end=None, **_):
            return TEST_BINARY_DATA[start:end]

        blob.download_as_bytes = mock.Mock(side_effect=read_from_fake_data)
        download_kwargs = {"raw_download": True}
        reader = self._make_blob_reader(blob, chunk_size=8, **download_kwargs)

        # Read and trigger the first download of chunk_size.
        self.assertEqual(reader.read(1), TEST_BINARY_DATA[0:1])
        blob.download_as_bytes.assert_called_once_with(
            start=0, end=8, checksum=None, retry=DEFAULT_RETRY, raw_download=True
        )

        reader.close()

    def test_retry_passed_through(self):
        blob = mock.Mock()

        def read_from_fake_data(start=0, end=None, **_):
            return TEST_BINARY_DATA[start:end]

        blob.download_as_bytes = mock.Mock(side_effect=read_from_fake_data)
        download_kwargs = {"if_metageneration_match": 1}
        reader = self._make_blob_reader(
            blob, chunk_size=8, retry=None, **download_kwargs
        )

        # Read and trigger the first download of chunk_size.
        self.assertEqual(reader.read(1), TEST_BINARY_DATA[0:1])
        blob.download_as_bytes.assert_called_once_with(
            start=0,
            end=8,
            checksum=None,
            retry=None,
            raw_download=True,
            **download_kwargs,
        )

        reader.close()

    def test_interrupted_download_error(self):
        # Errors are the same as for blob.download_as_bytes() with these options.
        for error, expected in (
            (urllib3.exceptions.ProtocolError("message"), "ChunkedEncodingError"),
            (
                urllib3.exceptions.ReadTimeoutError(None, None, "message"),
                "ConnectionError",
            ),
            (urllib3.exceptions.SSLError("message"), "SSLError"),
        ):
            blob = mock.Mock()
            blob.download_as_bytes.side_effect = error
            with self.subTest(error=error):
                with self.assertRaises(getattr(requests.exceptions, expected)):
                    self._make_blob_reader(blob, retry=None).read()
                for option in ("raw_download", "single_shot_download"):
                    reader = self._make_blob_reader(blob, retry=None, **{option: True})
                    with self.assertRaises(type(error)):
                        reader.read()

        # Other errors are left alone.
        blob.download_as_bytes.side_effect = urllib3.exceptions.HTTPError("message")
        with self.assertRaises(urllib3.exceptions.HTTPError):
            self._make_blob_reader(blob).read()

    def test_416_error_handled(self):
        blob = mock.Mock()
        blob.download_as_bytes = mock.Mock(
            side_effect=RequestRangeNotSatisfiable("message")
        )

        reader = self._make_blob_reader(blob)
        self.assertEqual(reader.read(), b"")

    def test_readline(self):
        blob = mock.Mock()

        def read_from_fake_data(start=0, end=None, **_):
            return TEST_BINARY_DATA[start:end]

        blob.download_as_bytes = mock.Mock(side_effect=read_from_fake_data)
        reader = self._make_blob_reader(blob, chunk_size=10)

        # Read a line. With chunk_size=10, expect three chunks downloaded.
        self.assertEqual(reader.readline(), TEST_BINARY_DATA[:27])
        blob.download_as_bytes.assert_called_with(
            start=20, end=30, checksum=None, retry=DEFAULT_RETRY, raw_download=True
        )
        self.assertEqual(blob.download_as_bytes.call_count, 3)

        # Read another line.
        self.assertEqual(reader.readline(), TEST_BINARY_DATA[27:])
        blob.download_as_bytes.assert_called_with(
            start=50, end=60, checksum=None, retry=DEFAULT_RETRY, raw_download=True
        )
        self.assertEqual(blob.download_as_bytes.call_count, 6)

        blob.size = len(TEST_BINARY_DATA)
        reader.seek(0)

        # Read all lines. The readlines algorithm will attempt to read past the end of the last line once to verify there is no more to read.
        self.assertEqual(b"".join(reader.readlines()), TEST_BINARY_DATA)
        blob.download_as_bytes.assert_called_with(
            start=len(TEST_BINARY_DATA),
            end=len(TEST_BINARY_DATA) + 10,
            checksum=None,
            retry=DEFAULT_RETRY,
            raw_download=True,
        )
        self.assertEqual(blob.download_as_bytes.call_count, 13)

        reader.seek(0)
        self.assertEqual(reader.readline(5), TEST_BINARY_DATA[:5])

        reader.close()

    def test_seek(self):
        blob = mock.Mock()

        def read_from_fake_data(start=0, end=None, **_):
            return TEST_BINARY_DATA[start:end]

        blob.download_as_bytes = mock.Mock(side_effect=read_from_fake_data)
        blob.size = None
        download_kwargs = {"if_metageneration_match": 1}
        reader = self._make_blob_reader(blob, chunk_size=8, **download_kwargs)

        # Seek needs the blob size to work and should call reload() if the size
        # is not known. Set a mock to initialize the size if reload() is called.
        def initialize_size(**_):
            blob.size = len(TEST_BINARY_DATA)

        blob.reload = mock.Mock(side_effect=initialize_size)

        # Seek, forcing a blob reload in order to validate the seek doesn't
        # exceed the end of the blob.
        self.assertEqual(reader.seek(4), 4)
        blob.reload.assert_called_once_with(**download_kwargs)
        self.assertEqual(reader.read(4), TEST_BINARY_DATA[4:8])
        self.assertEqual(blob.download_as_bytes.call_count, 1)

        # Seek forward 2 bytes with whence=1. Position is still in buffer.
        self.assertEqual(reader.seek(2, 1), 10)
        self.assertEqual(reader.read(2), TEST_BINARY_DATA[10:12])
        self.assertEqual(blob.download_as_bytes.call_count, 1)

        # Attempt seek past end of file. Position should be at end of file.
        self.assertEqual(
            reader.seek(len(TEST_BINARY_DATA) + 100), len(TEST_BINARY_DATA)
        )

        # Seek to beginning. The next read will need to download data again.
        self.assertEqual(reader.seek(0), 0)
        self.assertEqual(reader.read(4), TEST_BINARY_DATA[0:4])
        self.assertEqual(blob.download_as_bytes.call_count, 2)

        # Seek relative to end with whence=2.
        self.assertEqual(reader.seek(-1, 2), len(TEST_BINARY_DATA) - 1)
        self.assertEqual(reader.read(), TEST_BINARY_DATA[-1:])
        self.assertEqual(blob.download_as_bytes.call_count, 3)

        with self.assertRaises(ValueError):
            reader.seek(1, 4)

        # tell() is an inherited method that uses seek().
        self.assertEqual(reader.tell(), reader._pos)

        reader.close()

    def test_advanced_seek(self):
        blob = mock.Mock()

        def read_from_fake_data(start=0, end=None, **_):
            return TEST_BINARY_DATA[start:end] * 1024

        blob.download_as_bytes = mock.Mock(side_effect=read_from_fake_data)
        blob.size = None
        download_kwargs = {"if_metageneration_match": 1}
        reader = self._make_blob_reader(blob, chunk_size=1024, **download_kwargs)

        # Seek needs the blob size to work and should call reload() if the size
        # is not known. Set a mock to initialize the size if reload() is called.
        def initialize_size(**_):
            blob.size = len(TEST_BINARY_DATA) * 1024

        blob.reload = mock.Mock(side_effect=initialize_size)

        self.assertEqual(reader.tell(), 0)
        # Mimic tarfile access pattern. Read tarinfo block.
        reader.read(512)
        self.assertEqual(reader.tell(), 512)
        self.assertEqual(reader.seek(512), 512)
        # Mimic read actual tar content.
        reader.read(400)
        self.assertEqual(reader.tell(), 912)
        # Tarfile offsets are rounded up by block size
        # A sanity seek/read is used to check for unexpected ends.
        reader.seek(1023)
        reader.read(1)
        self.assertEqual(reader.tell(), 1024)
        reader.read(512)
        self.assertEqual(reader.tell(), 1536)
        reader.close()

    def test_close(self):
        blob = mock.Mock()
        reader = self._make_blob_reader(blob)

        reader.close()
        self.assertTrue(reader.closed)

        with self.assertRaises(ValueError):
            reader.read()

        with self.assertRaises(ValueError):
            reader.seek(0)

    def test_context_mgr(self):
        # Just very that the context manager form doesn't crash.
        blob = mock.Mock()
        with self._make_blob_reader(blob) as reader:
            reader.close()

    def test_rejects_invalid_kwargs(self):
        blob = mock.Mock()
        with self.assertRaises(ValueError):
            self._make_blob_reader(blob, invalid_kwarg=1)


class TestBlobReaderEncoded(unittest.TestCase, _BlobReaderBase):
    # Unpacks to more bytes than are stored, like most compressed objects.
    CONTENT = b"".join(b"%05d some log line\n" % i for i in range(500))
    STORED = gzip.compress(CONTENT)

    @staticmethod
    def _make_blob(stored, encoding="gzip", served_encoding=None):
        """Make a blob whose downloads work like the real ones."""
        blob = mock.Mock(
            content_encoding=None, self_link=None, size=None, chunk_size=None
        )

        def reload(**_):
            blob.self_link = "https://blob"
            blob.size = len(stored)
            blob.content_encoding = encoding

        def download(start, end, raw_download=False, **_):
            if start >= len(stored):
                raise RequestRangeNotSatisfiable("message")
            blob.content_encoding = served_encoding or encoding
            data = stored[start:] if end is None else stored[start : end + 1]
            if raw_download or blob.content_encoding != "gzip":
                return data
            try:
                return zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(data)
            except zlib.error as exc:
                raise requests.exceptions.ContentDecodingError(exc)

        blob.reload = mock.Mock(side_effect=reload)
        blob.download_as_bytes = mock.Mock(side_effect=download)
        return blob

    def test_read_in_chunks(self):
        stored_size = len(self.STORED)
        self.assertLess(stored_size, len(self.CONTENT))
        chunk_sizes = (1, 7, 100, stored_size // 2, stored_size - 2, stored_size * 2)
        for chunk_size in chunk_sizes:
            for size in (3, 1000, len(self.CONTENT) + 1):
                with self.subTest(chunk_size=chunk_size, size=size):
                    reader = self._make_blob_reader(
                        self._make_blob(self.STORED), chunk_size=chunk_size
                    )
                    parts = list(iter(lambda: reader.read(size), b""))
                    self.assertEqual(b"".join(parts), self.CONTENT)
                    # Only the last read can be short.
                    self.assertTrue(all(len(part) == size for part in parts[:-1]))
                    self.assertEqual(reader.read(), b"")

    def test_read_all(self):
        blob = self._make_blob(self.STORED)
        reader = self._make_blob_reader(blob, chunk_size=100)
        self.assertEqual(reader.read(), self.CONTENT)
        blob.download_as_bytes.assert_called_once_with(
            start=0, end=None, checksum=None, retry=DEFAULT_RETRY, raw_download=True
        )

        # Read the start first. The rest needs one more download.
        reader = self._make_blob_reader(blob, chunk_size=100)
        self.assertEqual(reader.read(10), self.CONTENT[:10])
        self.assertEqual(reader.read(), self.CONTENT[10:])
        self.assertEqual(reader.read(), b"")
        self.assertEqual(reader.tell(), len(self.CONTENT))
        self.assertEqual(blob.download_as_bytes.call_count, 3)

    def test_read_text_lines(self):
        # TextIOWrapper reads 8 KiB at a time, so this needs a larger blob.
        rng = random.Random(0)
        lines = [f"{rng.getrandbits(128):032x}\n" for _ in range(1000)]
        stored = gzip.compress("".join(lines).encode("utf-8"))
        chunk_size = len(stored) * 2 // 3
        self.assertGreater(chunk_size, 8192)
        reader = io.TextIOWrapper(
            self._make_blob_reader(self._make_blob(stored), chunk_size=chunk_size),
            encoding="utf-8",
        )
        self.assertEqual(list(reader), lines)

    def test_read_with_raw_download(self):
        reader = self._make_blob_reader(
            self._make_blob(self.STORED), chunk_size=100, raw_download=True
        )
        self.assertEqual(b"".join(iter(lambda: reader.read(64), b"")), self.STORED)
        self.assertEqual(reader.seek(0, 2), len(self.STORED))

    def test_read_several_gzip_members(self):
        stored = gzip.compress(self.CONTENT) + gzip.compress(b"another member")
        reader = self._make_blob_reader(self._make_blob(stored), chunk_size=100)
        parts = iter(lambda: reader.read(1000), b"")
        self.assertEqual(b"".join(parts), self.CONTENT + b"another member")

    def test_read_other_encodings(self):
        for encoding, stored in (
            ("GZIP", self.STORED),
            ("br", brotli.compress(self.CONTENT)),
            ("deflate", zlib.compress(self.CONTENT)),
            ("deflate, gzip", gzip.compress(zlib.compress(self.CONTENT))),
        ):
            with self.subTest(encoding=encoding):
                reader = self._make_blob_reader(
                    self._make_blob(stored, encoding), chunk_size=100
                )
                parts = iter(lambda: reader.read(1000), b"")
                self.assertEqual(b"".join(parts), self.CONTENT)

    def test_read_flushes_decoder(self):
        # Some decoders, such as zstd, only report missing data in flush().
        for sizes in ([-1], [8, 8]):
            with self.subTest(sizes=sizes):
                decoder = mock.Mock()
                decoder.decompress.side_effect = lambda data: data
                decoder.flush.side_effect = urllib3.exceptions.DecodeError("message")
                reader = self._make_blob_reader(self._make_blob(b"12345678"))
                with mock.patch("urllib3.response._get_decoder", return_value=decoder):
                    with self.assertRaises(requests.exceptions.ContentDecodingError):
                        for size in sizes:
                            reader.read(size)

    def test_read_unknown_encoding(self):
        reader = self._make_blob_reader(
            self._make_blob(TEST_BINARY_DATA, "unknown"), chunk_size=8
        )
        parts = iter(lambda: reader.read(5), b"")
        self.assertEqual(b"".join(parts), TEST_BINARY_DATA)

    def test_read_range_ignored(self):
        # The server sometimes sends the whole blob for any range.
        for chunk_size in (100, len(self.STORED) * 2):
            with self.subTest(chunk_size=chunk_size):
                blob = self._make_blob(self.STORED)
                blob.download_as_bytes.side_effect = lambda **_: self.STORED
                blob.content_encoding = "gzip"
                reader = self._make_blob_reader(blob, chunk_size=chunk_size)
                self.assertEqual(reader.read(len(self.CONTENT) + 1), self.CONTENT)
                self.assertEqual(reader.read(1), b"")

    def test_read_range_ignored_after_first_chunk(self):
        blob = self._make_blob(self.STORED)
        reader = self._make_blob_reader(blob, chunk_size=100)
        self.assertEqual(reader.read(10), self.CONTENT[:10])
        blob.download_as_bytes.side_effect = lambda **_: self.STORED
        # Count the reads, because without the fix the end of the file never comes.
        parts = [reader.read(1000) for _ in range(len(self.CONTENT) // 1000 + 1)]
        self.assertEqual(b"".join(parts), self.CONTENT[10:])
        self.assertEqual(reader.read(1000), b"")

    def test_range_always_ignored(self):
        # If the blob is exactly as long as the requested range, the first download
        # looks complete. The next ones must not count as more of the blob.
        for content in (b"", self.CONTENT):
            stored = gzip.compress(content)
            size = len(stored)
            for chunk_size in (size - 2, size - 1, size, 5):
                for method, *args in (("read", 1), ("read", size - 1), ("seek", 0, 2)):
                    blob = self._make_blob(stored)
                    blob.reload()

                    def download(**_):
                        if blob.download_as_bytes.call_count > 5:
                            raise AssertionError("too many downloads")
                        return stored

                    blob.download_as_bytes.side_effect = download
                    reader = self._make_blob_reader(blob, chunk_size=chunk_size)
                    with self.subTest(chunk_size=chunk_size, method=method, args=args):
                        expected = io.BytesIO(content)
                        self.assertEqual(
                            getattr(reader, method)(*args),
                            getattr(expected, method)(*args),
                        )
                        self.assertEqual(reader.seek(0), 0)
                        self.assertEqual(reader.seek(0, 2), len(content))
                        reader.seek(0)
                        self.assertEqual(reader.read(size), content[:size])

    def test_range_ignored_after_the_content(self):
        # The requested range can also be as long as the blob after the first
        # chunk, but only once per read, or this would never end.
        stored = zlib.compress(b"") + bytes(20)
        blob = self._make_blob(stored, encoding="deflate")
        reader = self._make_blob_reader(blob, chunk_size=10)

        def download(end, **_):
            count = blob.download_as_bytes.call_count
            if count == 2:
                raise ServiceUnavailable("message")
            if count > 5:
                raise AssertionError("too many downloads")
            blob.content_encoding = "deflate"
            return stored[: end + 1] if count == 1 else stored

        blob.download_as_bytes.side_effect = download
        with self.assertRaises(ServiceUnavailable):
            reader.read(1)
        self.assertEqual(reader.read(len(stored)), b"")

    def test_range_ignored_without_encoding_metadata(self):
        # Nothing is left of the download after the position, but it still shows
        # that the blob is encoded.
        blob = self._make_blob(self.STORED)
        blob.self_link = "https://blob"
        blob.size = size = len(self.STORED)

        def download(**_):
            blob.content_encoding = "gzip"
            return self.STORED

        blob.download_as_bytes.side_effect = download
        reader = self._make_blob_reader(blob, chunk_size=100)
        self.assertEqual(reader.seek(size), size)
        self.assertEqual(reader.read(10), self.CONTENT[size : size + 10])

    def test_read_nothing(self):
        blob = self._make_blob(self.CONTENT, encoding=None)
        reader = self._make_blob_reader(blob, chunk_size=100)
        self.assertEqual(reader.read(0), b"")
        blob.download_as_bytes.assert_not_called()
        self.assertEqual(reader.read(4), self.CONTENT[:4])
        # This keeps what is left of the first chunk.
        reader.seek(1000)
        self.assertEqual(reader.read(0), b"")
        reader.seek(4)
        self.assertEqual(reader.read(4), self.CONTENT[4:8])
        blob.download_as_bytes.assert_called_once()

    def test_download_length(self):
        # One byte too much means that the server ignored the range, and one byte
        # too little that the blob ends there.
        content = bytes(range(20))
        blob = self._make_blob(content, encoding=None)
        reader = self._make_blob_reader(blob, chunk_size=4)
        self.assertEqual(reader.read(5), content[:5])
        blob.download_as_bytes.side_effect = lambda **_: content
        self.assertEqual(reader.read(18), content[5:])

        blob = self._make_blob(self.STORED)
        reader = self._make_blob_reader(blob, chunk_size=len(self.STORED))
        self.assertEqual(reader.read(len(self.CONTENT) + 1), self.CONTENT)
        blob.download_as_bytes.assert_called_once()

    def test_read_all_memory(self):
        # Only one copy of the decoded content should be in memory, and none
        # after the caller is done with it.
        content = random.Random(0).randbytes(2_000_000).hex().encode("utf-8")
        reader = self._make_blob_reader(self._make_blob(gzip.compress(content)))
        tracemalloc.start()
        try:
            self.assertEqual(len(reader.read()), len(content))
            current, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 1.5 * len(content))
        self.assertLess(current, 0.5 * len(content))

    def test_read_almost_all_memory(self):
        # Only what wasn't read yet should stay in memory.
        content = bytes(4_000_000)
        reader = self._make_blob_reader(
            self._make_blob(content, encoding=None), chunk_size=1000
        )
        self.assertEqual(reader.read(10), content[:10])
        tracemalloc.start()
        try:
            self.assertEqual(reader.read(len(content) - 100), content[10:-90])
            current, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(current, 0.5 * len(content))

    def test_read_after_small_reads_memory(self):
        # What was read already is freed before a lot more is downloaded.
        content = bytes(4_000_000)
        for offset, size, limit in (
            (10, -1, 8.5e6),
            (10, 1_500_000, 4.5e6),
            (2e6, -1, 4.5e6),
        ):
            with self.subTest(offset=offset, size=size):
                blob = self._make_blob(content, encoding=None)
                reader = self._make_blob_reader(blob, chunk_size=1_000_000)
                tracemalloc.start()
                try:
                    reader.read(10)
                    reader.seek(int(offset), 1)
                    reader.read(size)
                    _, peak = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertLess(peak, limit)

    def test_read_again_after_the_end(self):
        blob = self._make_blob(self.STORED)
        reader = self._make_blob_reader(blob)
        for _ in range(2):
            pieces = iter(lambda: reader.read(1000), b"")
            self.assertEqual(b"".join(pieces), self.CONTENT)
            reader.seek(0)
        # Everything is still in the buffer, so nothing is downloaded twice.
        self.assertEqual(blob.download_as_bytes.call_count, 1)

    def test_read_empty(self):
        for stored in (b"", gzip.compress(b"")):
            with self.subTest(stored=stored):
                blob = self._make_blob(stored)
                blob.reload()
                reader = self._make_blob_reader(blob)
                self.assertEqual(reader.read(1), b"")
                self.assertEqual(reader.read(), b"")
                self.assertEqual(reader.seek(0, 2), 0)

    def test_read_not_gzip(self):
        reader = self._make_blob_reader(self._make_blob(TEST_BINARY_DATA))
        # The error has to stay, or a caller could take it for an empty file.
        for _ in range(2):
            with self.assertRaises(requests.exceptions.ContentDecodingError):
                reader.read(1)

    def test_read_damaged_after_first_chunk(self):
        stored = self.STORED[:200] + b"\xff" * 200 + self.STORED[400:]
        reader = self._make_blob_reader(self._make_blob(stored), chunk_size=99)
        self.assertEqual(reader.read(10), self.CONTENT[:10])
        for _ in range(2):
            with self.assertRaises(requests.exceptions.ContentDecodingError):
                reader.read()

    def test_failed_download_loses_nothing(self):
        for encoding, raw_download, content, size in (
            ("gzip", False, self.CONTENT, 5000),
            ("gzip", False, self.CONTENT, -1),
            ("gzip", True, self.STORED, 150),
            ("gzip", True, self.STORED, -1),
            (None, False, self.STORED, 150),
            (None, False, self.STORED, -1),
        ):
            with self.subTest(encoding=encoding, raw_download=raw_download, size=size):
                blob = self._make_blob(self.STORED, encoding)
                reader = self._make_blob_reader(
                    blob, chunk_size=100, raw_download=raw_download
                )
                self.assertEqual(reader.read(10), content[:10])

                download = blob.download_as_bytes.side_effect
                blob.download_as_bytes.side_effect = ServiceUnavailable("message")
                with self.assertRaises(ServiceUnavailable):
                    reader.read(size)
                blob.download_as_bytes.side_effect = download
                self.assertEqual(reader.tell(), 10)
                end = len(content) if size < 0 else 10 + size
                self.assertEqual(reader.read(size), content[10:end])

    def test_failed_readline_loses_nothing(self):
        lines = io.BytesIO(self.CONTENT).readlines()[:20]
        for stored, encoding in ((self.STORED, "gzip"), (self.CONTENT, None)):
            for fail_at in (1, 5, 55, 100):
                error = KeyboardInterrupt if fail_at == 55 else ServiceUnavailable("")
                with self.subTest(encoding=encoding, fail_at=fail_at):
                    blob = self._make_blob(stored, encoding)
                    download = blob.download_as_bytes.side_effect

                    def fail_once(**kwargs):
                        if blob.download_as_bytes.call_count == fail_at:
                            raise error
                        return download(**kwargs)

                    blob.download_as_bytes.side_effect = fail_once
                    reader = self._make_blob_reader(blob, chunk_size=1)
                    failed = 0
                    for line in lines:
                        position = reader.tell()
                        try:
                            actual = next(reader)
                        except (ServiceUnavailable, KeyboardInterrupt):
                            failed += 1
                            self.assertEqual(reader.tell(), position)
                            actual = next(reader)
                        self.assertEqual(actual, line)
                    self.assertEqual(failed, 1)

    def test_error_after_decoding_loses_nothing(self):
        # The end of the blob is only reached once its content is in the buffer.
        for fail_at in (1, 2, 3):
            with self.subTest(fail_at=fail_at):
                reader = self._make_blob_reader(
                    self._make_blob(self.STORED), chunk_size=100
                )
                self.assertEqual(reader.read(10), self.CONTENT[:10])
                read_buffer = reader._read_buffer
                patched = mock.Mock()

                def fail_once(*args):
                    if patched.call_count == fail_at:
                        raise MemoryError
                    return read_buffer(*args)

                patched.side_effect = fail_once
                with mock.patch.object(reader, "_read_buffer", patched):
                    with self.assertRaises(MemoryError):
                        reader.read()
                self.assertEqual(reader.tell(), 10)
                self.assertEqual(reader.read(), self.CONTENT[10:])

    def test_seek(self):
        # Compare with a file that holds the decoded content.
        expected = io.BytesIO(self.CONTENT)
        end = len(self.CONTENT)
        blob = self._make_blob(self.STORED)
        reader = self._make_blob_reader(blob, chunk_size=100)
        self.assertEqual(reader.tell(), 0)
        self.assertEqual(reader.seek(0), 0)
        blob.download_as_bytes.assert_not_called()
        for pos, whence in (
            (3000, 0),  # From the start, not downloaded yet.
            (3100, 0),
            (3050, 0),
            (20, 1),
            (-50, 1),
            (len(self.STORED) + 1, 0),  # Past the stored size.
            (10, 0),
            (-10, 2),
            (0, 2),
            (0, 0),
        ):
            with self.subTest(pos=pos, whence=whence):
                position = expected.seek(pos, whence)
                self.assertEqual(reader.seek(pos, whence), position)
                self.assertEqual(reader.tell(), position)
                self.assertEqual(reader.read(30), expected.read(30))
                self.assertEqual(reader.tell(), expected.tell())

        # The position stays inside the content, also before the first download.
        self.assertEqual(reader.seek(end + 100), end)
        self.assertEqual(reader.read(), b"")
        reader = self._make_blob_reader(self._make_blob(self.STORED), chunk_size=100)
        self.assertEqual(reader.seek(-1), 0)
        self.assertEqual(reader.read(), self.CONTENT)
        stored_size = len(self.STORED)
        reader = self._make_blob_reader(self._make_blob(self.STORED), chunk_size=100)
        self.assertEqual(reader.seek(-stored_size, 2), end - stored_size)

    def test_seek_served_decoded(self):
        # The server can decode the content even if the metadata says gzip.
        reader = self._make_blob_reader(
            self._make_blob(TEST_BINARY_DATA, served_encoding="identity"), chunk_size=8
        )
        self.assertEqual(reader.seek(5), 5)
        self.assertEqual(reader.read(10), TEST_BINARY_DATA[5:15])
        self.assertEqual(reader.seek(0, 2), len(TEST_BINARY_DATA))

        # The same, but the metadata is only loaded by the second seek().
        blob = self._make_blob(TEST_BINARY_DATA, served_encoding="identity")
        blob.size = len(TEST_BINARY_DATA)
        reader = self._make_blob_reader(blob, chunk_size=8)
        self.assertEqual(reader.seek(5), 5)
        self.assertEqual(reader.seek(-3, 2), len(TEST_BINARY_DATA) - 3)
        self.assertEqual(reader.read(), TEST_BINARY_DATA[-3:])

        # Nothing is downloaded at the end, so only the metadata says encoded.
        blob.reload()
        blob.download_as_bytes.reset_mock()
        self.assertEqual(reader.read(), b"")
        blob.download_as_bytes.assert_called_once()

    def test_seek_without_encoding_metadata(self):
        # The size can be known without the encoding, for example after
        # list_blobs() with fields="items(name,size)".
        blob = self._make_blob(self.STORED)
        blob.size = len(self.STORED)
        reader = self._make_blob_reader(blob, chunk_size=100)
        self.assertEqual(reader.seek(50), 50)
        self.assertEqual(reader.read(100), self.CONTENT[50:150])

        end = len(self.CONTENT)
        stored_size = len(self.STORED)
        for pos, whence, expected in (
            (stored_size, 0, stored_size),
            (stored_size + 1, 0, stored_size + 1),
            (stored_size, 1, stored_size + 20),
            (-10, 2, end - 10),
            (0, 2, end),
        ):
            with self.subTest(pos=pos, whence=whence):
                blob = self._make_blob(self.STORED)
                blob.size = stored_size
                reader = self._make_blob_reader(blob, chunk_size=100)
                self.assertEqual(reader.seek(0), 0)
                self.assertEqual(reader.seek(20), 20)
                self.assertEqual(reader.tell(), 20)
                blob.reload.assert_not_called()
                blob.download_as_bytes.assert_not_called()
                self.assertEqual(reader.seek(pos, whence), expected)
                self.assertEqual(reader.read(), self.CONTENT[expected:])
                blob.reload.assert_called_once_with()

    def test_seek_reloads_only_incomplete_metadata(self):
        # Most blobs have no encoding. If that is known, seeking needs no request.
        end = len(TEST_BINARY_DATA)
        for raw_download, self_link, reloads in (
            (False, "https://blob", 0),
            (False, None, 1),
            (True, None, 0),
        ):
            with self.subTest(raw_download=raw_download, self_link=self_link):
                blob = self._make_blob(TEST_BINARY_DATA, encoding=None)
                blob.size = end
                blob.self_link = self_link
                reader = self._make_blob_reader(blob, raw_download=raw_download)
                self.assertEqual(reader.seek(5), 5)
                blob.reload.assert_not_called()
                self.assertEqual(reader.seek(0, 2), end)
                self.assertEqual(reader.tell(), end)
                self.assertEqual(reader.seek(end + 1), end)
                self.assertEqual(reader.seek(-3, 2), end - 3)
                self.assertEqual(blob.reload.call_count, reloads)
                blob.download_as_bytes.assert_not_called()

        # A download shows the encoding too.
        blob = self._make_blob(TEST_BINARY_DATA, encoding=None)
        blob.size = end
        reader = self._make_blob_reader(blob)
        self.assertEqual(reader.read(1), TEST_BINARY_DATA[:1])
        self.assertEqual(reader.seek(-3, 2), end - 3)
        blob.reload.assert_not_called()

    def test_failed_read_past_the_buffer(self):
        # The metadata has a self link but no encoding, so seek() doesn't notice it.
        blob = self._make_blob(self.STORED)
        blob.self_link = "https://blob"
        blob.size = len(self.STORED)
        download = blob.download_as_bytes.side_effect

        def fail_once(**kwargs):
            if blob.download_as_bytes.call_count == 3:
                raise ServiceUnavailable("message")
            return download(**kwargs)

        blob.download_as_bytes.side_effect = fail_once
        reader = self._make_blob_reader(blob, chunk_size=100)
        reader.seek(1000)
        with self.assertRaises(ServiceUnavailable):
            reader.read(10)
        self.assertEqual(reader.read(10), self.CONTENT[1000:1010])

    def test_failed_seek_keeps_position(self):
        # With incomplete metadata, the first download shows that the blob is
        # encoded, and reading starts over. That can also fail.
        for complete in (True, False):
            for fail_at in (1, 2, 3):
                for pos, whence in ((3000, 0), (3000, 1), (-10, 2)):
                    with self.subTest(
                        complete=complete, fail_at=fail_at, pos=pos, whence=whence
                    ):
                        self._check_retries(complete, fail_at, pos, whence)

    def _check_retries(self, complete, fail_at, pos, whence):
        expected = io.BytesIO(self.CONTENT)
        blob = self._make_blob(self.STORED)
        if complete:
            blob.reload()
        blob.size = len(self.STORED)
        download = blob.download_as_bytes.side_effect

        def fail_once(**kwargs):
            if blob.download_as_bytes.call_count == fail_at:
                raise ServiceUnavailable("message")
            return download(**kwargs)

        blob.download_as_bytes.side_effect = fail_once
        reader = self._make_blob_reader(blob, chunk_size=100)
        failed = 0
        for method, *args in (
            ("seek", 50),
            ("read", 10),
            ("seek", pos, whence),
            ("read", 10),
            ("seek", -50, 1),
            ("read",),
        ):
            position = expected.tell()
            result = getattr(expected, method)(*args)
            try:
                actual = getattr(reader, method)(*args)
            except ServiceUnavailable:
                failed += 1
                self.assertEqual(reader.tell(), position)
                actual = getattr(reader, method)(*args)
            self.assertEqual(actual, result)
        self.assertEqual(failed, 1)

    def test_seek_served_decoded_range_ignored(self):
        # A server that decodes can also send everything for any range.
        blob = self._make_blob(self.CONTENT, encoding=None)

        def download(**_):
            blob.content_encoding = None
            return self.CONTENT

        blob.download_as_bytes.side_effect = download
        blob.size = len(self.STORED)
        for first in (0, 1):
            with self.subTest(first=first):
                reader = self._make_blob_reader(blob, chunk_size=100)
                self.assertEqual(reader.read(first), self.CONTENT[:first])
                blob.content_encoding = "gzip"
                self.assertEqual(reader.seek(80), 80)
                self.assertEqual(reader.seek(0), 0)
                self.assertEqual(reader.read(), self.CONTENT)
                self.assertEqual(reader.seek(0), 0)
                self.assertEqual(reader.seek(80), 80)
                self.assertEqual(reader.read(10), self.CONTENT[80:90])

    def test_seek_before_start(self):
        # The stored size is used if the metadata looks complete, and it can be
        # smaller than the offset from the end.
        for encoding, content in ((None, self.STORED), ("gzip", self.CONTENT)):
            with self.subTest(encoding=encoding):
                blob = self._make_blob(self.STORED, encoding)
                blob.size = len(self.STORED)
                blob.self_link = "https://blob"
                reader = self._make_blob_reader(blob, chunk_size=100)
                self.assertEqual(reader.seek(-len(self.STORED) - 10, 2), 0)
                self.assertEqual(reader.read(10), content[:10])
                self.assertEqual(reader.seek(-20, 1), 0)
                self.assertEqual(reader.read(), content)

    def test_failed_decoding_starts_over(self):
        # The decoder already has the data, so it can't take it again.
        blob = self._make_blob(self.STORED)
        reader = self._make_blob_reader(blob, chunk_size=100)
        self.assertEqual(reader.read(10), self.CONTENT[:10])
        decoder = reader._decoder
        decompress = decoder.decompress

        def fail(data):
            decompress(data)
            raise MemoryError

        with mock.patch.object(decoder, "decompress", fail):
            with self.assertRaises(MemoryError):
                reader.read(5000)
        self.assertEqual(reader.tell(), 10)
        self.assertEqual(reader.read(), self.CONTENT[10:])

    def test_replaced_by_encoded_blob(self):
        # Without a generation, reading goes on at the same position in the new
        # blob.
        blob = self._make_blob(b"x" * 101, encoding=None)
        reader = self._make_blob_reader(blob, chunk_size=100)
        self.assertEqual(reader.read(90), b"x" * 90)
        blob.download_as_bytes = self._make_blob(self.STORED).download_as_bytes
        blob.content_encoding = "gzip"
        self.assertEqual(reader.read(300), self.CONTENT[90:390])
        self.assertEqual(reader.tell(), 390)

    def test_only_some_downloads_decoded(self):
        # Reading must not start over forever.
        for decoded in (
            lambda start, count: start == 0,
            lambda start, count: count % 2 == 1,
        ):
            for method, *args in (("read", 300), ("read",), ("readline",)):
                blob = self._make_blob(self.STORED)
                reader = self._make_blob_reader(blob, chunk_size=7)

                def download(start, end, **_):
                    count = blob.download_as_bytes.call_count
                    if count > 10:
                        raise AssertionError("too many downloads")
                    is_decoded = decoded(start, count)
                    blob.content_encoding = None if is_decoded else "gzip"
                    data = self.CONTENT if is_decoded else self.STORED
                    return data[start : None if end is None else end + 1]

                blob.download_as_bytes.side_effect = download
                with self.subTest(method=method, args=args):
                    self.assertEqual(reader.read(1), self.CONTENT[:1])
                    with self.assertRaisesRegex(
                        requests.exceptions.ContentDecodingError, "changed"
                    ):
                        getattr(reader, method)(*args)
                    self.assertEqual(reader.tell(), 1)

    def test_seek_from_end_after_encoding_is_gone(self):
        blob = self._make_blob(self.STORED)
        reader = self._make_blob_reader(blob, chunk_size=20)
        self.assertEqual(reader.read(), self.CONTENT)
        reader.seek(0)

        # The headers of the new blob arrive, but the download fails.
        def fail(**_):
            blob.content_encoding = None
            raise ServiceUnavailable("unavailable")

        blob.download_as_bytes.side_effect = fail
        with self.assertRaises(ServiceUnavailable):
            reader.read(1)

        blob.download_as_bytes.side_effect = lambda start, end, **_: self.CONTENT[
            start : None if end is None else end + 1
        ]
        blob.size = len(self.CONTENT)
        self.assertEqual(reader.seek(-5, 2), len(self.CONTENT) - 5)
        self.assertEqual(reader.read(), self.CONTENT[-5:])

    def test_replaced_by_blob_with_other_encoding(self):
        # The old decoder takes the new data for more of its own, without an error.
        rng = random.Random(0)
        old, new = (
            "".join(f"{rng.randrange(10**7):07d}\n" for _ in range(2000)).encode()
            for _ in range(2)
        )
        for encoding, stored in ((None, new), ("deflate", zlib.compress(new))):
            with self.subTest(encoding=encoding):
                blob = self._make_blob(gzip.compress(old))
                reader = self._make_blob_reader(blob, chunk_size=1000)
                self.assertEqual(reader.read(60), old[:60])

                def download(start, end, **_):
                    blob.content_encoding = encoding
                    return stored[start : end + 1]

                blob.download_as_bytes.side_effect = download
                for _ in range(2):
                    with self.assertRaisesRegex(
                        requests.exceptions.ContentDecodingError, "changed"
                    ):
                        reader.read(len(old))
                self.assertEqual(reader.tell(), 60)


class TestBlobWriterBinary(unittest.TestCase, _BlobWriterBase):
    def test_attributes(self):
        blob = mock.Mock()
        blob.chunk_size = 256 * 1024
        writer = self._make_blob_writer(blob)
        self.assertFalse(writer.seekable())
        self.assertFalse(writer.readable())
        self.assertTrue(writer.writable())
        self.assertEqual(writer._chunk_size, 256 * 1024)

    def test_attributes_explicit(self):
        blob = mock.Mock()
        blob.chunk_size = 256 * 1024
        writer = self._make_blob_writer(
            blob, chunk_size=512 * 1024, retry=DEFAULT_RETRY
        )
        self.assertEqual(writer._chunk_size, 512 * 1024)
        self.assertEqual(writer._retry, DEFAULT_RETRY)

    def test_reject_wrong_chunk_size(self):
        blob = mock.Mock()
        blob.chunk_size = 123
        with self.assertRaises(ValueError):
            _ = self._make_blob_writer(blob)

    @mock.patch("warnings.warn")
    def test_write(self, mock_warn):
        blob = mock.Mock()
        upload = mock.Mock()
        transport = mock.Mock()
        timeout = 600

        blob._initiate_resumable_upload.return_value = (upload, transport)

        with mock.patch("google.cloud.storage.fileio.CHUNK_SIZE_MULTIPLE", 1):
            # Create a writer with (arbitrary) arguments so we can validate the
            # arguments are used.
            # It would be normal to use a context manager here, but not doing so
            # gives us more control over close() for test purposes.
            upload_kwargs = {
                "if_metageneration_match": 1,
                "timeout": timeout,
            }
            chunk_size = 8  # Note: Real upload requires a multiple of 256KiB.
            writer = self._make_blob_writer(
                blob,
                chunk_size=chunk_size,
                content_type=PLAIN_CONTENT_TYPE,
                **upload_kwargs,
            )

        # The transmit_next_chunk method must actually consume bytes from the
        # sliding buffer for the flush() feature to work properly.
        upload.transmit_next_chunk.side_effect = lambda _, timeout: writer._buffer.read(
            chunk_size
        )

        # Write under chunk_size. This should be buffered and the upload not
        # initiated.
        w1 = writer.write(TEST_BINARY_DATA[0:4])
        self.assertEqual(w1, 4)
        blob._initiate_resumable_upload.assert_not_called()

        # Write over chunk_size. This should result in upload initialization
        # and multiple chunks uploaded.
        w2 = writer.write(TEST_BINARY_DATA[4:32])
        self.assertEqual(w2, 28)
        blob._initiate_resumable_upload.assert_called_once_with(
            blob.bucket.client,
            writer._buffer,
            PLAIN_CONTENT_TYPE,
            None,
            chunk_size=chunk_size,
            retry=DEFAULT_RETRY,
            **upload_kwargs,
        )
        upload.transmit_next_chunk.assert_called_with(transport, timeout=timeout)
        self.assertEqual(upload.transmit_next_chunk.call_count, 4)

        # Write another byte, finalize and close.
        writer.write(TEST_BINARY_DATA[32:33])
        self.assertEqual(writer.tell(), 33)
        writer.close()
        self.assertEqual(upload.transmit_next_chunk.call_count, 5)

    def test_close_errors(self):
        blob = mock.Mock(chunk_size=None)

        upload = mock.Mock()
        transport = mock.Mock()

        blob._initiate_resumable_upload.return_value = (upload, transport)

        writer = self._make_blob_writer(blob)

        writer.close()
        # Close a second time to verify it successfully does nothing.
        writer.close()

        self.assertTrue(writer.closed)
        # Try to write to closed file.
        with self.assertRaises(ValueError):
            writer.write(TEST_BINARY_DATA)

    def test_terminate_after_initiate(self):
        blob = mock.Mock()

        upload = mock.Mock(upload_url="dummy")
        transport = mock.Mock()

        blob._initiate_resumable_upload.return_value = (upload, transport)

        with self.assertRaises(RuntimeError):
            with self._make_blob_writer(blob, chunk_size=CHUNK_SIZE_MULTIPLE) as writer:
                writer.write(bytes(CHUNK_SIZE_MULTIPLE + 1))  # initiate upload
                raise RuntimeError  # should terminate the upload
        blob._initiate_resumable_upload.assert_called_once()  # upload initiated
        self.assertTrue(writer.closed)  # terminate called
        transport.delete.assert_called_with("dummy")  # resumable upload terminated

    def test_terminate_before_initiate(self):
        blob = mock.Mock()

        upload = mock.Mock()
        transport = mock.Mock()

        blob._initiate_resumable_upload.return_value = (upload, transport)

        with self.assertRaises(RuntimeError):
            with self._make_blob_writer(blob, chunk_size=CHUNK_SIZE_MULTIPLE) as writer:
                writer.write(bytes(CHUNK_SIZE_MULTIPLE - 1))  # upload not yet initiated
                raise RuntimeError  # there is no resumable upload to terminate
        blob._initiate_resumable_upload.assert_not_called()  # upload not yet initiated
        self.assertTrue(writer.closed)  # terminate called
        transport.delete.assert_not_called()  # there's no resumable upload to terminate

    def test_terminate_skipped(self):
        blob = mock.Mock()

        upload = mock.Mock()
        transport = mock.Mock()

        blob._initiate_resumable_upload.return_value = (upload, transport)

        with self._make_blob_writer(blob, chunk_size=CHUNK_SIZE_MULTIPLE) as writer:
            writer.write(bytes(CHUNK_SIZE_MULTIPLE + 1))  # upload initiated
        blob._initiate_resumable_upload.assert_called()  # upload initiated
        self.assertTrue(writer.closed)  # close called
        transport.delete.assert_not_called()  # terminate not called

    def test_flush_fails(self):
        blob = mock.Mock(chunk_size=None)
        writer = self._make_blob_writer(blob)

        with self.assertRaises(io.UnsupportedOperation):
            writer.flush()

    def test_seek_fails(self):
        blob = mock.Mock(chunk_size=None)
        writer = self._make_blob_writer(blob)

        with self.assertRaises(io.UnsupportedOperation):
            writer.seek(0)

    def test_retry_enabled(self):
        blob = mock.Mock()

        upload = mock.Mock()
        transport = mock.Mock()

        blob._initiate_resumable_upload.return_value = (upload, transport)

        with mock.patch("google.cloud.storage.fileio.CHUNK_SIZE_MULTIPLE", 1):
            # Create a writer.
            # It would be normal to use a context manager here, but not doing so
            # gives us more control over close() for test purposes.
            chunk_size = 8  # Note: Real upload requires a multiple of 256KiB.
            writer = self._make_blob_writer(
                blob,
                chunk_size=chunk_size,
                content_type=PLAIN_CONTENT_TYPE,
                if_generation_match=123456,
            )

        # The transmit_next_chunk method must actually consume bytes from the
        # sliding buffer for the flush() feature to work properly.
        upload.transmit_next_chunk.side_effect = lambda _: writer._buffer.read(
            chunk_size
        )

        # Write under chunk_size. This should be buffered and the upload not
        # initiated.
        writer.write(TEST_BINARY_DATA[0:4])
        blob._initiate_resumable_upload.assert_not_called()

        # Write over chunk_size. This should result in upload initialization
        # and multiple chunks uploaded.
        # Retry should be DEFAULT_RETRY.
        writer.write(TEST_BINARY_DATA[4:32])
        blob._initiate_resumable_upload.assert_called_once_with(
            blob.bucket.client,
            writer._buffer,
            PLAIN_CONTENT_TYPE,
            None,  # size
            chunk_size=chunk_size,
            retry=DEFAULT_RETRY,
            if_generation_match=123456,
        )
        upload.transmit_next_chunk.assert_called_with(transport)
        self.assertEqual(upload.transmit_next_chunk.call_count, 4)

        # Write another byte, finalize and close.
        writer.write(TEST_BINARY_DATA[32:33])
        writer.close()
        self.assertEqual(upload.transmit_next_chunk.call_count, 5)

    def test_forced_default_retry(self):
        blob = mock.Mock()

        upload = mock.Mock()
        transport = mock.Mock()

        blob._initiate_resumable_upload.return_value = (upload, transport)

        with mock.patch("google.cloud.storage.fileio.CHUNK_SIZE_MULTIPLE", 1):
            # Create a writer.
            # It would be normal to use a context manager here, but not doing so
            # gives us more control over close() for test purposes.
            chunk_size = 8  # Note: Real upload requires a multiple of 256KiB.
            writer = self._make_blob_writer(
                blob,
                chunk_size=chunk_size,
                content_type=PLAIN_CONTENT_TYPE,
                retry=DEFAULT_RETRY,
            )

        # The transmit_next_chunk method must actually consume bytes from the
        # sliding buffer for the flush() feature to work properly.
        upload.transmit_next_chunk.side_effect = lambda _: writer._buffer.read(
            chunk_size
        )

        # Write under chunk_size. This should be buffered and the upload not
        # initiated.
        writer.write(TEST_BINARY_DATA[0:4])
        blob._initiate_resumable_upload.assert_not_called()

        # Write over chunk_size. This should result in upload initialization
        # and multiple chunks uploaded.
        writer.write(TEST_BINARY_DATA[4:32])
        blob._initiate_resumable_upload.assert_called_once_with(
            blob.bucket.client,
            writer._buffer,
            PLAIN_CONTENT_TYPE,
            None,  # size
            chunk_size=chunk_size,
            retry=DEFAULT_RETRY,
        )
        upload.transmit_next_chunk.assert_called_with(transport)
        self.assertEqual(upload.transmit_next_chunk.call_count, 4)

        # Write another byte, finalize and close.
        writer.write(TEST_BINARY_DATA[32:33])
        writer.close()
        self.assertEqual(upload.transmit_next_chunk.call_count, 5)

    def test_rejects_invalid_kwargs(self):
        blob = mock.Mock()
        with self.assertRaises(ValueError):
            self._make_blob_writer(blob, invalid_kwarg=1)

    def test_conditional_retry_w_condition(self):
        # Not the default, but still supported in the signature for compatibility.
        blob = mock.Mock()

        upload = mock.Mock()
        transport = mock.Mock()

        blob._initiate_resumable_upload.return_value = (upload, transport)

        with mock.patch("google.cloud.storage.fileio.CHUNK_SIZE_MULTIPLE", 1):
            # Create a writer.
            # It would be normal to use a context manager here, but not doing so
            # gives us more control over close() for test purposes.
            chunk_size = 8  # Note: Real upload requires a multiple of 256KiB.
            writer = self._make_blob_writer(
                blob,
                chunk_size=chunk_size,
                content_type=PLAIN_CONTENT_TYPE,
                retry=DEFAULT_RETRY_IF_GENERATION_SPECIFIED,
                if_generation_match=100,
            )

        # The transmit_next_chunk method must actually consume bytes from the
        # sliding buffer for the flush() feature to work properly.
        upload.transmit_next_chunk.side_effect = lambda _: writer._buffer.read(
            chunk_size
        )

        # Write under chunk_size. This should be buffered and the upload not
        # initiated.
        writer.write(TEST_BINARY_DATA[0:4])
        blob._initiate_resumable_upload.assert_not_called()

        # Write over chunk_size. This should result in upload initialization
        # and multiple chunks uploaded.
        writer.write(TEST_BINARY_DATA[4:32])
        blob._initiate_resumable_upload.assert_called_once_with(
            blob.bucket.client,
            writer._buffer,
            PLAIN_CONTENT_TYPE,
            None,  # size
            chunk_size=chunk_size,
            retry=DEFAULT_RETRY,
            if_generation_match=100,
        )

    def test_conditional_retry_wo_condition(self):
        # Not the default, but still supported in the signature for compatibility.
        blob = mock.Mock()

        upload = mock.Mock()
        transport = mock.Mock()

        blob._initiate_resumable_upload.return_value = (upload, transport)

        with mock.patch("google.cloud.storage.fileio.CHUNK_SIZE_MULTIPLE", 1):
            # Create a writer.
            # It would be normal to use a context manager here, but not doing so
            # gives us more control over close() for test purposes.
            chunk_size = 8  # Note: Real upload requires a multiple of 256KiB.
            writer = self._make_blob_writer(
                blob,
                chunk_size=chunk_size,
                content_type=PLAIN_CONTENT_TYPE,
                retry=DEFAULT_RETRY_IF_GENERATION_SPECIFIED,
            )

        # The transmit_next_chunk method must actually consume bytes from the
        # sliding buffer for the flush() feature to work properly.
        upload.transmit_next_chunk.side_effect = lambda _: writer._buffer.read(
            chunk_size
        )

        # Write under chunk_size. This should be buffered and the upload not
        # initiated.
        writer.write(TEST_BINARY_DATA[0:4])
        blob._initiate_resumable_upload.assert_not_called()

        # Write over chunk_size. This should result in upload initialization
        # and multiple chunks uploaded.
        writer.write(TEST_BINARY_DATA[4:32])
        blob._initiate_resumable_upload.assert_called_once_with(
            blob.bucket.client,
            writer._buffer,
            PLAIN_CONTENT_TYPE,
            None,  # size
            chunk_size=chunk_size,
            retry=None,
        )


class Test_SlidingBuffer(unittest.TestCase):
    @staticmethod
    def _make_sliding_buffer(*args, **kwargs):
        from google.cloud.storage.fileio import SlidingBuffer

        return SlidingBuffer(*args, **kwargs)

    def test_write_and_read(self):
        buff = self._make_sliding_buffer()

        # Write and verify tell() still reports 0 and len is correct.
        buff.write(TEST_BINARY_DATA)
        self.assertEqual(buff.tell(), 0)
        self.assertEqual(len(buff), len(TEST_BINARY_DATA))

        # Read and verify tell() reports end.
        self.assertEqual(buff.read(), TEST_BINARY_DATA)
        self.assertEqual(buff.tell(), len(TEST_BINARY_DATA))
        self.assertEqual(len(buff), len(TEST_BINARY_DATA))

    def test_flush(self):
        buff = self._make_sliding_buffer()

        # Write and verify tell() still reports 0 and len is correct.
        buff.write(TEST_BINARY_DATA)
        self.assertEqual(buff.tell(), 0)
        self.assertEqual(len(buff), len(TEST_BINARY_DATA))

        # Read 8 bytes and verify tell reports correctly.
        self.assertEqual(buff.read(8), TEST_BINARY_DATA[:8])
        self.assertEqual(buff.tell(), 8)
        self.assertEqual(len(buff), len(TEST_BINARY_DATA))

        # Flush buffer and verify tell doesn't change but len does.
        buff.flush()
        self.assertEqual(buff.tell(), 8)
        self.assertEqual(len(buff), len(TEST_BINARY_DATA) - 8)

        # Read remainder.
        self.assertEqual(buff.read(), TEST_BINARY_DATA[8:])
        self.assertEqual(buff.tell(), len(TEST_BINARY_DATA))
        self.assertEqual(len(buff), len(TEST_BINARY_DATA[8:]))

    def test_seek(self):
        buff = self._make_sliding_buffer()
        buff.write(TEST_BINARY_DATA)

        # Try to seek forward. Verify the tell() doesn't change.
        with self.assertRaises(ValueError):
            pos = buff.tell()
            buff.seek(len(TEST_BINARY_DATA) + 1)
        self.assertEqual(pos, buff.tell())

        # Read 8 bytes, test seek backwards, read again, and flush.
        self.assertEqual(buff.read(8), TEST_BINARY_DATA[:8])
        buff.seek(0)
        self.assertEqual(buff.read(8), TEST_BINARY_DATA[:8])
        buff.flush()
        self.assertEqual(buff.tell(), 8)

        # Try to seek to a byte that has already been flushed.
        with self.assertRaises(ValueError):
            pos = buff.tell()
            buff.seek(0)
        self.assertEqual(pos, buff.tell())

    def test_close(self):
        buff = self._make_sliding_buffer()
        buff.close()
        self.assertTrue(buff.closed)
        with self.assertRaises(ValueError):
            buff.read()


class TestBlobReaderText(unittest.TestCase, _BlobReaderBase):
    def test_attributes(self):
        blob = mock.Mock()
        reader = io.TextIOWrapper(self._make_blob_reader(blob))
        self.assertTrue(reader.seekable())
        self.assertTrue(reader.readable())
        self.assertFalse(reader.writable())

    def test_read(self):
        blob = mock.Mock()

        def read_from_fake_data(start=0, end=None, **_):
            return TEST_TEXT_DATA.encode("utf-8")[start:end]

        blob.download_as_bytes = mock.Mock(side_effect=read_from_fake_data)
        blob.chunk_size = None
        blob.size = len(TEST_TEXT_DATA.encode("utf-8"))
        download_kwargs = {"if_metageneration_match": 1}
        reader = io.TextIOWrapper(self._make_blob_reader(blob, **download_kwargs))

        # The TextIOWrapper class has an internally defined chunk size which
        # will override ours. The wrapper class is not under test.
        # Read and trigger the first download of chunk_size.
        self.assertEqual(reader.read(1), TEST_TEXT_DATA[0:1])
        blob.download_as_bytes.assert_called_once()

        # Read from buffered data only.
        self.assertEqual(reader.read(3), TEST_TEXT_DATA[1:4])
        blob.download_as_bytes.assert_called_once()

        # Read all remaining data.
        self.assertEqual(reader.read(), TEST_TEXT_DATA[4:])

        # Seek to 0 and read all remaining data again.
        reader.seek(0)
        self.assertEqual(reader.read(), TEST_TEXT_DATA)

        reader.close()

    def test_multibyte_read(self):
        blob = mock.Mock()

        def read_from_fake_data(start=0, end=None, **_):
            return TEST_MULTIBYTE_TEXT_DATA.encode("utf-8")[start:end]

        blob.download_as_bytes = mock.Mock(side_effect=read_from_fake_data)
        blob.chunk_size = None
        blob.size = len(TEST_MULTIBYTE_TEXT_DATA.encode("utf-8"))
        download_kwargs = {"if_metageneration_match": 1}
        reader = io.TextIOWrapper(self._make_blob_reader(blob, **download_kwargs))

        # The TextIOWrapper class has an internally defined chunk size which
        # will override ours. The wrapper class is not under test.
        # Read and trigger the first download of chunk_size.
        self.assertEqual(reader.read(1), TEST_MULTIBYTE_TEXT_DATA[0:1])
        blob.download_as_bytes.assert_called_once()

        # Read from buffered data only.
        self.assertEqual(reader.read(3), TEST_MULTIBYTE_TEXT_DATA[1:4])
        blob.download_as_bytes.assert_called_once()

        # Read all remaining data.
        self.assertEqual(reader.read(), TEST_MULTIBYTE_TEXT_DATA[4:])

        # Seek to 0 and read all remaining data again.
        reader.seek(0)
        self.assertEqual(reader.read(), TEST_MULTIBYTE_TEXT_DATA)

        reader.close()

    def test_seek(self):
        blob = mock.Mock()

        def read_from_fake_data(start=0, end=None, **_):
            return TEST_TEXT_DATA.encode("utf-8")[start:end]

        blob.download_as_bytes = mock.Mock(side_effect=read_from_fake_data)
        blob.size = None
        blob.chunk_size = None
        download_kwargs = {"if_metageneration_match": 1}
        reader = io.TextIOWrapper(self._make_blob_reader(blob, **download_kwargs))

        # Seek needs the blob size to work and should call reload() if the size
        # is not known. Set a mock to initialize the size if reload() is called.
        def initialize_size(**_):
            blob.size = len(TEST_TEXT_DATA.encode("utf-8"))

        blob.reload = mock.Mock(side_effect=initialize_size)

        # Seek, forcing a blob reload in order to validate the seek doesn't
        # exceed the end of the blob.
        self.assertEqual(reader.seek(4), 4)
        blob.reload.assert_called_once_with(**download_kwargs)
        self.assertEqual(reader.read(4), TEST_TEXT_DATA[4:8])
        self.assertEqual(blob.download_as_bytes.call_count, 1)

        # Seek to beginning. The next read will need to download data again.
        self.assertEqual(reader.seek(0), 0)
        self.assertEqual(reader.read(), TEST_TEXT_DATA)
        self.assertEqual(blob.download_as_bytes.call_count, 2)

        reader.close()

    def test_multibyte_seek(self):
        blob = mock.Mock()

        def read_from_fake_data(start=0, end=None, **_):
            return TEST_MULTIBYTE_TEXT_DATA.encode("utf-8")[start:end]

        blob.download_as_bytes = mock.Mock(side_effect=read_from_fake_data)
        blob.size = None
        blob.chunk_size = None
        download_kwargs = {"if_metageneration_match": 1}
        reader = io.TextIOWrapper(self._make_blob_reader(blob, **download_kwargs))

        # Seek needs the blob size to work and should call reload() if the size
        # is not known. Set a mock to initialize the size if reload() is called.
        def initialize_size(**_):
            blob.size = len(TEST_MULTIBYTE_TEXT_DATA.encode("utf-8"))

        blob.reload = mock.Mock(side_effect=initialize_size)

        # Seek, forcing a blob reload in order to validate the seek doesn't
        # exceed the end of the blob.
        self.assertEqual(reader.seek(4), 4)
        blob.reload.assert_called_once_with(**download_kwargs)

        # Seek to beginning.
        self.assertEqual(reader.seek(0), 0)
        self.assertEqual(reader.read(), TEST_MULTIBYTE_TEXT_DATA)
        self.assertEqual(blob.download_as_bytes.call_count, 1)

        # tell() is an inherited method that uses seek().
        self.assertEqual(reader.tell(), len(TEST_MULTIBYTE_TEXT_DATA.encode("utf-8")))

        reader.close()

    def test_close(self):
        blob = mock.Mock()
        reader = self._make_blob_reader(blob)

        reader.close()
        self.assertTrue(reader.closed)

        with self.assertRaises(ValueError):
            reader.read()

        with self.assertRaises(ValueError):
            reader.seek(0)


class TestBlobWriterText(unittest.TestCase, _BlobWriterBase):
    @mock.patch("warnings.warn")
    def test_write(self, mock_warn):
        blob = mock.Mock()
        upload = mock.Mock()
        transport = mock.Mock()

        blob._initiate_resumable_upload.return_value = (upload, transport)

        with mock.patch("google.cloud.storage.fileio.CHUNK_SIZE_MULTIPLE", 1):
            # Create a writer in text mode.
            # It would be normal to use a context manager here, but not doing so
            # gives us more control over close() for test purposes.
            chunk_size = 8  # Note: Real upload requires a multiple of 256KiB.
            unwrapped_writer = self._make_blob_writer(
                blob,
                chunk_size=chunk_size,
                ignore_flush=True,
                content_type=PLAIN_CONTENT_TYPE,
            )

        writer = io.TextIOWrapper(unwrapped_writer)

        # The transmit_next_chunk method must actually consume bytes from the
        # sliding buffer for the flush() feature to work properly.
        upload.transmit_next_chunk.side_effect = lambda _: (
            unwrapped_writer._buffer.read(chunk_size)
        )

        # Write under chunk_size. This should be buffered and the upload not
        # initiated.
        writer.write(TEST_MULTIBYTE_TEXT_DATA[0:2])
        blob._initiate_resumable_upload.assert_not_called()

        # Write all data and close.
        writer.write(TEST_MULTIBYTE_TEXT_DATA[2:])
        writer.close()

        blob._initiate_resumable_upload.assert_called_once_with(
            blob.bucket.client,
            unwrapped_writer._buffer,
            PLAIN_CONTENT_TYPE,
            None,
            chunk_size=chunk_size,
            retry=DEFAULT_RETRY,
        )
        upload.transmit_next_chunk.assert_called_with(transport)
