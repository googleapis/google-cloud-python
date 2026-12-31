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

import datetime
import http.client as http_client
import json
from unittest import mock

import pytest  # type: ignore

from google.auth import _helpers, exceptions, transport
from google.auth.aio import transport as aio_transport
from google.auth.compute_engine import _metadata, _metadata_async, _mtls

PATH = "instance/service-accounts/default"
ACCESS_TOKEN_REQUEST_METRICS_HEADER_VALUE = (
    "gl-python/<python-version> auth/<library-version> "
    "auth-request-type/at cred-type/mds"
)


def make_legacy_request(data, status=http_client.OK, headers=None, side_effect=None):
    response = mock.Mock(spec=["status", "headers", "content"])
    response.status = status
    response.headers = headers if headers is not None else {}
    response.content = mock.AsyncMock(return_value=_helpers.to_bytes(data))

    request = mock.AsyncMock(spec=transport.Request)
    if side_effect is not None:
        request.side_effect = side_effect
    else:
        request.return_value = response
    return request


def make_aio_request(data, status_code=http_client.OK, headers=None):
    response = mock.Mock(spec=aio_transport.Response)
    response.status_code = status_code
    response.headers = headers if headers is not None else {}
    response.read = mock.AsyncMock(return_value=_helpers.to_bytes(data))

    request = mock.AsyncMock(spec=aio_transport.Request)
    request.return_value = response
    return request


def test__build_mds_ssl_context():
    mock_context = mock.Mock()
    with (
        mock.patch("ssl.create_default_context", return_value=mock_context),
        mock.patch.object(
            _mtls,
            "MdsMtlsConfig",
            return_value=_mtls.MdsMtlsConfig(
                ca_cert_path="ca.crt", client_combined_cert_path="client.pem"
            ),
        ),
    ):
        result = _metadata_async._build_mds_ssl_context()

    assert result is mock_context
    mock_context.load_verify_locations.assert_called_once_with(cafile="ca.crt")
    mock_context.load_cert_chain.assert_called_once_with(
        certfile="client.pem", password=""
    )


@pytest.mark.asyncio
async def test_get_success_json():
    key, value = "foo", "bar"
    data = json.dumps({key: value})
    request = make_legacy_request(data, headers={"content-type": "application/json"})

    result = await _metadata_async.get(request, PATH)

    assert result == {key: value}
    request.assert_awaited_once_with(
        method="GET",
        url="http://metadata.google.internal/computeMetadata/v1/" + PATH,
        headers=_metadata._METADATA_HEADERS,
        timeout=_metadata._METADATA_DEFAULT_TIMEOUT,
    )


@pytest.mark.asyncio
async def test_get_success_aio_transport_response():
    data = json.dumps({"ok": True})
    request = make_aio_request(data, headers={"Content-Type": "application/json"})

    result = await _metadata_async.get(request, PATH)

    assert result == {"ok": True}


@pytest.mark.asyncio
async def test_get_success_legacy_data_response():
    response = mock.Mock(spec=["status", "headers", "data"])
    response.status = http_client.OK
    response.headers = {"content-type": "application/json"}
    response.data = _helpers.to_bytes(json.dumps({"legacy": True}))

    request = mock.AsyncMock(spec=transport.Request, return_value=response)

    assert await _metadata_async.get(request, PATH) == {"legacy": True}


@pytest.mark.asyncio
async def test_get_prefers_async_content_over_stream_data():
    response = mock.Mock(spec=["status", "headers", "data", "content"])
    response.status = http_client.OK
    response.headers = {"content-type": "application/json"}
    response.data = mock.Mock()  # StreamReader-like object on _CombinedResponse
    response.content = mock.AsyncMock(
        return_value=_helpers.to_bytes(json.dumps({"combined": True}))
    )

    request = mock.AsyncMock(spec=transport.Request, return_value=response)

    assert await _metadata_async.get(request, PATH) == {"combined": True}
    response.content.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_success_text_and_missing_content_type():
    request = make_legacy_request("plain-text", headers={"X-Other": "ignored"})
    assert await _metadata_async.get(request, PATH) == "plain-text"


@pytest.mark.asyncio
async def test_get_success_custom_root_params_recursive_headers_and_post():
    request = make_legacy_request("ok")

    result = await _metadata_async.get(
        request,
        PATH,
        root="http://custom.local/",
        params={"a": "1"},
        recursive=True,
        headers={"X-Custom": "val"},
        method="POST",
        body=b"payload",
    )

    assert result == "ok"
    request.assert_awaited_once_with(
        url="http://custom.local/" + PATH + "?a=1&recursive=true",
        method="POST",
        headers={**_metadata._METADATA_HEADERS, "X-Custom": "val"},
        timeout=_metadata._METADATA_DEFAULT_TIMEOUT,
        body=b"payload",
    )


@pytest.mark.asyncio
async def test_get_body_with_get_method_raises():
    request = make_legacy_request("ok")
    with pytest.raises(ValueError, match="Request body cannot be specified"):
        await _metadata_async.get(request, PATH, method="GET", body=b"bad")


@pytest.mark.asyncio
async def test_get_invalid_json_raises():
    request = make_legacy_request(
        "{invalid", headers={"content-type": "application/json"}
    )
    with pytest.raises(exceptions.TransportError, match="Received invalid JSON"):
        await _metadata_async.get(request, PATH)


@pytest.mark.asyncio
async def test_get_not_found_handling():
    request = make_legacy_request("", status=http_client.NOT_FOUND)
    assert (
        await _metadata_async.get(request, PATH, return_none_for_not_found_error=True)
        is None
    )

    with pytest.raises(exceptions.TransportError, match="Status: 404"):
        await _metadata_async.get(request, PATH, return_none_for_not_found_error=False)


@pytest.mark.asyncio
async def test_get_retry_on_status_and_exhaustion():
    retry_resp = mock.Mock(spec=["status", "headers", "content"])
    retry_resp.status = http_client.SERVICE_UNAVAILABLE
    retry_resp.headers = {}
    retry_resp.content = mock.AsyncMock(return_value=b"unavailable")

    ok_resp = mock.Mock(spec=["status", "headers", "content"])
    ok_resp.status = http_client.OK
    ok_resp.headers = {}
    ok_resp.content = mock.AsyncMock(return_value=b"recovered")

    with mock.patch("asyncio.sleep", new=mock.AsyncMock()):
        request = make_legacy_request("", side_effect=[retry_resp, ok_resp])
        assert await _metadata_async.get(request, PATH, retry_count=2) == "recovered"

        exhausted_request = make_legacy_request(
            "", side_effect=[retry_resp, retry_resp]
        )
        with pytest.raises(exceptions.TransportError, match="Response status: 503"):
            await _metadata_async.get(exhausted_request, PATH, retry_count=2)


@pytest.mark.asyncio
async def test_get_retry_on_transport_error_and_exhaustion():
    ok_resp = mock.Mock(spec=["status", "headers", "content"])
    ok_resp.status = http_client.OK
    ok_resp.headers = {}
    ok_resp.content = mock.AsyncMock(return_value=b"ok")

    with mock.patch("asyncio.sleep", new=mock.AsyncMock()):
        request = make_legacy_request(
            "", side_effect=[exceptions.TransportError("boom"), ok_resp]
        )
        assert await _metadata_async.get(request, PATH, retry_count=2) == "ok"

        exhausted = make_legacy_request(
            "", side_effect=exceptions.TransportError("still down")
        )
        with pytest.raises(exceptions.TransportError, match="still down"):
            await _metadata_async.get(exhausted, PATH, retry_count=2)


@pytest.mark.asyncio
async def test_get_empty_backoff_raises_transport_error():
    async def _empty_backoff():
        if False:
            yield 0

    request = make_legacy_request("unused")
    with (
        mock.patch.object(
            _metadata_async,
            "AsyncExponentialBackoff",
            return_value=_empty_backoff(),
        ),
        pytest.raises(exceptions.TransportError, match="No attempts were made"),
    ):
        await _metadata_async.get(request, PATH)
    request.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_mtls_default_fallback_and_strict():
    ok_resp = mock.Mock(spec=["status", "headers", "content"])
    ok_resp.status = http_client.OK
    ok_resp.headers = {}
    ok_resp.content = mock.AsyncMock(return_value=b"fallback-ok")

    fake_ssl = mock.Mock()
    with (
        mock.patch.object(_mtls, "should_use_mds_mtls", return_value=True),
        mock.patch.object(
            _metadata_async, "_build_mds_ssl_context", return_value=fake_ssl
        ),
        mock.patch.object(
            _mtls, "_parse_mds_mode", return_value=_mtls.MdsMtlsMode.DEFAULT
        ),
        mock.patch("asyncio.sleep", new=mock.AsyncMock()),
    ):
        request = make_legacy_request(
            "", side_effect=[exceptions.TransportError("ssl fail"), ok_resp]
        )
        result = await _metadata_async.get(request, PATH, retry_count=2)

    assert result == "fallback-ok"
    assert request.await_args_list[0].kwargs["url"].startswith("https://")
    assert request.await_args_list[0].kwargs["ssl"] is fake_ssl
    assert request.await_args_list[1].kwargs["url"].startswith("http://")
    assert "ssl" not in request.await_args_list[1].kwargs

    with (
        mock.patch.object(_mtls, "should_use_mds_mtls", return_value=True),
        mock.patch.object(
            _metadata_async, "_build_mds_ssl_context", return_value=fake_ssl
        ),
        mock.patch.object(
            _mtls, "_parse_mds_mode", return_value=_mtls.MdsMtlsMode.STRICT
        ),
        mock.patch("asyncio.sleep", new=mock.AsyncMock()),
    ):
        strict_request = make_legacy_request(
            "", side_effect=exceptions.TransportError("strict fail")
        )
        with pytest.raises(exceptions.TransportError, match="strict fail"):
            await _metadata_async.get(strict_request, PATH, retry_count=1)


@pytest.mark.asyncio
async def test_get_service_account_info():
    key, value = "email", "sa@example.iam.gserviceaccount.com"
    request = make_legacy_request(
        json.dumps({key: value}), headers={"content-type": "application/json"}
    )

    info = await _metadata_async.get_service_account_info(request)
    assert info == {key: value}
    assert (
        request.await_args.kwargs["url"]
        == "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/?recursive=true"
    )


@pytest.mark.asyncio
@mock.patch(
    "google.auth.metrics.token_request_access_token_mds",
    return_value=ACCESS_TOKEN_REQUEST_METRICS_HEADER_VALUE,
)
@mock.patch(
    "google.auth._helpers.utcnow",
    return_value=datetime.datetime.min + _helpers.REFRESH_THRESHOLD,
)
async def test_get_service_account_token(utcnow, unused_metrics):
    request = make_legacy_request(
        json.dumps({"access_token": "tok", "expires_in": 500}),
        headers={"content-type": "application/json"},
    )

    token, expiry = await _metadata_async.get_service_account_token(
        request, scopes=["s1", "s2"]
    )
    assert token == "tok"
    assert expiry == utcnow() + datetime.timedelta(seconds=500)
    assert "scopes=s1%2Cs2" in request.await_args.kwargs["url"]

    token2, _ = await _metadata_async.get_service_account_token(request, scopes="s1")
    assert token2 == "tok"
    assert "scopes=s1" in request.await_args.kwargs["url"]

    token3, _ = await _metadata_async.get_service_account_token(request)
    assert token3 == "tok"
    assert "scopes=" not in request.await_args.kwargs["url"]
