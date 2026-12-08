# Copyright 2016 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Transport adapter for Requests."""

from __future__ import absolute_import

import collections
import copy
import functools
import http.client as http_client
import logging
import numbers
import threading
import time
import urllib.parse as urllib_parse
from typing import Optional

try:
    import requests
except ImportError as caught_exc:  # pragma: NO COVER
    raise ImportError(
        "The requests library is not installed from please install the requests package to use the requests transport."
    ) from caught_exc
import requests.adapters  # pylint: disable=ungrouped-imports
import requests.exceptions  # pylint: disable=ungrouped-imports
from requests.packages.urllib3.util.ssl_ import (  # type: ignore
    create_urllib3_context,
)  # pylint: disable=ungrouped-imports

import google.auth.transport._mtls_helper
from google.auth import _helpers, exceptions, transport
from google.auth.transport import _mtls_helper
from google.oauth2 import service_account

_LOGGER = logging.getLogger(__name__)

_DEFAULT_TIMEOUT = 120  # in seconds


class _Response(transport.Response):
    """Requests transport response adapter.

    Args:
        response (requests.Response): The raw Requests response.
    """

    def __init__(self, response):
        self._response = response

    @property
    def status(self):
        return self._response.status_code

    @property
    def headers(self):
        return self._response.headers

    @property
    def data(self):
        return self._response.content


class TimeoutGuard(object):
    """A context manager raising an error if the suite execution took too long.

    Args:
        timeout (Union[None, Union[float, Tuple[float, float]]]):
            The maximum number of seconds a suite can run without the context
            manager raising a timeout exception on exit. If passed as a tuple,
            the smaller of the values is taken as a timeout. If ``None``, a
            timeout error is never raised.
        timeout_error_type (Optional[Exception]):
            The type of the error to raise on timeout. Defaults to
            :class:`requests.exceptions.Timeout`.
    """

    def __init__(self, timeout, timeout_error_type=requests.exceptions.Timeout):
        self._timeout = timeout
        self.remaining_timeout = timeout
        self._timeout_error_type = timeout_error_type

    def __enter__(self):
        self._start = time.time()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_value:
            return  # let the error bubble up automatically

        if self._timeout is None:
            return  # nothing to do, the timeout was not specified

        elapsed = time.time() - self._start
        deadline_hit = False

        if isinstance(self._timeout, numbers.Number):
            self.remaining_timeout = self._timeout - elapsed
            deadline_hit = self.remaining_timeout <= 0
        else:
            self.remaining_timeout = tuple(x - elapsed for x in self._timeout)
            deadline_hit = min(self.remaining_timeout) <= 0

        if deadline_hit:
            raise self._timeout_error_type()


def _replace_adapter(session, prefix, adapter, previous_adapter=None):
    """Mounts an adapter on a session without mutating its adapters in place.

    ``adapter`` is mounted on ``session`` for ``prefix``. When
    ``previous_adapter`` is provided, any prefixes currently mapped to that
    exact adapter instance are also updated to ``adapter`` in the same swap.
    :meth:`requests.Session.mount` mutates the ``session.adapters``
    OrderedDict in place. If another thread is iterating over it in
    :meth:`requests.Session.get_adapter` at the same time, that thread fails
    with ``RuntimeError: OrderedDict mutated during iteration``. This builds
    an updated copy and assigns it in one step instead, so threads that are
    already iterating over the old dictionary are not affected.

    Args:
        session (requests.Session): The session to mount the adapter on.
        prefix (str): The URL prefix to mount the adapter for.
        adapter (requests.adapters.BaseAdapter): The adapter to mount.
        previous_adapter (Optional[requests.adapters.BaseAdapter]): An earlier
            adapter instance whose existing mounts on ``session`` should be
            replaced with ``adapter``.
    """
    new_adapters = session.adapters.copy()
    if previous_adapter is not None:
        for mounted_prefix, mounted_adapter in new_adapters.items():
            if mounted_adapter is previous_adapter:
                new_adapters[mounted_prefix] = adapter
    new_adapters[prefix] = adapter
    # Keep the longest prefixes first, as requests.Session.mount() does, so
    # that get_adapter() matches the most specific prefix.
    session.adapters = collections.OrderedDict(
        sorted(new_adapters.items(), key=lambda item: len(item[0]), reverse=True)
    )


class _MtlsAdapterState(object):
    """Session-scoped mTLS adapter state shared across shallow copies of Request."""

    def __init__(self, adapter=None, generation_id=None, unavailable=False):
        self.lock = threading.Lock()
        self.adapter = adapter
        self.generation_id = generation_id
        self.unavailable = unavailable

    def __deepcopy__(self, memo):
        copied = _MtlsAdapterState(
            generation_id=self.generation_id,
            unavailable=self.unavailable,
        )
        memo[id(self)] = copied
        copied.adapter = copy.deepcopy(self.adapter, memo)
        return copied


class Request(transport.Request):
    """Requests request adapter.

    This class is used internally for making requests using various transports
    in a consistent way. If you use :class:`AuthorizedSession` you do not need
    to construct or use this class directly.

    This class can be useful if you want to manually refresh a
    :class:`~google.auth.credentials.Credentials` instance::

        import google.auth.transport.requests
        import requests

        request = google.auth.transport.requests.Request()

        credentials.refresh(request)

    Args:
        session (requests.Session): An instance :class:`requests.Session` used
            to make HTTP requests. If not specified, a session will be created.
        cert_manager (Optional[_mtls_helper._MtlsCertManager]): An optional
            certificate manager used to keep mTLS adapters synchronized with
            the active client certificate generation.

    .. automethod:: __call__
    """

    _cert_manager = None

    def __init__(
        self,
        session: Optional[requests.Session] = None,
        cert_manager: Optional[_mtls_helper._MtlsCertManager] = None,
    ) -> None:
        if not session:
            session = requests.Session()

        self.session = session
        self._cert_manager = cert_manager
        self._mtls_state = _MtlsAdapterState()

    @property
    def _mtls_lock(self):
        return self._mtls_state.lock

    @property
    def _mtls_adapter(self):
        return self._mtls_state.adapter

    @property
    def _adapter_generation_id(self):
        return self._mtls_state.generation_id

    @property
    def _mtls_unavailable(self):
        return self._mtls_state.unavailable

    def __copy__(self):
        copied = object.__new__(type(self))
        copied.__dict__.update(self.__dict__)
        return copied

    def __deepcopy__(self, memo):
        copied = object.__new__(type(self))
        memo[id(self)] = copied
        with self._mtls_state.lock:
            for key, value in self.__dict__.items():
                setattr(copied, key, copy.deepcopy(value, memo))
        return copied

    def __getstate__(self):
        state = self.__dict__.copy()
        state["_cert_manager"] = None
        state["_mtls_state"] = None
        state["_mtls_unavailable"] = self._mtls_state.unavailable
        return state

    def __setstate__(self, state):
        unavailable = state.get("_mtls_unavailable", False)
        self.__dict__.update(state)
        for legacy_key in (
            "_mtls_lock",
            "_mtls_adapter",
            "_adapter_generation_id",
            "_mtls_unavailable",
        ):
            self.__dict__.pop(legacy_key, None)
        self._cert_manager = None
        self._mtls_state = _MtlsAdapterState(unavailable=unavailable)

    def __del__(self):
        try:
            if hasattr(self, "session") and self.session is not None:
                self.session.close()
        except TypeError:
            # NOTE: For certain Python binary built, the queue.Empty exception
            # might not be considered a normal Python exception causing
            # TypeError.
            pass

    def _configure_mtls_if_needed(self, url):
        """Lazily mounts a mutual TLS adapter onto the session for mTLS endpoints.

        When ``self._cert_manager`` is set, keeps the mounted adapter synchronized
        with the manager's active certificate generation.

        Args:
            url (str): The target request URL.
        """
        if not _mtls_helper.is_mtls_endpoint(url):
            return

        # Mount on the specific origin rather than globally on "https://" so client
        # certificates are not sent to other hosts sharing this session. The trailing
        # slash prevents requests' startswith() matching from matching lookalike domains.
        parsed = urllib_parse.urlparse(url)
        prefix = f"{parsed.scheme}://{parsed.netloc.lower()}/"
        state = self._mtls_state
        with state.lock:
            session_adapter = self.session.get_adapter(url if parsed.path else prefix)
            is_owned_adapter = (
                state.adapter is not None and session_adapter is state.adapter
            )
            # Never overwrite a caller-mounted custom adapter or a more specific
            # sub-path mount.
            if (
                not is_owned_adapter
                and type(session_adapter) is not requests.adapters.HTTPAdapter
            ) or self.session.get_adapter(prefix) is not session_adapter:
                return

            previous_adapter = None
            if self._cert_manager is not None:
                if self._cert_manager.generation_id == 0:
                    self._cert_manager.refresh(expected_generation=0)
                cert, key, current_gen = self._cert_manager.get_credential_snapshot()
                if current_gen == 0 or cert is None or key is None:
                    return
                if state.adapter is None or state.generation_id != current_gen:
                    previous_adapter = state.adapter
                    pool_source = previous_adapter or session_adapter
                    state.adapter = _MutualTlsAdapter(
                        cert,
                        key,
                        max_retries=pool_source.max_retries,
                        pool_connections=pool_source._pool_connections,
                        pool_maxsize=pool_source._pool_maxsize,
                        pool_block=pool_source._pool_block,
                    )
                    state.generation_id = current_gen
            elif state.adapter is None:
                if state.unavailable or not _mtls_helper.check_use_client_cert():
                    return
                has_cert, cert, key = _mtls_helper.get_client_cert_and_key()
                if not has_cert:
                    state.unavailable = True
                    return

                state.adapter = _MutualTlsAdapter(
                    cert,
                    key,
                    max_retries=session_adapter.max_retries,
                    pool_connections=session_adapter._pool_connections,
                    pool_maxsize=session_adapter._pool_maxsize,
                    pool_block=session_adapter._pool_block,
                )

            if session_adapter is not state.adapter:
                _replace_adapter(
                    self.session,
                    prefix,
                    state.adapter,
                    previous_adapter=previous_adapter,
                )

    def __call__(
        self,
        url,
        method="GET",
        body=None,
        headers=None,
        timeout=_DEFAULT_TIMEOUT,
        **kwargs,
    ):
        """Make an HTTP request using requests.

        Args:
            url (str): The URI to be requested.
            method (str): The HTTP method to use for the request. Defaults
                to 'GET'.
            body (bytes): The payload or body in HTTP request.
            headers (Mapping[str, str]): Request headers.
            timeout (Optional[int]): The number of seconds to wait for a
                response from the server. If not specified or if None, the
                requests default timeout will be used.
            kwargs: Additional arguments passed through to the underlying
                requests :meth:`~requests.Session.request` method.

        Returns:
            google.auth.transport.Response: The HTTP response.

        Raises:
            google.auth.exceptions.TransportError: If any exception occurred.
        """
        if not kwargs.get("cert"):
            try:
                self._configure_mtls_if_needed(url)
            except (
                exceptions.MutualTLSChannelError,
                exceptions.ClientCertError,
                OSError,
            ) as caught_exc:
                new_exc = exceptions.TransportError(caught_exc)
                raise new_exc from caught_exc

        # Missing CA bundles or cert paths raised by requests must bubble up
        # unwrapped to fail immediately rather than triggering client retries.
        try:
            _helpers.request_log(_LOGGER, method, url, body, headers)
            response = self.session.request(
                method, url, data=body, headers=headers, timeout=timeout, **kwargs
            )
            _helpers.response_log(_LOGGER, response)
            return _Response(response)
        except requests.exceptions.RequestException as caught_exc:
            new_exc = exceptions.TransportError(caught_exc)
            raise new_exc from caught_exc


class _MutualTlsAdapter(requests.adapters.HTTPAdapter):
    """
    A TransportAdapter that enables mutual TLS.

    Args:
        cert (bytes): client certificate in PEM format
        key (bytes): client private key in PEM format

    Raises:
        ImportError: if certifi is not installed
        google.auth.exceptions.MutualTLSChannelError: If the cert or key is invalid.
    """

    def __init__(self, cert, key, **kwargs):
        import ssl

        import certifi

        ctx_poolmanager = create_urllib3_context()
        ctx_poolmanager.check_hostname = False
        ctx_poolmanager.load_verify_locations(cafile=certifi.where())

        ctx_proxymanager = create_urllib3_context()
        ctx_proxymanager.check_hostname = False
        ctx_proxymanager.load_verify_locations(cafile=certifi.where())

        try:
            with _mtls_helper.secure_cert_key_paths(cert, key) as (
                cert_path,
                key_path,
                passphrase,
            ):
                password = passphrase
                ctx_poolmanager.load_cert_chain(
                    certfile=cert_path,
                    keyfile=key_path,
                    password=password,
                )
                ctx_proxymanager.load_cert_chain(
                    certfile=cert_path,
                    keyfile=key_path,
                    password=password,
                )
        except (
            ssl.SSLError,
            OSError,
            IOError,
            ValueError,
            RuntimeError,
            TypeError,
        ) as exc:
            raise exceptions.MutualTLSChannelError(
                "Failed to configure client certificate and key for mTLS."
            ) from exc

        self._ctx_poolmanager = ctx_poolmanager
        self._ctx_proxymanager = ctx_proxymanager

        super(_MutualTlsAdapter, self).__init__(**kwargs)

    def __deepcopy__(self, memo):
        new_adapter = object.__new__(type(self))
        memo[id(self)] = new_adapter
        new_adapter._ctx_poolmanager = self._ctx_poolmanager
        new_adapter._ctx_proxymanager = self._ctx_proxymanager
        new_adapter.__setstate__(copy.deepcopy(self.__getstate__(), memo))
        return new_adapter

    def __reduce_ex__(self, protocol):
        return (requests.adapters.HTTPAdapter, (), self.__getstate__())

    def init_poolmanager(self, *args, **kwargs):
        kwargs["ssl_context"] = self._ctx_poolmanager
        super(_MutualTlsAdapter, self).init_poolmanager(*args, **kwargs)

    def proxy_manager_for(self, *args, **kwargs):
        kwargs["ssl_context"] = self._ctx_proxymanager
        return super(_MutualTlsAdapter, self).proxy_manager_for(*args, **kwargs)


class _MutualTlsOffloadAdapter(requests.adapters.HTTPAdapter):
    """
    A TransportAdapter that enables mutual TLS and offloads the client side
    signing operation to the signing library.

    Args:
        enterprise_cert_file_path (str): the path to a enterprise cert JSON
            file. The file should contain the following field:

                {
                    "libs": {
                        "signer_library": "...",
                        "offload_library": "..."
                    }
                }

    Raises:
        ImportError: if certifi is not installed
        google.auth.exceptions.MutualTLSChannelError: If mutual TLS channel
            creation failed for any reason.
    """

    def __init__(self, enterprise_cert_file_path):
        import certifi

        from google.auth.transport import _custom_tls_signer

        self.signer = _custom_tls_signer.CustomTlsSigner(enterprise_cert_file_path)
        self.signer.load_libraries()

        poolmanager = create_urllib3_context()
        poolmanager.load_verify_locations(cafile=certifi.where())
        self.signer.attach_to_ssl_context(poolmanager)
        self._ctx_poolmanager = poolmanager

        proxymanager = create_urllib3_context()
        proxymanager.load_verify_locations(cafile=certifi.where())
        self.signer.attach_to_ssl_context(proxymanager)
        self._ctx_proxymanager = proxymanager

        super(_MutualTlsOffloadAdapter, self).__init__()

    def init_poolmanager(self, *args, **kwargs):
        kwargs["ssl_context"] = self._ctx_poolmanager
        super(_MutualTlsOffloadAdapter, self).init_poolmanager(*args, **kwargs)

    def proxy_manager_for(self, *args, **kwargs):
        kwargs["ssl_context"] = self._ctx_proxymanager
        return super(_MutualTlsOffloadAdapter, self).proxy_manager_for(*args, **kwargs)


class AuthorizedSession(requests.Session):
    """A Requests Session class with credentials.

    This class is used to perform requests to API endpoints that require
    authorization::

        from google.auth.transport.requests import AuthorizedSession

        authed_session = AuthorizedSession(credentials)

        response = authed_session.request(
            'GET', 'https://www.googleapis.com/storage/v1/b')


    The underlying :meth:`request` implementation handles adding the
    credentials' headers to the request and refreshing credentials as needed.

    This class also supports mutual TLS via :meth:`configure_mtls_channel`
    method. In order to use this method, the `GOOGLE_API_USE_CLIENT_CERTIFICATE`
    environment variable must be explicitly set to ``true``, otherwise it does
    nothing. Assume the environment is set to ``true``, the method behaves in the
    following manner:

    If client_cert_callback is provided, client certificate and private
    key are loaded using the callback; if client_cert_callback is None,
    application default SSL credentials will be used. Exceptions are raised if
    there are problems with the certificate, private key, or the loading process,
    so it should be called within a try/except block.

    First we set the environment variable to ``true``, then create an :class:`AuthorizedSession`
    instance and specify the endpoints::

        regular_endpoint = 'https://pubsub.googleapis.com/v1/projects/{my_project_id}/topics'
        mtls_endpoint = 'https://pubsub.mtls.googleapis.com/v1/projects/{my_project_id}/topics'

        authed_session = AuthorizedSession(credentials)

    Now we can pass a callback to :meth:`configure_mtls_channel`::

        def my_cert_callback():
            # some code to load client cert bytes and private key bytes, both in
            # PEM format.
            some_code_to_load_client_cert_and_key()
            if loaded:
                return cert, key
            raise MyClientCertFailureException()

        # Always call configure_mtls_channel within a try/except block.
        try:
            authed_session.configure_mtls_channel(my_cert_callback)
        except:
            # handle exceptions.

        if authed_session.is_mtls:
            response = authed_session.request('GET', mtls_endpoint)
        else:
            response = authed_session.request('GET', regular_endpoint)


    You can alternatively use application default SSL credentials like this::

        try:
            authed_session.configure_mtls_channel()
        except:
            # handle exceptions.

    Args:
        credentials (google.auth.credentials.Credentials): The credentials to
            add to the request.
        refresh_status_codes (Sequence[int]): Which HTTP status codes indicate
            that credentials should be refreshed and the request should be
            retried.
        max_refresh_attempts (int): The maximum number of times to attempt to
            refresh the credentials and retry the request.
        refresh_timeout (Optional[int]): The timeout value in seconds for
            credential refresh HTTP requests.
        auth_request (google.auth.transport.requests.Request):
            (Optional) An instance of
            :class:`~google.auth.transport.requests.Request` used when
            refreshing credentials. If not passed,
            an instance of :class:`~google.auth.transport.requests.Request`
            is created.
        default_host (Optional[str]): A host like "pubsub.googleapis.com".
            This is used when a self-signed JWT is created from service
            account credentials.
    """

    def __init__(
        self,
        credentials,
        refresh_status_codes=transport.DEFAULT_REFRESH_STATUS_CODES,
        max_refresh_attempts=transport.DEFAULT_MAX_REFRESH_ATTEMPTS,
        refresh_timeout=None,
        auth_request=None,
        default_host=None,
    ):
        super(AuthorizedSession, self).__init__()
        self.credentials = credentials
        self._refresh_status_codes = refresh_status_codes
        self._max_refresh_attempts = max_refresh_attempts
        self._refresh_timeout = refresh_timeout
        self._is_mtls = False
        self._default_host = default_host
        self._mtls_reauth_lock = threading.Lock()

        if auth_request is None:
            self._auth_request_session = requests.Session()

            # Using an adapter to make HTTP requests robust to network errors.
            # This adapter retrys HTTP requests when network errors occur
            # and the requests seems safely retryable.
            retry_adapter = requests.adapters.HTTPAdapter(max_retries=3)
            self._auth_request_session.mount("https://", retry_adapter)

            # Do not pass `self` as the session here, as it can lead to
            # infinite recursion.
            auth_request = Request(self._auth_request_session)
        else:
            self._auth_request_session = None

        # Request instance used by internal methods (for example,
        # credentials.refresh).
        self._auth_request = auth_request

        # https://google.aip.dev/auth/4111
        # Attempt to use self-signed JWTs when a service account is used.
        if isinstance(self.credentials, service_account.Credentials):
            self.credentials._create_self_signed_jwt(
                "https://{}/".format(self._default_host) if self._default_host else None
            )

    def configure_mtls_channel(self, client_cert_callback=None):
        """Configure the client certificate and key for SSL connection.

        This method configures mTLS if client certificates are explicitly enabled
        (via GOOGLE_API_USE_CLIENT_CERTIFICATE=true) or auto-enabled (when the env
        variable is unset and workload certificates are discovered). In these cases,
        if the client certificate and key are successfully obtained, a
        :class:`_MutualTlsAdapter` instance will be mounted to the "https://" prefix.

        Args:
            client_cert_callback (Optional[Callable[[], (bytes, bytes)]]):
                The optional callback returns the client certificate and private
                key bytes both in PEM format.
                If the callback is None, application default SSL credentials
                will be used.

        .. warning::
            Calling this method replaces the underlying `requests.Session`
            adapters and closes the previous ones. It is not thread-safe to call
            this explicitly while other threads are making requests.

        Raises:
            google.auth.exceptions.MutualTLSChannelError: If mutual TLS channel
                creation failed for any reason. The existing session state (such
                as adapter mounts) remains unmodified if this error is raised.
        """
        use_client_cert = google.auth.transport._mtls_helper.check_use_client_cert()
        if not use_client_cert:
            return

        try:
            (
                is_mtls,
                cert,
                key,
            ) = google.auth.transport._mtls_helper.get_client_cert_and_key(
                client_cert_callback
            )

            old_adapter = self.adapters.get("https://")

            kwargs = {}
            if old_adapter is not None:
                kwargs["max_retries"] = getattr(old_adapter, "max_retries", 0)
                kwargs["pool_connections"] = getattr(
                    old_adapter, "_pool_connections", requests.adapters.DEFAULT_POOLSIZE
                )
                kwargs["pool_maxsize"] = getattr(
                    old_adapter, "_pool_maxsize", requests.adapters.DEFAULT_POOLSIZE
                )
                kwargs["pool_block"] = getattr(
                    old_adapter, "_pool_block", requests.adapters.DEFAULT_POOLBLOCK
                )

            old_auth_adapter = None
            auth_kwargs = {}
            if self._auth_request_session is not None:
                old_auth_adapter = self._auth_request_session.adapters.get("https://")

                if old_auth_adapter is not None:
                    auth_kwargs["max_retries"] = getattr(
                        old_auth_adapter, "max_retries", 0
                    )
                    auth_kwargs["pool_connections"] = getattr(
                        old_auth_adapter,
                        "_pool_connections",
                        requests.adapters.DEFAULT_POOLSIZE,
                    )
                    auth_kwargs["pool_maxsize"] = getattr(
                        old_auth_adapter,
                        "_pool_maxsize",
                        requests.adapters.DEFAULT_POOLSIZE,
                    )
                    auth_kwargs["pool_block"] = getattr(
                        old_auth_adapter,
                        "_pool_block",
                        requests.adapters.DEFAULT_POOLBLOCK,
                    )

            if is_mtls:
                new_adapter = _MutualTlsAdapter(cert, key, **kwargs)
                if self._auth_request_session is not None:
                    new_auth_adapter = _MutualTlsAdapter(cert, key, **auth_kwargs)
                else:
                    new_auth_adapter = None
            else:
                new_adapter = requests.adapters.HTTPAdapter(**kwargs)
                if self._auth_request_session is not None:
                    new_auth_adapter = requests.adapters.HTTPAdapter(**auth_kwargs)
                else:
                    new_auth_adapter = None
        except (
            exceptions.ClientCertError,
            ImportError,
            OSError,
            ValueError,
        ) as caught_exc:
            new_exc = exceptions.MutualTLSChannelError(caught_exc)
            raise new_exc from caught_exc

        _replace_adapter(self, "https://", new_adapter)

        if old_adapter is not None and old_adapter is not new_adapter:
            old_adapter.close()

        if self._auth_request_session is not None and new_auth_adapter is not None:
            _replace_adapter(self._auth_request_session, "https://", new_auth_adapter)

            if (
                old_auth_adapter is not None
                and old_auth_adapter is not new_auth_adapter
            ):
                old_auth_adapter.close()

        self._is_mtls = is_mtls
        if is_mtls:
            self._cached_cert = cert
        else:
            if hasattr(self, "_cached_cert"):
                del self._cached_cert

    def request(
        self,
        method,
        url,
        data=None,
        headers=None,
        max_allowed_time=None,
        timeout=_DEFAULT_TIMEOUT,
        **kwargs,
    ):
        """Implementation of Requests' request.

        Args:
            timeout (Optional[Union[float, Tuple[float, float]]]):
                The amount of time in seconds to wait for the server response
                with each individual request. Can also be passed as a tuple
                ``(connect_timeout, read_timeout)``. See :meth:`requests.Session.request`
                documentation for details.
            max_allowed_time (Optional[float]):
                If the method runs longer than this, a ``Timeout`` exception is
                automatically raised. Unlike the ``timeout`` parameter, this
                value applies to the total method execution time, even if
                multiple requests are made under the hood.

                Mind that it is not guaranteed that the timeout error is raised
                at ``max_allowed_time``. It might take longer, for example, if
                an underlying request takes a lot of time, but the request
                itself does not timeout, e.g. if a large file is being
                transmitted. The timeout error will be raised after such
                request completes.
        Raises:
            google.auth.exceptions.MutualTLSChannelError: If mutual TLS
                channel creation fails for any reason.
            ValueError: If the client certificate is invalid.
        """
        # pylint: disable=arguments-differ
        # Requests has a ton of arguments to request, but only two
        # (method, url) are required. We pass through all of the other
        # arguments to super, so no need to exhaustively list them here.

        # Use a kwarg for this instead of an attribute to maintain
        # thread-safety.
        _credential_refresh_attempt = kwargs.pop("_credential_refresh_attempt", 0)

        # Make a copy of the headers. They will be modified by the credentials
        # and we want to pass the original headers if we recurse.
        request_headers = headers.copy() if headers is not None else {}

        # Do not apply the timeout unconditionally in order to not override the
        # _auth_request's default timeout.
        auth_request = (
            self._auth_request
            if timeout is None
            else functools.partial(self._auth_request, timeout=timeout)
        )

        remaining_time = max_allowed_time

        with TimeoutGuard(remaining_time) as guard:
            self.credentials.before_request(auth_request, method, url, request_headers)
        remaining_time = guard.remaining_timeout

        # Remember the client certificate that this request is sent with. If
        # the request receives a 401 response, this tells whether another
        # thread has already rotated the certificate in the meantime.
        cert_at_request = getattr(self, "_cached_cert", None)

        with TimeoutGuard(remaining_time) as guard:
            _helpers.request_log(_LOGGER, method, url, data, headers)
            response = super(AuthorizedSession, self).request(
                method,
                url,
                data=data,
                headers=request_headers,
                timeout=timeout,
                **kwargs,
            )
        remaining_time = guard.remaining_timeout

        # If the response indicated that the credentials needed to be
        # refreshed, then refresh the credentials and re-attempt the
        # request.
        # A stored token may expire between the time it is retrieved and
        # the time the request is made, so we may need to try twice.
        if (
            response.status_code in self._refresh_status_codes
            and _credential_refresh_attempt < self._max_refresh_attempts
        ):
            # Handle unauthorized permission error(401 status code)
            if response.status_code == http_client.UNAUTHORIZED:
                use_mtls = self.is_mtls and _mtls_helper.is_mtls_endpoint(url)
                if use_mtls:
                    with TimeoutGuard(remaining_time) as guard:
                        self._reconfigure_mtls_channel_if_cert_changed(cert_at_request)
                    remaining_time = guard.remaining_timeout
            _LOGGER.info(
                "Refreshing credentials due to a %s response. Attempt %s/%s.",
                response.status_code,
                _credential_refresh_attempt + 1,
                self._max_refresh_attempts,
            )

            # Do not apply the timeout unconditionally in order to not override the
            # _auth_request's default timeout.
            auth_request = (
                self._auth_request
                if timeout is None
                else functools.partial(self._auth_request, timeout=timeout)
            )

            with TimeoutGuard(remaining_time) as guard:
                # Exact `is True` check avoids treating truthy Mock return
                # values on mocked service_account.Credentials as refreshed.
                if not (
                    isinstance(self.credentials, service_account.Credentials)
                    and self.credentials._refresh_self_signed_jwt_for_url(
                        auth_request, url
                    )
                    is True
                ):
                    self.credentials.refresh(auth_request)
            remaining_time = guard.remaining_timeout

            # Recurse. Pass in the original headers, not our modified set, but
            # do pass the adjusted max allowed time (i.e. the remaining total time).
            return self.request(
                method,
                url,
                data=data,
                headers=headers,
                max_allowed_time=remaining_time,
                timeout=timeout,
                _credential_refresh_attempt=_credential_refresh_attempt + 1,
                **kwargs,
            )

        return response

    def _reconfigure_mtls_channel_if_cert_changed(self, cert_at_request):
        """Reconfigures the mTLS channel if the client certificate has changed.

        This is called when a request to an mTLS endpoint receives a 401
        response. The certificate check and the channel reconfiguration run
        while holding ``_mtls_reauth_lock``. When several threads receive a 401
        response at the same time, only the first one reads the current
        certificate and remounts the adapters. The other threads see that the
        channel has already been reconfigured and reuse it.

        Args:
            cert_at_request (Optional[bytes]): The cached client certificate at
                the time the request that received the 401 response was sent.

        Raises:
            google.auth.exceptions.MutualTLSChannelError: If the client
                certificate has changed but the mTLS channel could not be
                reconfigured.
        """
        with self._mtls_reauth_lock:
            if not self.is_mtls:
                # mTLS was disabled by another thread while this one waited.
                return

            if getattr(self, "_cached_cert", None) != cert_at_request:
                _LOGGER.info(
                    "Skipping reconfiguration of mTLS channel because it has already"
                    " been reconfigured with a new client certificate."
                )
                return

            try:
                (
                    call_cert_bytes,
                    call_key_bytes,
                    cached_fingerprint,
                    current_cert_fingerprint,
                ) = _mtls_helper.check_parameters_for_unauthorized_response(
                    cert_at_request
                )
            except Exception as e:
                # Failing to load the current certificate (for example, because
                # the certificate file is missing or the certificate provider
                # failed) must not prevent the token refresh that follows.
                _LOGGER.warning(
                    "Failed to check whether the client certificate has changed: %s",
                    e,
                )
                return

            if cached_fingerprint == current_cert_fingerprint:
                _LOGGER.info(
                    "Skipping reconfiguration of mTLS channel because the client"
                    " certificate has not changed."
                )
                return

            try:
                _LOGGER.info(
                    "Client certificate has changed, reconfiguring mTLS channel."
                )
                self.configure_mtls_channel(lambda: (call_cert_bytes, call_key_bytes))
            except Exception as e:
                _LOGGER.error("Failed to reconfigure mTLS channel: %s", e)
                raise exceptions.MutualTLSChannelError(
                    "Failed to reconfigure mTLS channel"
                ) from e

    @property
    def is_mtls(self):
        """Indicates if the created SSL channel is mutual TLS."""
        return self._is_mtls

    def close(self):
        if self._auth_request_session is not None:
            self._auth_request_session.close()
        super(AuthorizedSession, self).close()
