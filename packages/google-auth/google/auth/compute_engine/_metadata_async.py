# Copyright 2026 Google LLC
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

"""Provides async helper methods for talking to the Compute Engine metadata server."""

import datetime
import http.client as http_client
import inspect
import json
import logging
import ssl
from urllib.parse import urljoin

from google.auth import _helpers, exceptions, metrics, transport
from google.auth._exponential_backoff import AsyncExponentialBackoff
from google.auth.compute_engine import _metadata, _mtls

_LOGGER = logging.getLogger(__name__)


def _build_mds_ssl_context():
    """Creates an SSLContext configured for Compute Engine metadata server mTLS."""
    mds_mtls_config = _mtls.MdsMtlsConfig()
    ssl_context = ssl.create_default_context()
    ssl_context.load_verify_locations(cafile=mds_mtls_config.ca_cert_path)
    ssl_context.load_cert_chain(
        certfile=mds_mtls_config.client_combined_cert_path, password=""
    )
    return ssl_context


async def _read_response_bytes(response):
    """Reads response bytes from either aio.transport.Response or legacy transports."""
    if inspect.iscoroutinefunction(getattr(response, "read", None)):
        return await response.read()
    if inspect.iscoroutinefunction(getattr(response, "content", None)):
        return await response.content()
    return response.data


def _get_status_code(response):
    """Returns HTTP status code from either aio.transport.Response or legacy responses."""
    status_code = getattr(response, "status_code", None)
    if isinstance(status_code, int):
        return status_code
    return response.status


def _get_content_type(headers):
    """Returns case-insensitive Content-Type header value."""
    for key, value in headers.items():
        if key.lower() == "content-type":
            return value
    return ""


async def get(
    request,
    path,
    root=None,
    params=None,
    recursive=False,
    retry_count=5,
    headers=None,
    return_none_for_not_found_error=False,
    timeout=_metadata._METADATA_DEFAULT_TIMEOUT,
    method="GET",
    body=None,
):
    """Asynchronously fetch a resource from the metadata server.

    Args:
        request (Callable): An async callable used to make HTTP requests.
        path (str): The resource to retrieve. For example,
            ``'instance/service-accounts/default'``.
        root (Optional[str]): The full path to the metadata server root. If not
            provided, the default root will be used.
        params (Optional[Mapping[str, str]]): A mapping of query parameter
            keys to values.
        recursive (bool): Whether to do a recursive query of metadata.
        retry_count (int): How many times to attempt connecting to metadata
            server using above timeout.
        headers (Optional[Mapping[str, str]]): Headers for the request.
        return_none_for_not_found_error (Optional[bool]): If True, returns None
            for 404 error instead of throwing an exception.
        timeout (int): How long to wait, in seconds, for the metadata server to respond.
        method (str): The HTTP method to use for the request. Defaults to "GET".
        body (Optional[bytes]): The HTTP request body payload to send. Defaults to None.

    Returns:
        Union[Mapping, str, None]: If the metadata server returns JSON, a mapping
            of the decoded JSON is returned. Otherwise, the response content is
            returned as a string, or None on 404 when
            ``return_none_for_not_found_error`` is True.

    Raises:
        google.auth.exceptions.TransportError: if an error occurred while
            retrieving metadata.
        google.auth.exceptions.MutualTLSChannelError: if using mTLS and the environment
            configuration is invalid for mTLS.
        ValueError: if a request body is specified with the GET method.
    """
    if body is not None and method.upper() == "GET":
        raise ValueError("Request body cannot be specified with GET method.")

    use_mtls = _mtls.should_use_mds_mtls()
    _metadata._validate_gce_mds_configured_environment()

    explicit_root = root
    if root is None:
        root = _metadata._get_metadata_root(use_mtls)

    ssl_context = _build_mds_ssl_context() if use_mtls else None

    query_params = dict(params) if params is not None else {}
    if recursive:
        query_params["recursive"] = "true"

    headers_to_use = _metadata._METADATA_HEADERS.copy()
    if headers:
        headers_to_use.update(headers)

    url = _helpers.update_query(urljoin(root, path), query_params)

    backoff = AsyncExponentialBackoff(total_attempts=retry_count)
    last_exception = None
    response = None
    async for attempt in backoff:
        try:
            kwargs = {
                "url": url,
                "method": method,
                "headers": headers_to_use,
                "timeout": timeout,
            }
            if body is not None:
                kwargs["body"] = body
            if ssl_context is not None and url.startswith("https://"):
                kwargs["ssl"] = ssl_context

            response = await request(**kwargs)
            status = _get_status_code(response)
            if status in transport.DEFAULT_RETRYABLE_STATUS_CODES:
                _LOGGER.warning(
                    "Compute Engine Metadata server unavailable on "
                    "attempt %s of %s. Response status: %s",
                    attempt,
                    retry_count,
                    status,
                )
                last_exception = None
                continue
            last_exception = None
            break
        except exceptions.TransportError as e:
            if (
                use_mtls
                and explicit_root is None
                and _mtls._parse_mds_mode() == _mtls.MdsMtlsMode.DEFAULT
                and url.startswith("https://")
            ):
                _LOGGER.warning(
                    "mTLS connection to Compute Engine Metadata server failed. "
                    "Falling back to standard HTTP. Reason: %s",
                    e,
                )
                ssl_context = None
                fallback_root = _metadata._get_metadata_root(False)
                url = _helpers.update_query(urljoin(fallback_root, path), query_params)
            else:
                _LOGGER.warning(
                    "Compute Engine Metadata server unavailable on "
                    "attempt %s of %s. Reason: %s",
                    attempt,
                    retry_count,
                    e,
                )
            last_exception = e
    else:
        if last_exception:
            raise exceptions.TransportError(
                "Failed to retrieve {} from the Google Compute Engine "
                "metadata service. Compute Engine Metadata server unavailable. "
                "Last exception: {}".format(url, last_exception)
            ) from last_exception
        if response is None:
            raise exceptions.TransportError(
                "Failed to retrieve {} from the Google Compute Engine "
                "metadata service. No attempts were made.".format(url)
            )
        raw_error = await _read_response_bytes(response)
        error_details = _helpers.from_bytes(raw_error)
        raise exceptions.TransportError(
            "Failed to retrieve {} from the Google Compute Engine "
            "metadata service. Compute Engine Metadata server unavailable. "
            "Response status: {}\nResponse details:\n{}".format(
                url, _get_status_code(response), error_details
            )
        )

    raw_content = await _read_response_bytes(response)
    content = _helpers.from_bytes(raw_content)
    status = _get_status_code(response)

    if status == http_client.NOT_FOUND and return_none_for_not_found_error:
        return None

    if status == http_client.OK:
        content_type = _get_content_type(response.headers)
        if _helpers.parse_content_type(content_type) == "application/json":
            try:
                return json.loads(content)
            except ValueError as caught_exc:
                new_exc = exceptions.TransportError(
                    "Received invalid JSON from the Google Compute Engine "
                    "metadata service: {:.20}".format(content)
                )
                raise new_exc from caught_exc
        return content

    raise exceptions.TransportError(
        "Failed to retrieve {} from the Google Compute Engine "
        "metadata service. Status: {} Response:\n{}".format(url, status, raw_content),
        response,
    )


async def get_service_account_info(request, service_account="default"):
    """Asynchronously get information about a service account from the metadata server.

    Args:
        request (Callable): An async callable used to make HTTP requests.
        service_account (str): The string 'default' or a service account email
            address.

    Returns:
        Mapping: The service account's information.
    """
    path = "instance/service-accounts/{0}/".format(service_account)
    return await get(request, path, params={"recursive": "true"})


async def get_service_account_token(request, service_account="default", scopes=None):
    """Asynchronously get the OAuth 2.0 access token for a service account.

    Args:
        request (Callable): An async callable used to make HTTP requests.
        service_account (str): The string 'default' or a service account email
            address.
        scopes (Optional[Union[str, List[str]]]): Optional string or list of
            strings with auth scopes.

    Returns:
        Tuple[str, datetime.datetime]: The access token and its expiration.
    """
    params = {}
    if scopes:
        if not isinstance(scopes, str):
            scopes = ",".join(scopes)
        params["scopes"] = scopes

    method, body, headers = _metadata._build_token_request_options(
        metrics.token_request_access_token_mds()
    )

    path = "instance/service-accounts/{0}/token".format(service_account)
    token_json = await get(
        request, path, params=params, headers=headers, method=method, body=body
    )
    token_expiry = _helpers.utcnow() + datetime.timedelta(
        seconds=token_json["expires_in"]
    )
    return token_json["access_token"], token_expiry
