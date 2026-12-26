# Copyright 2025 Google LLC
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

import asyncio
import linecache
import warnings
from unittest import mock

import grpc
import grpc.aio
import pytest
from google.api_core import client_info as client_info_lib
from google.api_core import client_options, exceptions
from google.auth import api_key as auth_api_key
from google.auth import credentials as auth_credentials
from google.auth import exceptions as auth_exceptions
from google.auth.credentials import AnonymousCredentials
from google.auth.exceptions import MutualTLSChannelError

from google.cloud import _storage_v2
from google.cloud.storage import __version__
from google.cloud.storage.asyncio import async_grpc_client
from google.cloud.storage.asyncio.async_read_object_stream import (
    _AsyncReadObjectStream,
)

_DEFAULT_CHANNEL_OPTIONS = (
    ("grpc.max_send_message_length", -1),
    ("grpc.max_receive_message_length", -1),
)

_EXPECTED_KEEPALIVE_OPTIONS = (
    ("grpc.keepalive_time_ms", 30000),
    ("grpc.keepalive_timeout_ms", 20000),
    ("grpc.http2.ping_timeout_ms", 20000),
)
_INTERCONNECT_ENV = "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT"
_ARGUMENT_SOURCE = "The attempt_direct_path_xds_over_interconnect argument"
_ENV_SOURCE = f"The {_INTERCONNECT_ENV} environment variable"


@pytest.fixture(autouse=True)
def _hermetic_env(monkeypatch):
    """Keeps the runner's environment from changing host, mTLS, or DirectPath resolution."""
    monkeypatch.delenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", raising=False)
    monkeypatch.delenv("GOOGLE_API_CERTIFICATE_CONFIG", raising=False)
    monkeypatch.delenv(
        "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT", raising=False
    )
    monkeypatch.setenv("GOOGLE_API_USE_CLIENT_CERTIFICATE", "false")
    monkeypatch.setenv("GOOGLE_API_USE_MTLS_ENDPOINT", "auto")
    monkeypatch.delenv("GCP_STORAGE_PYTHON_ENABLE_OTEL_METRICS", raising=False)
    monkeypatch.delenv("GCP_STORAGE_PYTHON_ENABLE_OTEL_DEBUG_METRICS", raising=False)
    monkeypatch.delenv("GCS_PYTHON_CLIENT_ZERO_COPY_BIDI_READ", raising=False)


def _make_credentials(spec=None):
    if spec is None:
        return mock.Mock(
            spec=auth_credentials.Credentials, universe_domain="googleapis.com"
        )
    return mock.Mock(spec=spec)


class _FakeCredentials(auth_credentials.Credentials):
    """Credentials that google-api-core accepts and that are never refreshed."""

    def __init__(self):
        super().__init__()
        self.token = "token"

    def refresh(self, request):
        raise AssertionError("The test must not refresh the credentials.")


def _make_mock_channel():
    mock_channel = mock.MagicMock(spec=grpc.aio.Channel)
    mock_channel._unary_unary_interceptors = []
    return mock_channel


def _example_cert_source():
    return b"example-cert", b"example-key"


def _invoke_factories(
    mock_async_storage_client,
    mock_transport_cls,
    **transport_kwargs,
):
    """Invokes transport and channel factories using StorageGrpcAsyncIOTransport's call shape."""
    transport_factory = mock_async_storage_client.call_args.kwargs["transport"]
    assert callable(transport_factory)
    transport = transport_factory(**transport_kwargs)
    channel_factory = mock_transport_cls.call_args.kwargs["channel"]
    assert callable(channel_factory)
    mock_transport_cls.assert_called_once_with(
        channel=channel_factory, **transport_kwargs
    )
    host = transport_kwargs.get("host", "storage.googleapis.com")
    channel_factory(
        host,
        credentials=transport_kwargs.get("credentials"),
        credentials_file=None,
        scopes=transport_kwargs.get("scopes"),
        ssl_credentials=None,
        quota_project_id=transport_kwargs.get("quota_project_id"),
        options=list(_DEFAULT_CHANNEL_OPTIONS),
    )
    return transport


def _expected_merged_options(primary_user_agent):
    return [
        *_DEFAULT_CHANNEL_OPTIONS,
        ("grpc.primary_user_agent", primary_user_agent),
        *_EXPECTED_KEEPALIVE_OPTIONS,
    ]


class TestAsyncGrpcClient:
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_constructor_default_options(self, mock_async_storage_client):
        # Arrange
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        # Act
        async_grpc_client.AsyncGrpcClient(credentials=mock_creds)

        # Assert
        mock_async_storage_client.get_transport_class.assert_called_once_with(
            "grpc_asyncio"
        )
        kwargs = mock_async_storage_client.call_args.kwargs
        client_info = kwargs["client_info"]
        agent_version = f"gcloud-python/{__version__}"
        assert agent_version in client_info.user_agent
        primary_user_agent = client_info.to_user_agent()
        expected_options = _expected_merged_options(primary_user_agent)

        assert kwargs["credentials"] is mock_creds
        assert kwargs["client_options"] is None
        transport = _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="storage.googleapis.com",
            credentials=mock_creds,
        )
        assert transport is mock_transport_cls.return_value
        mock_transport_cls.create_channel.assert_called_once_with(
            "storage.googleapis.com",
            credentials=mock_creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id=None,
            options=expected_options,
            attempt_direct_path=True,
        )

    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_constructor_with_client_info(self, mock_create_channel):
        mock_create_channel.return_value = _make_mock_channel()
        mock_creds = _make_credentials()
        client_info = client_info_lib.ClientInfo(
            client_library_version="1.2.3",
        )

        async_grpc_client.AsyncGrpcClient(
            credentials=mock_creds, client_info=client_info
        )

        agent_version = f"gcloud-python/{__version__}"
        assert agent_version in client_info.user_agent
        primary_user_agent = client_info.to_user_agent()

        mock_create_channel.assert_called_once()
        assert mock_create_channel.call_args.args[0] == "storage.googleapis.com:443"
        call_kwargs = mock_create_channel.call_args.kwargs
        assert call_kwargs["credentials"] is mock_creds
        assert call_kwargs["attempt_direct_path"] is True
        options = dict(call_kwargs["options"])
        assert options["grpc.primary_user_agent"] == primary_user_agent
        for key, value in _EXPECTED_KEEPALIVE_OPTIONS:
            assert options[key] == value

    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_constructor_with_quota_project_and_endpoint(self, mock_create_channel):
        mock_create_channel.return_value = _make_mock_channel()
        mock_creds = _make_credentials()
        mock_client_options = client_options.ClientOptions(
            api_endpoint="custom-endpoint.com", quota_project_id="my-quota-project"
        )

        client = async_grpc_client.AsyncGrpcClient(
            credentials=mock_creds, client_options=mock_client_options
        )

        assert client.grpc_client.api_endpoint == "custom-endpoint.com"
        mock_create_channel.assert_called_once()
        assert mock_create_channel.call_args.args[0] == "custom-endpoint.com:443"
        call_kwargs = mock_create_channel.call_args.kwargs
        assert call_kwargs["credentials"] is mock_creds
        assert call_kwargs["quota_project_id"] == "my-quota-project"
        assert call_kwargs["attempt_direct_path"] is True
        options = dict(call_kwargs["options"])
        assert options["grpc.max_send_message_length"] == -1
        assert options["grpc.max_receive_message_length"] == -1
        assert f"gcloud-python/{__version__}" in options["grpc.primary_user_agent"]
        for key, value in _EXPECTED_KEEPALIVE_OPTIONS:
            assert options[key] == value

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_constructor_disables_directpath(self, mock_async_storage_client):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        async_grpc_client.AsyncGrpcClient(
            credentials=mock_creds, attempt_direct_path=False
        )

        kwargs = mock_async_storage_client.call_args.kwargs
        client_info = kwargs["client_info"]
        agent_version = f"gcloud-python/{__version__}"
        assert agent_version in client_info.user_agent
        primary_user_agent = client_info.to_user_agent()
        expected_options = _expected_merged_options(primary_user_agent)

        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="storage.googleapis.com",
            credentials=mock_creds,
        )
        mock_transport_cls.create_channel.assert_called_once_with(
            "storage.googleapis.com",
            credentials=mock_creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id=None,
            options=expected_options,
            attempt_direct_path=False,
        )

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_metrics_properties(self, mock_async_storage_client):
        from google.cloud.storage import _opentelemetry_metrics

        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        with mock.patch.multiple(
            _opentelemetry_metrics,
            HAS_OPENTELEMETRY_METRICS=True,
            _ENABLE_METRICS_DEV_GATE=True,
        ):
            client = async_grpc_client.AsyncGrpcClient(
                credentials=mock_creds,
                enable_metrics=True,
                enable_debug_metrics=True,
            )
            assert client.metrics_enabled is True
            assert client.debug_metrics_enabled is True

            client_base_false = async_grpc_client.AsyncGrpcClient(
                credentials=mock_creds,
                enable_metrics=False,
                enable_debug_metrics=True,
            )
            assert client_base_false.metrics_enabled is False
            assert client_base_false.debug_metrics_enabled is True

            client_both_false = async_grpc_client.AsyncGrpcClient(
                credentials=mock_creds,
                enable_metrics=False,
                enable_debug_metrics=False,
            )
            assert client_both_false.metrics_enabled is False
            assert client_both_false.debug_metrics_enabled is False

        with mock.patch.multiple(
            _opentelemetry_metrics,
            HAS_OPENTELEMETRY_METRICS=True,
            _ENABLE_METRICS_DEV_GATE=False,
        ):
            client = async_grpc_client.AsyncGrpcClient(
                credentials=mock_creds,
                enable_metrics=True,
                enable_debug_metrics=True,
            )
            assert client.metrics_enabled is False
            assert client.debug_metrics_enabled is False

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_ctor_w_invalid_enable_metrics_raises_type_error(
        self, mock_async_storage_client
    ):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        with pytest.raises(TypeError):
            async_grpc_client.AsyncGrpcClient(
                credentials=mock_creds,
                enable_metrics="true",
            )
        with pytest.raises(TypeError):
            async_grpc_client.AsyncGrpcClient(
                credentials=mock_creds,
                enable_debug_metrics="true",
            )

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_ctor_metrics_defaults_and_env_fallback(self, mock_async_storage_client):
        from google.cloud.storage import _opentelemetry_metrics

        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        with mock.patch.multiple(
            _opentelemetry_metrics,
            HAS_OPENTELEMETRY_METRICS=True,
            _ENABLE_METRICS_DEV_GATE=True,
        ):
            with mock.patch.dict("os.environ", {}, clear=True):
                client = async_grpc_client.AsyncGrpcClient(credentials=mock_creds)
                assert client._enable_metrics is None
                assert client._enable_debug_metrics is None
                assert client.metrics_enabled is False
                assert client.debug_metrics_enabled is False

            with mock.patch.dict(
                "os.environ",
                {
                    "GCP_STORAGE_PYTHON_ENABLE_OTEL_METRICS": "true",
                    "GCP_STORAGE_PYTHON_ENABLE_OTEL_DEBUG_METRICS": "true",
                },
                clear=True,
            ):
                client = async_grpc_client.AsyncGrpcClient(credentials=mock_creds)
                assert client.metrics_enabled is True
                assert client.debug_metrics_enabled is True

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_grpc_client_property(self, mock_grpc_gapic_client):
        # Arrange
        mock_transport_cls = mock.MagicMock()
        mock_grpc_gapic_client.get_transport_class.return_value = mock_transport_cls
        channel_sentinel = mock.sentinel.channel
        mock_transport_cls.create_channel.return_value = channel_sentinel
        mock_transport_instance = mock.sentinel.transport
        mock_transport_cls.return_value = mock_transport_instance

        mock_creds = _make_credentials()
        # Use a real ClientInfo instance instead of a mock to properly test user agent logic
        client_info = client_info_lib.ClientInfo(user_agent="test-user-agent")
        mock_client_options = mock.sentinel.client_options
        mock_attempt_direct_path = mock.sentinel.attempt_direct_path

        # Act
        client = async_grpc_client.AsyncGrpcClient(
            credentials=mock_creds,
            client_info=client_info,
            client_options=mock_client_options,
            attempt_direct_path=mock_attempt_direct_path,
        )
        retrieved_client = client.grpc_client  # This is what is being tested

        # Assert - verify that gcloud-python agent version was added
        agent_version = f"gcloud-python/{__version__}"
        assert agent_version in client_info.user_agent
        # Also verify original user_agent is still there
        assert "test-user-agent" in client_info.user_agent

        primary_user_agent = client_info.to_user_agent()
        expected_options = _expected_merged_options(primary_user_agent)

        kwargs = mock_grpc_gapic_client.call_args.kwargs
        assert kwargs["credentials"] is mock_creds
        assert kwargs["client_info"] is client_info
        assert kwargs["client_options"] is mock_client_options
        transport = _invoke_factories(
            mock_grpc_gapic_client,
            mock_transport_cls,
            host="storage.googleapis.com",
            credentials=mock_creds,
        )
        assert transport is mock_transport_instance
        mock_transport_cls.create_channel.assert_called_once_with(
            "storage.googleapis.com",
            credentials=mock_creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id=None,
            options=expected_options,
            attempt_direct_path=mock_attempt_direct_path,
        )
        assert retrieved_client is mock_grpc_gapic_client.return_value

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    @mock.patch(
        "google.cloud.storage.asyncio.async_grpc_client.grpc.aio.insecure_channel"
    )
    def test_grpc_client_with_anon_creds(
        self, mock_insecure_channel, mock_async_storage_client
    ):
        # Arrange
        mock_channel = mock.MagicMock()
        mock_insecure_channel.return_value = mock_channel

        # Act
        client = async_grpc_client.AsyncGrpcClient(
            client_options=client_options.ClientOptions(
                api_endpoint="my-grpc-endpoint"
            ),
            credentials=AnonymousCredentials(),
        )

        # Assert
        assert client.grpc_client is mock_async_storage_client.return_value
        mock_insecure_channel.assert_called_once_with("my-grpc-endpoint")

        kwargs = mock_async_storage_client.call_args.kwargs
        transport = kwargs["transport"]
        assert isinstance(transport._credentials, AnonymousCredentials)

    def test_grpc_client_with_anon_creds_no_client_options(self):
        # Act & Assert
        message = "Either client_options or `client_option.api_endpoint` is None. Please provide api_endpoint when `AnonymousCredentials` is used "
        with pytest.raises(ValueError, match=message):
            async_grpc_client.AsyncGrpcClient(
                credentials=AnonymousCredentials(),
            )

    def test_grpc_client_with_anon_creds_empty_client_options(self):
        # Act & Assert
        message = "Either client_options or `client_option.api_endpoint` is None. Please provide api_endpoint when `AnonymousCredentials` is used "
        with pytest.raises(ValueError, match=message):
            async_grpc_client.AsyncGrpcClient(
                client_options=client_options.ClientOptions(),
                credentials=AnonymousCredentials(),
            )

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_user_agent_with_custom_client_info(self, mock_async_storage_client):
        """Test that gcloud-python user agent is appended to existing user agent.

        Regression test similar to test__http.py::TestConnection::test_duplicate_user_agent
        """
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        # Create a client_info with an existing user_agent
        client_info = client_info_lib.ClientInfo(user_agent="custom-app/1.0")

        # Act
        async_grpc_client.AsyncGrpcClient(
            credentials=mock_creds,
            client_info=client_info,
        )

        # Assert - verify that gcloud-python version was appended
        agent_version = f"gcloud-python/{__version__}"
        expected_user_agent = f"custom-app/1.0 {agent_version} "
        assert client_info.user_agent == expected_user_agent

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    @pytest.mark.asyncio
    async def test_delete_object(self, mock_async_storage_client):
        # Arrange
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_gapic_client = mock.AsyncMock()
        mock_async_storage_client.return_value = mock_gapic_client

        client = async_grpc_client.AsyncGrpcClient(credentials=_make_credentials())

        bucket_name = "bucket"
        object_name = "object"
        generation = 123
        if_generation_match = 456
        if_generation_not_match = 789
        if_metageneration_match = 111
        if_metageneration_not_match = 222

        # New parameters
        metadata = (("x-goog-api-client", "test-ua"),)
        timeout = 10.0
        retry = mock.Mock()

        # Act
        await client.delete_object(
            bucket_name,
            object_name,
            generation=generation,
            if_generation_match=if_generation_match,
            if_generation_not_match=if_generation_not_match,
            if_metageneration_match=if_metageneration_match,
            if_metageneration_not_match=if_metageneration_not_match,
            metadata=metadata,
            timeout=timeout,
            retry=retry,
        )

        # Assert
        call_args, call_kwargs = mock_gapic_client.delete_object.call_args
        request = call_kwargs["request"]
        assert request.bucket == "projects/_/buckets/bucket"
        assert request.object == "object"
        assert request.generation == generation
        assert request.if_generation_match == if_generation_match
        assert request.if_generation_not_match == if_generation_not_match
        assert request.if_metageneration_match == if_metageneration_match
        assert request.if_metageneration_not_match == if_metageneration_not_match
        assert call_kwargs["metadata"] == metadata
        assert call_kwargs["timeout"] == timeout
        assert call_kwargs["retry"] == retry

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    @pytest.mark.asyncio
    async def test_get_object(self, mock_async_storage_client):
        # Arrange
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_gapic_client = mock.AsyncMock()
        mock_async_storage_client.return_value = mock_gapic_client

        client = async_grpc_client.AsyncGrpcClient(credentials=_make_credentials())

        bucket_name = "bucket"
        object_name = "object"

        # Act
        await client.get_object(
            bucket_name,
            object_name,
        )

        # Assert
        call_args, call_kwargs = mock_gapic_client.get_object.call_args
        request = call_kwargs["request"]
        assert request.bucket == "projects/_/buckets/bucket"
        assert request.object == "object"
        assert request.soft_deleted is False

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    @pytest.mark.asyncio
    async def test_get_object_with_all_parameters(self, mock_async_storage_client):
        # Arrange
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_gapic_client = mock.AsyncMock()
        mock_async_storage_client.return_value = mock_gapic_client

        client = async_grpc_client.AsyncGrpcClient(credentials=_make_credentials())

        bucket_name = "bucket"
        object_name = "object"
        generation = 123
        if_generation_match = 456
        if_generation_not_match = 789
        if_metageneration_match = 111
        if_metageneration_not_match = 222
        soft_deleted = True

        # New parameters
        metadata = (("x-goog-api-client", "test-ua"),)
        timeout = 10.0
        retry = mock.Mock()

        # Act
        await client.get_object(
            bucket_name,
            object_name,
            generation=generation,
            if_generation_match=if_generation_match,
            if_generation_not_match=if_generation_not_match,
            if_metageneration_match=if_metageneration_match,
            if_metageneration_not_match=if_metageneration_not_match,
            soft_deleted=soft_deleted,
            metadata=metadata,
            timeout=timeout,
            retry=retry,
        )

        # Assert
        call_args, call_kwargs = mock_gapic_client.get_object.call_args
        request = call_kwargs["request"]
        assert request.bucket == "projects/_/buckets/bucket"
        assert request.object == "object"
        assert request.generation == generation
        assert request.if_generation_match == if_generation_match
        assert request.if_generation_not_match == if_generation_not_match
        assert request.if_metageneration_match == if_metageneration_match
        assert request.if_metageneration_not_match == if_metageneration_not_match
        assert request.soft_deleted is True
        assert call_kwargs["metadata"] == metadata
        assert call_kwargs["timeout"] == timeout
        assert call_kwargs["retry"] == retry

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "invalid_metadata, expected_exc",
        [
            ("not-a-sequence", TypeError),
            ([("key_only",)], ValueError),
            ([("too", "many", "items")], ValueError),
            ([(123, "val")], TypeError),
            ([("key", 456)], TypeError),
        ],
    )
    async def test_delete_object_invalid_metadata(self, invalid_metadata, expected_exc):
        client = async_grpc_client.AsyncGrpcClient(credentials=_make_credentials())
        with pytest.raises(expected_exc):
            await client.delete_object("bucket", "object", metadata=invalid_metadata)

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "invalid_metadata, expected_exc",
        [
            ("not-a-sequence", TypeError),
            ([("key_only",)], ValueError),
            ([("too", "many", "items")], ValueError),
            ([(123, "val")], TypeError),
            ([("key", 456)], TypeError),
        ],
    )
    async def test_get_object_invalid_metadata(self, invalid_metadata, expected_exc):
        client = async_grpc_client.AsyncGrpcClient(credentials=_make_credentials())
        with pytest.raises(expected_exc):
            await client.get_object("bucket", "object", metadata=invalid_metadata)

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_async_grpc_client_attempt_direct_path_xds_over_interconnect(
        self, mock_async_storage_client
    ):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        async_grpc_client.AsyncGrpcClient(
            credentials=mock_creds,
            attempt_direct_path_xds_over_interconnect=True,
        )

        kwargs = mock_async_storage_client.call_args.kwargs
        client_info = kwargs["client_info"]
        primary_user_agent = client_info.to_user_agent()
        expected_options = _expected_merged_options(primary_user_agent)

        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="storage.googleapis.com",
            credentials=mock_creds,
        )
        mock_transport_cls.create_channel.assert_called_once_with(
            "storage-direct.googleapis.com",
            credentials=mock_creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id=None,
            options=expected_options,
            attempt_direct_path=True,
            attempt_direct_path_xds_over_interconnect=True,
        )

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_create_gapic_client_custom_client_options_with_interconnect(
        self, mock_async_storage_client
    ):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        client_options_obj = client_options.ClientOptions(
            api_endpoint="custom.endpoint.com",
            quota_project_id="my-quota-proj",
        )
        async_grpc_client.AsyncGrpcClient(
            credentials=mock_creds,
            client_options=client_options_obj,
            attempt_direct_path_xds_over_interconnect=True,
        )

        kwargs = mock_async_storage_client.call_args.kwargs
        client_info = kwargs["client_info"]
        primary_user_agent = client_info.to_user_agent()
        expected_options = _expected_merged_options(primary_user_agent)

        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="custom.endpoint.com",
            quota_project_id="my-quota-proj",
            credentials=mock_creds,
        )
        mock_transport_cls.create_channel.assert_called_once_with(
            "custom.endpoint.com",
            credentials=mock_creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id="my-quota-proj",
            options=expected_options,
            attempt_direct_path=True,
            attempt_direct_path_xds_over_interconnect=True,
        )

    @pytest.mark.parametrize(
        "env,opts,expected_api_endpoint,expected_target,expected_quota_project",
        [
            pytest.param(
                {"GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT": "true"},
                {"universe_domain": "example.com"},
                "storage.example.com",
                "storage.example.com:443",
                None,
                id="option_universe",
            ),
            pytest.param(
                {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "example.com"},
                None,
                "storage.example.com",
                "storage.example.com:443",
                None,
                id="env_universe",
            ),
            pytest.param(
                {},
                client_options.ClientOptions(
                    universe_domain="example.com",
                    api_endpoint="custom.example.com:443",
                    quota_project_id="example-project",
                ),
                "custom.example.com:443",
                "custom.example.com:443",
                "example-project",
                id="explicit_endpoint",
            ),
        ],
    )
    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_universe_domain_routing_and_direct_path_disabled(
        self,
        mock_create_channel,
        env,
        opts,
        expected_api_endpoint,
        expected_target,
        expected_quota_project,
    ):
        mock_create_channel.return_value = _make_mock_channel()
        mock_creds = _make_credentials()
        mock_creds.universe_domain = "example.com"

        with (
            mock.patch.dict("os.environ", env),
            pytest.warns(UserWarning, match="is ignored for the universe domain"),
        ):
            client = async_grpc_client.AsyncGrpcClient(
                credentials=mock_creds,
                client_options=opts,
                attempt_direct_path=True,
                attempt_direct_path_xds_over_interconnect=True,
            )

        assert client.universe_domain == "example.com"
        assert client.grpc_client.universe_domain == "example.com"
        assert client.grpc_client.api_endpoint == expected_api_endpoint
        mock_create_channel.assert_called_once()
        assert mock_create_channel.call_args.args[0] == expected_target
        call_kwargs = mock_create_channel.call_args.kwargs
        assert call_kwargs["credentials"] is mock_creds
        assert call_kwargs["quota_project_id"] == expected_quota_project
        assert call_kwargs["attempt_direct_path"] is False
        assert call_kwargs["attempt_direct_path_xds_over_interconnect"] is False

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_empty_universe_domain_error(self, mock_async_storage_client):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls

        with pytest.raises(
            ValueError, match="Universe Domain cannot be an empty string"
        ):
            async_grpc_client.AsyncGrpcClient(
                credentials=_make_credentials(),
                client_options=client_options.ClientOptions(universe_domain=""),
            )
        mock_transport_cls.create_channel.assert_not_called()

    @mock.patch("google.auth.default")
    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_universe_domain_validation_errors(
        self, mock_create_channel, mock_auth_default
    ):
        other_creds = _make_credentials()
        other_creds.universe_domain = "example.com"
        mock_auth_default.return_value = (other_creds, "test-project")

        with pytest.raises(ValueError, match="example.com"):
            async_grpc_client.AsyncGrpcClient(credentials=other_creds)
        with pytest.raises(ValueError, match="example.com"):
            async_grpc_client.AsyncGrpcClient()
        mock_create_channel.assert_not_called()

    @mock.patch("google.auth.load_credentials_from_file")
    @mock.patch("google.auth.default")
    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_credentials_from_client_options_and_adc(
        self, mock_create_channel, mock_auth_default, mock_load_creds
    ):
        mock_create_channel.return_value = _make_mock_channel()
        mock_creds = _make_credentials()
        mock_auth_default.return_value = (mock_creds, "test-project")
        scopes = ["https://www.googleapis.com/auth/devstorage.read_only"]

        async_grpc_client.AsyncGrpcClient(
            client_options={"scopes": scopes, "quota_project_id": "example-qp"}
        )

        mock_auth_default.assert_called_once_with(
            scopes=scopes,
            quota_project_id="example-qp",
            default_scopes=_storage_v2.StorageAsyncClient.get_transport_class(
                "grpc_asyncio"
            ).AUTH_SCOPES,
        )
        assert mock_create_channel.call_args.kwargs["credentials"] is mock_creds
        assert mock_create_channel.call_args.kwargs["scopes"] == scopes
        assert mock_create_channel.call_args.kwargs["quota_project_id"] == "example-qp"

        mock_auth_default.reset_mock()
        mock_auth_default.side_effect = auth_exceptions.DefaultCredentialsError(
            "no adc"
        )
        mock_load_creds.return_value = (mock_creds, "test-project")
        mock_create_channel.reset_mock()

        async_grpc_client.AsyncGrpcClient(
            client_options={
                "credentials_file": "example-credentials.json",
                "scopes": scopes,
            }
        )

        mock_auth_default.assert_not_called()
        assert mock_create_channel.call_args.kwargs["credentials"] is mock_creds
        assert mock_create_channel.call_args.kwargs["scopes"] == scopes

        mock_create_channel.reset_mock()
        with pytest.raises(ValueError, match="example.com"):
            async_grpc_client.AsyncGrpcClient(
                client_options={
                    "credentials_file": "example-credentials.json",
                    "universe_domain": "example.com",
                }
            )
        mock_create_channel.assert_not_called()

        async_grpc_client.AsyncGrpcClient(client_options={"api_key": "example-api-key"})

        mock_auth_default.assert_not_called()
        channel_creds = mock_create_channel.call_args.kwargs["credentials"]
        assert isinstance(channel_creds, auth_api_key.Credentials)
        assert channel_creds.token == "example-api-key"

    @pytest.mark.parametrize("creds_universe", ["__missing__", None, 123])
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_universe_domain_validation_unusable_creds(
        self, mock_async_storage_client, creds_universe
    ):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        creds = _make_credentials()
        if creds_universe == "__missing__":
            del creds.universe_domain
        else:
            creds.universe_domain = creds_universe

        with pytest.raises(ValueError, match="does not match"):
            async_grpc_client.AsyncGrpcClient(
                credentials=creds,
                client_options={"universe_domain": "example.com"},
            )
        mock_transport_cls.create_channel.assert_not_called()

    @pytest.mark.parametrize(
        "creds_factory",
        [mock.Mock, lambda: mock.Mock(spec=auth_credentials.Credentials)],
    )
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_unconfigured_mock_credentials_allowed(
        self, mock_async_storage_client, creds_factory
    ):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = creds_factory()

        client = async_grpc_client.AsyncGrpcClient(credentials=mock_creds)

        assert client.universe_domain == "googleapis.com"
        kwargs = mock_async_storage_client.call_args.kwargs
        assert kwargs["credentials"] is mock_creds
        primary_ua = kwargs["client_info"].to_user_agent()
        expected_options = _expected_merged_options(primary_ua)
        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="storage.googleapis.com",
            credentials=mock_creds,
        )
        mock_transport_cls.create_channel.assert_called_once_with(
            "storage.googleapis.com",
            credentials=mock_creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id=None,
            options=expected_options,
            attempt_direct_path=True,
        )

    @pytest.mark.parametrize(
        "env,universe_opt,expected",
        [
            ({}, "example.com", "example.com"),
            ({"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "example.com"}, None, "example.com"),
            ({}, None, "googleapis.com"),
        ],
    )
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    @mock.patch(
        "google.cloud.storage.asyncio.async_grpc_client.grpc.aio.insecure_channel"
    )
    def test_anonymous_credentials_universe_domain(
        self,
        mock_insecure_channel,
        mock_async_storage_client,
        env,
        universe_opt,
        expected,
    ):
        with mock.patch.dict("os.environ", env):
            client = async_grpc_client.AsyncGrpcClient(
                client_options=client_options.ClientOptions(
                    api_endpoint="localhost:8888", universe_domain=universe_opt
                ),
                credentials=AnonymousCredentials(),
            )

        assert client.universe_domain == expected
        mock_insecure_channel.assert_called_once_with("localhost:8888")

    @pytest.mark.parametrize(
        "env,opts,has_default_cert,expected_api_endpoint,expected_target,expected_direct_path,expect_ssl",
        [
            pytest.param(
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "auto",
                },
                {"client_cert_source": _example_cert_source},
                False,
                "storage.mtls.googleapis.com",
                "storage.mtls.googleapis.com:443",
                False,
                True,
                id="cert_flag_true_auto_explicit_source",
            ),
            pytest.param(
                {"GOOGLE_API_USE_MTLS_ENDPOINT": "always"},
                None,
                False,
                "storage.mtls.googleapis.com",
                "storage.mtls.googleapis.com:443",
                False,
                False,
                id="mtls_always_no_cert",
            ),
            pytest.param(
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "never",
                },
                client_options.ClientOptions(client_cert_source=_example_cert_source),
                False,
                "storage.googleapis.com",
                "storage.googleapis.com:443",
                False,
                True,
                id="cert_flag_true_never_explicit_source",
            ),
            pytest.param(
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "always",
                },
                client_options.ClientOptions(
                    api_endpoint="custom.example.com:443",
                    client_cert_source=_example_cert_source,
                ),
                False,
                "custom.example.com:443",
                "custom.example.com:443",
                False,
                True,
                id="cert_flag_true_always_custom_endpoint",
            ),
            pytest.param(
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "auto",
                },
                None,
                True,
                "storage.mtls.googleapis.com",
                "storage.mtls.googleapis.com:443",
                False,
                True,
                id="cert_flag_true_auto_default_cert",
            ),
            pytest.param(
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "auto",
                },
                None,
                False,
                "storage.googleapis.com",
                "storage.googleapis.com:443",
                True,
                False,
                id="cert_flag_true_auto_no_cert",
            ),
            pytest.param(
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "false",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "auto",
                },
                client_options.ClientOptions(client_cert_source=_example_cert_source),
                False,
                "storage.googleapis.com",
                "storage.googleapis.com:443",
                True,
                False,
                id="cert_flag_false_auto_explicit_source",
            ),
            pytest.param(
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "false",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "auto",
                },
                None,
                True,
                "storage.googleapis.com",
                "storage.googleapis.com:443",
                True,
                False,
                id="cert_flag_false_auto_default_cert",
            ),
        ],
    )
    @mock.patch("grpc.ssl_channel_credentials")
    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_mtls_channel_configuration(
        self,
        mock_create_channel,
        mock_ssl_channel_credentials,
        env,
        opts,
        has_default_cert,
        expected_api_endpoint,
        expected_target,
        expected_direct_path,
        expect_ssl,
    ):
        mock_create_channel.return_value = _make_mock_channel()
        mock_creds = _make_credentials()
        mock_ssl_creds = mock.sentinel.ssl_credentials
        mock_ssl_channel_credentials.return_value = mock_ssl_creds

        with (
            mock.patch.dict("os.environ", env),
            mock.patch(
                "google.auth.transport.mtls.has_default_client_cert_source",
                return_value=has_default_cert,
            ),
            mock.patch(
                "google.auth.transport.mtls.default_client_cert_source",
                return_value=_example_cert_source,
            ),
        ):
            client = async_grpc_client.AsyncGrpcClient(
                credentials=mock_creds,
                client_options=opts,
            )

        assert client.grpc_client.api_endpoint == expected_api_endpoint
        mock_create_channel.assert_called_once()
        assert mock_create_channel.call_args.args[0] == expected_target
        call_kwargs = mock_create_channel.call_args.kwargs
        assert call_kwargs["credentials"] is mock_creds
        assert call_kwargs["quota_project_id"] is None
        assert call_kwargs["attempt_direct_path"] is expected_direct_path
        if expect_ssl:
            mock_ssl_channel_credentials.assert_called_once_with(
                certificate_chain=b"example-cert", private_key=b"example-key"
            )
            assert call_kwargs["ssl_credentials"] is mock_ssl_creds
        else:
            mock_ssl_channel_credentials.assert_not_called()
            assert call_kwargs["ssl_credentials"] is None

        raw_options = call_kwargs["options"]
        assert len({key for key, _ in raw_options}) == len(raw_options)
        options = dict(raw_options)
        assert options["grpc.max_send_message_length"] == -1
        assert options["grpc.max_receive_message_length"] == -1
        assert f"gcloud-python/{__version__}" in options["grpc.primary_user_agent"]
        for key, value in _EXPECTED_KEEPALIVE_OPTIONS:
            assert options[key] == value

    @pytest.mark.parametrize(
        "env,opts,interconnect_opt,expected_target,expect_ssl",
        [
            pytest.param(
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "auto",
                },
                {"client_cert_source": _example_cert_source},
                True,
                "storage.mtls.googleapis.com:443",
                True,
                id="mtls_endpoint_with_cert",
            ),
            pytest.param(
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "auto",
                    _INTERCONNECT_ENV: "true",
                },
                {"client_cert_source": _example_cert_source},
                None,
                "storage.mtls.googleapis.com:443",
                True,
                id="mtls_endpoint_with_cert_and_interconnect_env",
            ),
            pytest.param(
                {"GOOGLE_API_USE_MTLS_ENDPOINT": "always"},
                None,
                True,
                "storage.mtls.googleapis.com:443",
                False,
                id="mtls_endpoint_always_no_cert",
            ),
            pytest.param(
                {},
                {"api_endpoint": "https://storage.mtls.googleapis.com"},
                True,
                "https://storage.mtls.googleapis.com",
                False,
                id="explicit_https_mtls_endpoint_no_cert",
            ),
            pytest.param(
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "never",
                },
                client_options.ClientOptions(client_cert_source=_example_cert_source),
                True,
                "storage.googleapis.com:443",
                True,
                id="ssl_creds_with_mtls_never",
            ),
        ],
    )
    @mock.patch("grpc.ssl_channel_credentials")
    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_mtls_disables_interconnect(
        self,
        mock_create_channel,
        mock_ssl_channel_credentials,
        env,
        opts,
        interconnect_opt,
        expected_target,
        expect_ssl,
    ):
        mock_create_channel.return_value = _make_mock_channel()
        mock_ssl_creds = mock.sentinel.ssl_credentials
        mock_ssl_channel_credentials.return_value = mock_ssl_creds

        with mock.patch.dict("os.environ", env):
            async_grpc_client.AsyncGrpcClient(
                credentials=_make_credentials(),
                client_options=opts,
                attempt_direct_path_xds_over_interconnect=interconnect_opt,
            )

        mock_create_channel.assert_called_once()
        assert mock_create_channel.call_args.args[0] == expected_target
        call_kwargs = mock_create_channel.call_args.kwargs
        assert call_kwargs["attempt_direct_path"] is False
        assert call_kwargs["attempt_direct_path_xds_over_interconnect"] is False
        if expect_ssl:
            assert call_kwargs["ssl_credentials"] is mock_ssl_creds
        else:
            assert call_kwargs["ssl_credentials"] is None

    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_real_gapic_client_integration_interconnect(self, mock_create_channel):
        mock_create_channel.return_value = _make_mock_channel()
        client = async_grpc_client.AsyncGrpcClient(
            credentials=_make_credentials(),
            attempt_direct_path_xds_over_interconnect=True,
        )
        assert client.universe_domain == "googleapis.com"
        assert client.grpc_client.api_endpoint == "storage.googleapis.com"
        assert (
            mock_create_channel.call_args.args[0] == "storage-direct.googleapis.com:443"
        )
        kwargs = mock_create_channel.call_args.kwargs
        assert kwargs["attempt_direct_path"] is True
        assert kwargs["attempt_direct_path_xds_over_interconnect"] is True
        for option in _EXPECTED_KEEPALIVE_OPTIONS:
            assert option in kwargs["options"]

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_universe_domain_and_interconnect_from_env(self, mock_async_storage_client):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        creds = _make_credentials()
        creds.universe_domain = "example.com"
        env = {
            "GOOGLE_CLOUD_UNIVERSE_DOMAIN": "example.com",
            "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT": "true",
        }

        with mock.patch.dict("os.environ", env):
            with pytest.warns(UserWarning, match="is ignored for the universe domain"):
                client = async_grpc_client.AsyncGrpcClient(credentials=creds)

        assert client.universe_domain == "example.com"
        primary_ua = mock_async_storage_client.call_args.kwargs[
            "client_info"
        ].to_user_agent()
        expected_options = _expected_merged_options(primary_ua)
        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="storage.example.com",
            credentials=creds,
        )
        mock_transport_cls.create_channel.assert_called_once_with(
            "storage.example.com",
            credentials=creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id=None,
            options=expected_options,
            attempt_direct_path=False,
            attempt_direct_path_xds_over_interconnect=False,
        )

    @staticmethod
    def _make_client_w_mock_transport(
        mock_async_storage_client, universe_domain=None, **kwargs
    ):
        """Builds an ``AsyncGrpcClient`` and returns it with the mocked transport class."""
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        creds = _make_credentials()
        if universe_domain is not None:
            creds.universe_domain = universe_domain
            kwargs["client_options"] = {"universe_domain": universe_domain}

        client = async_grpc_client.AsyncGrpcClient(credentials=creds, **kwargs)
        return client, mock_transport_cls

    @pytest.mark.parametrize(
        "option, env, expected_enabled, expected_host",
        [
            pytest.param(
                True,
                {_INTERCONNECT_ENV: "false"},
                True,
                "storage-direct.googleapis.com",
                id="argument_true_over_env_var_false",
            ),
            pytest.param(
                False,
                {_INTERCONNECT_ENV: "true"},
                False,
                "storage.googleapis.com",
                id="argument_false_over_env_var_true",
            ),
            # The variable is not read, so its value is not validated.
            pytest.param(
                True,
                {_INTERCONNECT_ENV: "invalid"},
                True,
                "storage-direct.googleapis.com",
                id="argument_w_invalid_env_var",
            ),
            pytest.param(
                False, {}, False, "storage.googleapis.com", id="argument_false"
            ),
        ],
    )
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_interconnect_argument_takes_precedence_over_env_var(
        self, mock_async_storage_client, option, env, expected_enabled, expected_host
    ):
        with mock.patch.dict("os.environ", env):
            _, mock_transport_cls = self._make_client_w_mock_transport(
                mock_async_storage_client,
                attempt_direct_path_xds_over_interconnect=option,
            )

        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="storage.googleapis.com",
            credentials=mock_async_storage_client.call_args.kwargs["credentials"],
        )
        # The resolved value is passed explicitly, so that google-api-core does
        # not read the variable itself.
        mock_transport_cls.create_channel.assert_called_once()
        assert mock_transport_cls.create_channel.call_args.args[0] == expected_host
        channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert channel_kwargs["attempt_direct_path"] is True
        assert (
            channel_kwargs["attempt_direct_path_xds_over_interconnect"]
            is expected_enabled
        )

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_non_bool_interconnect_argument_raises(self, mock_async_storage_client):
        with pytest.raises(TypeError, match="must be a boolean or None"):
            self._make_client_w_mock_transport(
                mock_async_storage_client,
                attempt_direct_path_xds_over_interconnect="false",
            )

        transport_cls = mock_async_storage_client.get_transport_class.return_value
        transport_cls.create_channel.assert_not_called()

    @pytest.mark.parametrize(
        "option, expected_host, expected_force_xds",
        [
            # google-api-core reads the variable itself unless the client
            # passes an explicit value.
            pytest.param(
                False,
                "storage.googleapis.com",
                False,
                id="argument_false_over_env_var_true",
            ),
            pytest.param(
                True, "storage-direct.googleapis.com", True, id="argument_true"
            ),
        ],
    )
    @mock.patch("grpc.aio.secure_channel", autospec=True)
    def test_interconnect_w_google_api_core_create_channel(
        self, mock_secure_channel, option, expected_host, expected_force_xds
    ):
        # Only the gRPC channel constructor is replaced, so the keyword
        # reaches ``create_channel`` of the installed google-api-core.
        mock_channel = mock.MagicMock(spec=grpc.aio.Channel)
        mock_channel._unary_unary_interceptors = []
        mock_secure_channel.return_value = mock_channel

        with mock.patch.dict("os.environ", {_INTERCONNECT_ENV: "true"}):
            async_grpc_client.AsyncGrpcClient(
                credentials=_FakeCredentials(),
                attempt_direct_path_xds_over_interconnect=option,
            )

        mock_secure_channel.assert_called_once()
        target = mock_secure_channel.call_args.args[0]
        assert expected_host in target
        assert ("force-xds" in target) is expected_force_xds

    @pytest.mark.parametrize(
        "kwargs, env",
        [
            pytest.param(
                {"attempt_direct_path_xds_over_interconnect": True}, {}, id="argument"
            ),
            pytest.param({}, {_INTERCONNECT_ENV: "true"}, id="env_var"),
        ],
    )
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_interconnect_turns_direct_path_on(
        self, mock_async_storage_client, kwargs, env
    ):
        with mock.patch.dict("os.environ", env):
            _, mock_transport_cls = self._make_client_w_mock_transport(
                mock_async_storage_client, attempt_direct_path=False, **kwargs
            )

        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="storage.googleapis.com",
            credentials=mock_async_storage_client.call_args.kwargs["credentials"],
        )
        mock_transport_cls.create_channel.assert_called_once()
        assert (
            mock_transport_cls.create_channel.call_args.args[0]
            == "storage-direct.googleapis.com"
        )
        channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert channel_kwargs["attempt_direct_path"] is True
        assert channel_kwargs["attempt_direct_path_xds_over_interconnect"] is True

    @pytest.mark.parametrize(
        "kwargs, env, expected_source",
        [
            pytest.param(
                {"attempt_direct_path_xds_over_interconnect": True},
                {},
                _ARGUMENT_SOURCE,
                id="argument",
            ),
            pytest.param({}, {_INTERCONNECT_ENV: "true"}, _ENV_SOURCE, id="env_var"),
            # The variable is not read when the argument is passed, so it is
            # not named as the source.
            pytest.param(
                {"attempt_direct_path_xds_over_interconnect": True},
                {_INTERCONNECT_ENV: "true"},
                _ARGUMENT_SOURCE,
                id="argument_w_env_var_true",
            ),
        ],
    )
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_interconnect_outside_default_universe_warns(
        self, mock_async_storage_client, kwargs, env, expected_source
    ):
        with mock.patch.dict("os.environ", env):
            with pytest.warns(UserWarning) as record:
                client, mock_transport_cls = self._make_client_w_mock_transport(
                    mock_async_storage_client, universe_domain="example.com", **kwargs
                )

        assert len(record) == 1
        message = str(record[0].message)
        assert message.startswith(expected_source)
        assert "'example.com'" in message
        # The warning points at the line that builds the client.
        assert record[0].filename == __file__
        source_line = linecache.getline(__file__, record[0].lineno)
        assert "async_grpc_client.AsyncGrpcClient(" in source_line
        assert client.universe_domain == "example.com"
        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="storage.example.com",
            credentials=mock_async_storage_client.call_args.kwargs["credentials"],
        )
        mock_transport_cls.create_channel.assert_called_once()
        assert (
            mock_transport_cls.create_channel.call_args.args[0] == "storage.example.com"
        )
        channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert channel_kwargs["attempt_direct_path"] is False
        assert channel_kwargs["attempt_direct_path_xds_over_interconnect"] is False

    @pytest.mark.parametrize(
        "kwargs, env, expected_interconnect_kwargs",
        [
            # Neither the argument nor the variable is set, so the keyword is
            # left out. google-api-core then has no variable to read.
            pytest.param({}, {}, {}, id="defaults"),
            pytest.param(
                {},
                {_INTERCONNECT_ENV: "false"},
                {"attempt_direct_path_xds_over_interconnect": False},
                id="env_var_false",
            ),
            pytest.param(
                {"attempt_direct_path_xds_over_interconnect": False},
                {_INTERCONNECT_ENV: "true"},
                {"attempt_direct_path_xds_over_interconnect": False},
                id="argument_false_over_env_var_true",
            ),
        ],
    )
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_no_interconnect_request_outside_default_universe_is_silent(
        self, mock_async_storage_client, kwargs, env, expected_interconnect_kwargs
    ):
        with mock.patch.dict("os.environ", env), warnings.catch_warnings():
            warnings.simplefilter("error")
            _, mock_transport_cls = self._make_client_w_mock_transport(
                mock_async_storage_client, universe_domain="example.com", **kwargs
            )

        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="storage.example.com",
            credentials=mock_async_storage_client.call_args.kwargs["credentials"],
        )
        mock_transport_cls.create_channel.assert_called_once()
        assert (
            mock_transport_cls.create_channel.call_args.args[0] == "storage.example.com"
        )
        channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert channel_kwargs["attempt_direct_path"] is False
        interconnect_kwargs = {
            key: value
            for key, value in channel_kwargs.items()
            if key == "attempt_direct_path_xds_over_interconnect"
        }
        assert interconnect_kwargs == expected_interconnect_kwargs

    @pytest.mark.parametrize("universe_domain", [None, "example.com"])
    @pytest.mark.parametrize("value", ["invalid", ""])
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_invalid_interconnect_env_raises_in_every_universe(
        self, mock_async_storage_client, value, universe_domain
    ):
        with mock.patch.dict("os.environ", {_INTERCONNECT_ENV: value}):
            with pytest.raises(ValueError, match=_INTERCONNECT_ENV):
                self._make_client_w_mock_transport(
                    mock_async_storage_client, universe_domain=universe_domain
                )

        transport_cls = mock_async_storage_client.get_transport_class.return_value
        transport_cls.create_channel.assert_not_called()

    @mock.patch(
        "google.cloud.storage.asyncio.async_grpc_client.grpc.aio.insecure_channel"
    )
    def test_anon_creds_w_invalid_interconnect_env_raises(self, mock_insecure_channel):
        # The anonymous client validates the variable, as ``GrpcClient`` does.
        with mock.patch.dict("os.environ", {_INTERCONNECT_ENV: "invalid"}):
            with pytest.raises(ValueError, match=_INTERCONNECT_ENV):
                async_grpc_client.AsyncGrpcClient(
                    client_options=client_options.ClientOptions(
                        api_endpoint="localhost:8888"
                    ),
                    credentials=AnonymousCredentials(),
                )

        mock_insecure_channel.assert_not_called()

    @pytest.mark.parametrize(
        "kwargs, env",
        [
            # The variable is not read when the argument is passed.
            pytest.param(
                {"attempt_direct_path_xds_over_interconnect": True},
                {_INTERCONNECT_ENV: "invalid"},
                id="argument_w_invalid_env_var",
            ),
            pytest.param({}, {_INTERCONNECT_ENV: "true"}, id="env_var"),
        ],
    )
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    @mock.patch(
        "google.cloud.storage.asyncio.async_grpc_client.grpc.aio.insecure_channel"
    )
    def test_anon_creds_does_not_use_interconnect(
        self, mock_insecure_channel, mock_async_storage_client, kwargs, env
    ):
        with mock.patch.dict("os.environ", env), warnings.catch_warnings():
            warnings.simplefilter("error")
            async_grpc_client.AsyncGrpcClient(
                client_options=client_options.ClientOptions(
                    api_endpoint="localhost:8888"
                ),
                credentials=AnonymousCredentials(),
                **kwargs,
            )

        mock_insecure_channel.assert_called_once_with("localhost:8888")
        mock_async_storage_client.get_transport_class.assert_not_called()

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_interconnect_w_mixed_case_api_endpoint(self, mock_async_storage_client):
        _, mock_transport_cls = self._make_client_w_mock_transport(
            mock_async_storage_client,
            client_options={"api_endpoint": "https://STORAGE.GOOGLEAPIS.COM"},
            attempt_direct_path_xds_over_interconnect=True,
        )

        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="https://STORAGE.GOOGLEAPIS.COM",
            credentials=mock_async_storage_client.call_args.kwargs["credentials"],
        )
        assert (
            mock_transport_cls.create_channel.call_args.args[0]
            == "https://storage-direct.googleapis.com"
        )
        channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert channel_kwargs["attempt_direct_path_xds_over_interconnect"] is True

    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_real_gapic_client_integration_non_default_universe(
        self, mock_create_channel
    ):
        mock_create_channel.return_value = _make_mock_channel()
        mock_creds = _make_credentials()
        mock_creds.universe_domain = "example.com"
        client = async_grpc_client.AsyncGrpcClient(
            credentials=mock_creds,
            client_options=client_options.ClientOptions(universe_domain="example.com"),
        )
        assert client.universe_domain == "example.com"
        assert client.grpc_client.universe_domain == "example.com"
        assert client.grpc_client.api_endpoint == "storage.example.com"
        assert mock_create_channel.call_args.args[0] == "storage.example.com:443"
        assert mock_create_channel.call_args.kwargs["attempt_direct_path"] is False

    @pytest.mark.parametrize(
        "env,use_cert_source",
        [
            ({"GOOGLE_API_USE_MTLS_ENDPOINT": "always"}, False),
            (
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "auto",
                },
                True,
            ),
        ],
    )
    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_mtls_non_default_universe_raises(
        self,
        mock_create_channel,
        env,
        use_cert_source,
    ):
        mock_creds = _make_credentials()
        mock_creds.universe_domain = "example.com"
        cert_source = mock.Mock(return_value=(b"example-cert", b"example-key"))

        opts = client_options.ClientOptions(
            universe_domain="example.com",
            client_cert_source=cert_source if use_cert_source else None,
        )

        with mock.patch.dict("os.environ", env):
            with pytest.raises(MutualTLSChannelError):
                async_grpc_client.AsyncGrpcClient(
                    credentials=mock_creds,
                    client_options=opts,
                )
        cert_source.assert_not_called()
        mock_create_channel.assert_not_called()

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_channel_options_include_keepalive(
        self,
        mock_async_storage_client,
    ):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        async_grpc_client.AsyncGrpcClient(credentials=mock_creds)

        _invoke_factories(
            mock_async_storage_client,
            mock_transport_cls,
            host="storage.googleapis.com",
            credentials=mock_creds,
        )
        raw_options = mock_transport_cls.create_channel.call_args.kwargs["options"]
        # gRPC uses the first occurrence of a duplicated key; dict() keeps the last.
        assert len({key for key, _ in raw_options}) == len(raw_options)
        options = dict(raw_options)
        assert options["grpc.max_send_message_length"] == -1
        assert options["grpc.max_receive_message_length"] == -1
        assert options["grpc.keepalive_time_ms"] == 30000
        assert options["grpc.keepalive_timeout_ms"] == 20000
        assert options["grpc.http2.ping_timeout_ms"] == 20000
        assert "grpc.keepalive_permit_without_calls" not in options

    @pytest.mark.asyncio
    async def test_keepalive_fails_blackholed_bidi_stream(self):
        """A real gRPC channel fails a silently dropped bidi stream instead of hanging.

        gRPC ignores unknown channel option keys, so this catches misspelled
        keepalive options that a mocked ``create_channel`` cannot.
        """

        async def bidi_read(request_iterator, context):
            await request_iterator.__anext__()
            yield _storage_v2.BidiReadObjectResponse(
                metadata=_storage_v2.Object(
                    bucket="projects/_/buckets/b", name="o", generation=1
                )
            )
            await asyncio.Event().wait()  # Keep the stream open.

        server = grpc.aio.server()
        server.add_generic_rpc_handlers(
            [
                grpc.method_handlers_generic_handler(
                    "google.storage.v2.Storage",
                    {
                        "BidiReadObject": grpc.stream_stream_rpc_method_handler(
                            bidi_read,
                            request_deserializer=_storage_v2.BidiReadObjectRequest.deserialize,
                            response_serializer=_storage_v2.BidiReadObjectResponse.serialize,
                        )
                    },
                )
            ]
        )
        backend_port = server.add_insecure_port("127.0.0.1:0")
        await server.start()

        # TCP relay that keeps both sockets open but drops all bytes once
        # `blackhole` is set, like a path that silently stops forwarding.
        blackhole = asyncio.Event()
        writers = []

        async def pipe(reader, writer):
            try:
                while data := await reader.read(65536):
                    if not blackhole.is_set():
                        writer.write(data)
                        await writer.drain()
            except OSError:
                pass

        async def on_connect(client_reader, client_writer):
            backend_reader, backend_writer = await asyncio.open_connection(
                "127.0.0.1", backend_port
            )
            writers.extend([client_writer, backend_writer])
            await asyncio.gather(
                pipe(client_reader, backend_writer),
                pipe(backend_reader, client_writer),
            )

        relay = await asyncio.start_server(on_connect, "127.0.0.1", 0)
        relay_port = relay.sockets[0].getsockname()[1]
        # Reuse the production keys so a typo there is caught; only shrink values.
        fast_keepalive = tuple(
            (key, 100) for key, _ in async_grpc_client._KEEPALIVE_CHANNEL_OPTIONS
        )

        def insecure_channel(target, credentials=None, **kwargs):
            return grpc.aio.insecure_channel(target, options=kwargs.get("options"))

        try:
            with (
                mock.patch.object(
                    async_grpc_client, "_KEEPALIVE_CHANNEL_OPTIONS", fast_keepalive
                ),
                mock.patch(
                    "google.api_core.grpc_helpers_async.create_channel",
                    side_effect=insecure_channel,
                ),
            ):
                client = async_grpc_client.AsyncGrpcClient(
                    credentials=_make_credentials(),
                    client_options=client_options.ClientOptions(
                        api_endpoint=f"127.0.0.1:{relay_port}"
                    ),
                    attempt_direct_path=False,
                )
            try:
                stream = _AsyncReadObjectStream(
                    client=client.grpc_client, bucket_name="b", object_name="o"
                )
                await stream.open()
                blackhole.set()
                # Usually fails in ~0.1 s. If a ping was ACKed just before the
                # blackhole, gRPC waits 1 s before the next ping, so allow ~5x.
                with pytest.raises(exceptions.ServiceUnavailable):
                    await asyncio.wait_for(stream.recv(), timeout=5)
            finally:
                await client.grpc_client.transport.close()
        finally:
            relay.close()
            for writer in writers:
                writer.close()
            await asyncio.gather(
                relay.wait_closed(),
                *(writer.wait_closed() for writer in writers),
                return_exceptions=True,
            )
            await server.stop(0)
