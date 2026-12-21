# -*- coding: utf-8 -*-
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
#
import asyncio
import json
import math
import os
from collections.abc import AsyncIterable, Iterable, Mapping, Sequence
from unittest import mock
from unittest.mock import AsyncMock

import grpc
import pytest
from google.api_core import api_core_version
from google.protobuf import json_format
from grpc.experimental import aio
from proto.marshal.rules import wrappers
from proto.marshal.rules.dates import DurationRule, TimestampRule
from requests import PreparedRequest, Request, Response
from requests.sessions import Session

try:
    from google.auth.aio import credentials as ga_credentials_async

    HAS_GOOGLE_AUTH_AIO = True
except ImportError:  # pragma: NO COVER
    HAS_GOOGLE_AUTH_AIO = False

import google.auth
import google.protobuf.duration_pb2 as duration_pb2  # type: ignore
import google.protobuf.field_mask_pb2 as field_mask_pb2  # type: ignore
import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore
import google.type.dayofweek_pb2 as dayofweek_pb2  # type: ignore
import google.type.interval_pb2 as interval_pb2  # type: ignore
import google.type.money_pb2 as money_pb2  # type: ignore
import google.type.timeofday_pb2 as timeofday_pb2  # type: ignore
from google.api_core import (
    client_options,
    gapic_v1,
    grpc_helpers,
    grpc_helpers_async,
    path_template,
)
from google.api_core import exceptions as core_exceptions
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials
from google.auth.exceptions import MutualTLSChannelError
from google.longrunning import operations_pb2  # type: ignore
from google.oauth2 import service_account

from google.ads.admanager_v1.services.proposal_line_item_service import (
    ProposalLineItemServiceClient,
    pagers,
    transports,
)
from google.ads.admanager_v1.services.proposal_line_item_service.client import (
    _observability,
)
from google.ads.admanager_v1.types import (
    applied_label,
    brand_lift_partner_enum,
    creative_placeholder,
    custom_field_value,
    dayparting_time_zone_enum,
    deal_buyer_permission_type_enum,
    delivery_enums,
    delivery_indicator,
    environment_type_enum,
    frequency_cap,
    goal,
    goal_enums,
    grp_provider_enum,
    grp_settings,
    grp_target_gender_enum,
    line_item_allowed_format_enum,
    line_item_enums,
    nielsen_ctv_pacing_enum,
    pacing_device_categorization_enum,
    programmatic_creative_source_enum,
    proposal_line_item_enums,
    proposal_line_item_messages,
    proposal_line_item_service,
    proposal_negotiation_role_enum,
    reach_partner_enum,
    request_platform_enum,
    size,
    size_type_enum,
    skippable_ad_type_enum,
    targeted_video_bumper_type_enum,
    targeting,
    third_party_measurement_settings,
    time_unit_enum,
    video_position_enum,
    viewability_partner_enum,
)

CRED_INFO_JSON = {
    "credential_source": "/path/to/file",
    "credential_type": "service account credentials",
    "principal": "service-account@example.com",
}
CRED_INFO_STRING = json.dumps(CRED_INFO_JSON)


@pytest.fixture(autouse=True)
def disable_mtls_env():
    with mock.patch.dict(
        os.environ,
        {
            "GOOGLE_API_USE_CLIENT_CERTIFICATE": "false",
            "CLOUDSDK_CONTEXT_AWARE_USE_CLIENT_CERTIFICATE": "false",
        },
    ):
        yield


async def mock_async_gen(data, chunk_size=1):
    for i in range(0, len(data)):  # pragma: NO COVER
        chunk = data[i : i + chunk_size]
        yield chunk.encode("utf-8")


def client_cert_source_callback():
    return b"cert bytes", b"key bytes"


# TODO: use async auth anon credentials by default once the minimum version of google-auth is upgraded.
# See related issue: https://github.com/googleapis/gapic-generator-python/issues/2107.
def async_anonymous_credentials():
    if HAS_GOOGLE_AUTH_AIO:
        return ga_credentials_async.AnonymousCredentials()
    return ga_credentials.AnonymousCredentials()


# If default endpoint is localhost, then default mtls endpoint will be the same.
# This method modifies the default endpoint so the client can produce a different
# mtls endpoint for endpoint testing purposes.
def modify_default_endpoint(client):
    return (
        "foo.googleapis.com"
        if ("localhost" in client.DEFAULT_ENDPOINT)
        else client.DEFAULT_ENDPOINT
    )


# If default endpoint template is localhost, then default mtls endpoint will be the same.
# This method modifies the default endpoint template so the client can produce a different
# mtls endpoint for endpoint testing purposes.
def modify_default_endpoint_template(client):
    return (
        "test.{UNIVERSE_DOMAIN}"
        if ("localhost" in client._DEFAULT_ENDPOINT_TEMPLATE)
        else client._DEFAULT_ENDPOINT_TEMPLATE
    )


@pytest.fixture(autouse=True)
def set_event_loop():
    try:
        asyncio.get_running_loop()
        yield
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            yield
        finally:
            loop.close()
            asyncio.set_event_loop(None)


def test__get_client_cert_source():
    mock_provided_cert_source = mock.Mock()
    mock_default_cert_source = mock.Mock()

    assert ProposalLineItemServiceClient._get_client_cert_source(None, False) is None
    assert (
        ProposalLineItemServiceClient._get_client_cert_source(
            mock_provided_cert_source, False
        )
        is None
    )
    assert (
        ProposalLineItemServiceClient._get_client_cert_source(
            mock_provided_cert_source, True
        )
        == mock_provided_cert_source
    )

    with mock.patch(
        "google.auth.transport.mtls.has_default_client_cert_source", return_value=True
    ):
        with mock.patch(
            "google.auth.transport.mtls.default_client_cert_source",
            return_value=mock_default_cert_source,
        ):
            assert (
                ProposalLineItemServiceClient._get_client_cert_source(None, True)
                is mock_default_cert_source
            )
            assert (
                ProposalLineItemServiceClient._get_client_cert_source(
                    mock_provided_cert_source, "true"
                )
                is mock_provided_cert_source
            )


@pytest.mark.parametrize(
    "error_code,cred_info_json,show_cred_info",
    [
        (401, CRED_INFO_JSON, True),
        (403, CRED_INFO_JSON, True),
        (404, CRED_INFO_JSON, True),
        (500, CRED_INFO_JSON, False),
        (401, None, False),
        (403, None, False),
        (404, None, False),
        (500, None, False),
    ],
)
def test__add_cred_info_for_auth_errors(error_code, cred_info_json, show_cred_info):
    cred = mock.Mock(["get_cred_info"])
    cred.get_cred_info = mock.Mock(return_value=cred_info_json)
    client = ProposalLineItemServiceClient(credentials=cred)
    client._transport._credentials = cred

    error = core_exceptions.GoogleAPICallError("message", details=["foo"])
    error.code = error_code

    client._add_cred_info_for_auth_errors(error)
    if show_cred_info:
        assert error.details == ["foo", CRED_INFO_STRING]
    else:
        assert error.details == ["foo"]


@pytest.mark.parametrize("error_code", [401, 403, 404, 500])
def test__add_cred_info_for_auth_errors_no_get_cred_info(error_code):
    cred = mock.Mock([])
    assert not hasattr(cred, "get_cred_info")
    client = ProposalLineItemServiceClient(credentials=cred)
    client._transport._credentials = cred

    error = core_exceptions.GoogleAPICallError("message", details=[])
    error.code = error_code

    client._add_cred_info_for_auth_errors(error)
    assert error.details == []


@pytest.mark.parametrize(
    "client_class,transport_name",
    [
        (ProposalLineItemServiceClient, "rest"),
    ],
)
def test_proposal_line_item_service_client_from_service_account_info(
    client_class, transport_name
):
    creds = ga_credentials.AnonymousCredentials()
    with mock.patch.object(
        service_account.Credentials, "from_service_account_info"
    ) as factory:
        factory.return_value = creds
        info = {"valid": True}
        client = client_class.from_service_account_info(info, transport=transport_name)
        assert client.transport._credentials == creds
        assert isinstance(client, client_class)

        assert client.transport._host == (
            "admanager.googleapis.com:443"
            if transport_name in ["grpc", "grpc_asyncio"]
            else "https://admanager.googleapis.com"
        )


@pytest.mark.parametrize(
    "transport_class,transport_name",
    [
        (transports.ProposalLineItemServiceRestTransport, "rest"),
    ],
)
def test_proposal_line_item_service_client_service_account_always_use_jwt(
    transport_class, transport_name
):
    with mock.patch.object(
        service_account.Credentials, "with_always_use_jwt_access", create=True
    ) as use_jwt:
        creds = service_account.Credentials(None, None, None)
        transport = transport_class(credentials=creds, always_use_jwt_access=True)
        use_jwt.assert_called_once_with(True)

    with mock.patch.object(
        service_account.Credentials, "with_always_use_jwt_access", create=True
    ) as use_jwt:
        creds = service_account.Credentials(None, None, None)
        transport = transport_class(credentials=creds, always_use_jwt_access=False)
        use_jwt.assert_not_called()


@pytest.mark.parametrize(
    "client_class,transport_name",
    [
        (ProposalLineItemServiceClient, "rest"),
    ],
)
def test_proposal_line_item_service_client_from_service_account_file(
    client_class, transport_name
):
    creds = ga_credentials.AnonymousCredentials()
    with mock.patch.object(
        service_account.Credentials, "from_service_account_file"
    ) as factory:
        factory.return_value = creds
        client = client_class.from_service_account_file(
            "dummy/file/path.json", transport=transport_name
        )
        assert client.transport._credentials == creds
        assert isinstance(client, client_class)

        client = client_class.from_service_account_json(
            "dummy/file/path.json", transport=transport_name
        )
        assert client.transport._credentials == creds
        assert isinstance(client, client_class)

        assert client.transport._host == (
            "admanager.googleapis.com:443"
            if transport_name in ["grpc", "grpc_asyncio"]
            else "https://admanager.googleapis.com"
        )


def test_proposal_line_item_service_client_get_transport_class():
    transport = ProposalLineItemServiceClient.get_transport_class()
    available_transports = [
        transports.ProposalLineItemServiceRestTransport,
    ]
    assert transport in available_transports

    transport = ProposalLineItemServiceClient.get_transport_class("rest")
    assert transport == transports.ProposalLineItemServiceRestTransport


@pytest.mark.parametrize(
    "client_class,transport_class,transport_name",
    [
        (
            ProposalLineItemServiceClient,
            transports.ProposalLineItemServiceRestTransport,
            "rest",
        ),
    ],
)
@mock.patch.object(
    ProposalLineItemServiceClient,
    "_DEFAULT_ENDPOINT_TEMPLATE",
    modify_default_endpoint_template(ProposalLineItemServiceClient),
)
def test_proposal_line_item_service_client_client_options(
    client_class, transport_class, transport_name
):
    # Check that if channel is provided we won't create a new one.
    with mock.patch.object(ProposalLineItemServiceClient, "get_transport_class") as gtc:
        transport = transport_class(credentials=ga_credentials.AnonymousCredentials())
        client = client_class(transport=transport)
        gtc.assert_not_called()

    # Check that if channel is provided via str we will create a new one.
    with mock.patch.object(ProposalLineItemServiceClient, "get_transport_class") as gtc:
        client = client_class(transport=transport_name)
        gtc.assert_called()

    # Check the case api_endpoint is provided.
    options = client_options.ClientOptions(api_endpoint="squid.clam.whelk")
    with mock.patch.object(transport_class, "__init__") as patched:
        patched.return_value = None
        client = client_class(transport=transport_name, client_options=options)
        patched.assert_called_once_with(
            credentials=None,
            credentials_file=None,
            host="squid.clam.whelk",
            scopes=None,
            client_cert_source_for_mtls=None,
            quota_project_id=None,
            client_info=transports.base.DEFAULT_CLIENT_INFO,
            always_use_jwt_access=True,
            api_audience=None,
        )

    # Check the case api_endpoint is not provided and GOOGLE_API_USE_MTLS_ENDPOINT is
    # "never".
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_MTLS_ENDPOINT": "never"}):
        with mock.patch.object(transport_class, "__init__") as patched:
            patched.return_value = None
            client = client_class(transport=transport_name)
            patched.assert_called_once_with(
                credentials=None,
                credentials_file=None,
                host=client._DEFAULT_ENDPOINT_TEMPLATE.format(
                    UNIVERSE_DOMAIN=client._DEFAULT_UNIVERSE
                ),
                scopes=None,
                client_cert_source_for_mtls=None,
                quota_project_id=None,
                client_info=transports.base.DEFAULT_CLIENT_INFO,
                always_use_jwt_access=True,
                api_audience=None,
            )

    # Check the case api_endpoint is not provided and GOOGLE_API_USE_MTLS_ENDPOINT is
    # "always".
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_MTLS_ENDPOINT": "always"}):
        with mock.patch.object(transport_class, "__init__") as patched:
            patched.return_value = None
            client = client_class(transport=transport_name)
            patched.assert_called_once_with(
                credentials=None,
                credentials_file=None,
                host=client.DEFAULT_MTLS_ENDPOINT,
                scopes=None,
                client_cert_source_for_mtls=None,
                quota_project_id=None,
                client_info=transports.base.DEFAULT_CLIENT_INFO,
                always_use_jwt_access=True,
                api_audience=None,
            )

    # Check the case api_endpoint is not provided and GOOGLE_API_USE_MTLS_ENDPOINT has
    # unsupported value.
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_MTLS_ENDPOINT": "Unsupported"}):
        with pytest.raises(MutualTLSChannelError) as excinfo:
            client = client_class(transport=transport_name)
    assert (
        str(excinfo.value)
        == "Environment variable `GOOGLE_API_USE_MTLS_ENDPOINT` must be `never`, `auto` or `always`"
    )

    # Check the case quota_project_id is provided
    options = client_options.ClientOptions(quota_project_id="octopus")
    with mock.patch.object(transport_class, "__init__") as patched:
        patched.return_value = None
        client = client_class(client_options=options, transport=transport_name)
        patched.assert_called_once_with(
            credentials=None,
            credentials_file=None,
            host=client._DEFAULT_ENDPOINT_TEMPLATE.format(
                UNIVERSE_DOMAIN=client._DEFAULT_UNIVERSE
            ),
            scopes=None,
            client_cert_source_for_mtls=None,
            quota_project_id="octopus",
            client_info=transports.base.DEFAULT_CLIENT_INFO,
            always_use_jwt_access=True,
            api_audience=None,
        )
    # Check the case api_endpoint is provided
    options = client_options.ClientOptions(
        api_audience="https://language.googleapis.com"
    )
    with mock.patch.object(transport_class, "__init__") as patched:
        patched.return_value = None
        client = client_class(client_options=options, transport=transport_name)
        patched.assert_called_once_with(
            credentials=None,
            credentials_file=None,
            host=client._DEFAULT_ENDPOINT_TEMPLATE.format(
                UNIVERSE_DOMAIN=client._DEFAULT_UNIVERSE
            ),
            scopes=None,
            client_cert_source_for_mtls=None,
            quota_project_id=None,
            client_info=transports.base.DEFAULT_CLIENT_INFO,
            always_use_jwt_access=True,
            api_audience="https://language.googleapis.com",
        )


@pytest.mark.parametrize(
    "client_class,transport_class,transport_name,use_client_cert_env",
    [
        (
            ProposalLineItemServiceClient,
            transports.ProposalLineItemServiceRestTransport,
            "rest",
            "true",
        ),
        (
            ProposalLineItemServiceClient,
            transports.ProposalLineItemServiceRestTransport,
            "rest",
            "false",
        ),
    ],
)
@mock.patch.object(
    ProposalLineItemServiceClient,
    "_DEFAULT_ENDPOINT_TEMPLATE",
    modify_default_endpoint_template(ProposalLineItemServiceClient),
)
@mock.patch.dict(os.environ, {"GOOGLE_API_USE_MTLS_ENDPOINT": "auto"})
def test_proposal_line_item_service_client_mtls_env_auto(
    client_class, transport_class, transport_name, use_client_cert_env
):
    # This tests the endpoint autoswitch behavior. Endpoint is autoswitched to the default
    # mtls endpoint, if GOOGLE_API_USE_CLIENT_CERTIFICATE is "true" and client cert exists.

    # Check the case client_cert_source is provided. Whether client cert is used depends on
    # GOOGLE_API_USE_CLIENT_CERTIFICATE value.
    with mock.patch.dict(
        os.environ, {"GOOGLE_API_USE_CLIENT_CERTIFICATE": use_client_cert_env}
    ):
        options = client_options.ClientOptions(
            client_cert_source=client_cert_source_callback
        )
        with mock.patch.object(transport_class, "__init__") as patched:
            patched.return_value = None
            client = client_class(client_options=options, transport=transport_name)

            if use_client_cert_env == "false":
                expected_client_cert_source = None
                expected_host = client._DEFAULT_ENDPOINT_TEMPLATE.format(
                    UNIVERSE_DOMAIN=client._DEFAULT_UNIVERSE
                )
            else:
                expected_client_cert_source = client_cert_source_callback
                expected_host = client.DEFAULT_MTLS_ENDPOINT

            patched.assert_called_once_with(
                credentials=None,
                credentials_file=None,
                host=expected_host,
                scopes=None,
                client_cert_source_for_mtls=expected_client_cert_source,
                quota_project_id=None,
                client_info=transports.base.DEFAULT_CLIENT_INFO,
                always_use_jwt_access=True,
                api_audience=None,
            )

    # Check the case ADC client cert is provided. Whether client cert is used depends on
    # GOOGLE_API_USE_CLIENT_CERTIFICATE value.
    with mock.patch.dict(
        os.environ, {"GOOGLE_API_USE_CLIENT_CERTIFICATE": use_client_cert_env}
    ):
        with mock.patch.object(transport_class, "__init__") as patched:
            with mock.patch(
                "google.auth.transport.mtls.has_default_client_cert_source",
                return_value=True,
            ):
                with mock.patch(
                    "google.auth.transport.mtls.default_client_cert_source",
                    return_value=client_cert_source_callback,
                ):
                    if use_client_cert_env == "false":
                        expected_host = client._DEFAULT_ENDPOINT_TEMPLATE.format(
                            UNIVERSE_DOMAIN=client._DEFAULT_UNIVERSE
                        )
                        expected_client_cert_source = None
                    else:
                        expected_host = client.DEFAULT_MTLS_ENDPOINT
                        expected_client_cert_source = client_cert_source_callback

                    patched.return_value = None
                    client = client_class(transport=transport_name)
                    patched.assert_called_once_with(
                        credentials=None,
                        credentials_file=None,
                        host=expected_host,
                        scopes=None,
                        client_cert_source_for_mtls=expected_client_cert_source,
                        quota_project_id=None,
                        client_info=transports.base.DEFAULT_CLIENT_INFO,
                        always_use_jwt_access=True,
                        api_audience=None,
                    )

    # Check the case client_cert_source and ADC client cert are not provided.
    with mock.patch.dict(
        os.environ, {"GOOGLE_API_USE_CLIENT_CERTIFICATE": use_client_cert_env}
    ):
        with mock.patch.object(transport_class, "__init__") as patched:
            with mock.patch(
                "google.auth.transport.mtls.has_default_client_cert_source",
                return_value=False,
            ):
                patched.return_value = None
                client = client_class(transport=transport_name)
                patched.assert_called_once_with(
                    credentials=None,
                    credentials_file=None,
                    host=client._DEFAULT_ENDPOINT_TEMPLATE.format(
                        UNIVERSE_DOMAIN=client._DEFAULT_UNIVERSE
                    ),
                    scopes=None,
                    client_cert_source_for_mtls=None,
                    quota_project_id=None,
                    client_info=transports.base.DEFAULT_CLIENT_INFO,
                    always_use_jwt_access=True,
                    api_audience=None,
                )


@pytest.mark.parametrize("client_class", [ProposalLineItemServiceClient])
@mock.patch.object(
    ProposalLineItemServiceClient,
    "DEFAULT_ENDPOINT",
    modify_default_endpoint(ProposalLineItemServiceClient),
)
def test_proposal_line_item_service_client_get_mtls_endpoint_and_cert_source(
    client_class,
):
    mock_client_cert_source = mock.Mock()

    # Test the case GOOGLE_API_USE_CLIENT_CERTIFICATE is "true".
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "true"}):
        mock_api_endpoint = "foo"
        options = client_options.ClientOptions(
            client_cert_source=mock_client_cert_source, api_endpoint=mock_api_endpoint
        )
        api_endpoint, cert_source = client_class.get_mtls_endpoint_and_cert_source(
            options
        )
        assert api_endpoint == mock_api_endpoint
        assert cert_source == mock_client_cert_source

    # Test the case GOOGLE_API_USE_CLIENT_CERTIFICATE is "false".
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "false"}):
        mock_client_cert_source = mock.Mock()
        mock_api_endpoint = "foo"
        options = client_options.ClientOptions(
            client_cert_source=mock_client_cert_source, api_endpoint=mock_api_endpoint
        )
        api_endpoint, cert_source = client_class.get_mtls_endpoint_and_cert_source(
            options
        )
        assert api_endpoint == mock_api_endpoint
        assert cert_source is None

    # Test the case GOOGLE_API_USE_CLIENT_CERTIFICATE is "Unsupported".
    with mock.patch.dict(
        os.environ, {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "Unsupported"}
    ):
        if hasattr(google.auth.transport.mtls, "should_use_client_cert"):
            mock_client_cert_source = mock.Mock()
            mock_api_endpoint = "foo"
            options = client_options.ClientOptions(
                client_cert_source=mock_client_cert_source,
                api_endpoint=mock_api_endpoint,
            )
            api_endpoint, cert_source = client_class.get_mtls_endpoint_and_cert_source(
                options
            )
            assert api_endpoint == mock_api_endpoint
            assert cert_source is None

    # Test cases for mTLS enablement when GOOGLE_API_USE_CLIENT_CERTIFICATE is unset.
    test_cases = [
        (
            # With workloads present in config, mTLS is enabled.
            {
                "version": 1,
                "cert_configs": {
                    "workload": {
                        "cert_path": "path/to/cert/file",
                        "key_path": "path/to/key/file",
                    }
                },
            },
            mock_client_cert_source,
        ),
        (
            # With workloads not present in config, mTLS is disabled.
            {
                "version": 1,
                "cert_configs": {},
            },
            None,
        ),
    ]
    if hasattr(google.auth.transport.mtls, "should_use_client_cert"):
        for config_data, expected_cert_source in test_cases:
            env = os.environ.copy()
            env.pop("GOOGLE_API_USE_CLIENT_CERTIFICATE", None)
            env.pop("CLOUDSDK_CONTEXT_AWARE_USE_CLIENT_CERTIFICATE", None)
            with mock.patch.dict(os.environ, env, clear=True):
                config_filename = "mock_certificate_config.json"
                config_file_content = json.dumps(config_data)
                m = mock.mock_open(read_data=config_file_content)
                with (
                    mock.patch("builtins.open", m),
                    mock.patch(
                        "os.path.exists",
                        side_effect=lambda path: os.path.basename(path)
                        == config_filename,
                    ),
                ):
                    with mock.patch.dict(
                        os.environ, {"GOOGLE_API_CERTIFICATE_CONFIG": config_filename}
                    ):
                        mock_api_endpoint = "foo"
                        options = client_options.ClientOptions(
                            client_cert_source=mock_client_cert_source,
                            api_endpoint=mock_api_endpoint,
                        )
                        api_endpoint, cert_source = (
                            client_class.get_mtls_endpoint_and_cert_source(options)
                        )
                        assert api_endpoint == mock_api_endpoint
                        assert cert_source is expected_cert_source

    # Test cases for mTLS enablement when GOOGLE_API_USE_CLIENT_CERTIFICATE is unset(empty).
    test_cases = [
        (
            # With workloads present in config, mTLS is enabled.
            {
                "version": 1,
                "cert_configs": {
                    "workload": {
                        "cert_path": "path/to/cert/file",
                        "key_path": "path/to/key/file",
                    }
                },
            },
            mock_client_cert_source,
        ),
        (
            # With workloads not present in config, mTLS is disabled.
            {
                "version": 1,
                "cert_configs": {},
            },
            None,
        ),
    ]
    if hasattr(google.auth.transport.mtls, "should_use_client_cert"):
        for config_data, expected_cert_source in test_cases:
            env = os.environ.copy()
            env.pop("GOOGLE_API_USE_CLIENT_CERTIFICATE", "")
            env.pop("CLOUDSDK_CONTEXT_AWARE_USE_CLIENT_CERTIFICATE", "")
            with mock.patch.dict(os.environ, env, clear=True):
                config_filename = "mock_certificate_config.json"
                config_file_content = json.dumps(config_data)
                m = mock.mock_open(read_data=config_file_content)
                with (
                    mock.patch("builtins.open", m),
                    mock.patch(
                        "os.path.exists",
                        side_effect=lambda path: os.path.basename(path)
                        == config_filename,
                    ),
                ):
                    with mock.patch.dict(
                        os.environ, {"GOOGLE_API_CERTIFICATE_CONFIG": config_filename}
                    ):
                        mock_api_endpoint = "foo"
                        options = client_options.ClientOptions(
                            client_cert_source=mock_client_cert_source,
                            api_endpoint=mock_api_endpoint,
                        )
                        api_endpoint, cert_source = (
                            client_class.get_mtls_endpoint_and_cert_source(options)
                        )
                        assert api_endpoint == mock_api_endpoint
                        assert cert_source is expected_cert_source

    # Test the case GOOGLE_API_USE_MTLS_ENDPOINT is "never".
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_MTLS_ENDPOINT": "never"}):
        api_endpoint, cert_source = client_class.get_mtls_endpoint_and_cert_source()
        assert api_endpoint == client_class.DEFAULT_ENDPOINT
        assert cert_source is None

    # Test the case GOOGLE_API_USE_MTLS_ENDPOINT is "always".
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_MTLS_ENDPOINT": "always"}):
        api_endpoint, cert_source = client_class.get_mtls_endpoint_and_cert_source()
        assert api_endpoint == client_class.DEFAULT_MTLS_ENDPOINT
        assert cert_source is None

    # Test the case GOOGLE_API_USE_MTLS_ENDPOINT is "auto" and default cert doesn't exist.
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "true"}):
        with mock.patch(
            "google.auth.transport.mtls.has_default_client_cert_source",
            return_value=False,
        ):
            api_endpoint, cert_source = client_class.get_mtls_endpoint_and_cert_source()
            assert api_endpoint == client_class.DEFAULT_ENDPOINT
            assert cert_source is None

    # Test the case GOOGLE_API_USE_MTLS_ENDPOINT is "auto" and default cert exists.
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "true"}):
        with mock.patch(
            "google.auth.transport.mtls.has_default_client_cert_source",
            return_value=True,
        ):
            with mock.patch(
                "google.auth.transport.mtls.default_client_cert_source",
                return_value=mock_client_cert_source,
            ):
                api_endpoint, cert_source = (
                    client_class.get_mtls_endpoint_and_cert_source()
                )
                assert api_endpoint == client_class.DEFAULT_MTLS_ENDPOINT
                assert cert_source == mock_client_cert_source

    # Check the case api_endpoint is not provided and GOOGLE_API_USE_MTLS_ENDPOINT has
    # unsupported value.
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_MTLS_ENDPOINT": "Unsupported"}):
        with pytest.raises(MutualTLSChannelError) as excinfo:
            client_class.get_mtls_endpoint_and_cert_source()

        assert (
            str(excinfo.value)
            == "Environment variable `GOOGLE_API_USE_MTLS_ENDPOINT` must be `never`, `auto` or `always`"
        )


@pytest.mark.parametrize("client_class", [ProposalLineItemServiceClient])
@mock.patch.object(
    ProposalLineItemServiceClient,
    "_DEFAULT_ENDPOINT_TEMPLATE",
    modify_default_endpoint_template(ProposalLineItemServiceClient),
)
def test_proposal_line_item_service_client_client_api_endpoint(client_class):
    mock_client_cert_source = client_cert_source_callback
    api_override = "foo.com"
    default_universe = ProposalLineItemServiceClient._DEFAULT_UNIVERSE
    default_endpoint = ProposalLineItemServiceClient._DEFAULT_ENDPOINT_TEMPLATE.format(
        UNIVERSE_DOMAIN=default_universe
    )
    mock_universe = "bar.com"
    mock_endpoint = ProposalLineItemServiceClient._DEFAULT_ENDPOINT_TEMPLATE.format(
        UNIVERSE_DOMAIN=mock_universe
    )

    # If ClientOptions.api_endpoint is set and GOOGLE_API_USE_CLIENT_CERTIFICATE="true",
    # use ClientOptions.api_endpoint as the api endpoint regardless.
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "true"}):
        with mock.patch(
            "google.auth.transport.requests.AuthorizedSession.configure_mtls_channel"
        ):
            options = client_options.ClientOptions(
                client_cert_source=mock_client_cert_source, api_endpoint=api_override
            )
            client = client_class(
                client_options=options,
                credentials=ga_credentials.AnonymousCredentials(),
            )
            assert client.api_endpoint == api_override

    # If ClientOptions.api_endpoint is not set and GOOGLE_API_USE_MTLS_ENDPOINT="never",
    # use the _DEFAULT_ENDPOINT_TEMPLATE populated with GDU as the api endpoint.
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_MTLS_ENDPOINT": "never"}):
        client = client_class(credentials=ga_credentials.AnonymousCredentials())
        assert client.api_endpoint == default_endpoint

    # If ClientOptions.api_endpoint is not set and GOOGLE_API_USE_MTLS_ENDPOINT="always",
    # use the DEFAULT_MTLS_ENDPOINT as the api endpoint.
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_MTLS_ENDPOINT": "always"}):
        client = client_class(credentials=ga_credentials.AnonymousCredentials())
        assert client.api_endpoint == client_class.DEFAULT_MTLS_ENDPOINT

    # If ClientOptions.api_endpoint is not set, GOOGLE_API_USE_MTLS_ENDPOINT="auto" (default),
    # GOOGLE_API_USE_CLIENT_CERTIFICATE="false" (default), default cert source doesn't exist,
    # and ClientOptions.universe_domain="bar.com",
    # use the _DEFAULT_ENDPOINT_TEMPLATE populated with universe domain as the api endpoint.
    options = client_options.ClientOptions()
    universe_exists = hasattr(options, "universe_domain")
    if universe_exists:
        options = client_options.ClientOptions(universe_domain=mock_universe)
        client = client_class(
            client_options=options, credentials=ga_credentials.AnonymousCredentials()
        )
    else:
        client = client_class(
            client_options=options, credentials=ga_credentials.AnonymousCredentials()
        )
    assert client.api_endpoint == (
        mock_endpoint if universe_exists else default_endpoint
    )
    assert client.universe_domain == (
        mock_universe if universe_exists else default_universe
    )

    # If ClientOptions does not have a universe domain attribute and GOOGLE_API_USE_MTLS_ENDPOINT="never",
    # use the _DEFAULT_ENDPOINT_TEMPLATE populated with GDU as the api endpoint.
    options = client_options.ClientOptions()
    if hasattr(options, "universe_domain"):
        delattr(options, "universe_domain")
    with mock.patch.dict(os.environ, {"GOOGLE_API_USE_MTLS_ENDPOINT": "never"}):
        client = client_class(
            client_options=options, credentials=ga_credentials.AnonymousCredentials()
        )
        assert client.api_endpoint == default_endpoint


@pytest.mark.parametrize(
    "client_class,transport_class,transport_name",
    [
        (
            ProposalLineItemServiceClient,
            transports.ProposalLineItemServiceRestTransport,
            "rest",
        ),
    ],
)
def test_proposal_line_item_service_client_client_options_scopes(
    client_class, transport_class, transport_name
):
    # Check the case scopes are provided.
    options = client_options.ClientOptions(
        scopes=["1", "2"],
    )
    with mock.patch.object(transport_class, "__init__") as patched:
        patched.return_value = None
        client = client_class(client_options=options, transport=transport_name)
        patched.assert_called_once_with(
            credentials=None,
            credentials_file=None,
            host=client._DEFAULT_ENDPOINT_TEMPLATE.format(
                UNIVERSE_DOMAIN=client._DEFAULT_UNIVERSE
            ),
            scopes=["1", "2"],
            client_cert_source_for_mtls=None,
            quota_project_id=None,
            client_info=transports.base.DEFAULT_CLIENT_INFO,
            always_use_jwt_access=True,
            api_audience=None,
        )


@pytest.mark.parametrize(
    "client_class,transport_class,transport_name,grpc_helpers",
    [
        (
            ProposalLineItemServiceClient,
            transports.ProposalLineItemServiceRestTransport,
            "rest",
            None,
        ),
    ],
)
def test_proposal_line_item_service_client_client_options_credentials_file(
    client_class, transport_class, transport_name, grpc_helpers
):
    # Check the case credentials file is provided.
    options = client_options.ClientOptions(credentials_file="credentials.json")

    with mock.patch.object(transport_class, "__init__") as patched:
        patched.return_value = None
        client = client_class(client_options=options, transport=transport_name)
        patched.assert_called_once_with(
            credentials=None,
            credentials_file="credentials.json",
            host=client._DEFAULT_ENDPOINT_TEMPLATE.format(
                UNIVERSE_DOMAIN=client._DEFAULT_UNIVERSE
            ),
            scopes=None,
            client_cert_source_for_mtls=None,
            quota_project_id=None,
            client_info=transports.base.DEFAULT_CLIENT_INFO,
            always_use_jwt_access=True,
            api_audience=None,
        )


def test_get_proposal_line_item_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.get_proposal_line_item
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[client._transport.get_proposal_line_item] = (
            mock_rpc
        )

        request = {}
        client.get_proposal_line_item(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.get_proposal_line_item(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_get_proposal_line_item_rest_required_fields(
    request_type=proposal_line_item_service.GetProposalLineItemRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["name"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseGetProposalLineItem,
        "_BaseGetProposalLineItem__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["name"] = "name_value"

    # verify required fields with non-default values are left alone
    assert "name" in jsonified_request
    assert jsonified_request["name"] == "name_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_messages.ProposalLineItem()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "get",
                "query_params": pb_request,
            }
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = proposal_line_item_messages.ProposalLineItem.pb(return_value)
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.get_proposal_line_item(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_get_proposal_line_item_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_messages.ProposalLineItem()

        # get arguments that satisfy an http rule for this method
        sample_request = {"name": "networks/sample1/proposalLineItems/sample2"}

        # get truthy value for each flattened field
        mock_args = dict(
            name="name_value",
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = proposal_line_item_messages.ProposalLineItem.pb(return_value)
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.get_proposal_line_item(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{name=networks/*/proposalLineItems/*}" % client.transport._host,
            args[1],
        )


def test_get_proposal_line_item_rest_flattened_error(transport: str = "rest"):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.get_proposal_line_item(
            proposal_line_item_service.GetProposalLineItemRequest(),
            name="name_value",
        )


def test_list_proposal_line_items_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.list_proposal_line_items
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.list_proposal_line_items
        ] = mock_rpc

        request = {}
        client.list_proposal_line_items(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.list_proposal_line_items(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_list_proposal_line_items_rest_required_fields(
    request_type=proposal_line_item_service.ListProposalLineItemsRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["parent"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseListProposalLineItems,
        "_BaseListProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["parent"] = "parent_value"

    # Check that path parameters and body parameters are not mixing in.
    assert not set(unset_fields) - set(
        (
            "filter",
            "orderBy",
            "pageSize",
            "pageToken",
            "skip",
        )
    )

    # verify required fields with non-default values are left alone
    assert "parent" in jsonified_request
    assert jsonified_request["parent"] == "parent_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_service.ListProposalLineItemsResponse()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "get",
                "query_params": pb_request,
            }
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = proposal_line_item_service.ListProposalLineItemsResponse.pb(
                return_value
            )
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.list_proposal_line_items(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_list_proposal_line_items_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_service.ListProposalLineItemsResponse()

        # get arguments that satisfy an http rule for this method
        sample_request = {"parent": "networks/sample1"}

        # get truthy value for each flattened field
        mock_args = dict(
            parent="parent_value",
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = proposal_line_item_service.ListProposalLineItemsResponse.pb(
            return_value
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.list_proposal_line_items(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{parent=networks/*}/proposalLineItems" % client.transport._host,
            args[1],
        )


def test_list_proposal_line_items_rest_flattened_error(transport: str = "rest"):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.list_proposal_line_items(
            proposal_line_item_service.ListProposalLineItemsRequest(),
            parent="parent_value",
        )


def test_list_proposal_line_items_rest_pager(transport: str = "rest"):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # TODO(kbandes): remove this mock unless there's a good reason for it.
        # with mock.patch.object(path_template, 'transcode') as transcode:
        # Set the response as a series of pages
        response = (
            proposal_line_item_service.ListProposalLineItemsResponse(
                proposal_line_items=[
                    proposal_line_item_messages.ProposalLineItem(),
                    proposal_line_item_messages.ProposalLineItem(),
                    proposal_line_item_messages.ProposalLineItem(),
                ],
                next_page_token="abc",
            ),
            proposal_line_item_service.ListProposalLineItemsResponse(
                proposal_line_items=[],
                next_page_token="def",
            ),
            proposal_line_item_service.ListProposalLineItemsResponse(
                proposal_line_items=[
                    proposal_line_item_messages.ProposalLineItem(),
                ],
                next_page_token="ghi",
            ),
            proposal_line_item_service.ListProposalLineItemsResponse(
                proposal_line_items=[
                    proposal_line_item_messages.ProposalLineItem(),
                    proposal_line_item_messages.ProposalLineItem(),
                ],
            ),
        )
        # Two responses for two calls
        response = response + response

        # Wrap the values into proper Response objs
        response = tuple(
            proposal_line_item_service.ListProposalLineItemsResponse.to_json(x)
            for x in response
        )
        return_values = tuple(Response() for i in response)
        for return_val, response_val in zip(return_values, response):
            return_val._content = response_val.encode("UTF-8")
            return_val.status_code = 200
        req.side_effect = return_values

        sample_request = {"parent": "networks/sample1"}

        pager = client.list_proposal_line_items(request=sample_request)

        assert pager.next_page_token == "abc"
        assert str(pager).startswith(f"{pager.__class__.__name__}<")

        results = list(pager)
        assert len(results) == 6
        assert all(
            isinstance(i, proposal_line_item_messages.ProposalLineItem) for i in results
        )

        pages = list(client.list_proposal_line_items(request=sample_request).pages)
        for page_, token in zip(pages, ["abc", "def", "ghi", ""]):
            assert page_.raw_page.next_page_token == token


def test_create_proposal_line_item_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.create_proposal_line_item
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.create_proposal_line_item
        ] = mock_rpc

        request = {}
        client.create_proposal_line_item(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.create_proposal_line_item(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_create_proposal_line_item_rest_required_fields(
    request_type=proposal_line_item_service.CreateProposalLineItemRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["parent"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseCreateProposalLineItem,
        "_BaseCreateProposalLineItem__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["parent"] = "parent_value"

    # verify required fields with non-default values are left alone
    assert "parent" in jsonified_request
    assert jsonified_request["parent"] == "parent_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_messages.ProposalLineItem()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "post",
                "query_params": pb_request,
            }
            transcode_result["body"] = pb_request
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = proposal_line_item_messages.ProposalLineItem.pb(return_value)
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.create_proposal_line_item(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_create_proposal_line_item_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_messages.ProposalLineItem()

        # get arguments that satisfy an http rule for this method
        sample_request = {"parent": "networks/sample1"}

        # get truthy value for each flattened field
        mock_args = dict(
            parent="parent_value",
            proposal_line_item=proposal_line_item_messages.ProposalLineItem(
                name="name_value"
            ),
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = proposal_line_item_messages.ProposalLineItem.pb(return_value)
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.create_proposal_line_item(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{parent=networks/*}/proposalLineItems" % client.transport._host,
            args[1],
        )


def test_create_proposal_line_item_rest_flattened_error(transport: str = "rest"):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.create_proposal_line_item(
            proposal_line_item_service.CreateProposalLineItemRequest(),
            parent="parent_value",
            proposal_line_item=proposal_line_item_messages.ProposalLineItem(
                name="name_value"
            ),
        )


def test_batch_create_proposal_line_items_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.batch_create_proposal_line_items
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.batch_create_proposal_line_items
        ] = mock_rpc

        request = {}
        client.batch_create_proposal_line_items(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.batch_create_proposal_line_items(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_batch_create_proposal_line_items_rest_required_fields(
    request_type=proposal_line_item_service.BatchCreateProposalLineItemsRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["parent"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseBatchCreateProposalLineItems,
        "_BaseBatchCreateProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["parent"] = "parent_value"

    # verify required fields with non-default values are left alone
    assert "parent" in jsonified_request
    assert jsonified_request["parent"] == "parent_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_service.BatchCreateProposalLineItemsResponse()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "post",
                "query_params": pb_request,
            }
            transcode_result["body"] = pb_request
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = (
                proposal_line_item_service.BatchCreateProposalLineItemsResponse.pb(
                    return_value
                )
            )
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.batch_create_proposal_line_items(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_batch_create_proposal_line_items_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_service.BatchCreateProposalLineItemsResponse()

        # get arguments that satisfy an http rule for this method
        sample_request = {"parent": "networks/sample1"}

        # get truthy value for each flattened field
        mock_args = dict(
            parent="parent_value",
            requests=[
                proposal_line_item_service.CreateProposalLineItemRequest(
                    parent="parent_value"
                )
            ],
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchCreateProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.batch_create_proposal_line_items(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{parent=networks/*}/proposalLineItems:batchCreate"
            % client.transport._host,
            args[1],
        )


def test_batch_create_proposal_line_items_rest_flattened_error(transport: str = "rest"):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.batch_create_proposal_line_items(
            proposal_line_item_service.BatchCreateProposalLineItemsRequest(),
            parent="parent_value",
            requests=[
                proposal_line_item_service.CreateProposalLineItemRequest(
                    parent="parent_value"
                )
            ],
        )


def test_update_proposal_line_item_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.update_proposal_line_item
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.update_proposal_line_item
        ] = mock_rpc

        request = {}
        client.update_proposal_line_item(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.update_proposal_line_item(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_update_proposal_line_item_rest_required_fields(
    request_type=proposal_line_item_service.UpdateProposalLineItemRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseUpdateProposalLineItem,
        "_BaseUpdateProposalLineItem__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    # Check that path parameters and body parameters are not mixing in.
    assert not set(unset_fields) - set(("updateMask",))

    # verify required fields with non-default values are left alone

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_messages.ProposalLineItem()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "patch",
                "query_params": pb_request,
            }
            transcode_result["body"] = pb_request
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = proposal_line_item_messages.ProposalLineItem.pb(return_value)
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.update_proposal_line_item(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_update_proposal_line_item_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_messages.ProposalLineItem()

        # get arguments that satisfy an http rule for this method
        sample_request = {
            "proposal_line_item": {"name": "networks/sample1/proposalLineItems/sample2"}
        }

        # get truthy value for each flattened field
        mock_args = dict(
            proposal_line_item=proposal_line_item_messages.ProposalLineItem(
                name="name_value"
            ),
            update_mask=field_mask_pb2.FieldMask(paths=["paths_value"]),
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = proposal_line_item_messages.ProposalLineItem.pb(return_value)
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.update_proposal_line_item(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{proposal_line_item.name=networks/*/proposalLineItems/*}"
            % client.transport._host,
            args[1],
        )


def test_update_proposal_line_item_rest_flattened_error(transport: str = "rest"):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.update_proposal_line_item(
            proposal_line_item_service.UpdateProposalLineItemRequest(),
            proposal_line_item=proposal_line_item_messages.ProposalLineItem(
                name="name_value"
            ),
            update_mask=field_mask_pb2.FieldMask(paths=["paths_value"]),
        )


def test_batch_update_proposal_line_items_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.batch_update_proposal_line_items
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.batch_update_proposal_line_items
        ] = mock_rpc

        request = {}
        client.batch_update_proposal_line_items(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.batch_update_proposal_line_items(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_batch_update_proposal_line_items_rest_required_fields(
    request_type=proposal_line_item_service.BatchUpdateProposalLineItemsRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["parent"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseBatchUpdateProposalLineItems,
        "_BaseBatchUpdateProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["parent"] = "parent_value"

    # verify required fields with non-default values are left alone
    assert "parent" in jsonified_request
    assert jsonified_request["parent"] == "parent_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_service.BatchUpdateProposalLineItemsResponse()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "post",
                "query_params": pb_request,
            }
            transcode_result["body"] = pb_request
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = (
                proposal_line_item_service.BatchUpdateProposalLineItemsResponse.pb(
                    return_value
                )
            )
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.batch_update_proposal_line_items(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_batch_update_proposal_line_items_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_service.BatchUpdateProposalLineItemsResponse()

        # get arguments that satisfy an http rule for this method
        sample_request = {"parent": "networks/sample1"}

        # get truthy value for each flattened field
        mock_args = dict(
            parent="parent_value",
            requests=[
                proposal_line_item_service.UpdateProposalLineItemRequest(
                    proposal_line_item=proposal_line_item_messages.ProposalLineItem(
                        name="name_value"
                    )
                )
            ],
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchUpdateProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.batch_update_proposal_line_items(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{parent=networks/*}/proposalLineItems:batchUpdate"
            % client.transport._host,
            args[1],
        )


def test_batch_update_proposal_line_items_rest_flattened_error(transport: str = "rest"):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.batch_update_proposal_line_items(
            proposal_line_item_service.BatchUpdateProposalLineItemsRequest(),
            parent="parent_value",
            requests=[
                proposal_line_item_service.UpdateProposalLineItemRequest(
                    proposal_line_item=proposal_line_item_messages.ProposalLineItem(
                        name="name_value"
                    )
                )
            ],
        )


def test_batch_archive_proposal_line_items_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.batch_archive_proposal_line_items
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.batch_archive_proposal_line_items
        ] = mock_rpc

        request = {}
        client.batch_archive_proposal_line_items(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.batch_archive_proposal_line_items(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_batch_archive_proposal_line_items_rest_required_fields(
    request_type=proposal_line_item_service.BatchArchiveProposalLineItemsRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["parent"] = ""
    request_init["names"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseBatchArchiveProposalLineItems,
        "_BaseBatchArchiveProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["parent"] = "parent_value"
    jsonified_request["names"] = "names_value"

    # verify required fields with non-default values are left alone
    assert "parent" in jsonified_request
    assert jsonified_request["parent"] == "parent_value"
    assert "names" in jsonified_request
    assert jsonified_request["names"] == "names_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_service.BatchArchiveProposalLineItemsResponse()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "post",
                "query_params": pb_request,
            }
            transcode_result["body"] = pb_request
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = (
                proposal_line_item_service.BatchArchiveProposalLineItemsResponse.pb(
                    return_value
                )
            )
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.batch_archive_proposal_line_items(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_batch_archive_proposal_line_items_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = (
            proposal_line_item_service.BatchArchiveProposalLineItemsResponse()
        )

        # get arguments that satisfy an http rule for this method
        sample_request = {"parent": "networks/sample1"}

        # get truthy value for each flattened field
        mock_args = dict(
            parent="parent_value",
            names=["names_value"],
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchArchiveProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.batch_archive_proposal_line_items(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{parent=networks/*}/proposalLineItems:batchArchive"
            % client.transport._host,
            args[1],
        )


def test_batch_archive_proposal_line_items_rest_flattened_error(
    transport: str = "rest",
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.batch_archive_proposal_line_items(
            proposal_line_item_service.BatchArchiveProposalLineItemsRequest(),
            parent="parent_value",
            names=["names_value"],
        )


def test_batch_unarchive_proposal_line_items_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.batch_unarchive_proposal_line_items
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.batch_unarchive_proposal_line_items
        ] = mock_rpc

        request = {}
        client.batch_unarchive_proposal_line_items(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.batch_unarchive_proposal_line_items(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_batch_unarchive_proposal_line_items_rest_required_fields(
    request_type=proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["parent"] = ""
    request_init["names"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseBatchUnarchiveProposalLineItems,
        "_BaseBatchUnarchiveProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["parent"] = "parent_value"
    jsonified_request["names"] = "names_value"

    # verify required fields with non-default values are left alone
    assert "parent" in jsonified_request
    assert jsonified_request["parent"] == "parent_value"
    assert "names" in jsonified_request
    assert jsonified_request["names"] == "names_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "post",
                "query_params": pb_request,
            }
            transcode_result["body"] = pb_request
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = (
                proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse.pb(
                    return_value
                )
            )
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.batch_unarchive_proposal_line_items(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_batch_unarchive_proposal_line_items_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = (
            proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse()
        )

        # get arguments that satisfy an http rule for this method
        sample_request = {"parent": "networks/sample1"}

        # get truthy value for each flattened field
        mock_args = dict(
            parent="parent_value",
            names=["names_value"],
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.batch_unarchive_proposal_line_items(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{parent=networks/*}/proposalLineItems:batchUnarchive"
            % client.transport._host,
            args[1],
        )


def test_batch_unarchive_proposal_line_items_rest_flattened_error(
    transport: str = "rest",
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.batch_unarchive_proposal_line_items(
            proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest(),
            parent="parent_value",
            names=["names_value"],
        )


def test_batch_release_proposal_line_items_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.batch_release_proposal_line_items
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.batch_release_proposal_line_items
        ] = mock_rpc

        request = {}
        client.batch_release_proposal_line_items(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.batch_release_proposal_line_items(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_batch_release_proposal_line_items_rest_required_fields(
    request_type=proposal_line_item_service.BatchReleaseProposalLineItemsRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["parent"] = ""
    request_init["names"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseBatchReleaseProposalLineItems,
        "_BaseBatchReleaseProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["parent"] = "parent_value"
    jsonified_request["names"] = "names_value"

    # verify required fields with non-default values are left alone
    assert "parent" in jsonified_request
    assert jsonified_request["parent"] == "parent_value"
    assert "names" in jsonified_request
    assert jsonified_request["names"] == "names_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_service.BatchReleaseProposalLineItemsResponse()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "post",
                "query_params": pb_request,
            }
            transcode_result["body"] = pb_request
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = (
                proposal_line_item_service.BatchReleaseProposalLineItemsResponse.pb(
                    return_value
                )
            )
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.batch_release_proposal_line_items(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_batch_release_proposal_line_items_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = (
            proposal_line_item_service.BatchReleaseProposalLineItemsResponse()
        )

        # get arguments that satisfy an http rule for this method
        sample_request = {"parent": "networks/sample1"}

        # get truthy value for each flattened field
        mock_args = dict(
            parent="parent_value",
            names=["names_value"],
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchReleaseProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.batch_release_proposal_line_items(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{parent=networks/*}/proposalLineItems:batchRelease"
            % client.transport._host,
            args[1],
        )


def test_batch_release_proposal_line_items_rest_flattened_error(
    transport: str = "rest",
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.batch_release_proposal_line_items(
            proposal_line_item_service.BatchReleaseProposalLineItemsRequest(),
            parent="parent_value",
            names=["names_value"],
        )


def test_batch_pause_proposal_line_items_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.batch_pause_proposal_line_items
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.batch_pause_proposal_line_items
        ] = mock_rpc

        request = {}
        client.batch_pause_proposal_line_items(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.batch_pause_proposal_line_items(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_batch_pause_proposal_line_items_rest_required_fields(
    request_type=proposal_line_item_service.BatchPauseProposalLineItemsRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["parent"] = ""
    request_init["names"] = ""
    request_init["reason"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseBatchPauseProposalLineItems,
        "_BaseBatchPauseProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["parent"] = "parent_value"
    jsonified_request["names"] = "names_value"
    jsonified_request["reason"] = "reason_value"

    # verify required fields with non-default values are left alone
    assert "parent" in jsonified_request
    assert jsonified_request["parent"] == "parent_value"
    assert "names" in jsonified_request
    assert jsonified_request["names"] == "names_value"
    assert "reason" in jsonified_request
    assert jsonified_request["reason"] == "reason_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_service.BatchPauseProposalLineItemsResponse()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "post",
                "query_params": pb_request,
            }
            transcode_result["body"] = pb_request
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = (
                proposal_line_item_service.BatchPauseProposalLineItemsResponse.pb(
                    return_value
                )
            )
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.batch_pause_proposal_line_items(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_batch_pause_proposal_line_items_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_service.BatchPauseProposalLineItemsResponse()

        # get arguments that satisfy an http rule for this method
        sample_request = {"parent": "networks/sample1"}

        # get truthy value for each flattened field
        mock_args = dict(
            parent="parent_value",
            names=["names_value"],
            reason="reason_value",
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchPauseProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.batch_pause_proposal_line_items(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{parent=networks/*}/proposalLineItems:batchPause"
            % client.transport._host,
            args[1],
        )


def test_batch_pause_proposal_line_items_rest_flattened_error(transport: str = "rest"):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.batch_pause_proposal_line_items(
            proposal_line_item_service.BatchPauseProposalLineItemsRequest(),
            parent="parent_value",
            names=["names_value"],
            reason="reason_value",
        )


def test_batch_resume_proposal_line_items_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.batch_resume_proposal_line_items
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.batch_resume_proposal_line_items
        ] = mock_rpc

        request = {}
        client.batch_resume_proposal_line_items(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.batch_resume_proposal_line_items(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_batch_resume_proposal_line_items_rest_required_fields(
    request_type=proposal_line_item_service.BatchResumeProposalLineItemsRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["parent"] = ""
    request_init["names"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseBatchResumeProposalLineItems,
        "_BaseBatchResumeProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["parent"] = "parent_value"
    jsonified_request["names"] = "names_value"

    # verify required fields with non-default values are left alone
    assert "parent" in jsonified_request
    assert jsonified_request["parent"] == "parent_value"
    assert "names" in jsonified_request
    assert jsonified_request["names"] == "names_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_service.BatchResumeProposalLineItemsResponse()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "post",
                "query_params": pb_request,
            }
            transcode_result["body"] = pb_request
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = (
                proposal_line_item_service.BatchResumeProposalLineItemsResponse.pb(
                    return_value
                )
            )
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.batch_resume_proposal_line_items(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_batch_resume_proposal_line_items_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_service.BatchResumeProposalLineItemsResponse()

        # get arguments that satisfy an http rule for this method
        sample_request = {"parent": "networks/sample1"}

        # get truthy value for each flattened field
        mock_args = dict(
            parent="parent_value",
            names=["names_value"],
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchResumeProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.batch_resume_proposal_line_items(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{parent=networks/*}/proposalLineItems:batchResume"
            % client.transport._host,
            args[1],
        )


def test_batch_resume_proposal_line_items_rest_flattened_error(transport: str = "rest"):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.batch_resume_proposal_line_items(
            proposal_line_item_service.BatchResumeProposalLineItemsRequest(),
            parent="parent_value",
            names=["names_value"],
        )


def test_batch_reserve_proposal_line_items_rest_use_cached_wrapped_rpc():
    # Clients should use _prep_wrapped_messages to create cached wrapped rpcs,
    # instead of constructing them on each call
    with mock.patch("google.api_core.gapic_v1.method.wrap_method") as wrapper_fn:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport="rest",
        )

        # Should wrap all calls on client creation
        assert wrapper_fn.call_count > 0
        wrapper_fn.reset_mock()

        # Ensure method has been cached
        assert (
            client._transport.batch_reserve_proposal_line_items
            in client._transport._wrapped_methods
        )

        # Replace cached wrapped function with mock
        mock_rpc = mock.Mock()
        mock_rpc.return_value.name = (
            "foo"  # operation_request.operation in compute client(s) expect a string.
        )
        client._transport._wrapped_methods[
            client._transport.batch_reserve_proposal_line_items
        ] = mock_rpc

        request = {}
        client.batch_reserve_proposal_line_items(request)

        # Establish that the underlying gRPC stub method was called.
        assert mock_rpc.call_count == 1

        client.batch_reserve_proposal_line_items(request)

        # Establish that a new wrapper was not created for this call
        assert wrapper_fn.call_count == 0
        assert mock_rpc.call_count == 2


def test_batch_reserve_proposal_line_items_rest_required_fields(
    request_type=proposal_line_item_service.BatchReserveProposalLineItemsRequest,
):
    transport_class = transports.ProposalLineItemServiceRestTransport

    request_init = {}
    request_init["parent"] = ""
    request_init["names"] = ""
    request = request_type(**request_init)
    pb_request = request_type.pb(request)
    jsonified_request = json.loads(
        json_format.MessageToJson(pb_request, use_integers_for_enums=False)
    )

    # verify fields with default values are dropped

    default_values = getattr(
        transport_class._BaseBatchReserveProposalLineItems,
        "_BaseBatchReserveProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
        {},
    )
    unset_fields = {
        k: v for k, v in default_values.items() if k not in jsonified_request
    }
    jsonified_request.update(unset_fields)

    # verify required fields with default values are now present

    jsonified_request["parent"] = "parent_value"
    jsonified_request["names"] = "names_value"

    # verify required fields with non-default values are left alone
    assert "parent" in jsonified_request
    assert jsonified_request["parent"] == "parent_value"
    assert "names" in jsonified_request
    assert jsonified_request["names"] == "names_value"

    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type(**request_init)

    # Designate an appropriate value for the returned response.
    return_value = proposal_line_item_service.BatchReserveProposalLineItemsResponse()
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # We need to mock transcode() because providing default values
        # for required fields will fail the real version if the http_options
        # expect actual values for those fields.
        with mock.patch.object(path_template, "transcode") as transcode:
            # A uri without fields and an empty body will force all the
            # request fields to show up in the query_params.
            pb_request = request_type.pb(request)
            transcode_result = {
                "uri": "v1/sample_method",
                "method": "post",
                "query_params": pb_request,
            }
            transcode_result["body"] = pb_request
            transcode.return_value = transcode_result

            response_value = Response()
            response_value.status_code = 200

            # Convert return value to protobuf type
            return_value = (
                proposal_line_item_service.BatchReserveProposalLineItemsResponse.pb(
                    return_value
                )
            )
            json_return_value = json_format.MessageToJson(return_value)

            response_value._content = json_return_value.encode("UTF-8")
            req.return_value = response_value
            req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

            response = client.batch_reserve_proposal_line_items(request)

            expected_params = [("$alt", "json;enum-encoding=int")]
            actual_params = req.call_args.kwargs["params"]
            assert sorted(expected_params) == sorted(actual_params)


def test_batch_reserve_proposal_line_items_rest_flattened():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = (
            proposal_line_item_service.BatchReserveProposalLineItemsResponse()
        )

        # get arguments that satisfy an http rule for this method
        sample_request = {"parent": "networks/sample1"}

        # get truthy value for each flattened field
        mock_args = dict(
            parent="parent_value",
            names=["names_value"],
        )
        mock_args.update(sample_request)

        # Wrap the value into a proper Response obj
        response_value = Response()
        response_value.status_code = 200
        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchReserveProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value._content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        client.batch_reserve_proposal_line_items(**mock_args)

        # Establish that the underlying call was made with the expected
        # request object values.
        assert len(req.mock_calls) == 1
        _, args, _ = req.mock_calls[0]
        assert path_template.validate(
            "%s/v1/{parent=networks/*}/proposalLineItems:batchReserve"
            % client.transport._host,
            args[1],
        )


def test_batch_reserve_proposal_line_items_rest_flattened_error(
    transport: str = "rest",
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport=transport,
    )

    # Attempting to call a method with both a request object and flattened
    # fields is an error.
    with pytest.raises(ValueError):
        client.batch_reserve_proposal_line_items(
            proposal_line_item_service.BatchReserveProposalLineItemsRequest(),
            parent="parent_value",
            names=["names_value"],
        )


def test_credentials_transport_error():
    # It is an error to provide credentials and a transport instance.
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
    )
    with pytest.raises(ValueError):
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            transport=transport,
        )

    # It is an error to provide a credentials file and a transport instance.
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
    )
    with pytest.raises(ValueError):
        client = ProposalLineItemServiceClient(
            client_options={"credentials_file": "credentials.json"},
            transport=transport,
        )

    # It is an error to provide an api_key and a transport instance.
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
    )
    options = client_options.ClientOptions()
    options.api_key = "api_key"
    with pytest.raises(ValueError):
        client = ProposalLineItemServiceClient(
            client_options=options,
            transport=transport,
        )

    # It is an error to provide an api_key and a credential.
    options = client_options.ClientOptions()
    options.api_key = "api_key"
    with pytest.raises(ValueError):
        client = ProposalLineItemServiceClient(
            client_options=options, credentials=ga_credentials.AnonymousCredentials()
        )

    # It is an error to provide scopes and a transport instance.
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
    )
    with pytest.raises(ValueError):
        client = ProposalLineItemServiceClient(
            client_options={"scopes": ["1", "2"]},
            transport=transport,
        )


def test_transport_instance():
    # A client may be instantiated with a custom transport instance.
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
    )
    client = ProposalLineItemServiceClient(transport=transport)
    assert client.transport is transport


@pytest.mark.parametrize(
    "transport_class",
    [
        transports.ProposalLineItemServiceRestTransport,
    ],
)
def test_transport_adc(transport_class):
    # Test default credentials are used if not provided.
    with mock.patch.object(google.auth, "default") as adc:
        adc.return_value = (ga_credentials.AnonymousCredentials(), None)
        transport_class()
        adc.assert_called_once()


def test_transport_kind_rest():
    transport = ProposalLineItemServiceClient.get_transport_class("rest")(
        credentials=ga_credentials.AnonymousCredentials()
    )
    assert transport.kind == "rest"


def test_get_proposal_line_item_rest_bad_request(
    request_type=proposal_line_item_service.GetProposalLineItemRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"name": "networks/sample1/proposalLineItems/sample2"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.get_proposal_line_item(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.GetProposalLineItemRequest,
        dict,
    ],
)
def test_get_proposal_line_item_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"name": "networks/sample1/proposalLineItems/sample2"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_messages.ProposalLineItem(
            name="name_value",
            proposal="proposal_value",
            display_name="display_name_value",
            notes="notes_value",
            archived=True,
            contracted_units_bought=2465,
            delivery_rate_type=delivery_enums.LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType.AS_FAST_AS_POSSIBLE,
            roadblocking_type=delivery_enums.RoadblockingTypeEnum.RoadblockingType.ALL_ROADBLOCK,
            buyer_permission_type=deal_buyer_permission_type_enum.DealBuyerPermissionTypeEnum.DealBuyerPermissionType.NEGOTIATOR_ONLY,
            companion_delivery_option=delivery_enums.CompanionDeliveryOptionEnum.CompanionDeliveryOption.OPTIONAL,
            skippable_ad_type=skippable_ad_type_enum.SkippableAdTypeEnum.SkippableAdType.ANY,
            line_item="line_item_value",
            line_item_type=line_item_enums.LineItemTypeEnum.LineItemType.SPONSORSHIP,
            line_item_priority=1943,
            cost_type=line_item_enums.LineItemCostTypeEnum.LineItemCostType.CPA,
            enabled_for_same_advertiser_exception=True,
            sold=True,
            computed_status=line_item_enums.LineItemComputedStatusEnum.LineItemComputedStatus.CANCELED,
            reservation_status=proposal_line_item_enums.ProposalLineItemReservationStatusEnum.ProposalLineItemReservationStatus.RESERVED,
            environment_type=environment_type_enum.EnvironmentTypeEnum.EnvironmentType.BROWSER,
            allowed_formats=[
                line_item_allowed_format_enum.LineItemAllowedFormatEnum.LineItemAllowedFormat.AUDIO
            ],
            additional_terms="additional_terms_value",
            programmatic_creative_source=programmatic_creative_source_enum.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource.ADVERTISER,
            estimated_minimum_impressions=3126,
            pause_role=proposal_negotiation_role_enum.ProposalNegotiationRoleEnum.ProposalNegotiationRole.BUYER,
            pause_reason="pause_reason_value",
        )

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = proposal_line_item_messages.ProposalLineItem.pb(return_value)
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.get_proposal_line_item(request)

    # Establish that the response is the type that we expect.
    assert isinstance(response, proposal_line_item_messages.ProposalLineItem)
    assert response.name == "name_value"
    assert response.proposal == "proposal_value"
    assert response.display_name == "display_name_value"
    assert response.notes == "notes_value"
    assert response.archived is True
    assert response.contracted_units_bought == 2465
    assert (
        response.delivery_rate_type
        == delivery_enums.LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType.AS_FAST_AS_POSSIBLE
    )
    assert (
        response.roadblocking_type
        == delivery_enums.RoadblockingTypeEnum.RoadblockingType.ALL_ROADBLOCK
    )
    assert (
        response.buyer_permission_type
        == deal_buyer_permission_type_enum.DealBuyerPermissionTypeEnum.DealBuyerPermissionType.NEGOTIATOR_ONLY
    )
    assert (
        response.companion_delivery_option
        == delivery_enums.CompanionDeliveryOptionEnum.CompanionDeliveryOption.OPTIONAL
    )
    assert (
        response.skippable_ad_type
        == skippable_ad_type_enum.SkippableAdTypeEnum.SkippableAdType.ANY
    )
    assert response.line_item == "line_item_value"
    assert (
        response.line_item_type
        == line_item_enums.LineItemTypeEnum.LineItemType.SPONSORSHIP
    )
    assert response.line_item_priority == 1943
    assert (
        response.cost_type == line_item_enums.LineItemCostTypeEnum.LineItemCostType.CPA
    )
    assert response.enabled_for_same_advertiser_exception is True
    assert response.sold is True
    assert (
        response.computed_status
        == line_item_enums.LineItemComputedStatusEnum.LineItemComputedStatus.CANCELED
    )
    assert (
        response.reservation_status
        == proposal_line_item_enums.ProposalLineItemReservationStatusEnum.ProposalLineItemReservationStatus.RESERVED
    )
    assert (
        response.environment_type
        == environment_type_enum.EnvironmentTypeEnum.EnvironmentType.BROWSER
    )
    assert response.allowed_formats == [
        line_item_allowed_format_enum.LineItemAllowedFormatEnum.LineItemAllowedFormat.AUDIO
    ]
    assert response.additional_terms == "additional_terms_value"
    assert (
        response.programmatic_creative_source
        == programmatic_creative_source_enum.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource.ADVERTISER
    )
    assert response.estimated_minimum_impressions == 3126
    assert (
        response.pause_role
        == proposal_negotiation_role_enum.ProposalNegotiationRoleEnum.ProposalNegotiationRole.BUYER
    )
    assert response.pause_reason == "pause_reason_value"


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_get_proposal_line_item_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_get_proposal_line_item",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_get_proposal_line_item_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_get_proposal_line_item",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.GetProposalLineItemRequest.pb(
            proposal_line_item_service.GetProposalLineItemRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = proposal_line_item_messages.ProposalLineItem.to_json(
            proposal_line_item_messages.ProposalLineItem()
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.GetProposalLineItemRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = proposal_line_item_messages.ProposalLineItem()
        post_with_metadata.return_value = (
            proposal_line_item_messages.ProposalLineItem(),
            metadata,
        )

        client.get_proposal_line_item(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_list_proposal_line_items_rest_bad_request(
    request_type=proposal_line_item_service.ListProposalLineItemsRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.list_proposal_line_items(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.ListProposalLineItemsRequest,
        dict,
    ],
)
def test_list_proposal_line_items_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_service.ListProposalLineItemsResponse(
            next_page_token="next_page_token_value",
            total_size=1086,
        )

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = proposal_line_item_service.ListProposalLineItemsResponse.pb(
            return_value
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.list_proposal_line_items(request)

    # Establish that the response is the type that we expect.
    assert isinstance(response, pagers.ListProposalLineItemsPager)
    assert response.next_page_token == "next_page_token_value"
    assert response.total_size == 1086


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_list_proposal_line_items_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_list_proposal_line_items",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_list_proposal_line_items_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_list_proposal_line_items",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.ListProposalLineItemsRequest.pb(
            proposal_line_item_service.ListProposalLineItemsRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = proposal_line_item_service.ListProposalLineItemsResponse.to_json(
            proposal_line_item_service.ListProposalLineItemsResponse()
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.ListProposalLineItemsRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = proposal_line_item_service.ListProposalLineItemsResponse()
        post_with_metadata.return_value = (
            proposal_line_item_service.ListProposalLineItemsResponse(),
            metadata,
        )

        client.list_proposal_line_items(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_create_proposal_line_item_rest_bad_request(
    request_type=proposal_line_item_service.CreateProposalLineItemRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.create_proposal_line_item(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.CreateProposalLineItemRequest,
        dict,
    ],
)
def test_create_proposal_line_item_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request_init["proposal_line_item"] = {
        "name": "name_value",
        "proposal": "proposal_value",
        "display_name": "display_name_value",
        "start_time": {"seconds": 751, "nanos": 543},
        "end_time": {},
        "notes": "notes_value",
        "archived": True,
        "goal": {"goal_type": 1, "unit_type": 1, "units": 563},
        "secondary_goals": {},
        "contracted_units_bought": 2465,
        "delivery_rate_type": 3,
        "roadblocking_type": 1,
        "buyer_permission_type": 1,
        "companion_delivery_option": 1,
        "max_video_creative_duration": {"seconds": 751, "nanos": 543},
        "skippable_ad_type": 1,
        "frequency_caps": [
            {"max_impressions": 1633, "time_amount": 1186, "time_unit": 1}
        ],
        "line_item": "line_item_value",
        "line_item_type": 12,
        "line_item_priority": 1943,
        "cost_type": 1,
        "creative_placeholders": [
            {
                "size": {"width": 544, "height": 633, "size_type": 1},
                "companions": [{"size": {}}],
                "expected_creative_count": 2444,
                "applied_labels": [{"label": "label_value", "negated": True}],
                "amp_only": True,
                "creative_targeting_display_name": "creative_targeting_display_name_value",
            }
        ],
        "targeting": {
            "inventory_url_targeting": {
                "targeted_inventory_urls": [
                    "targeted_inventory_urls_value1",
                    "targeted_inventory_urls_value2",
                ],
                "excluded_inventory_urls": [
                    "excluded_inventory_urls_value1",
                    "excluded_inventory_urls_value2",
                ],
            },
            "geo_targeting": {
                "targeted_geos": ["targeted_geos_value1", "targeted_geos_value2"],
                "excluded_geos": ["excluded_geos_value1", "excluded_geos_value2"],
            },
            "technology_targeting": {
                "bandwidth_targeting": {
                    "targeted_bandwidth_groups": [
                        "targeted_bandwidth_groups_value1",
                        "targeted_bandwidth_groups_value2",
                    ],
                    "excluded_bandwidth_groups": [
                        "excluded_bandwidth_groups_value1",
                        "excluded_bandwidth_groups_value2",
                    ],
                },
                "browser_targeting": {
                    "targeted_browsers": [
                        "targeted_browsers_value1",
                        "targeted_browsers_value2",
                    ],
                    "excluded_browsers": [
                        "excluded_browsers_value1",
                        "excluded_browsers_value2",
                    ],
                },
                "browser_language_targeting": {
                    "targeted_browser_languages": [
                        "targeted_browser_languages_value1",
                        "targeted_browser_languages_value2",
                    ],
                    "excluded_browser_languages": [
                        "excluded_browser_languages_value1",
                        "excluded_browser_languages_value2",
                    ],
                },
                "device_capability_targeting": {
                    "targeted_capabilities": [
                        "targeted_capabilities_value1",
                        "targeted_capabilities_value2",
                    ],
                    "excluded_capabilities": [
                        "excluded_capabilities_value1",
                        "excluded_capabilities_value2",
                    ],
                },
                "device_category_targeting": {
                    "targeted_categories": [
                        "targeted_categories_value1",
                        "targeted_categories_value2",
                    ],
                    "excluded_categories": [
                        "excluded_categories_value1",
                        "excluded_categories_value2",
                    ],
                },
                "device_manufacturer_targeting": {
                    "targeted_device_manufacturers": [
                        "targeted_device_manufacturers_value1",
                        "targeted_device_manufacturers_value2",
                    ],
                    "excluded_device_manufacturers": [
                        "excluded_device_manufacturers_value1",
                        "excluded_device_manufacturers_value2",
                    ],
                    "targeted_mobile_devices": [
                        "targeted_mobile_devices_value1",
                        "targeted_mobile_devices_value2",
                    ],
                    "excluded_mobile_devices": [
                        "excluded_mobile_devices_value1",
                        "excluded_mobile_devices_value2",
                    ],
                    "targeted_mobile_device_submodels": [
                        "targeted_mobile_device_submodels_value1",
                        "targeted_mobile_device_submodels_value2",
                    ],
                    "excluded_mobile_device_submodels": [
                        "excluded_mobile_device_submodels_value1",
                        "excluded_mobile_device_submodels_value2",
                    ],
                },
                "mobile_carrier_targeting": {
                    "targeted_mobile_carriers": [
                        "targeted_mobile_carriers_value1",
                        "targeted_mobile_carriers_value2",
                    ],
                    "excluded_mobile_carriers": [
                        "excluded_mobile_carriers_value1",
                        "excluded_mobile_carriers_value2",
                    ],
                },
                "operating_system_targeting": {
                    "targeted_operating_systems": [
                        "targeted_operating_systems_value1",
                        "targeted_operating_systems_value2",
                    ],
                    "excluded_operating_systems": [
                        "excluded_operating_systems_value1",
                        "excluded_operating_systems_value2",
                    ],
                    "targeted_operating_system_versions": [
                        "targeted_operating_system_versions_value1",
                        "targeted_operating_system_versions_value2",
                    ],
                    "excluded_operating_system_versions": [
                        "excluded_operating_system_versions_value1",
                        "excluded_operating_system_versions_value2",
                    ],
                },
            },
            "inventory_size_targeting": {
                "targeted_inventory_sizes": {},
                "excluded_inventory_sizes": {},
            },
            "inventory_targeting": {
                "targeted_ad_units": [
                    {"include_descendants": True, "ad_unit": "ad_unit_value"}
                ],
                "excluded_ad_units": {},
                "targeted_placements": [
                    "targeted_placements_value1",
                    "targeted_placements_value2",
                ],
            },
            "request_platform_targeting": {"request_platforms": [1]},
            "custom_targeting": {
                "custom_targeting_clauses": [
                    {
                        "custom_targeting_literals": [
                            {
                                "negative": True,
                                "custom_targeting_key": "custom_targeting_key_value",
                                "custom_targeting_values": [
                                    "custom_targeting_values_value1",
                                    "custom_targeting_values_value2",
                                ],
                            }
                        ],
                        "audience_segment_targetings": [
                            {
                                "negative": True,
                                "audience_segments": [
                                    "audience_segments_value1",
                                    "audience_segments_value2",
                                ],
                            }
                        ],
                        "cms_metadata_targetings": [
                            {
                                "negative": True,
                                "cms_metadata_values": [
                                    "cms_metadata_values_value1",
                                    "cms_metadata_values_value2",
                                ],
                            }
                        ],
                    }
                ]
            },
            "date_time_range_targeting": {
                "targeted_range": [{"start_time": {}, "end_time": {}}]
            },
            "publisher_provided_signals_targeting": {
                "targeted_taxonomy_categories": [
                    "targeted_taxonomy_categories_value1",
                    "targeted_taxonomy_categories_value2",
                ],
                "excluded_taxonomy_categories": [
                    "excluded_taxonomy_categories_value1",
                    "excluded_taxonomy_categories_value2",
                ],
            },
            "user_domain_targeting": {
                "targeted_user_domains": [
                    "targeted_user_domains_value1",
                    "targeted_user_domains_value2",
                ],
                "excluded_user_domains": [
                    "excluded_user_domains_value1",
                    "excluded_user_domains_value2",
                ],
            },
            "contextual_targeting": {
                "targeted_verticals": [
                    "targeted_verticals_value1",
                    "targeted_verticals_value2",
                ],
                "excluded_verticals": [
                    "excluded_verticals_value1",
                    "excluded_verticals_value2",
                ],
                "excluded_content_labels": [
                    "excluded_content_labels_value1",
                    "excluded_content_labels_value2",
                ],
            },
            "video_position_targeting": {
                "video_positions": [
                    {
                        "midroll_index": 1386,
                        "reverse_midroll_index": 2245,
                        "pod_position": 1303,
                        "ad_spot": "ad_spot_value",
                        "position_type": 1,
                        "bumper_type": 1,
                    }
                ]
            },
            "data_segment_targeting": {"has_data_segment_targeting": True},
            "request_format_targeting": {
                "app_open_enabled": True,
                "rewarded_enabled": True,
                "rewarded_interstitial_enabled": True,
                "interstitial_enabled": True,
                "anchor_enabled": True,
                "banner_enabled": True,
                "instream_video_enabled": True,
                "instream_audio_enabled": True,
                "native_advanced_enabled": True,
            },
            "content_targeting": {
                "targeted_content": [
                    "targeted_content_value1",
                    "targeted_content_value2",
                ],
                "excluded_content": [
                    "excluded_content_value1",
                    "excluded_content_value2",
                ],
                "targeted_content_bundles": [
                    "targeted_content_bundles_value1",
                    "targeted_content_bundles_value2",
                ],
                "excluded_content_bundles": [
                    "excluded_content_bundles_value1",
                    "excluded_content_bundles_value2",
                ],
            },
            "mobile_application_targeting": {
                "first_party_targeting": {
                    "targeted_applications": [
                        "targeted_applications_value1",
                        "targeted_applications_value2",
                    ],
                    "excluded_applications": [
                        "excluded_applications_value1",
                        "excluded_applications_value2",
                    ],
                }
            },
            "day_part_targeting": {
                "targeted_day_parts": [
                    {
                        "day_of_week": 1,
                        "start_time": {
                            "hours": 561,
                            "minutes": 773,
                            "seconds": 751,
                            "nanos": 543,
                        },
                        "end_time": {},
                    }
                ],
                "dayparting_time_zone": 1,
            },
            "buyer_user_list_targeting": {"has_buyer_user_list_targeting": True},
        },
        "custom_field_values": [
            {
                "custom_field": "custom_field_value",
                "value": {
                    "dropdown_value": 1513,
                    "string_value": "string_value_value",
                    "number_value": 0.1285,
                    "toggle_value": True,
                },
            }
        ],
        "applied_labels": {},
        "effective_applied_labels": {},
        "enabled_for_same_advertiser_exception": True,
        "sold": True,
        "net_rate": {
            "currency_code": "currency_code_value",
            "units": 563,
            "nanos": 543,
        },
        "delivery_indicator": {
            "expected_delivery_percentage": 0.2962,
            "actual_delivery_percentage": 0.2746,
        },
        "stats": {"last_seven_day_impressions": [2797, 2798]},
        "computed_status": 1,
        "reservation_status": 1,
        "last_reservation_time": {},
        "environment_type": 1,
        "allowed_formats": [1],
        "additional_terms": "additional_terms_value",
        "programmatic_creative_source": 1,
        "grp_settings": {
            "min_target_age": 1462,
            "max_target_age": 1464,
            "target_gender": 1,
            "provider": 1,
            "in_target_ratio_estimate_milli_percent": 4028,
            "nielsen_ctv_pacing_type": 1,
            "pacing_device_categorization_type": 1,
            "apply_true_coview": True,
        },
        "estimated_minimum_impressions": 3126,
        "third_party_measurement_settings": {
            "viewability_partner": 1,
            "viewability_client_id": "viewability_client_id_value",
            "viewability_reporting_id": "viewability_reporting_id_value",
            "publisher_viewability_partner": 1,
            "publisher_viewability_client_id": "publisher_viewability_client_id_value",
            "publisher_viewability_reporting_id": "publisher_viewability_reporting_id_value",
            "brand_lift_partner": 1,
            "brand_lift_client_id": "brand_lift_client_id_value",
            "brand_lift_reporting_id": "brand_lift_reporting_id_value",
            "reach_partner": 1,
            "reach_client_id": "reach_client_id_value",
            "reach_reporting_id": "reach_reporting_id_value",
            "publisher_reach_partner": 1,
            "publisher_reach_client_id": "publisher_reach_client_id_value",
            "publisher_reach_reporting_id": "publisher_reach_reporting_id_value",
        },
        "makegood_info": {
            "original_proposal_line_item": "original_proposal_line_item_value",
            "reason": "reason_value",
        },
        "pause_role": 1,
        "pause_reason": "pause_reason_value",
        "update_time": {},
    }
    # The version of a generated dependency at test runtime may differ from the version used during generation.
    # Delete any fields which are not present in the current runtime dependency
    # See https://github.com/googleapis/gapic-generator-python/issues/1748

    # Determine if the message type is proto-plus or protobuf
    test_field = proposal_line_item_service.CreateProposalLineItemRequest.meta.fields[
        "proposal_line_item"
    ]

    def get_message_fields(field):
        # Given a field which is a message (composite type), return a list with
        # all the fields of the message.
        # If the field is not a composite type, return an empty list.
        message_fields = []

        if hasattr(field, "message") and field.message:
            is_field_type_proto_plus_type = not hasattr(field.message, "DESCRIPTOR")

            if is_field_type_proto_plus_type:
                message_fields = field.message.meta.fields.values()
            # Add `# pragma: NO COVER` because there may not be any `*_pb2` field types
            else:  # pragma: NO COVER
                message_fields = field.message.DESCRIPTOR.fields
        return message_fields

    runtime_nested_fields = [
        (field.name, nested_field.name)
        for field in get_message_fields(test_field)
        for nested_field in get_message_fields(field)
    ]

    subfields_not_in_runtime = []

    # For each item in the sample request, create a list of sub fields which are not present at runtime
    # Add `# pragma: NO COVER` because this test code will not run if all subfields are present at runtime
    for field, value in request_init["proposal_line_item"].items():  # pragma: NO COVER
        result = None
        is_repeated = False
        # For repeated fields
        if isinstance(value, list) and len(value):
            is_repeated = True
            result = value[0]
        # For fields where the type is another message
        if isinstance(value, dict):
            result = value

        if result and hasattr(result, "keys"):
            for subfield in result.keys():
                if (field, subfield) not in runtime_nested_fields:
                    subfields_not_in_runtime.append(
                        {
                            "field": field,
                            "subfield": subfield,
                            "is_repeated": is_repeated,
                        }
                    )

    # Remove fields from the sample request which are not present in the runtime version of the dependency
    # Add `# pragma: NO COVER` because this test code will not run if all subfields are present at runtime
    for subfield_to_delete in subfields_not_in_runtime:  # pragma: NO COVER
        field = subfield_to_delete.get("field")
        field_repeated = subfield_to_delete.get("is_repeated")
        subfield = subfield_to_delete.get("subfield")
        if subfield:
            if field_repeated:
                for i in range(0, len(request_init["proposal_line_item"][field])):
                    del request_init["proposal_line_item"][field][i][subfield]
            else:
                del request_init["proposal_line_item"][field][subfield]
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_messages.ProposalLineItem(
            name="name_value",
            proposal="proposal_value",
            display_name="display_name_value",
            notes="notes_value",
            archived=True,
            contracted_units_bought=2465,
            delivery_rate_type=delivery_enums.LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType.AS_FAST_AS_POSSIBLE,
            roadblocking_type=delivery_enums.RoadblockingTypeEnum.RoadblockingType.ALL_ROADBLOCK,
            buyer_permission_type=deal_buyer_permission_type_enum.DealBuyerPermissionTypeEnum.DealBuyerPermissionType.NEGOTIATOR_ONLY,
            companion_delivery_option=delivery_enums.CompanionDeliveryOptionEnum.CompanionDeliveryOption.OPTIONAL,
            skippable_ad_type=skippable_ad_type_enum.SkippableAdTypeEnum.SkippableAdType.ANY,
            line_item="line_item_value",
            line_item_type=line_item_enums.LineItemTypeEnum.LineItemType.SPONSORSHIP,
            line_item_priority=1943,
            cost_type=line_item_enums.LineItemCostTypeEnum.LineItemCostType.CPA,
            enabled_for_same_advertiser_exception=True,
            sold=True,
            computed_status=line_item_enums.LineItemComputedStatusEnum.LineItemComputedStatus.CANCELED,
            reservation_status=proposal_line_item_enums.ProposalLineItemReservationStatusEnum.ProposalLineItemReservationStatus.RESERVED,
            environment_type=environment_type_enum.EnvironmentTypeEnum.EnvironmentType.BROWSER,
            allowed_formats=[
                line_item_allowed_format_enum.LineItemAllowedFormatEnum.LineItemAllowedFormat.AUDIO
            ],
            additional_terms="additional_terms_value",
            programmatic_creative_source=programmatic_creative_source_enum.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource.ADVERTISER,
            estimated_minimum_impressions=3126,
            pause_role=proposal_negotiation_role_enum.ProposalNegotiationRoleEnum.ProposalNegotiationRole.BUYER,
            pause_reason="pause_reason_value",
        )

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = proposal_line_item_messages.ProposalLineItem.pb(return_value)
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.create_proposal_line_item(request)

    # Establish that the response is the type that we expect.
    assert isinstance(response, proposal_line_item_messages.ProposalLineItem)
    assert response.name == "name_value"
    assert response.proposal == "proposal_value"
    assert response.display_name == "display_name_value"
    assert response.notes == "notes_value"
    assert response.archived is True
    assert response.contracted_units_bought == 2465
    assert (
        response.delivery_rate_type
        == delivery_enums.LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType.AS_FAST_AS_POSSIBLE
    )
    assert (
        response.roadblocking_type
        == delivery_enums.RoadblockingTypeEnum.RoadblockingType.ALL_ROADBLOCK
    )
    assert (
        response.buyer_permission_type
        == deal_buyer_permission_type_enum.DealBuyerPermissionTypeEnum.DealBuyerPermissionType.NEGOTIATOR_ONLY
    )
    assert (
        response.companion_delivery_option
        == delivery_enums.CompanionDeliveryOptionEnum.CompanionDeliveryOption.OPTIONAL
    )
    assert (
        response.skippable_ad_type
        == skippable_ad_type_enum.SkippableAdTypeEnum.SkippableAdType.ANY
    )
    assert response.line_item == "line_item_value"
    assert (
        response.line_item_type
        == line_item_enums.LineItemTypeEnum.LineItemType.SPONSORSHIP
    )
    assert response.line_item_priority == 1943
    assert (
        response.cost_type == line_item_enums.LineItemCostTypeEnum.LineItemCostType.CPA
    )
    assert response.enabled_for_same_advertiser_exception is True
    assert response.sold is True
    assert (
        response.computed_status
        == line_item_enums.LineItemComputedStatusEnum.LineItemComputedStatus.CANCELED
    )
    assert (
        response.reservation_status
        == proposal_line_item_enums.ProposalLineItemReservationStatusEnum.ProposalLineItemReservationStatus.RESERVED
    )
    assert (
        response.environment_type
        == environment_type_enum.EnvironmentTypeEnum.EnvironmentType.BROWSER
    )
    assert response.allowed_formats == [
        line_item_allowed_format_enum.LineItemAllowedFormatEnum.LineItemAllowedFormat.AUDIO
    ]
    assert response.additional_terms == "additional_terms_value"
    assert (
        response.programmatic_creative_source
        == programmatic_creative_source_enum.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource.ADVERTISER
    )
    assert response.estimated_minimum_impressions == 3126
    assert (
        response.pause_role
        == proposal_negotiation_role_enum.ProposalNegotiationRoleEnum.ProposalNegotiationRole.BUYER
    )
    assert response.pause_reason == "pause_reason_value"


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_create_proposal_line_item_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_create_proposal_line_item",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_create_proposal_line_item_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_create_proposal_line_item",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.CreateProposalLineItemRequest.pb(
            proposal_line_item_service.CreateProposalLineItemRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = proposal_line_item_messages.ProposalLineItem.to_json(
            proposal_line_item_messages.ProposalLineItem()
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.CreateProposalLineItemRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = proposal_line_item_messages.ProposalLineItem()
        post_with_metadata.return_value = (
            proposal_line_item_messages.ProposalLineItem(),
            metadata,
        )

        client.create_proposal_line_item(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_batch_create_proposal_line_items_rest_bad_request(
    request_type=proposal_line_item_service.BatchCreateProposalLineItemsRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.batch_create_proposal_line_items(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.BatchCreateProposalLineItemsRequest,
        dict,
    ],
)
def test_batch_create_proposal_line_items_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_service.BatchCreateProposalLineItemsResponse()

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchCreateProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.batch_create_proposal_line_items(request)

    # Establish that the response is the type that we expect.
    assert isinstance(
        response, proposal_line_item_service.BatchCreateProposalLineItemsResponse
    )


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_batch_create_proposal_line_items_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_create_proposal_line_items",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_create_proposal_line_items_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_batch_create_proposal_line_items",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.BatchCreateProposalLineItemsRequest.pb(
            proposal_line_item_service.BatchCreateProposalLineItemsRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = (
            proposal_line_item_service.BatchCreateProposalLineItemsResponse.to_json(
                proposal_line_item_service.BatchCreateProposalLineItemsResponse()
            )
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.BatchCreateProposalLineItemsRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = (
            proposal_line_item_service.BatchCreateProposalLineItemsResponse()
        )
        post_with_metadata.return_value = (
            proposal_line_item_service.BatchCreateProposalLineItemsResponse(),
            metadata,
        )

        client.batch_create_proposal_line_items(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_update_proposal_line_item_rest_bad_request(
    request_type=proposal_line_item_service.UpdateProposalLineItemRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {
        "proposal_line_item": {"name": "networks/sample1/proposalLineItems/sample2"}
    }
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.update_proposal_line_item(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.UpdateProposalLineItemRequest,
        dict,
    ],
)
def test_update_proposal_line_item_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {
        "proposal_line_item": {"name": "networks/sample1/proposalLineItems/sample2"}
    }
    request_init["proposal_line_item"] = {
        "name": "networks/sample1/proposalLineItems/sample2",
        "proposal": "proposal_value",
        "display_name": "display_name_value",
        "start_time": {"seconds": 751, "nanos": 543},
        "end_time": {},
        "notes": "notes_value",
        "archived": True,
        "goal": {"goal_type": 1, "unit_type": 1, "units": 563},
        "secondary_goals": {},
        "contracted_units_bought": 2465,
        "delivery_rate_type": 3,
        "roadblocking_type": 1,
        "buyer_permission_type": 1,
        "companion_delivery_option": 1,
        "max_video_creative_duration": {"seconds": 751, "nanos": 543},
        "skippable_ad_type": 1,
        "frequency_caps": [
            {"max_impressions": 1633, "time_amount": 1186, "time_unit": 1}
        ],
        "line_item": "line_item_value",
        "line_item_type": 12,
        "line_item_priority": 1943,
        "cost_type": 1,
        "creative_placeholders": [
            {
                "size": {"width": 544, "height": 633, "size_type": 1},
                "companions": [{"size": {}}],
                "expected_creative_count": 2444,
                "applied_labels": [{"label": "label_value", "negated": True}],
                "amp_only": True,
                "creative_targeting_display_name": "creative_targeting_display_name_value",
            }
        ],
        "targeting": {
            "inventory_url_targeting": {
                "targeted_inventory_urls": [
                    "targeted_inventory_urls_value1",
                    "targeted_inventory_urls_value2",
                ],
                "excluded_inventory_urls": [
                    "excluded_inventory_urls_value1",
                    "excluded_inventory_urls_value2",
                ],
            },
            "geo_targeting": {
                "targeted_geos": ["targeted_geos_value1", "targeted_geos_value2"],
                "excluded_geos": ["excluded_geos_value1", "excluded_geos_value2"],
            },
            "technology_targeting": {
                "bandwidth_targeting": {
                    "targeted_bandwidth_groups": [
                        "targeted_bandwidth_groups_value1",
                        "targeted_bandwidth_groups_value2",
                    ],
                    "excluded_bandwidth_groups": [
                        "excluded_bandwidth_groups_value1",
                        "excluded_bandwidth_groups_value2",
                    ],
                },
                "browser_targeting": {
                    "targeted_browsers": [
                        "targeted_browsers_value1",
                        "targeted_browsers_value2",
                    ],
                    "excluded_browsers": [
                        "excluded_browsers_value1",
                        "excluded_browsers_value2",
                    ],
                },
                "browser_language_targeting": {
                    "targeted_browser_languages": [
                        "targeted_browser_languages_value1",
                        "targeted_browser_languages_value2",
                    ],
                    "excluded_browser_languages": [
                        "excluded_browser_languages_value1",
                        "excluded_browser_languages_value2",
                    ],
                },
                "device_capability_targeting": {
                    "targeted_capabilities": [
                        "targeted_capabilities_value1",
                        "targeted_capabilities_value2",
                    ],
                    "excluded_capabilities": [
                        "excluded_capabilities_value1",
                        "excluded_capabilities_value2",
                    ],
                },
                "device_category_targeting": {
                    "targeted_categories": [
                        "targeted_categories_value1",
                        "targeted_categories_value2",
                    ],
                    "excluded_categories": [
                        "excluded_categories_value1",
                        "excluded_categories_value2",
                    ],
                },
                "device_manufacturer_targeting": {
                    "targeted_device_manufacturers": [
                        "targeted_device_manufacturers_value1",
                        "targeted_device_manufacturers_value2",
                    ],
                    "excluded_device_manufacturers": [
                        "excluded_device_manufacturers_value1",
                        "excluded_device_manufacturers_value2",
                    ],
                    "targeted_mobile_devices": [
                        "targeted_mobile_devices_value1",
                        "targeted_mobile_devices_value2",
                    ],
                    "excluded_mobile_devices": [
                        "excluded_mobile_devices_value1",
                        "excluded_mobile_devices_value2",
                    ],
                    "targeted_mobile_device_submodels": [
                        "targeted_mobile_device_submodels_value1",
                        "targeted_mobile_device_submodels_value2",
                    ],
                    "excluded_mobile_device_submodels": [
                        "excluded_mobile_device_submodels_value1",
                        "excluded_mobile_device_submodels_value2",
                    ],
                },
                "mobile_carrier_targeting": {
                    "targeted_mobile_carriers": [
                        "targeted_mobile_carriers_value1",
                        "targeted_mobile_carriers_value2",
                    ],
                    "excluded_mobile_carriers": [
                        "excluded_mobile_carriers_value1",
                        "excluded_mobile_carriers_value2",
                    ],
                },
                "operating_system_targeting": {
                    "targeted_operating_systems": [
                        "targeted_operating_systems_value1",
                        "targeted_operating_systems_value2",
                    ],
                    "excluded_operating_systems": [
                        "excluded_operating_systems_value1",
                        "excluded_operating_systems_value2",
                    ],
                    "targeted_operating_system_versions": [
                        "targeted_operating_system_versions_value1",
                        "targeted_operating_system_versions_value2",
                    ],
                    "excluded_operating_system_versions": [
                        "excluded_operating_system_versions_value1",
                        "excluded_operating_system_versions_value2",
                    ],
                },
            },
            "inventory_size_targeting": {
                "targeted_inventory_sizes": {},
                "excluded_inventory_sizes": {},
            },
            "inventory_targeting": {
                "targeted_ad_units": [
                    {"include_descendants": True, "ad_unit": "ad_unit_value"}
                ],
                "excluded_ad_units": {},
                "targeted_placements": [
                    "targeted_placements_value1",
                    "targeted_placements_value2",
                ],
            },
            "request_platform_targeting": {"request_platforms": [1]},
            "custom_targeting": {
                "custom_targeting_clauses": [
                    {
                        "custom_targeting_literals": [
                            {
                                "negative": True,
                                "custom_targeting_key": "custom_targeting_key_value",
                                "custom_targeting_values": [
                                    "custom_targeting_values_value1",
                                    "custom_targeting_values_value2",
                                ],
                            }
                        ],
                        "audience_segment_targetings": [
                            {
                                "negative": True,
                                "audience_segments": [
                                    "audience_segments_value1",
                                    "audience_segments_value2",
                                ],
                            }
                        ],
                        "cms_metadata_targetings": [
                            {
                                "negative": True,
                                "cms_metadata_values": [
                                    "cms_metadata_values_value1",
                                    "cms_metadata_values_value2",
                                ],
                            }
                        ],
                    }
                ]
            },
            "date_time_range_targeting": {
                "targeted_range": [{"start_time": {}, "end_time": {}}]
            },
            "publisher_provided_signals_targeting": {
                "targeted_taxonomy_categories": [
                    "targeted_taxonomy_categories_value1",
                    "targeted_taxonomy_categories_value2",
                ],
                "excluded_taxonomy_categories": [
                    "excluded_taxonomy_categories_value1",
                    "excluded_taxonomy_categories_value2",
                ],
            },
            "user_domain_targeting": {
                "targeted_user_domains": [
                    "targeted_user_domains_value1",
                    "targeted_user_domains_value2",
                ],
                "excluded_user_domains": [
                    "excluded_user_domains_value1",
                    "excluded_user_domains_value2",
                ],
            },
            "contextual_targeting": {
                "targeted_verticals": [
                    "targeted_verticals_value1",
                    "targeted_verticals_value2",
                ],
                "excluded_verticals": [
                    "excluded_verticals_value1",
                    "excluded_verticals_value2",
                ],
                "excluded_content_labels": [
                    "excluded_content_labels_value1",
                    "excluded_content_labels_value2",
                ],
            },
            "video_position_targeting": {
                "video_positions": [
                    {
                        "midroll_index": 1386,
                        "reverse_midroll_index": 2245,
                        "pod_position": 1303,
                        "ad_spot": "ad_spot_value",
                        "position_type": 1,
                        "bumper_type": 1,
                    }
                ]
            },
            "data_segment_targeting": {"has_data_segment_targeting": True},
            "request_format_targeting": {
                "app_open_enabled": True,
                "rewarded_enabled": True,
                "rewarded_interstitial_enabled": True,
                "interstitial_enabled": True,
                "anchor_enabled": True,
                "banner_enabled": True,
                "instream_video_enabled": True,
                "instream_audio_enabled": True,
                "native_advanced_enabled": True,
            },
            "content_targeting": {
                "targeted_content": [
                    "targeted_content_value1",
                    "targeted_content_value2",
                ],
                "excluded_content": [
                    "excluded_content_value1",
                    "excluded_content_value2",
                ],
                "targeted_content_bundles": [
                    "targeted_content_bundles_value1",
                    "targeted_content_bundles_value2",
                ],
                "excluded_content_bundles": [
                    "excluded_content_bundles_value1",
                    "excluded_content_bundles_value2",
                ],
            },
            "mobile_application_targeting": {
                "first_party_targeting": {
                    "targeted_applications": [
                        "targeted_applications_value1",
                        "targeted_applications_value2",
                    ],
                    "excluded_applications": [
                        "excluded_applications_value1",
                        "excluded_applications_value2",
                    ],
                }
            },
            "day_part_targeting": {
                "targeted_day_parts": [
                    {
                        "day_of_week": 1,
                        "start_time": {
                            "hours": 561,
                            "minutes": 773,
                            "seconds": 751,
                            "nanos": 543,
                        },
                        "end_time": {},
                    }
                ],
                "dayparting_time_zone": 1,
            },
            "buyer_user_list_targeting": {"has_buyer_user_list_targeting": True},
        },
        "custom_field_values": [
            {
                "custom_field": "custom_field_value",
                "value": {
                    "dropdown_value": 1513,
                    "string_value": "string_value_value",
                    "number_value": 0.1285,
                    "toggle_value": True,
                },
            }
        ],
        "applied_labels": {},
        "effective_applied_labels": {},
        "enabled_for_same_advertiser_exception": True,
        "sold": True,
        "net_rate": {
            "currency_code": "currency_code_value",
            "units": 563,
            "nanos": 543,
        },
        "delivery_indicator": {
            "expected_delivery_percentage": 0.2962,
            "actual_delivery_percentage": 0.2746,
        },
        "stats": {"last_seven_day_impressions": [2797, 2798]},
        "computed_status": 1,
        "reservation_status": 1,
        "last_reservation_time": {},
        "environment_type": 1,
        "allowed_formats": [1],
        "additional_terms": "additional_terms_value",
        "programmatic_creative_source": 1,
        "grp_settings": {
            "min_target_age": 1462,
            "max_target_age": 1464,
            "target_gender": 1,
            "provider": 1,
            "in_target_ratio_estimate_milli_percent": 4028,
            "nielsen_ctv_pacing_type": 1,
            "pacing_device_categorization_type": 1,
            "apply_true_coview": True,
        },
        "estimated_minimum_impressions": 3126,
        "third_party_measurement_settings": {
            "viewability_partner": 1,
            "viewability_client_id": "viewability_client_id_value",
            "viewability_reporting_id": "viewability_reporting_id_value",
            "publisher_viewability_partner": 1,
            "publisher_viewability_client_id": "publisher_viewability_client_id_value",
            "publisher_viewability_reporting_id": "publisher_viewability_reporting_id_value",
            "brand_lift_partner": 1,
            "brand_lift_client_id": "brand_lift_client_id_value",
            "brand_lift_reporting_id": "brand_lift_reporting_id_value",
            "reach_partner": 1,
            "reach_client_id": "reach_client_id_value",
            "reach_reporting_id": "reach_reporting_id_value",
            "publisher_reach_partner": 1,
            "publisher_reach_client_id": "publisher_reach_client_id_value",
            "publisher_reach_reporting_id": "publisher_reach_reporting_id_value",
        },
        "makegood_info": {
            "original_proposal_line_item": "original_proposal_line_item_value",
            "reason": "reason_value",
        },
        "pause_role": 1,
        "pause_reason": "pause_reason_value",
        "update_time": {},
    }
    # The version of a generated dependency at test runtime may differ from the version used during generation.
    # Delete any fields which are not present in the current runtime dependency
    # See https://github.com/googleapis/gapic-generator-python/issues/1748

    # Determine if the message type is proto-plus or protobuf
    test_field = proposal_line_item_service.UpdateProposalLineItemRequest.meta.fields[
        "proposal_line_item"
    ]

    def get_message_fields(field):
        # Given a field which is a message (composite type), return a list with
        # all the fields of the message.
        # If the field is not a composite type, return an empty list.
        message_fields = []

        if hasattr(field, "message") and field.message:
            is_field_type_proto_plus_type = not hasattr(field.message, "DESCRIPTOR")

            if is_field_type_proto_plus_type:
                message_fields = field.message.meta.fields.values()
            # Add `# pragma: NO COVER` because there may not be any `*_pb2` field types
            else:  # pragma: NO COVER
                message_fields = field.message.DESCRIPTOR.fields
        return message_fields

    runtime_nested_fields = [
        (field.name, nested_field.name)
        for field in get_message_fields(test_field)
        for nested_field in get_message_fields(field)
    ]

    subfields_not_in_runtime = []

    # For each item in the sample request, create a list of sub fields which are not present at runtime
    # Add `# pragma: NO COVER` because this test code will not run if all subfields are present at runtime
    for field, value in request_init["proposal_line_item"].items():  # pragma: NO COVER
        result = None
        is_repeated = False
        # For repeated fields
        if isinstance(value, list) and len(value):
            is_repeated = True
            result = value[0]
        # For fields where the type is another message
        if isinstance(value, dict):
            result = value

        if result and hasattr(result, "keys"):
            for subfield in result.keys():
                if (field, subfield) not in runtime_nested_fields:
                    subfields_not_in_runtime.append(
                        {
                            "field": field,
                            "subfield": subfield,
                            "is_repeated": is_repeated,
                        }
                    )

    # Remove fields from the sample request which are not present in the runtime version of the dependency
    # Add `# pragma: NO COVER` because this test code will not run if all subfields are present at runtime
    for subfield_to_delete in subfields_not_in_runtime:  # pragma: NO COVER
        field = subfield_to_delete.get("field")
        field_repeated = subfield_to_delete.get("is_repeated")
        subfield = subfield_to_delete.get("subfield")
        if subfield:
            if field_repeated:
                for i in range(0, len(request_init["proposal_line_item"][field])):
                    del request_init["proposal_line_item"][field][i][subfield]
            else:
                del request_init["proposal_line_item"][field][subfield]
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_messages.ProposalLineItem(
            name="name_value",
            proposal="proposal_value",
            display_name="display_name_value",
            notes="notes_value",
            archived=True,
            contracted_units_bought=2465,
            delivery_rate_type=delivery_enums.LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType.AS_FAST_AS_POSSIBLE,
            roadblocking_type=delivery_enums.RoadblockingTypeEnum.RoadblockingType.ALL_ROADBLOCK,
            buyer_permission_type=deal_buyer_permission_type_enum.DealBuyerPermissionTypeEnum.DealBuyerPermissionType.NEGOTIATOR_ONLY,
            companion_delivery_option=delivery_enums.CompanionDeliveryOptionEnum.CompanionDeliveryOption.OPTIONAL,
            skippable_ad_type=skippable_ad_type_enum.SkippableAdTypeEnum.SkippableAdType.ANY,
            line_item="line_item_value",
            line_item_type=line_item_enums.LineItemTypeEnum.LineItemType.SPONSORSHIP,
            line_item_priority=1943,
            cost_type=line_item_enums.LineItemCostTypeEnum.LineItemCostType.CPA,
            enabled_for_same_advertiser_exception=True,
            sold=True,
            computed_status=line_item_enums.LineItemComputedStatusEnum.LineItemComputedStatus.CANCELED,
            reservation_status=proposal_line_item_enums.ProposalLineItemReservationStatusEnum.ProposalLineItemReservationStatus.RESERVED,
            environment_type=environment_type_enum.EnvironmentTypeEnum.EnvironmentType.BROWSER,
            allowed_formats=[
                line_item_allowed_format_enum.LineItemAllowedFormatEnum.LineItemAllowedFormat.AUDIO
            ],
            additional_terms="additional_terms_value",
            programmatic_creative_source=programmatic_creative_source_enum.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource.ADVERTISER,
            estimated_minimum_impressions=3126,
            pause_role=proposal_negotiation_role_enum.ProposalNegotiationRoleEnum.ProposalNegotiationRole.BUYER,
            pause_reason="pause_reason_value",
        )

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = proposal_line_item_messages.ProposalLineItem.pb(return_value)
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.update_proposal_line_item(request)

    # Establish that the response is the type that we expect.
    assert isinstance(response, proposal_line_item_messages.ProposalLineItem)
    assert response.name == "name_value"
    assert response.proposal == "proposal_value"
    assert response.display_name == "display_name_value"
    assert response.notes == "notes_value"
    assert response.archived is True
    assert response.contracted_units_bought == 2465
    assert (
        response.delivery_rate_type
        == delivery_enums.LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType.AS_FAST_AS_POSSIBLE
    )
    assert (
        response.roadblocking_type
        == delivery_enums.RoadblockingTypeEnum.RoadblockingType.ALL_ROADBLOCK
    )
    assert (
        response.buyer_permission_type
        == deal_buyer_permission_type_enum.DealBuyerPermissionTypeEnum.DealBuyerPermissionType.NEGOTIATOR_ONLY
    )
    assert (
        response.companion_delivery_option
        == delivery_enums.CompanionDeliveryOptionEnum.CompanionDeliveryOption.OPTIONAL
    )
    assert (
        response.skippable_ad_type
        == skippable_ad_type_enum.SkippableAdTypeEnum.SkippableAdType.ANY
    )
    assert response.line_item == "line_item_value"
    assert (
        response.line_item_type
        == line_item_enums.LineItemTypeEnum.LineItemType.SPONSORSHIP
    )
    assert response.line_item_priority == 1943
    assert (
        response.cost_type == line_item_enums.LineItemCostTypeEnum.LineItemCostType.CPA
    )
    assert response.enabled_for_same_advertiser_exception is True
    assert response.sold is True
    assert (
        response.computed_status
        == line_item_enums.LineItemComputedStatusEnum.LineItemComputedStatus.CANCELED
    )
    assert (
        response.reservation_status
        == proposal_line_item_enums.ProposalLineItemReservationStatusEnum.ProposalLineItemReservationStatus.RESERVED
    )
    assert (
        response.environment_type
        == environment_type_enum.EnvironmentTypeEnum.EnvironmentType.BROWSER
    )
    assert response.allowed_formats == [
        line_item_allowed_format_enum.LineItemAllowedFormatEnum.LineItemAllowedFormat.AUDIO
    ]
    assert response.additional_terms == "additional_terms_value"
    assert (
        response.programmatic_creative_source
        == programmatic_creative_source_enum.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource.ADVERTISER
    )
    assert response.estimated_minimum_impressions == 3126
    assert (
        response.pause_role
        == proposal_negotiation_role_enum.ProposalNegotiationRoleEnum.ProposalNegotiationRole.BUYER
    )
    assert response.pause_reason == "pause_reason_value"


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_update_proposal_line_item_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_update_proposal_line_item",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_update_proposal_line_item_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_update_proposal_line_item",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.UpdateProposalLineItemRequest.pb(
            proposal_line_item_service.UpdateProposalLineItemRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = proposal_line_item_messages.ProposalLineItem.to_json(
            proposal_line_item_messages.ProposalLineItem()
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.UpdateProposalLineItemRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = proposal_line_item_messages.ProposalLineItem()
        post_with_metadata.return_value = (
            proposal_line_item_messages.ProposalLineItem(),
            metadata,
        )

        client.update_proposal_line_item(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_batch_update_proposal_line_items_rest_bad_request(
    request_type=proposal_line_item_service.BatchUpdateProposalLineItemsRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.batch_update_proposal_line_items(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.BatchUpdateProposalLineItemsRequest,
        dict,
    ],
)
def test_batch_update_proposal_line_items_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_service.BatchUpdateProposalLineItemsResponse()

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchUpdateProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.batch_update_proposal_line_items(request)

    # Establish that the response is the type that we expect.
    assert isinstance(
        response, proposal_line_item_service.BatchUpdateProposalLineItemsResponse
    )


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_batch_update_proposal_line_items_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_update_proposal_line_items",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_update_proposal_line_items_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_batch_update_proposal_line_items",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.BatchUpdateProposalLineItemsRequest.pb(
            proposal_line_item_service.BatchUpdateProposalLineItemsRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = (
            proposal_line_item_service.BatchUpdateProposalLineItemsResponse.to_json(
                proposal_line_item_service.BatchUpdateProposalLineItemsResponse()
            )
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.BatchUpdateProposalLineItemsRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = (
            proposal_line_item_service.BatchUpdateProposalLineItemsResponse()
        )
        post_with_metadata.return_value = (
            proposal_line_item_service.BatchUpdateProposalLineItemsResponse(),
            metadata,
        )

        client.batch_update_proposal_line_items(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_batch_archive_proposal_line_items_rest_bad_request(
    request_type=proposal_line_item_service.BatchArchiveProposalLineItemsRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.batch_archive_proposal_line_items(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.BatchArchiveProposalLineItemsRequest,
        dict,
    ],
)
def test_batch_archive_proposal_line_items_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = (
            proposal_line_item_service.BatchArchiveProposalLineItemsResponse()
        )

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchArchiveProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.batch_archive_proposal_line_items(request)

    # Establish that the response is the type that we expect.
    assert isinstance(
        response, proposal_line_item_service.BatchArchiveProposalLineItemsResponse
    )


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_batch_archive_proposal_line_items_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_archive_proposal_line_items",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_archive_proposal_line_items_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_batch_archive_proposal_line_items",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.BatchArchiveProposalLineItemsRequest.pb(
            proposal_line_item_service.BatchArchiveProposalLineItemsRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = (
            proposal_line_item_service.BatchArchiveProposalLineItemsResponse.to_json(
                proposal_line_item_service.BatchArchiveProposalLineItemsResponse()
            )
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.BatchArchiveProposalLineItemsRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = (
            proposal_line_item_service.BatchArchiveProposalLineItemsResponse()
        )
        post_with_metadata.return_value = (
            proposal_line_item_service.BatchArchiveProposalLineItemsResponse(),
            metadata,
        )

        client.batch_archive_proposal_line_items(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_batch_unarchive_proposal_line_items_rest_bad_request(
    request_type=proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.batch_unarchive_proposal_line_items(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest,
        dict,
    ],
)
def test_batch_unarchive_proposal_line_items_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = (
            proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse()
        )

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.batch_unarchive_proposal_line_items(request)

    # Establish that the response is the type that we expect.
    assert isinstance(
        response, proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse
    )


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_batch_unarchive_proposal_line_items_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_unarchive_proposal_line_items",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_unarchive_proposal_line_items_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_batch_unarchive_proposal_line_items",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = (
            proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest.pb(
                proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest()
            )
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = (
            proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse.to_json(
                proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse()
            )
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = (
            proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse()
        )
        post_with_metadata.return_value = (
            proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse(),
            metadata,
        )

        client.batch_unarchive_proposal_line_items(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_batch_release_proposal_line_items_rest_bad_request(
    request_type=proposal_line_item_service.BatchReleaseProposalLineItemsRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.batch_release_proposal_line_items(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.BatchReleaseProposalLineItemsRequest,
        dict,
    ],
)
def test_batch_release_proposal_line_items_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = (
            proposal_line_item_service.BatchReleaseProposalLineItemsResponse()
        )

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchReleaseProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.batch_release_proposal_line_items(request)

    # Establish that the response is the type that we expect.
    assert isinstance(
        response, proposal_line_item_service.BatchReleaseProposalLineItemsResponse
    )


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_batch_release_proposal_line_items_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_release_proposal_line_items",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_release_proposal_line_items_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_batch_release_proposal_line_items",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.BatchReleaseProposalLineItemsRequest.pb(
            proposal_line_item_service.BatchReleaseProposalLineItemsRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = (
            proposal_line_item_service.BatchReleaseProposalLineItemsResponse.to_json(
                proposal_line_item_service.BatchReleaseProposalLineItemsResponse()
            )
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.BatchReleaseProposalLineItemsRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = (
            proposal_line_item_service.BatchReleaseProposalLineItemsResponse()
        )
        post_with_metadata.return_value = (
            proposal_line_item_service.BatchReleaseProposalLineItemsResponse(),
            metadata,
        )

        client.batch_release_proposal_line_items(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_batch_pause_proposal_line_items_rest_bad_request(
    request_type=proposal_line_item_service.BatchPauseProposalLineItemsRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.batch_pause_proposal_line_items(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.BatchPauseProposalLineItemsRequest,
        dict,
    ],
)
def test_batch_pause_proposal_line_items_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_service.BatchPauseProposalLineItemsResponse()

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchPauseProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.batch_pause_proposal_line_items(request)

    # Establish that the response is the type that we expect.
    assert isinstance(
        response, proposal_line_item_service.BatchPauseProposalLineItemsResponse
    )


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_batch_pause_proposal_line_items_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_pause_proposal_line_items",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_pause_proposal_line_items_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_batch_pause_proposal_line_items",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.BatchPauseProposalLineItemsRequest.pb(
            proposal_line_item_service.BatchPauseProposalLineItemsRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = (
            proposal_line_item_service.BatchPauseProposalLineItemsResponse.to_json(
                proposal_line_item_service.BatchPauseProposalLineItemsResponse()
            )
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.BatchPauseProposalLineItemsRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = (
            proposal_line_item_service.BatchPauseProposalLineItemsResponse()
        )
        post_with_metadata.return_value = (
            proposal_line_item_service.BatchPauseProposalLineItemsResponse(),
            metadata,
        )

        client.batch_pause_proposal_line_items(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_batch_resume_proposal_line_items_rest_bad_request(
    request_type=proposal_line_item_service.BatchResumeProposalLineItemsRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.batch_resume_proposal_line_items(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.BatchResumeProposalLineItemsRequest,
        dict,
    ],
)
def test_batch_resume_proposal_line_items_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = proposal_line_item_service.BatchResumeProposalLineItemsResponse()

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchResumeProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.batch_resume_proposal_line_items(request)

    # Establish that the response is the type that we expect.
    assert isinstance(
        response, proposal_line_item_service.BatchResumeProposalLineItemsResponse
    )


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_batch_resume_proposal_line_items_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_resume_proposal_line_items",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_resume_proposal_line_items_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_batch_resume_proposal_line_items",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.BatchResumeProposalLineItemsRequest.pb(
            proposal_line_item_service.BatchResumeProposalLineItemsRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = (
            proposal_line_item_service.BatchResumeProposalLineItemsResponse.to_json(
                proposal_line_item_service.BatchResumeProposalLineItemsResponse()
            )
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.BatchResumeProposalLineItemsRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = (
            proposal_line_item_service.BatchResumeProposalLineItemsResponse()
        )
        post_with_metadata.return_value = (
            proposal_line_item_service.BatchResumeProposalLineItemsResponse(),
            metadata,
        )

        client.batch_resume_proposal_line_items(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_batch_reserve_proposal_line_items_rest_bad_request(
    request_type=proposal_line_item_service.BatchReserveProposalLineItemsRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = mock.Mock()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.batch_reserve_proposal_line_items(request)


@pytest.mark.parametrize(
    "request_type",
    [
        proposal_line_item_service.BatchReserveProposalLineItemsRequest,
        dict,
    ],
)
def test_batch_reserve_proposal_line_items_rest_call_success(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )

    # send a request that will satisfy transcoding
    request_init = {"parent": "networks/sample1"}
    request = request_type(**request_init)

    # Mock the http request call within the method and fake a response.
    with mock.patch.object(type(client.transport._session), "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = (
            proposal_line_item_service.BatchReserveProposalLineItemsResponse()
        )

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200

        # Convert return value to protobuf type
        return_value = (
            proposal_line_item_service.BatchReserveProposalLineItemsResponse.pb(
                return_value
            )
        )
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        response = client.batch_reserve_proposal_line_items(request)

    # Establish that the response is the type that we expect.
    assert isinstance(
        response, proposal_line_item_service.BatchReserveProposalLineItemsResponse
    )


@pytest.mark.parametrize("null_interceptor", [True, False])
def test_batch_reserve_proposal_line_items_rest_interceptors(null_interceptor):
    transport = transports.ProposalLineItemServiceRestTransport(
        credentials=ga_credentials.AnonymousCredentials(),
        interceptor=None
        if null_interceptor
        else transports.ProposalLineItemServiceRestInterceptor(),
    )
    client = ProposalLineItemServiceClient(transport=transport)

    with (
        mock.patch.object(type(client.transport._session), "request") as req,
        mock.patch.object(path_template, "transcode") as transcode,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_reserve_proposal_line_items",
        ) as post,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "post_batch_reserve_proposal_line_items_with_metadata",
        ) as post_with_metadata,
        mock.patch.object(
            transports.ProposalLineItemServiceRestInterceptor,
            "pre_batch_reserve_proposal_line_items",
        ) as pre,
    ):
        pre.assert_not_called()
        post.assert_not_called()
        post_with_metadata.assert_not_called()
        pb_message = proposal_line_item_service.BatchReserveProposalLineItemsRequest.pb(
            proposal_line_item_service.BatchReserveProposalLineItemsRequest()
        )
        transcode.return_value = {
            "method": "post",
            "uri": "my_uri",
            "body": pb_message,
            "query_params": pb_message,
        }

        req.return_value = mock.Mock()
        req.return_value.status_code = 200
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        return_value = (
            proposal_line_item_service.BatchReserveProposalLineItemsResponse.to_json(
                proposal_line_item_service.BatchReserveProposalLineItemsResponse()
            )
        )
        req.return_value.content = return_value

        request = proposal_line_item_service.BatchReserveProposalLineItemsRequest()
        metadata = [
            ("key", "val"),
            ("cephalopod", "squid"),
        ]
        pre.return_value = request, metadata
        post.return_value = (
            proposal_line_item_service.BatchReserveProposalLineItemsResponse()
        )
        post_with_metadata.return_value = (
            proposal_line_item_service.BatchReserveProposalLineItemsResponse(),
            metadata,
        )

        client.batch_reserve_proposal_line_items(
            request,
            metadata=[
                ("key", "val"),
                ("cephalopod", "squid"),
            ],
        )

        pre.assert_called_once()
        post.assert_called_once()
        post_with_metadata.assert_called_once()


def test_cancel_operation_rest_bad_request(
    request_type=operations_pb2.CancelOperationRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type()
    request = json_format.ParseDict(
        {"name": "networks/sample1/operations/reports/runs/sample2"}, request
    )

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = Response()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = Request()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.cancel_operation(request)


@pytest.mark.parametrize(
    "request_type",
    [
        operations_pb2.CancelOperationRequest,
        dict,
    ],
)
def test_cancel_operation_rest(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    request_init = {"name": "networks/sample1/operations/reports/runs/sample2"}
    request = request_type(**request_init)
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = None

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200
        json_return_value = "{}"
        response_value.content = json_return_value.encode("UTF-8")

        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        response = client.cancel_operation(request)

    # Establish that the response is the type that we expect.
    assert response is None


@pytest.mark.parametrize(
    "request_val",
    [
        pytest.param(None, id="none_request"),
        pytest.param({}, id="empty_dict_request"),
    ],
)
def test_cancel_operation_empty_call_rest(request_val):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.cancel_operation),
        "__call__",
        autospec=True,
        spec_set=True,
    ) as call:
        client.cancel_operation(request=request_val)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        assert args[1] == operations_pb2.CancelOperationRequest()


def test_get_operation_rest_bad_request(
    request_type=operations_pb2.GetOperationRequest,
):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )
    request = request_type()
    request = json_format.ParseDict(
        {"name": "networks/sample1/operations/reports/runs/sample2"}, request
    )

    # Mock the http request call within the method and fake a BadRequest error.
    with (
        mock.patch.object(Session, "request") as req,
        pytest.raises(core_exceptions.BadRequest),
    ):
        # Wrap the value into a proper Response obj
        response_value = Response()
        json_return_value = ""
        response_value.json = mock.Mock(return_value={})
        response_value.status_code = 400
        response_value.request = Request()
        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}
        client.get_operation(request)


@pytest.mark.parametrize(
    "request_type",
    [
        operations_pb2.GetOperationRequest,
        dict,
    ],
)
def test_get_operation_rest(request_type):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    request_init = {"name": "networks/sample1/operations/reports/runs/sample2"}
    request = request_type(**request_init)
    # Mock the http request call within the method and fake a response.
    with mock.patch.object(Session, "request") as req:
        # Designate an appropriate value for the returned response.
        return_value = operations_pb2.Operation()

        # Wrap the value into a proper Response obj
        response_value = mock.Mock()
        response_value.status_code = 200
        json_return_value = json_format.MessageToJson(return_value)
        response_value.content = json_return_value.encode("UTF-8")

        req.return_value = response_value
        req.return_value.headers = {"header-1": "value-1", "header-2": "value-2"}

        response = client.get_operation(request)

    # Establish that the response is the type that we expect.
    assert isinstance(response, operations_pb2.Operation)


@pytest.mark.parametrize(
    "request_val",
    [
        pytest.param(None, id="none_request"),
        pytest.param({}, id="empty_dict_request"),
    ],
)
def test_get_operation_empty_call_rest(request_val):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.get_operation),
        "__call__",
        autospec=True,
        spec_set=True,
    ) as call:
        client.get_operation(request=request_val)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        assert args[1] == operations_pb2.GetOperationRequest()


def test_initialize_client_w_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    assert client is not None


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_get_proposal_line_item_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.get_proposal_line_item), "__call__"
    ) as call:
        client.get_proposal_line_item(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.GetProposalLineItemRequest()
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_list_proposal_line_items_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.list_proposal_line_items), "__call__"
    ) as call:
        client.list_proposal_line_items(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.ListProposalLineItemsRequest()
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_create_proposal_line_item_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.create_proposal_line_item), "__call__"
    ) as call:
        client.create_proposal_line_item(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.CreateProposalLineItemRequest()
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_batch_create_proposal_line_items_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.batch_create_proposal_line_items), "__call__"
    ) as call:
        client.batch_create_proposal_line_items(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.BatchCreateProposalLineItemsRequest()
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_update_proposal_line_item_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.update_proposal_line_item), "__call__"
    ) as call:
        client.update_proposal_line_item(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.UpdateProposalLineItemRequest()
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_batch_update_proposal_line_items_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.batch_update_proposal_line_items), "__call__"
    ) as call:
        client.batch_update_proposal_line_items(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.BatchUpdateProposalLineItemsRequest()
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_batch_archive_proposal_line_items_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.batch_archive_proposal_line_items), "__call__"
    ) as call:
        client.batch_archive_proposal_line_items(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.BatchArchiveProposalLineItemsRequest()
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_batch_unarchive_proposal_line_items_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.batch_unarchive_proposal_line_items), "__call__"
    ) as call:
        client.batch_unarchive_proposal_line_items(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = (
            proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest()
        )
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_batch_release_proposal_line_items_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.batch_release_proposal_line_items), "__call__"
    ) as call:
        client.batch_release_proposal_line_items(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.BatchReleaseProposalLineItemsRequest()
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_batch_pause_proposal_line_items_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.batch_pause_proposal_line_items), "__call__"
    ) as call:
        client.batch_pause_proposal_line_items(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.BatchPauseProposalLineItemsRequest()
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_batch_resume_proposal_line_items_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.batch_resume_proposal_line_items), "__call__"
    ) as call:
        client.batch_resume_proposal_line_items(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.BatchResumeProposalLineItemsRequest()
        assert args[0] == request_msg


# This test is a coverage failsafe to make sure that totally empty calls,
# i.e. request == None and no flattened fields passed, work.
def test_batch_reserve_proposal_line_items_empty_call_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        transport="rest",
    )

    # Mock the actual call, and fake the request.
    with mock.patch.object(
        type(client.transport.batch_reserve_proposal_line_items), "__call__"
    ) as call:
        client.batch_reserve_proposal_line_items(request=None)

        # Establish that the underlying stub method was called.
        call.assert_called()
        _, args, _ = call.mock_calls[0]
        request_msg = proposal_line_item_service.BatchReserveProposalLineItemsRequest()
        assert args[0] == request_msg


def test_proposal_line_item_service_base_transport_error():
    # Passing both a credentials object and credentials_file should raise an error
    with pytest.raises(core_exceptions.DuplicateCredentialArgs):
        transport = transports.ProposalLineItemServiceTransport(
            credentials=ga_credentials.AnonymousCredentials(),
            credentials_file="credentials.json",
        )


def test_proposal_line_item_service_base_transport():
    # Instantiate the base transport.
    with mock.patch(
        "google.ads.admanager_v1.services.proposal_line_item_service.transports.ProposalLineItemServiceTransport.__init__"
    ) as Transport:
        Transport.return_value = None
        transport = transports.ProposalLineItemServiceTransport(
            credentials=ga_credentials.AnonymousCredentials(),
        )

    # Every method on the transport should just blindly
    # raise NotImplementedError.
    methods = (
        "get_proposal_line_item",
        "list_proposal_line_items",
        "create_proposal_line_item",
        "batch_create_proposal_line_items",
        "update_proposal_line_item",
        "batch_update_proposal_line_items",
        "batch_archive_proposal_line_items",
        "batch_unarchive_proposal_line_items",
        "batch_release_proposal_line_items",
        "batch_pause_proposal_line_items",
        "batch_resume_proposal_line_items",
        "batch_reserve_proposal_line_items",
        "get_operation",
        "cancel_operation",
    )
    for method in methods:
        with pytest.raises(NotImplementedError):
            getattr(transport, method)(request=object())

    with pytest.raises(NotImplementedError):
        transport.close()

    # Catch all for all remaining methods and properties
    remainder = [
        "kind",
    ]
    for r in remainder:
        with pytest.raises(NotImplementedError):
            getattr(transport, r)()


def test_proposal_line_item_service_base_transport_with_credentials_file():
    # Instantiate the base transport with a credentials file
    with (
        mock.patch.object(
            google.auth, "load_credentials_from_file", autospec=True
        ) as load_creds,
        mock.patch(
            "google.ads.admanager_v1.services.proposal_line_item_service.transports.ProposalLineItemServiceTransport._prep_wrapped_messages"
        ) as Transport,
    ):
        Transport.return_value = None
        load_creds.return_value = (ga_credentials.AnonymousCredentials(), None)
        transport = transports.ProposalLineItemServiceTransport(
            credentials_file="credentials.json",
            quota_project_id="octopus",
        )
        load_creds.assert_called_once_with(
            "credentials.json",
            scopes=None,
            default_scopes=(
                "https://www.googleapis.com/auth/admanager",
                "https://www.googleapis.com/auth/admanager.readonly",
            ),
            quota_project_id="octopus",
        )


def test_proposal_line_item_service_base_transport_with_adc():
    # Test the default credentials are used if credentials and credentials_file are None.
    with (
        mock.patch.object(google.auth, "default", autospec=True) as adc,
        mock.patch(
            "google.ads.admanager_v1.services.proposal_line_item_service.transports.ProposalLineItemServiceTransport._prep_wrapped_messages"
        ) as Transport,
    ):
        Transport.return_value = None
        adc.return_value = (ga_credentials.AnonymousCredentials(), None)
        transport = transports.ProposalLineItemServiceTransport()
        adc.assert_called_once()


# Test _ignore_credentials=True skips Application Default Credentials (ADC)
# and a host without a port defaults to :443.


@pytest.mark.parametrize(
    "host,expected_host",
    [
        pytest.param(
            "squid.clam.whelk",
            "squid.clam.whelk:443",
            id="host_without_port_defaults_to_443",
        ),
        pytest.param(
            "squid.clam.whelk:8080",
            "squid.clam.whelk:8080",
            id="host_with_port_preserved",
        ),
    ],
)
def test_proposal_line_item_service_base_transport_ignore_credentials(
    host, expected_host
):
    class IgnoreCredsTransport(transports.ProposalLineItemServiceTransport):
        _ignore_credentials = True

    with mock.patch.object(google.auth, "default", autospec=True, spec_set=True) as adc:
        transport = IgnoreCredsTransport(host=host)
        adc.assert_not_called()
        assert transport._credentials is None
        assert transport.host == expected_host


def test_proposal_line_item_service_auth_adc():
    # If no credentials are provided, we should use ADC credentials.
    with mock.patch.object(google.auth, "default", autospec=True) as adc:
        adc.return_value = (ga_credentials.AnonymousCredentials(), None)
        ProposalLineItemServiceClient()
        adc.assert_called_once_with(
            scopes=None,
            default_scopes=(
                "https://www.googleapis.com/auth/admanager",
                "https://www.googleapis.com/auth/admanager.readonly",
            ),
            quota_project_id=None,
        )


@pytest.mark.parametrize(
    "transport_class",
    [
        transports.ProposalLineItemServiceRestTransport,
    ],
)
def test_proposal_line_item_service_transport_auth_gdch_credentials(transport_class):
    host = "https://language.com"
    api_audience_tests = [None, "https://language2.com"]
    api_audience_expect = [host, "https://language2.com"]
    for t, e in zip(api_audience_tests, api_audience_expect):
        with mock.patch.object(google.auth, "default", autospec=True) as adc:
            gdch_mock = mock.MagicMock()
            type(gdch_mock).with_gdch_audience = mock.PropertyMock(
                return_value=gdch_mock
            )
            adc.return_value = (gdch_mock, None)
            transport_class(host=host, api_audience=t)
            gdch_mock.with_gdch_audience.assert_called_once_with(e)


def test_proposal_line_item_service_http_transport_client_cert_source_for_mtls():
    cred = ga_credentials.AnonymousCredentials()
    with mock.patch(
        "google.auth.transport.requests.AuthorizedSession.configure_mtls_channel"
    ) as mock_configure_mtls_channel:
        transports.ProposalLineItemServiceRestTransport(
            credentials=cred, client_cert_source_for_mtls=client_cert_source_callback
        )
        mock_configure_mtls_channel.assert_called_once_with(client_cert_source_callback)


@pytest.mark.parametrize(
    "transport_name",
    [
        "rest",
    ],
)
def test_proposal_line_item_service_host_no_port(transport_name):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        client_options=client_options.ClientOptions(
            api_endpoint="admanager.googleapis.com"
        ),
        transport=transport_name,
    )
    assert client.transport._host == (
        "admanager.googleapis.com:443"
        if transport_name in ["grpc", "grpc_asyncio"]
        else "https://admanager.googleapis.com"
    )


@pytest.mark.parametrize(
    "transport_name",
    [
        "rest",
    ],
)
def test_proposal_line_item_service_host_with_port(transport_name):
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(),
        client_options=client_options.ClientOptions(
            api_endpoint="admanager.googleapis.com:8000"
        ),
        transport=transport_name,
    )
    assert client.transport._host == (
        "admanager.googleapis.com:8000"
        if transport_name in ["grpc", "grpc_asyncio"]
        else "https://admanager.googleapis.com:8000"
    )


@pytest.mark.parametrize(
    "transport_name",
    [
        "rest",
    ],
)
def test_proposal_line_item_service_client_transport_session_collision(transport_name):
    creds1 = ga_credentials.AnonymousCredentials()
    creds2 = ga_credentials.AnonymousCredentials()
    client1 = ProposalLineItemServiceClient(
        credentials=creds1,
        transport=transport_name,
    )
    client2 = ProposalLineItemServiceClient(
        credentials=creds2,
        transport=transport_name,
    )
    session1 = client1.transport.get_proposal_line_item._session
    session2 = client2.transport.get_proposal_line_item._session
    assert session1 != session2
    session1 = client1.transport.list_proposal_line_items._session
    session2 = client2.transport.list_proposal_line_items._session
    assert session1 != session2
    session1 = client1.transport.create_proposal_line_item._session
    session2 = client2.transport.create_proposal_line_item._session
    assert session1 != session2
    session1 = client1.transport.batch_create_proposal_line_items._session
    session2 = client2.transport.batch_create_proposal_line_items._session
    assert session1 != session2
    session1 = client1.transport.update_proposal_line_item._session
    session2 = client2.transport.update_proposal_line_item._session
    assert session1 != session2
    session1 = client1.transport.batch_update_proposal_line_items._session
    session2 = client2.transport.batch_update_proposal_line_items._session
    assert session1 != session2
    session1 = client1.transport.batch_archive_proposal_line_items._session
    session2 = client2.transport.batch_archive_proposal_line_items._session
    assert session1 != session2
    session1 = client1.transport.batch_unarchive_proposal_line_items._session
    session2 = client2.transport.batch_unarchive_proposal_line_items._session
    assert session1 != session2
    session1 = client1.transport.batch_release_proposal_line_items._session
    session2 = client2.transport.batch_release_proposal_line_items._session
    assert session1 != session2
    session1 = client1.transport.batch_pause_proposal_line_items._session
    session2 = client2.transport.batch_pause_proposal_line_items._session
    assert session1 != session2
    session1 = client1.transport.batch_resume_proposal_line_items._session
    session2 = client2.transport.batch_resume_proposal_line_items._session
    assert session1 != session2
    session1 = client1.transport.batch_reserve_proposal_line_items._session
    session2 = client2.transport.batch_reserve_proposal_line_items._session
    assert session1 != session2


def test_ad_category_path():
    network_code = "squid"
    ad_category = "clam"
    expected = "networks/{network_code}/adCategories/{ad_category}".format(
        network_code=network_code,
        ad_category=ad_category,
    )
    actual = ProposalLineItemServiceClient.ad_category_path(network_code, ad_category)
    assert expected == actual


def test_parse_ad_category_path():
    expected = {
        "network_code": "whelk",
        "ad_category": "octopus",
    }
    path = ProposalLineItemServiceClient.ad_category_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_ad_category_path(path)
    assert expected == actual


def test_ad_spot_path():
    network_code = "oyster"
    ad_spot = "nudibranch"
    expected = "networks/{network_code}/adSpots/{ad_spot}".format(
        network_code=network_code,
        ad_spot=ad_spot,
    )
    actual = ProposalLineItemServiceClient.ad_spot_path(network_code, ad_spot)
    assert expected == actual


def test_parse_ad_spot_path():
    expected = {
        "network_code": "cuttlefish",
        "ad_spot": "mussel",
    }
    path = ProposalLineItemServiceClient.ad_spot_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_ad_spot_path(path)
    assert expected == actual


def test_ad_unit_path():
    network_code = "winkle"
    ad_unit = "nautilus"
    expected = "networks/{network_code}/adUnits/{ad_unit}".format(
        network_code=network_code,
        ad_unit=ad_unit,
    )
    actual = ProposalLineItemServiceClient.ad_unit_path(network_code, ad_unit)
    assert expected == actual


def test_parse_ad_unit_path():
    expected = {
        "network_code": "scallop",
        "ad_unit": "abalone",
    }
    path = ProposalLineItemServiceClient.ad_unit_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_ad_unit_path(path)
    assert expected == actual


def test_application_path():
    network_code = "squid"
    application = "clam"
    expected = "networks/{network_code}/applications/{application}".format(
        network_code=network_code,
        application=application,
    )
    actual = ProposalLineItemServiceClient.application_path(network_code, application)
    assert expected == actual


def test_parse_application_path():
    expected = {
        "network_code": "whelk",
        "application": "octopus",
    }
    path = ProposalLineItemServiceClient.application_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_application_path(path)
    assert expected == actual


def test_audience_segment_path():
    network_code = "oyster"
    audience_segment = "nudibranch"
    expected = "networks/{network_code}/audienceSegments/{audience_segment}".format(
        network_code=network_code,
        audience_segment=audience_segment,
    )
    actual = ProposalLineItemServiceClient.audience_segment_path(
        network_code, audience_segment
    )
    assert expected == actual


def test_parse_audience_segment_path():
    expected = {
        "network_code": "cuttlefish",
        "audience_segment": "mussel",
    }
    path = ProposalLineItemServiceClient.audience_segment_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_audience_segment_path(path)
    assert expected == actual


def test_bandwidth_group_path():
    network_code = "winkle"
    bandwidth_group = "nautilus"
    expected = "networks/{network_code}/bandwidthGroups/{bandwidth_group}".format(
        network_code=network_code,
        bandwidth_group=bandwidth_group,
    )
    actual = ProposalLineItemServiceClient.bandwidth_group_path(
        network_code, bandwidth_group
    )
    assert expected == actual


def test_parse_bandwidth_group_path():
    expected = {
        "network_code": "scallop",
        "bandwidth_group": "abalone",
    }
    path = ProposalLineItemServiceClient.bandwidth_group_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_bandwidth_group_path(path)
    assert expected == actual


def test_browser_path():
    network_code = "squid"
    browser = "clam"
    expected = "networks/{network_code}/browsers/{browser}".format(
        network_code=network_code,
        browser=browser,
    )
    actual = ProposalLineItemServiceClient.browser_path(network_code, browser)
    assert expected == actual


def test_parse_browser_path():
    expected = {
        "network_code": "whelk",
        "browser": "octopus",
    }
    path = ProposalLineItemServiceClient.browser_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_browser_path(path)
    assert expected == actual


def test_browser_language_path():
    network_code = "oyster"
    browser_language = "nudibranch"
    expected = "networks/{network_code}/browserLanguages/{browser_language}".format(
        network_code=network_code,
        browser_language=browser_language,
    )
    actual = ProposalLineItemServiceClient.browser_language_path(
        network_code, browser_language
    )
    assert expected == actual


def test_parse_browser_language_path():
    expected = {
        "network_code": "cuttlefish",
        "browser_language": "mussel",
    }
    path = ProposalLineItemServiceClient.browser_language_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_browser_language_path(path)
    assert expected == actual


def test_cms_metadata_value_path():
    network_code = "winkle"
    cms_metadata_value = "nautilus"
    expected = "networks/{network_code}/cmsMetadataValues/{cms_metadata_value}".format(
        network_code=network_code,
        cms_metadata_value=cms_metadata_value,
    )
    actual = ProposalLineItemServiceClient.cms_metadata_value_path(
        network_code, cms_metadata_value
    )
    assert expected == actual


def test_parse_cms_metadata_value_path():
    expected = {
        "network_code": "scallop",
        "cms_metadata_value": "abalone",
    }
    path = ProposalLineItemServiceClient.cms_metadata_value_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_cms_metadata_value_path(path)
    assert expected == actual


def test_content_path():
    network_code = "squid"
    content = "clam"
    expected = "networks/{network_code}/content/{content}".format(
        network_code=network_code,
        content=content,
    )
    actual = ProposalLineItemServiceClient.content_path(network_code, content)
    assert expected == actual


def test_parse_content_path():
    expected = {
        "network_code": "whelk",
        "content": "octopus",
    }
    path = ProposalLineItemServiceClient.content_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_content_path(path)
    assert expected == actual


def test_content_bundle_path():
    network_code = "oyster"
    content_bundle = "nudibranch"
    expected = "networks/{network_code}/contentBundles/{content_bundle}".format(
        network_code=network_code,
        content_bundle=content_bundle,
    )
    actual = ProposalLineItemServiceClient.content_bundle_path(
        network_code, content_bundle
    )
    assert expected == actual


def test_parse_content_bundle_path():
    expected = {
        "network_code": "cuttlefish",
        "content_bundle": "mussel",
    }
    path = ProposalLineItemServiceClient.content_bundle_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_content_bundle_path(path)
    assert expected == actual


def test_content_label_path():
    network_code = "winkle"
    content_label = "nautilus"
    expected = "networks/{network_code}/contentLabels/{content_label}".format(
        network_code=network_code,
        content_label=content_label,
    )
    actual = ProposalLineItemServiceClient.content_label_path(
        network_code, content_label
    )
    assert expected == actual


def test_parse_content_label_path():
    expected = {
        "network_code": "scallop",
        "content_label": "abalone",
    }
    path = ProposalLineItemServiceClient.content_label_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_content_label_path(path)
    assert expected == actual


def test_custom_field_path():
    network_code = "squid"
    custom_field = "clam"
    expected = "networks/{network_code}/customFields/{custom_field}".format(
        network_code=network_code,
        custom_field=custom_field,
    )
    actual = ProposalLineItemServiceClient.custom_field_path(network_code, custom_field)
    assert expected == actual


def test_parse_custom_field_path():
    expected = {
        "network_code": "whelk",
        "custom_field": "octopus",
    }
    path = ProposalLineItemServiceClient.custom_field_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_custom_field_path(path)
    assert expected == actual


def test_custom_targeting_key_path():
    network_code = "oyster"
    custom_targeting_key = "nudibranch"
    expected = (
        "networks/{network_code}/customTargetingKeys/{custom_targeting_key}".format(
            network_code=network_code,
            custom_targeting_key=custom_targeting_key,
        )
    )
    actual = ProposalLineItemServiceClient.custom_targeting_key_path(
        network_code, custom_targeting_key
    )
    assert expected == actual


def test_parse_custom_targeting_key_path():
    expected = {
        "network_code": "cuttlefish",
        "custom_targeting_key": "mussel",
    }
    path = ProposalLineItemServiceClient.custom_targeting_key_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_custom_targeting_key_path(path)
    assert expected == actual


def test_custom_targeting_value_path():
    network_code = "winkle"
    custom_targeting_value = "nautilus"
    expected = (
        "networks/{network_code}/customTargetingValues/{custom_targeting_value}".format(
            network_code=network_code,
            custom_targeting_value=custom_targeting_value,
        )
    )
    actual = ProposalLineItemServiceClient.custom_targeting_value_path(
        network_code, custom_targeting_value
    )
    assert expected == actual


def test_parse_custom_targeting_value_path():
    expected = {
        "network_code": "scallop",
        "custom_targeting_value": "abalone",
    }
    path = ProposalLineItemServiceClient.custom_targeting_value_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_custom_targeting_value_path(path)
    assert expected == actual


def test_device_capability_path():
    network_code = "squid"
    device_capability = "clam"
    expected = "networks/{network_code}/deviceCapabilities/{device_capability}".format(
        network_code=network_code,
        device_capability=device_capability,
    )
    actual = ProposalLineItemServiceClient.device_capability_path(
        network_code, device_capability
    )
    assert expected == actual


def test_parse_device_capability_path():
    expected = {
        "network_code": "whelk",
        "device_capability": "octopus",
    }
    path = ProposalLineItemServiceClient.device_capability_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_device_capability_path(path)
    assert expected == actual


def test_device_category_path():
    network_code = "oyster"
    device_category = "nudibranch"
    expected = "networks/{network_code}/deviceCategories/{device_category}".format(
        network_code=network_code,
        device_category=device_category,
    )
    actual = ProposalLineItemServiceClient.device_category_path(
        network_code, device_category
    )
    assert expected == actual


def test_parse_device_category_path():
    expected = {
        "network_code": "cuttlefish",
        "device_category": "mussel",
    }
    path = ProposalLineItemServiceClient.device_category_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_device_category_path(path)
    assert expected == actual


def test_device_manufacturer_path():
    network_code = "winkle"
    device_manufacturer = "nautilus"
    expected = (
        "networks/{network_code}/deviceManufacturers/{device_manufacturer}".format(
            network_code=network_code,
            device_manufacturer=device_manufacturer,
        )
    )
    actual = ProposalLineItemServiceClient.device_manufacturer_path(
        network_code, device_manufacturer
    )
    assert expected == actual


def test_parse_device_manufacturer_path():
    expected = {
        "network_code": "scallop",
        "device_manufacturer": "abalone",
    }
    path = ProposalLineItemServiceClient.device_manufacturer_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_device_manufacturer_path(path)
    assert expected == actual


def test_geo_target_path():
    network_code = "squid"
    geo_target = "clam"
    expected = "networks/{network_code}/geoTargets/{geo_target}".format(
        network_code=network_code,
        geo_target=geo_target,
    )
    actual = ProposalLineItemServiceClient.geo_target_path(network_code, geo_target)
    assert expected == actual


def test_parse_geo_target_path():
    expected = {
        "network_code": "whelk",
        "geo_target": "octopus",
    }
    path = ProposalLineItemServiceClient.geo_target_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_geo_target_path(path)
    assert expected == actual


def test_inventory_url_path():
    network_code = "oyster"
    inventory_url = "nudibranch"
    expected = "networks/{network_code}/inventoryUrls/{inventory_url}".format(
        network_code=network_code,
        inventory_url=inventory_url,
    )
    actual = ProposalLineItemServiceClient.inventory_url_path(
        network_code, inventory_url
    )
    assert expected == actual


def test_parse_inventory_url_path():
    expected = {
        "network_code": "cuttlefish",
        "inventory_url": "mussel",
    }
    path = ProposalLineItemServiceClient.inventory_url_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_inventory_url_path(path)
    assert expected == actual


def test_label_path():
    network_code = "winkle"
    label = "nautilus"
    expected = "networks/{network_code}/labels/{label}".format(
        network_code=network_code,
        label=label,
    )
    actual = ProposalLineItemServiceClient.label_path(network_code, label)
    assert expected == actual


def test_parse_label_path():
    expected = {
        "network_code": "scallop",
        "label": "abalone",
    }
    path = ProposalLineItemServiceClient.label_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_label_path(path)
    assert expected == actual


def test_line_item_path():
    network_code = "squid"
    line_item = "clam"
    expected = "networks/{network_code}/lineItems/{line_item}".format(
        network_code=network_code,
        line_item=line_item,
    )
    actual = ProposalLineItemServiceClient.line_item_path(network_code, line_item)
    assert expected == actual


def test_parse_line_item_path():
    expected = {
        "network_code": "whelk",
        "line_item": "octopus",
    }
    path = ProposalLineItemServiceClient.line_item_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_line_item_path(path)
    assert expected == actual


def test_mobile_carrier_path():
    network_code = "oyster"
    mobile_carrier = "nudibranch"
    expected = "networks/{network_code}/mobileCarriers/{mobile_carrier}".format(
        network_code=network_code,
        mobile_carrier=mobile_carrier,
    )
    actual = ProposalLineItemServiceClient.mobile_carrier_path(
        network_code, mobile_carrier
    )
    assert expected == actual


def test_parse_mobile_carrier_path():
    expected = {
        "network_code": "cuttlefish",
        "mobile_carrier": "mussel",
    }
    path = ProposalLineItemServiceClient.mobile_carrier_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_mobile_carrier_path(path)
    assert expected == actual


def test_mobile_device_path():
    network_code = "winkle"
    mobile_device = "nautilus"
    expected = "networks/{network_code}/mobileDevices/{mobile_device}".format(
        network_code=network_code,
        mobile_device=mobile_device,
    )
    actual = ProposalLineItemServiceClient.mobile_device_path(
        network_code, mobile_device
    )
    assert expected == actual


def test_parse_mobile_device_path():
    expected = {
        "network_code": "scallop",
        "mobile_device": "abalone",
    }
    path = ProposalLineItemServiceClient.mobile_device_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_mobile_device_path(path)
    assert expected == actual


def test_mobile_device_submodel_path():
    network_code = "squid"
    mobile_device_submodel = "clam"
    expected = (
        "networks/{network_code}/mobileDeviceSubmodels/{mobile_device_submodel}".format(
            network_code=network_code,
            mobile_device_submodel=mobile_device_submodel,
        )
    )
    actual = ProposalLineItemServiceClient.mobile_device_submodel_path(
        network_code, mobile_device_submodel
    )
    assert expected == actual


def test_parse_mobile_device_submodel_path():
    expected = {
        "network_code": "whelk",
        "mobile_device_submodel": "octopus",
    }
    path = ProposalLineItemServiceClient.mobile_device_submodel_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_mobile_device_submodel_path(path)
    assert expected == actual


def test_network_path():
    network_code = "oyster"
    expected = "networks/{network_code}".format(
        network_code=network_code,
    )
    actual = ProposalLineItemServiceClient.network_path(network_code)
    assert expected == actual


def test_parse_network_path():
    expected = {
        "network_code": "nudibranch",
    }
    path = ProposalLineItemServiceClient.network_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_network_path(path)
    assert expected == actual


def test_operating_system_path():
    network_code = "cuttlefish"
    operating_system = "mussel"
    expected = "networks/{network_code}/operatingSystems/{operating_system}".format(
        network_code=network_code,
        operating_system=operating_system,
    )
    actual = ProposalLineItemServiceClient.operating_system_path(
        network_code, operating_system
    )
    assert expected == actual


def test_parse_operating_system_path():
    expected = {
        "network_code": "winkle",
        "operating_system": "nautilus",
    }
    path = ProposalLineItemServiceClient.operating_system_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_operating_system_path(path)
    assert expected == actual


def test_operating_system_version_path():
    network_code = "scallop"
    operating_system_version = "abalone"
    expected = "networks/{network_code}/operatingSystemVersions/{operating_system_version}".format(
        network_code=network_code,
        operating_system_version=operating_system_version,
    )
    actual = ProposalLineItemServiceClient.operating_system_version_path(
        network_code, operating_system_version
    )
    assert expected == actual


def test_parse_operating_system_version_path():
    expected = {
        "network_code": "squid",
        "operating_system_version": "clam",
    }
    path = ProposalLineItemServiceClient.operating_system_version_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_operating_system_version_path(path)
    assert expected == actual


def test_placement_path():
    network_code = "whelk"
    placement = "octopus"
    expected = "networks/{network_code}/placements/{placement}".format(
        network_code=network_code,
        placement=placement,
    )
    actual = ProposalLineItemServiceClient.placement_path(network_code, placement)
    assert expected == actual


def test_parse_placement_path():
    expected = {
        "network_code": "oyster",
        "placement": "nudibranch",
    }
    path = ProposalLineItemServiceClient.placement_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_placement_path(path)
    assert expected == actual


def test_proposal_path():
    network_code = "cuttlefish"
    proposal = "mussel"
    expected = "networks/{network_code}/proposals/{proposal}".format(
        network_code=network_code,
        proposal=proposal,
    )
    actual = ProposalLineItemServiceClient.proposal_path(network_code, proposal)
    assert expected == actual


def test_parse_proposal_path():
    expected = {
        "network_code": "winkle",
        "proposal": "nautilus",
    }
    path = ProposalLineItemServiceClient.proposal_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_proposal_path(path)
    assert expected == actual


def test_proposal_line_item_path():
    network_code = "scallop"
    proposal_line_item = "abalone"
    expected = "networks/{network_code}/proposalLineItems/{proposal_line_item}".format(
        network_code=network_code,
        proposal_line_item=proposal_line_item,
    )
    actual = ProposalLineItemServiceClient.proposal_line_item_path(
        network_code, proposal_line_item
    )
    assert expected == actual


def test_parse_proposal_line_item_path():
    expected = {
        "network_code": "squid",
        "proposal_line_item": "clam",
    }
    path = ProposalLineItemServiceClient.proposal_line_item_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_proposal_line_item_path(path)
    assert expected == actual


def test_taxonomy_category_path():
    network_code = "whelk"
    taxonomy_category = "octopus"
    expected = "networks/{network_code}/taxonomyCategories/{taxonomy_category}".format(
        network_code=network_code,
        taxonomy_category=taxonomy_category,
    )
    actual = ProposalLineItemServiceClient.taxonomy_category_path(
        network_code, taxonomy_category
    )
    assert expected == actual


def test_parse_taxonomy_category_path():
    expected = {
        "network_code": "oyster",
        "taxonomy_category": "nudibranch",
    }
    path = ProposalLineItemServiceClient.taxonomy_category_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_taxonomy_category_path(path)
    assert expected == actual


def test_common_billing_account_path():
    billing_account = "cuttlefish"
    expected = "billingAccounts/{billing_account}".format(
        billing_account=billing_account,
    )
    actual = ProposalLineItemServiceClient.common_billing_account_path(billing_account)
    assert expected == actual


def test_parse_common_billing_account_path():
    expected = {
        "billing_account": "mussel",
    }
    path = ProposalLineItemServiceClient.common_billing_account_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_common_billing_account_path(path)
    assert expected == actual


def test_common_folder_path():
    folder = "winkle"
    expected = "folders/{folder}".format(
        folder=folder,
    )
    actual = ProposalLineItemServiceClient.common_folder_path(folder)
    assert expected == actual


def test_parse_common_folder_path():
    expected = {
        "folder": "nautilus",
    }
    path = ProposalLineItemServiceClient.common_folder_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_common_folder_path(path)
    assert expected == actual


def test_common_organization_path():
    organization = "scallop"
    expected = "organizations/{organization}".format(
        organization=organization,
    )
    actual = ProposalLineItemServiceClient.common_organization_path(organization)
    assert expected == actual


def test_parse_common_organization_path():
    expected = {
        "organization": "abalone",
    }
    path = ProposalLineItemServiceClient.common_organization_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_common_organization_path(path)
    assert expected == actual


def test_common_project_path():
    project = "squid"
    expected = "projects/{project}".format(
        project=project,
    )
    actual = ProposalLineItemServiceClient.common_project_path(project)
    assert expected == actual


def test_parse_common_project_path():
    expected = {
        "project": "clam",
    }
    path = ProposalLineItemServiceClient.common_project_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_common_project_path(path)
    assert expected == actual


def test_common_location_path():
    project = "whelk"
    location = "octopus"
    expected = "projects/{project}/locations/{location}".format(
        project=project,
        location=location,
    )
    actual = ProposalLineItemServiceClient.common_location_path(project, location)
    assert expected == actual


def test_parse_common_location_path():
    expected = {
        "project": "oyster",
        "location": "nudibranch",
    }
    path = ProposalLineItemServiceClient.common_location_path(**expected)

    # Check that the path construction is reversible.
    actual = ProposalLineItemServiceClient.parse_common_location_path(path)
    assert expected == actual


def test_client_with_default_client_info():
    client_info = gapic_v1.client_info.ClientInfo()

    with mock.patch.object(
        transports.ProposalLineItemServiceTransport, "_prep_wrapped_messages"
    ) as prep:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(),
            client_info=client_info,
        )
        prep.assert_called_once_with(client_info)

    with mock.patch.object(
        transports.ProposalLineItemServiceTransport, "_prep_wrapped_messages"
    ) as prep:
        transport_class = ProposalLineItemServiceClient.get_transport_class()
        transport = transport_class(
            credentials=ga_credentials.AnonymousCredentials(),
            client_info=client_info,
        )
        prep.assert_called_once_with(client_info)


def test_transport_close_rest():
    client = ProposalLineItemServiceClient(
        credentials=ga_credentials.AnonymousCredentials(), transport="rest"
    )
    with mock.patch.object(
        type(getattr(client.transport, "_session")), "close"
    ) as close:
        with client:
            close.assert_not_called()
        close.assert_called_once()


def test_client_ctx():
    transports = [
        "rest",
    ]
    for transport in transports:
        client = ProposalLineItemServiceClient(
            credentials=ga_credentials.AnonymousCredentials(), transport=transport
        )
        # Test client calls underlying transport.
        with mock.patch.object(type(client.transport), "close") as close:
            close.assert_not_called()
            with client:
                pass
            close.assert_called()


@pytest.mark.parametrize(
    "client_class,transport_class",
    [
        (
            ProposalLineItemServiceClient,
            transports.ProposalLineItemServiceRestTransport,
        ),
    ],
)
def test_api_key_credentials(client_class, transport_class):
    with mock.patch.object(
        google.auth._default, "get_api_key_credentials", create=True
    ) as get_api_key_credentials:
        mock_cred = mock.Mock()
        get_api_key_credentials.return_value = mock_cred
        options = client_options.ClientOptions()
        options.api_key = "api_key"
        with mock.patch.object(transport_class, "__init__") as patched:
            patched.return_value = None
            client = client_class(client_options=options)
            patched.assert_called_once_with(
                credentials=mock_cred,
                credentials_file=None,
                host=client._DEFAULT_ENDPOINT_TEMPLATE.format(
                    UNIVERSE_DOMAIN=client._DEFAULT_UNIVERSE
                ),
                scopes=None,
                client_cert_source_for_mtls=None,
                quota_project_id=None,
                client_info=transports.base.DEFAULT_CLIENT_INFO,
                always_use_jwt_access=True,
                api_audience=None,
            )


@pytest.mark.parametrize(
    "supports_default_host,is_concrete,expected_kind,expected_has_default_host",
    [
        pytest.param(
            True,
            True,
            "rest",
            True,
            id="concrete_transport_supports_default_host",
        ),
        pytest.param(
            False,
            False,
            None,
            False,
            id="base_transport_no_default_host",
        ),
    ],
)
def test_proposal_line_item_service_base_transport_wrap_method_modern_api_core(
    monkeypatch,
    supports_default_host,
    is_concrete,
    expected_kind,
    expected_has_default_host,
):
    monkeypatch.setattr(transports.base, "_WRAP_METHOD_SUPPORTS_TRACING", True)
    monkeypatch.setattr(
        transports.base, "_SUPPORTS_DEFAULT_HOST", supports_default_host
    )
    transport_cls = (
        transports.ProposalLineItemServiceRestTransport
        if is_concrete
        else transports.ProposalLineItemServiceTransport
    )
    with mock.patch.object(transports.base.gapic_v1.method, "wrap_method") as mock_wrap:
        transport = transport_cls(credentials=ga_credentials.AnonymousCredentials())
        func = mock.MagicMock()
        transport._wrap_method(func)
        if expected_kind:
            assert mock_wrap.call_args.kwargs["kind"] == expected_kind
        else:
            assert "kind" not in mock_wrap.call_args.kwargs
        assert "client_options" in mock_wrap.call_args.kwargs
        if expected_has_default_host:
            assert mock_wrap.call_args.kwargs["default_host"] == transport._default_host
        else:
            assert "default_host" not in mock_wrap.call_args.kwargs


def test_proposal_line_item_service_base_transport_client_options_none():
    transport = transports.ProposalLineItemServiceTransport(
        host="default.example.com:443",
        credentials=ga_credentials.AnonymousCredentials(),
        client_options=None,
    )
    assert transport._client_options is None
    assert transport._default_host == "default.example.com:443"


@pytest.mark.parametrize(
    "initial_endpoint",
    [
        pytest.param(None, id="unset_api_endpoint"),
        pytest.param("custom.example.com:443", id="explicit_api_endpoint"),
    ],
)
def test_proposal_line_item_service_base_transport_client_options_object(
    initial_endpoint,
):
    options = client_options.ClientOptions(api_endpoint=initial_endpoint)
    transport = transports.ProposalLineItemServiceTransport(
        host="default.example.com:443",
        credentials=ga_credentials.AnonymousCredentials(),
        client_options=options,
    )
    assert transport._client_options is options
    assert transport._client_options.api_endpoint == initial_endpoint
    assert transport._user_provided_channel is False
    assert transport._default_host == "default.example.com:443"


@pytest.mark.parametrize(
    "initial_options,expected_endpoint",
    [
        pytest.param(
            {},
            None,
            id="unset_api_endpoint",
        ),
        pytest.param(
            {"api_endpoint": "custom.example.com:443"},
            "custom.example.com:443",
            id="explicit_api_endpoint",
        ),
    ],
)
def test_proposal_line_item_service_base_transport_client_options_dict(
    initial_options, expected_endpoint
):
    options = dict(initial_options)
    transport = transports.ProposalLineItemServiceTransport(
        host="default.example.com:443",
        credentials=ga_credentials.AnonymousCredentials(),
        client_options=options,
    )
    assert transport._client_options is options
    assert transport._client_options.get("api_endpoint") == expected_endpoint
    assert transport._user_provided_channel is False
    assert transport._default_host == "default.example.com:443"
    assert options == initial_options


def test_proposal_line_item_service_base_transport_default_host_ignored_when_custom_grpc_channel():
    class _CustomChannelTransport(transports.ProposalLineItemServiceTransport):
        def __init__(self, **kwargs):
            self._ignore_credentials = True
            self._user_provided_channel = True
            super().__init__(**kwargs)

    options = client_options.ClientOptions()
    transport = _CustomChannelTransport(
        host="default.example.com:443",
        client_options=options,
    )
    assert transport._client_options is options
    assert transport._client_options.api_endpoint is None
    assert transport._user_provided_channel is True
    assert transport._default_host is None


def test_proposal_line_item_service_base_transport_wrap_method_older_api_core_fallbacks(
    monkeypatch,
):
    monkeypatch.setattr(transports.base, "_WRAP_METHOD_SUPPORTS_TRACING", False)
    with mock.patch.object(transports.base.gapic_v1.method, "wrap_method"):
        transport = transports.ProposalLineItemServiceRestTransport(
            credentials=ga_credentials.AnonymousCredentials()
        )

    # Era 1: Ancient google-api-core (< 2.29.0: can be removed once google-api-core < 2.29.0 is no longer supported)
    monkeypatch.setattr(transports.base, "_WRAP_METHOD_SUPPORTS_KIND", False)
    with mock.patch.object(transports.base.gapic_v1.method, "wrap_method") as mock_wrap:
        func = mock.MagicMock()
        transport._wrap_method(
            func,
            client_options="fake_options",
            method_name="fake_method",
            is_streaming=False,
        )
        kwargs = mock_wrap.call_args.kwargs
        assert "kind" not in kwargs
        assert "client_options" not in kwargs
        assert "method_name" not in kwargs
        assert "is_streaming" not in kwargs

    with mock.patch.object(transports.base.gapic_v1.method, "wrap_method") as mock_wrap:
        base_transport = transports.ProposalLineItemServiceTransport(
            credentials=ga_credentials.AnonymousCredentials()
        )
        func = mock.MagicMock()
        base_transport._wrap_method(
            func,
            client_options="fake_options",
            method_name="fake_method",
            is_streaming=False,
        )
        kwargs = mock_wrap.call_args.kwargs
        assert "kind" not in kwargs
        assert "client_options" not in kwargs
        assert "method_name" not in kwargs
        assert "is_streaming" not in kwargs

    # Era 2: Intermediate google-api-core (>= 2.29.0, < 2.36.0: can be removed once google-api-core < 2.36.0 is no longer supported)
    monkeypatch.setattr(transports.base, "_WRAP_METHOD_SUPPORTS_KIND", True)
    with mock.patch.object(transports.base.gapic_v1.method, "wrap_method") as mock_wrap:
        func = mock.MagicMock()
        transport._wrap_method(
            func,
            client_options="fake_options",
            method_name="fake_method",
            is_streaming=False,
        )
        kwargs = mock_wrap.call_args.kwargs
        assert kwargs.get("kind") == "rest"
        assert "client_options" not in kwargs
        assert "method_name" not in kwargs
        assert "is_streaming" not in kwargs

    with mock.patch.object(transports.base.gapic_v1.method, "wrap_method") as mock_wrap:
        base_transport = transports.ProposalLineItemServiceTransport(
            credentials=ga_credentials.AnonymousCredentials()
        )
        func = mock.MagicMock()
        base_transport._wrap_method(
            func,
            client_options="fake_options",
            method_name="fake_method",
            is_streaming=False,
        )
        kwargs = mock_wrap.call_args.kwargs
        assert "kind" not in kwargs
        assert "client_options" not in kwargs
        assert "method_name" not in kwargs
        assert "is_streaming" not in kwargs


@pytest.mark.parametrize(
    "supports_default_host,is_concrete,expected_kind,expected_has_default_host",
    [
        pytest.param(
            True,
            True,
            "rest",
            True,
            id="concrete_transport_supports_default_host",
        ),
        pytest.param(
            False,
            False,
            None,
            False,
            id="base_transport_no_default_host",
        ),
    ],
)
def test_proposal_line_item_service_base_transport_wrap_async_method_modern_api_core(
    monkeypatch,
    supports_default_host,
    is_concrete,
    expected_kind,
    expected_has_default_host,
):
    monkeypatch.setattr(transports.base, "_ASYNC_WRAP_METHOD_SUPPORTS_TRACING", True)
    monkeypatch.setattr(
        transports.base, "_SUPPORTS_DEFAULT_HOST", supports_default_host
    )
    transport_cls = (
        transports.ProposalLineItemServiceRestTransport
        if is_concrete
        else transports.ProposalLineItemServiceTransport
    )
    with mock.patch.object(
        transports.base.gapic_v1.method_async, "wrap_method"
    ) as mock_wrap:
        transport = transport_cls(credentials=ga_credentials.AnonymousCredentials())
        func = mock.MagicMock()
        transport._wrap_async_method(func)
        if expected_kind:
            assert mock_wrap.call_args.kwargs["kind"] == expected_kind
        else:
            assert "kind" not in mock_wrap.call_args.kwargs
        assert "client_options" in mock_wrap.call_args.kwargs
        if expected_has_default_host:
            assert mock_wrap.call_args.kwargs["default_host"] == transport._default_host
        else:
            assert "default_host" not in mock_wrap.call_args.kwargs


def test_proposal_line_item_service_base_transport_wrap_async_method_older_api_core_fallbacks(
    monkeypatch,
):
    monkeypatch.setattr(transports.base, "_ASYNC_WRAP_METHOD_SUPPORTS_TRACING", False)
    with mock.patch.object(transports.base.gapic_v1.method_async, "wrap_method"):
        transport = transports.ProposalLineItemServiceRestTransport(
            credentials=ga_credentials.AnonymousCredentials()
        )

    # Era 1: Ancient google-api-core (< 2.29.0: can be removed once google-api-core < 2.29.0 is no longer supported)
    monkeypatch.setattr(transports.base, "_ASYNC_WRAP_METHOD_SUPPORTS_KIND", False)
    with mock.patch.object(
        transports.base.gapic_v1.method_async, "wrap_method"
    ) as mock_wrap:
        func = mock.MagicMock()
        transport._wrap_async_method(
            func,
            client_options="fake_options",
            method_name="fake_method",
            is_streaming=False,
        )
        kwargs = mock_wrap.call_args.kwargs
        assert "kind" not in kwargs
        assert "client_options" not in kwargs
        assert "method_name" not in kwargs
        assert "is_streaming" not in kwargs

    with mock.patch.object(
        transports.base.gapic_v1.method_async, "wrap_method"
    ) as mock_wrap:
        base_transport = transports.ProposalLineItemServiceTransport(
            credentials=ga_credentials.AnonymousCredentials()
        )
        func = mock.MagicMock()
        base_transport._wrap_async_method(
            func,
            client_options="fake_options",
            method_name="fake_method",
            is_streaming=False,
        )
        kwargs = mock_wrap.call_args.kwargs
        assert "kind" not in kwargs
        assert "client_options" not in kwargs
        assert "method_name" not in kwargs
        assert "is_streaming" not in kwargs

    # Era 2: Intermediate google-api-core (>= 2.29.0, < 2.36.0: can be removed once google-api-core < 2.36.0 is no longer supported)
    monkeypatch.setattr(transports.base, "_ASYNC_WRAP_METHOD_SUPPORTS_KIND", True)
    with mock.patch.object(
        transports.base.gapic_v1.method_async, "wrap_method"
    ) as mock_wrap:
        func = mock.MagicMock()
        transport._wrap_async_method(
            func,
            client_options="fake_options",
            method_name="fake_method",
            is_streaming=False,
        )
        kwargs = mock_wrap.call_args.kwargs
        assert kwargs.get("kind") == "rest"
        assert "client_options" not in kwargs
        assert "method_name" not in kwargs
        assert "is_streaming" not in kwargs

    with mock.patch.object(
        transports.base.gapic_v1.method_async, "wrap_method"
    ) as mock_wrap:
        base_transport = transports.ProposalLineItemServiceTransport(
            credentials=ga_credentials.AnonymousCredentials()
        )
        func = mock.MagicMock()
        base_transport._wrap_async_method(
            func,
            client_options="fake_options",
            method_name="fake_method",
            is_streaming=False,
        )
        kwargs = mock_wrap.call_args.kwargs
        assert "kind" not in kwargs
        assert "client_options" not in kwargs
        assert "method_name" not in kwargs
        assert "is_streaming" not in kwargs
