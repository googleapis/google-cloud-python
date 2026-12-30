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
        # The position in the content. It only changes once everything else in a
        # call worked, so the call can be repeated after an error.
        self._pos = 0
        # Downloaded content, starting at _buffer_pos.
        self._buffer = b""
        self._buffer_pos = 0
        self._chunk_size = chunk_size or blob.chunk_size or DEFAULT_CHUNK_SIZE
        self._retry = retry
        # Ranges count stored bytes. To keep track of them, always download the
        # stored bytes and do any decoding here.
        self._raw_download = download_kwargs.get("raw_download", False)
        self._download_kwargs = {**download_kwargs, "raw_download": True}
        # The next stored byte to download, or 0 if nothing was downloaded yet or
        # decoding has to start over.
        self._stored_pos = 0
        # Only used if the content needs decoding.
        self._decoder = None
        self._stored_eof = False

    def _reload(self):
        reload_kwargs = {
            k: v
            for k, v in self._download_kwargs.items()
            if (k != "raw_download" and k != "single_shot_download")
        }
        self._blob.reload(**reload_kwargs)

    def _download(self, start, size):
        """Download at least size bytes, or everything if size is negative.

        Returns the data, a decoder if it needs one, and if the blob ends there.
        """
        # Fetch the larger of self._chunk_size or the requested size.
        end = None if size < 0 else start + max(size, self._chunk_size)
        if end is not None and start and self._decoder is not None:
            # The first download had at least chunk_size + 1 bytes. A server that
            # ignores the range sends the whole blob, so if this asks for only
            # chunk_size bytes, the answer is too long and that is noticed below.
            end -= 1
        # Checksumming must be disabled as we are using chunked downloads, and
        # the server only knows the checksum of the entire file.
        try:
            data = self._blob.download_as_bytes(
                start=start,
                end=end,
                checksum=None,
                retry=self._retry,
                **self._download_kwargs,
            )
        except RequestRangeNotSatisfiable:
            # We've reached the end of the file. Python file objects should
            # return an empty response in this case, not raise an error.
            data = b""
        except urllib3.exceptions.HTTPError as exc:
            if self._raw_download or self._download_kwargs.get("single_shot_download"):
                raise
            # A regular download gets these errors from requests.
            for error, requests_error in _REQUESTS_ERRORS:
                if isinstance(exc, error):
                    raise requests_error(exc) from exc
            raise

        # Every download updates blob.content_encoding.
        decoder = self._new_decoder() if data else self._decoder
        if end is not None and len(data) > end - start + 1:
            # The server ignored the range and sent everything.
            return data[start:], decoder, True
        # Stop at the first download that isn't as long as requested. One more
        # request isn't always answered with an error: for some gzip blobs the
        # server ignores the range now and then, and sends everything again.
        return data, decoder, end is None or len(data) <= end - start

    def _new_decoder(self):
        return None if self._raw_download else _get_decoder(self._blob.content_encoding)

    def _decode(self, decoder, data, final):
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
            raise requests.exceptions.ContentDecodingError(
                f"Failed to decode content-encoding {self._blob.content_encoding}: {exc}"
            ) from exc
        return decoded.getvalue()

    def _buffer_end(self):
        return self._buffer_pos + len(self._buffer)

    def _read_buffer(self, pos, size=-1):
        start = pos - self._buffer_pos
        if start < 0:
            return b""
        return self._buffer[start:] if size < 0 else self._buffer[start : start + size]

    def _fetch(self, pos, size):
        """Download more, and keep what is buffered from pos on.

        Returns True at the end of the blob. Otherwise there is more in the buffer
        or in the decoder than before, so a loop can't go on forever.
        """
        if pos < self._buffer_pos:
            start = content_start = pos if self._decoder is None else 0
        elif self._decoder is None:
            start = content_start = max(pos, self._buffer_end())
        elif self._stored_pos == 0:
            start = content_start = 0
        elif self._stored_eof:
            return True
        else:
            start = self._stored_pos
            content_start = self._buffer_end()

        data, decoder, eof = self._download(start, size)
        changed = start > 0 and type(decoder) is not type(self._decoder)
        if changed and self._decoder is None:
            # Decoding has to begin at the first stored byte.
            start = content_start = 0
            data, decoder, eof = self._download(start, size)
            changed = decoder is None
        if changed:
            # Decoding could turn this data into wrong bytes without an error.
            raise requests.exceptions.ContentDecodingError(
                "The content-encoding of the blob changed while it was read. Open "
                "the blob again."
            )

        stored_pos = start + len(data)
        if decoder is not None:
            if start > 0:
                decoder = self._decoder
            # A decoder can't take the same data twice, so start over if it fails.
            self._stored_pos = 0
            data = self._decode(decoder, data, eof)
        buffered = self._read_buffer(pos) if start > 0 else b""
        buffer_pos = content_start - len(buffered)
        # Only the next line can still fail, so all of this changes or none of it.
        self._buffer = buffered + data
        self._buffer_pos = buffer_pos
        self._stored_pos = stored_pos
        self._stored_eof = eof
        self._decoder = decoder
        return eof

    def read(self, size=-1):
        pos = self._pos
        start = pos - self._buffer_pos
        if size > 0:
            result = self._buffer[start : start + size]
            if len(result) == size and start >= 0:
                self._pos = pos + size
                return result
            del result  # Don't hold it while downloading more.

        self._checkClosed()  # Raises ValueError if closed.
        if size == 0:
            return b""
        if start > 0 and size != 1 and not self._stored_eof:
            # Free what was read already, before downloading more. Only readline()
            # can go back to that, and it calls read(1).
            end = self._buffer_end()
            self._buffer, self._buffer_pos = self._buffer[start:], min(pos, end)
            start = 0
        missing = size
        if size > 0 and start >= 0:
            missing -= max(len(self._buffer) - start, 0)
        done = False
        # One chunk can decode to less than was asked for, or to nothing.
        while not done:
            eof = self._fetch(pos, missing)
            done = eof or 0 < size <= self._buffer_end() - pos
            # Go on with single chunks, see _download().
            missing = min(missing, 1)
        result = self._read_buffer(pos, size)
        pos += len(result)
        if size < 0 or self._decoder is None:
            # Don't keep a second copy of what can be a lot of data.
            self._buffer = self._read_buffer(pos)
            self._buffer_pos = pos
        self._pos = pos
        return result

    def readline(self, size=-1):
        pos = self._pos
        try:
            return super().readline(size)  # Calls read() for each byte.
        except BaseException:
            # Don't lose the start of the line.
            self._pos = pos
            raise

    def read1(self, size=-1):
        return self.read(size)

    def seek(self, pos, whence=0):
        """Seek within the blob.

        This implementation of seek() uses knowledge of the blob size to
        validate that the reported position does not exceed the blob last byte.
        If the blob size is not already known it will call blob.reload(). It
        also does that if the size is needed before the first download and the
        blob has no self link, because its encoding can be missing too.

        The blob size is the stored size, so it isn't used if the content needs
        decoding. The blob is then read up to the requested position instead.
        """
        self._checkClosed()  # Raises ValueError if closed.

        if self._blob.size is None:
            self._reload()

        if whence not in {0, 1, 2}:
            raise ValueError("invalid whence value")
        if whence == 1:
            pos += self._pos
        if whence != 2 and pos == self._pos:
            return pos

        if self._stored_pos == 0 and not self._raw_download:
            # Metadata without a self link is incomplete, for example after
            # list_blobs(fields="items(name,size)").
            unknown = self._blob.content_encoding is None and not self._blob.self_link
            if unknown and (whence == 2 or pos >= self._blob.size):
                self._reload()
            # The metadata can say encoded for content that the server decodes.
            # The first chunk shows which.
            if self._new_decoder() is not None:
                self._fetch(0, 1)

        if self._decoder is not None:
            if whence == 2:
                while not self._fetch(self._buffer_end(), 1):
                    pass
                pos += self._buffer_end()
            while pos > self._buffer_end() and not self._fetch(pos, 1):
                pass
            pos = max(0, min(pos, self._buffer_end()))
        else:
            if whence == 2:
                pos += self._blob.size
            pos = max(0, min(pos, self._blob.size))
            if pos < max(self._buffer_pos, 1):
                # Going back needs a new download, also to the start after looking
                # at the first chunk: a server that decodes can ignore the range
                # of a later download and send everything again.
                self._buffer = b""
                self._buffer_pos = pos
        self._pos = pos
        return pos

    def close(self):
        self._buffer = b""
        super().close()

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
