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

"""Module for file-like access of blobs, usually invoked via Blob.open()."""

import io

import requests.exceptions
import urllib3
from google.api_core.exceptions import RequestRangeNotSatisfiable

from google.cloud.storage._media.requests._request_helpers import (
    _SINGLE_GET_CHUNK_SIZE,
)
from google.cloud.storage.retry import DEFAULT_RETRY, ConditionalRetryPolicy

# Resumable uploads require a chunk size of precisely a multiple of 256 KiB.
CHUNK_SIZE_MULTIPLE = 256 * 1024  # 256 KiB
DEFAULT_CHUNK_SIZE = 40 * 1024 * 1024  # 40 MiB

# Valid keyword arguments for download methods, and blob.reload() if needed.
# Note: Changes here need to be reflected in the blob.open() docstring.
VALID_DOWNLOAD_KWARGS = {
    "if_generation_match",
    "if_generation_not_match",
    "if_metageneration_match",
    "if_metageneration_not_match",
    "timeout",
    "retry",
    "raw_download",
    "single_shot_download",
}

# Valid keyword arguments for upload methods.
# Note: Changes here need to be reflected in the blob.open() docstring.
VALID_UPLOAD_KWARGS = {
    "content_type",
    "predefined_acl",
    "if_generation_match",
    "if_generation_not_match",
    "if_metageneration_match",
    "if_metageneration_not_match",
    "timeout",
    "checksum",
    "retry",
}


# The errors that requests raises for urllib3 errors in the middle of a response.
_REQUESTS_ERRORS = (
    (urllib3.exceptions.ProtocolError, requests.exceptions.ChunkedEncodingError),
    (urllib3.exceptions.ReadTimeoutError, requests.exceptions.ConnectionError),
    (urllib3.exceptions.SSLError, requests.exceptions.SSLError),
)


def _get_decoder(encoding):
    """Get the decoder that a regular (not raw) download would use.

    :type encoding: str or ``NoneType``
    :param encoding: The Content-Encoding of the downloaded data.

    :rtype: object or ``NoneType``
    :returns: A new ``urllib3`` decoder, or None if the data needs no decoding.
    """
    if not isinstance(encoding, str):
        return None
    encoding = encoding.lower()
    supported = urllib3.HTTPResponse.CONTENT_DECODERS
    if not any(part.strip() in supported for part in encoding.split(",")):
        return None
    return urllib3.response._get_decoder(encoding)


class BlobReader(io.BufferedIOBase):
    """A file-like object that reads from a blob.

    If the blob has a Content-Encoding such as gzip, the content is decoded
    unless ``raw_download`` is set, and positions refer to the decoded content.
    In that case seeking backwards can download the blob again from the start,
    and seeking relative to the end downloads all of it.

    :type blob: 'google.cloud.storage.blob.Blob'
    :param blob:
        The blob to download.

    :type chunk_size: long
    :param chunk_size:
        (Optional) The minimum number of bytes to read at a time. If fewer
        bytes than the chunk_size are requested, the remainder is buffered.
        The default is the chunk_size of the blob, or 40MiB.

    :type retry: google.api_core.retry.Retry or google.cloud.storage.retry.ConditionalRetryPolicy
    :param retry:
        (Optional) How to retry the RPC. A None value will disable
        retries. A google.api_core.retry.Retry value will enable retries,
        and the object will define retriable response codes and errors and
        configure backoff and timeout options.

        A google.cloud.storage.retry.ConditionalRetryPolicy value wraps a
        Retry object and activates it only if certain conditions are met.
        This class exists to provide safe defaults for RPC calls that are
        not technically safe to retry normally (due to potential data
        duplication or other side-effects) but become safe to retry if a
        condition such as if_metageneration_match is set.

        See the retry.py source code and docstrings in this package
        (google.cloud.storage.retry) for information on retry types and how
        to configure them.

        Media operations (downloads and uploads) do not support non-default
        predicates in a Retry object. The default will always be used. Other
        configuration changes for Retry objects such as delays and deadlines
        are respected.

    :type download_kwargs: dict
    :param download_kwargs:
        Keyword arguments to pass to the underlying API calls.
        The following arguments are supported:

        - ``if_generation_match``
        - ``if_generation_not_match``
        - ``if_metageneration_match``
        - ``if_metageneration_not_match``
        - ``timeout``
        - ``raw_download``
        - ``single_shot_download``

        Note that download_kwargs (excluding ``raw_download`` and ``single_shot_download``) are also applied to blob.reload(),
        if a reload is needed during seek().
    """

    def __init__(self, blob, chunk_size=None, retry=DEFAULT_RETRY, **download_kwargs):
        for kwarg in download_kwargs:
            if kwarg not in VALID_DOWNLOAD_KWARGS:
                raise ValueError(
                    f"BlobReader does not support keyword argument {kwarg}."
                )

        self._blob = blob
        self._pos = 0
        self._buffer = io.BytesIO()
        self._chunk_size = chunk_size or blob.chunk_size or DEFAULT_CHUNK_SIZE
        self._retry = retry
        # Ranges count stored bytes. To keep track of them, always download the
        # stored bytes and do any decoding here.
        self._raw_download = download_kwargs.get("raw_download", False)
        self._download_kwargs = {**download_kwargs, "raw_download": True}
        # Only used if the content needs decoding.
        self._decoder = None
        self._stored_pos = 0  # The next stored byte to download.
        self._stored_eof = False

    def _download(self, start, end):
        # Checksumming must be disabled as we are using chunked downloads, and
        # the server only knows the checksum of the entire file.
        try:
            return self._blob.download_as_bytes(
                start=start,
                end=end,
                checksum=None,
                retry=self._retry,
                **self._download_kwargs,
            )
        except RequestRangeNotSatisfiable:
            # We've reached the end of the file. Python file objects should
            # return an empty response in this case, not raise an error.
            return b""
        except urllib3.exceptions.HTTPError as exc:
            if self._raw_download or self._download_kwargs.get("single_shot_download"):
                raise
            # A regular download gets these errors from requests.
            for error, requests_error in _REQUESTS_ERRORS:
                if isinstance(exc, error):
                    raise requests_error(exc) from exc
            raise

    def _new_decoder(self):
        # Every download updates blob.content_encoding.
        return None if self._raw_download else _get_decoder(self._blob.content_encoding)

    def _reset(self):
        """Go back to the start and forget what was downloaded."""
        self._buffer = io.BytesIO()
        self._pos = 0
        self._decoder = None
        self._stored_pos = 0
        self._stored_eof = False

    def _buffer_decoded(self, decoder, data, end):
        """Decode the stored bytes up to end and add them to the unread buffer."""
        if end is not None and len(data) > end - self._stored_pos + 1:
            # The server ignored the range and sent all stored bytes.
            data = data[self._stored_pos :]
        # Stop at the first download that isn't as long as requested. One more
        # request isn't always answered with an error: for some gzip blobs the
        # server ignores the range now and then, and sends everything again.
        final = end is None or len(data) != end - self._stored_pos + 1
        decoded = io.BytesIO()
        try:
            # Decoding everything in one call would need twice the memory.
            for start in range(0, len(data), _SINGLE_GET_CHUNK_SIZE):
                part = data[start : start + _SINGLE_GET_CHUNK_SIZE]
                decoded.write(decoder.decompress(part))
            if final:
                decoded.write(decoder.flush())
        except (
            urllib3.exceptions.DecodeError,
            *urllib3.HTTPResponse.DECODER_ERROR_CLASSES,
        ) as exc:
            if self._decoder is not None:
                # A decoder can ignore input after an error, which would look
                # like the end of the file. Fail again on the next read instead.
                self._decoder = self._new_decoder()
            raise requests.exceptions.ContentDecodingError(
                f"Failed to decode content-encoding {self._blob.content_encoding}: {exc}"
            ) from exc

        self._decoder = decoder
        self._stored_pos += len(data)
        self._stored_eof = final
        self._pos += self._buffer.tell()
        self._buffer = io.BytesIO(self._buffer.read() + decoded.getvalue())

    def _read_decoded(self, size):
        result = self._buffer.read(size)
        # One chunk can decode to less than was asked for, or to nothing.
        while not self._stored_eof and (size < 0 or len(result) < size):
            # Put the result back, so it isn't lost if the download fails.
            self._buffer.seek(-len(result), io.SEEK_CUR)
            end = None if size < 0 else self._stored_pos + max(size, self._chunk_size)
            data = self._download(self._stored_pos, end)
            self._buffer_decoded(self._decoder, data, end)
            result = self._buffer.read(size)
        if size < 0:
            # Don't keep a second reference to what can be a lot of data.
            self._pos += self._buffer.tell()
            self._buffer = io.BytesIO()
        return result

    def read(self, size=-1):
        self._checkClosed()  # Raises ValueError if closed.

        if self._decoder is not None:
            return self._read_decoded(size)

        result = self._buffer.read(size)
        # If the read request demands more bytes than are buffered, fetch more.
        remaining_size = size - len(result)
        if remaining_size > 0 or size < 0:
            self._pos += self._buffer.tell()
            read_size = len(result)

            self._buffer.seek(0)
            self._buffer.truncate(0)  # Clear the buffer to make way for new data.
            fetch_start = self._pos
            if size > 0:
                # Fetch the larger of self._chunk_size or the remaining_size.
                fetch_end = fetch_start + max(remaining_size, self._chunk_size)
            else:
                fetch_end = None

            data = self._download(fetch_start, fetch_end)
            decoder = self._new_decoder() if data else None
            if decoder is not None:
                if fetch_start == 0:
                    self._buffer_decoded(decoder, data, fetch_end)
                else:
                    # Decoding has to begin at the first stored byte.
                    self._reset()
                    self.seek(fetch_start)
                return result + self.read(remaining_size if size > 0 else -1)
            result += data
            del data  # Don't keep a second copy of the chunk.

            # If more bytes were read than is immediately needed, buffer the
            # remainder and then trim the result.
            if size > 0 and len(result) > size:
                self._buffer.write(result[size:])
                self._buffer.seek(0)
                result = result[:size]
            # Increment relative offset by true amount read.
            self._pos += len(result) - read_size
        return result

    def read1(self, size=-1):
        return self.read(size)

    def seek(self, pos, whence=0):
        """Seek within the blob.

        This implementation of seek() uses knowledge of the blob size to
        validate that the reported position does not exceed the blob last byte.
        If the blob size is not already known it will call blob.reload().

        The blob size is the stored size, so it isn't used if the content needs
        decoding. The blob is then read up to the requested position instead.
        """
        self._checkClosed()  # Raises ValueError if closed.

        if self._blob.size is None:
            reload_kwargs = {
                k: v
                for k, v in self._download_kwargs.items()
                if (k != "raw_download" and k != "single_shot_download")
            }
            self._blob.reload(**reload_kwargs)

        initial_offset = self._pos + self._buffer.tell()

        if whence == 0:
            target_pos = pos
        elif whence == 1:
            target_pos = initial_offset + pos
        elif whence == 2:
            target_pos = self._blob.size + pos
        if whence not in {0, 1, 2}:
            raise ValueError("invalid whence value")

        moves = whence == 2 or target_pos != 0
        if self._decoder is None and initial_offset == 0 and moves:
            if self._new_decoder() is not None:
                # The metadata says encoded, but the server may have decoded it.
                # The first chunk shows which.
                initial_offset = len(self.read(1))
        if self._decoder is not None:
            return self._seek_decoded(pos if whence == 2 else target_pos, whence)

        if target_pos > self._blob.size:
            target_pos = self._blob.size

        # Seek or invalidate buffer as needed.
        if target_pos < self._pos:
            # Target position < relative offset <= true offset.
            # As data is not in buffer, invalidate buffer.
            self._buffer.seek(0)
            self._buffer.truncate(0)
            new_pos = target_pos
            self._pos = target_pos
        else:
            # relative offset <= target position <= size of file.
            difference = target_pos - initial_offset
            new_pos = self._pos + self._buffer.seek(difference, 1)
        return new_pos

    def _seek_decoded(self, target_pos, whence):
        if whence == 2:
            while self.read(self._chunk_size):
                pass
            target_pos += self._pos + self._buffer.tell()

        if target_pos < self._pos:
            self._reset()
        else:
            buffered = self._buffer.seek(0, io.SEEK_END)
            self._buffer.seek(min(target_pos - self._pos, buffered))

        offset = self._pos + self._buffer.tell()
        while offset < target_pos:
            skipped = len(self.read(min(target_pos - offset, self._chunk_size)))
            if not skipped:
                break
            offset += skipped
        return offset

    def close(self):
        self._buffer.close()

    @property
    def closed(self):
        return self._buffer.closed

    def readable(self):
        return True

    def writable(self):
        return False

    def seekable(self):
        return True


class BlobWriter(io.BufferedIOBase):
    """A file-like object that writes to a blob.

    :type blob: 'google.cloud.storage.blob.Blob'
    :param blob:
        The blob to which to write.

    :type chunk_size: long
    :param chunk_size:
        (Optional) The maximum number of bytes to buffer before sending data
        to the server, and the size of each request when data is sent.
        Writes are implemented as a "resumable upload", so chunk_size for
        writes must be exactly a multiple of 256KiB as with other resumable
        uploads. The default is the chunk_size of the blob, or 40 MiB.

    :type ignore_flush: bool
    :param ignore_flush:
        Makes flush() do nothing instead of raise an error. flush() without
        closing is not supported by the remote service and therefore calling it
        on this class normally results in io.UnsupportedOperation. However, that
        behavior is incompatible with some consumers and wrappers of file
        objects in Python, such as zipfile.ZipFile or io.TextIOWrapper. Setting
        ignore_flush will cause flush() to successfully do nothing, for
        compatibility with those contexts. The correct way to actually flush
        data to the remote server is to close() (using this object as a context
        manager is recommended).

    :type retry: google.api_core.retry.Retry or google.cloud.storage.retry.ConditionalRetryPolicy
    :param retry:
        (Optional) How to retry the RPC. A None value will disable
        retries. A google.api_core.retry.Retry value will enable retries,
        and the object will define retriable response codes and errors and
        configure backoff and timeout options.

        A google.cloud.storage.retry.ConditionalRetryPolicy value wraps a
        Retry object and activates it only if certain conditions are met.
        This class exists to provide safe defaults for RPC calls that are
        not technically safe to retry normally (due to potential data
        duplication or other side-effects) but become safe to retry if a
        condition such as if_metageneration_match is set.

        See the retry.py source code and docstrings in this package
        (google.cloud.storage.retry) for information on retry types and how
        to configure them.

        Media operations (downloads and uploads) do not support non-default
        predicates in a Retry object. The default will always be used. Other
        configuration changes for Retry objects such as delays and deadlines
        are respected.

    :type upload_kwargs: dict
    :param upload_kwargs:
        Keyword arguments to pass to the underlying API
        calls. The following arguments are supported:

        - ``if_generation_match``
        - ``if_generation_not_match``
        - ``if_metageneration_match``
        - ``if_metageneration_not_match``
        - ``timeout``
        - ``content_type``
        - ``predefined_acl``
        - ``checksum``
    """

    def __init__(
        self,
        blob,
        chunk_size=None,
        ignore_flush=False,
        retry=DEFAULT_RETRY,
        **upload_kwargs,
    ):
        for kwarg in upload_kwargs:
            if kwarg not in VALID_UPLOAD_KWARGS:
                raise ValueError(
                    f"BlobWriter does not support keyword argument {kwarg}."
                )
        self._blob = blob
        self._buffer = SlidingBuffer()
        self._upload_and_transport = None
        # Resumable uploads require a chunk size of a multiple of 256KiB.
        # self._chunk_size must not be changed after the upload is initiated.
        self._chunk_size = chunk_size or blob.chunk_size or DEFAULT_CHUNK_SIZE
        self._ignore_flush = ignore_flush
        self._retry = retry
        self._upload_kwargs = upload_kwargs

    @property
    def _chunk_size(self):
        """Get the blob's default chunk size.

        :rtype: int or ``NoneType``
        :returns: The current blob's chunk size, if it is set.
        """
        return self.__chunk_size

    @_chunk_size.setter
    def _chunk_size(self, value):
        """Set the blob's default chunk size.

        :type value: int
        :param value: (Optional) The current blob's chunk size, if it is set.

        :raises: :class:`ValueError` if ``value`` is not ``None`` and is not a
                 multiple of 256 KiB.
        """
        if value is not None and value > 0 and value % CHUNK_SIZE_MULTIPLE != 0:
            raise ValueError(
                "Chunk size must be a multiple of %d." % CHUNK_SIZE_MULTIPLE
            )
        self.__chunk_size = value

    def write(self, b):
        self._checkClosed()  # Raises ValueError if closed.

        pos = self._buffer.write(b)

        # If there is enough content, upload chunks.
        num_chunks = len(self._buffer) // self._chunk_size
        if num_chunks:
            self._upload_chunks_from_buffer(num_chunks)

        return pos

    def _initiate_upload(self):
        retry = self._retry
        content_type = self._upload_kwargs.pop("content_type", None)

        # Handle ConditionalRetryPolicy.
        if isinstance(retry, ConditionalRetryPolicy):
            # Conditional retries are designed for non-media calls, which change
            # arguments into query_params dictionaries. Media operations work
            # differently, so here we make a "fake" query_params to feed to the
            # ConditionalRetryPolicy.
            query_params = {
                "ifGenerationMatch": self._upload_kwargs.get("if_generation_match"),
                "ifMetagenerationMatch": self._upload_kwargs.get(
                    "if_metageneration_match"
                ),
            }
            retry = retry.get_retry_policy_if_conditions_met(query_params=query_params)

        self._upload_and_transport = self._blob._initiate_resumable_upload(
            self._blob.bucket.client,
            self._buffer,
            content_type,
            None,
            chunk_size=self._chunk_size,
            retry=retry,
            **self._upload_kwargs,
        )

    def _upload_chunks_from_buffer(self, num_chunks):
        """Upload a specified number of chunks."""

        # Initialize the upload if necessary.
        if not self._upload_and_transport:
            self._initiate_upload()

        upload, transport = self._upload_and_transport

        # Attach timeout if specified in the keyword arguments.
        # Otherwise, the default timeout will be used from the media library.
        kwargs = {}
        if "timeout" in self._upload_kwargs:
            kwargs = {"timeout": self._upload_kwargs.get("timeout")}

        # Upload chunks. The SlidingBuffer class will manage seek position.
        for _ in range(num_chunks):
            upload.transmit_next_chunk(transport, **kwargs)

        # Wipe the buffer of chunks uploaded, preserving any remaining data.
        self._buffer.flush()

    def tell(self):
        return self._buffer.tell() + len(self._buffer)

    def flush(self):
        # flush() is not fully supported by the remote service, so raise an
        # error here, unless self._ignore_flush is set.
        if not self._ignore_flush:
            raise io.UnsupportedOperation(
                "Cannot flush without finalizing upload. Use close() instead, "
                "or set ignore_flush=True when constructing this class (see "
                "docstring)."
            )

    def close(self):
        if not self._buffer.closed:
            self._upload_chunks_from_buffer(1)
        self._buffer.close()

    def terminate(self):
        """Cancel the ResumableUpload."""
        if self._upload_and_transport:
            upload, transport = self._upload_and_transport
            transport.delete(upload.upload_url)
        self._buffer.close()

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.terminate()
        else:
            self.close()

    @property
    def closed(self):
        return self._buffer.closed

    def readable(self):
        return False

    def writable(self):
        return True

    def seekable(self):
        return False


class SlidingBuffer(object):
    """A non-rewindable buffer that frees memory of chunks already consumed.

    This class is necessary because `google-resumable-media-python` expects
    `tell()` to work relative to the start of the file, not relative to a place
    in an intermediate buffer. Using this class, we present an external
    interface with consistent seek and tell behavior without having to actually
    store bytes already sent.

    Behavior of this class differs from an ordinary BytesIO buffer. `write()`
    will always append to the end of the file only and not change the seek
    position otherwise. `flush()` will delete all data already read (data to the
    left of the seek position). `tell()` will report the seek position of the
    buffer including all deleted data. Additionally the class implements
    __len__() which will report the size of the actual underlying buffer.

    This class does not attempt to implement the entire Python I/O interface.
    """

    def __init__(self):
        self._buffer = io.BytesIO()
        self._cursor = 0

    def write(self, b):
        """Append to the end of the buffer without changing the position."""
        self._checkClosed()  # Raises ValueError if closed.

        bookmark = self._buffer.tell()
        self._buffer.seek(0, io.SEEK_END)
        pos = self._buffer.write(b)
        self._buffer.seek(bookmark)
        return pos

    def read(self, size=-1):
        """Read and move the cursor."""
        self._checkClosed()  # Raises ValueError if closed.

        data = self._buffer.read(size)
        self._cursor += len(data)
        return data

    def flush(self):
        """Delete already-read data (all data to the left of the position)."""
        self._checkClosed()  # Raises ValueError if closed.

        # BytesIO can't be deleted from the left, so save any leftover, unread
        # data and truncate at 0, then readd leftover data.
        leftover = self._buffer.read()
        self._buffer.seek(0)
        self._buffer.truncate(0)
        self._buffer.write(leftover)
        self._buffer.seek(0)

    def tell(self):
        """Report how many bytes have been read from the buffer in total."""
        return self._cursor

    def seek(self, pos):
        """Seek to a position (backwards only) within the internal buffer.

        This implementation of seek() verifies that the seek destination is
        contained in _buffer. It will raise ValueError if the destination byte
        has already been purged from the buffer.

        The "whence" argument is not supported in this implementation.
        """
        self._checkClosed()  # Raises ValueError if closed.

        buffer_initial_pos = self._buffer.tell()
        difference = pos - self._cursor
        buffer_seek_result = self._buffer.seek(difference, io.SEEK_CUR)
        if (
            not buffer_seek_result - buffer_initial_pos == difference
            or pos > self._cursor
        ):
            # The seek did not arrive at the expected byte because the internal
            # buffer does not (or no longer) contains the byte. Reset and raise.
            self._buffer.seek(buffer_initial_pos)
            raise ValueError("Cannot seek() to that value.")

        self._cursor = pos
        return self._cursor

    def __len__(self):
        """Determine the size of the buffer by seeking to the end."""
        bookmark = self._buffer.tell()
        length = self._buffer.seek(0, io.SEEK_END)
        self._buffer.seek(bookmark)
        return length

    def close(self):
        return self._buffer.close()

    def _checkClosed(self):
        return self._buffer._checkClosed()

    @property
    def closed(self):
        return self._buffer.closed
