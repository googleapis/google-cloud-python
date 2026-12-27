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
import types
import warnings
from unittest import mock

import grpc
import pytest
from google.api_core import client_info as client_info_lib
from google.api_core import client_options, exceptions
from google.auth import credentials as auth_credentials
from google.auth.credentials import AnonymousCredentials

from google.cloud import _storage_v2
from google.cloud.storage import __version__, _opentelemetry_metrics
from google.cloud.storage.asyncio import async_grpc_client
from google.cloud.storage.asyncio.async_read_object_stream import (
    _AsyncReadObjectStream,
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
    """Keeps the runner's environment from changing host or DirectPath resolution."""
    monkeypatch.delenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", raising=False)
    monkeypatch.delenv(
        "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT", raising=False
    )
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
        expected_options = (
            ("grpc.primary_user_agent", primary_user_agent),
        ) + _EXPECTED_KEEPALIVE_OPTIONS

        mock_transport_cls.create_channel.assert_called_once_with(
            host="storage.googleapis.com",
            quota_project_id=None,
            attempt_direct_path=True,
            credentials=mock_creds,
            options=expected_options,
        )
        mock_channel = mock_transport_cls.create_channel.return_value
        mock_transport_cls.assert_called_once_with(
            host="storage.googleapis.com", channel=mock_channel
        )
        mock_transport = mock_transport_cls.return_value
        assert kwargs["transport"] is mock_transport
        assert kwargs["client_options"] is None

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_constructor_with_client_info(self, mock_async_storage_client):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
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
        expected_options = (
            ("grpc.primary_user_agent", primary_user_agent),
        ) + _EXPECTED_KEEPALIVE_OPTIONS

        mock_transport_cls.create_channel.assert_called_once_with(
            host="storage.googleapis.com",
            quota_project_id=None,
            attempt_direct_path=True,
            credentials=mock_creds,
            options=expected_options,
        )

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_constructor_with_quota_project_and_endpoint(
        self, mock_async_storage_client
    ):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        from google.api_core import client_options

        mock_client_options = client_options.ClientOptions(
            api_endpoint="custom-endpoint.com", quota_project_id="my-quota-project"
        )

        async_grpc_client.AsyncGrpcClient(
            credentials=mock_creds, client_options=mock_client_options
        )

        kwargs = mock_async_storage_client.call_args.kwargs
        client_info = kwargs["client_info"]
        primary_user_agent = client_info.to_user_agent()
        expected_options = (
            ("grpc.primary_user_agent", primary_user_agent),
        ) + _EXPECTED_KEEPALIVE_OPTIONS

        mock_transport_cls.create_channel.assert_called_once_with(
            host="custom-endpoint.com",
            quota_project_id="my-quota-project",
            attempt_direct_path=True,
            credentials=mock_creds,
            options=expected_options,
        )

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
        expected_options = (
            ("grpc.primary_user_agent", primary_user_agent),
        ) + _EXPECTED_KEEPALIVE_OPTIONS

        mock_transport_cls.create_channel.assert_called_once_with(
            host="storage.googleapis.com",
            quota_project_id=None,
            attempt_direct_path=False,
            credentials=mock_creds,
            options=expected_options,
        )
        mock_channel = mock_transport_cls.create_channel.return_value
        mock_transport_cls.assert_called_once_with(
            host="storage.googleapis.com", channel=mock_channel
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
        expected_options = (
            ("grpc.primary_user_agent", primary_user_agent),
        ) + _EXPECTED_KEEPALIVE_OPTIONS

        mock_transport_cls.create_channel.assert_called_once_with(
            host="storage.googleapis.com",
            quota_project_id=None,
            attempt_direct_path=mock_attempt_direct_path,
            credentials=mock_creds,
            options=expected_options,
        )
        mock_transport_cls.assert_called_once_with(
            host="storage.googleapis.com", channel=channel_sentinel
        )
        mock_grpc_gapic_client.assert_called_once_with(
            transport=mock_transport_instance,
            client_info=client_info,
            client_options=mock_client_options,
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
        expected_options = (
            ("grpc.primary_user_agent", primary_user_agent),
        ) + _EXPECTED_KEEPALIVE_OPTIONS

        mock_transport_cls.create_channel.assert_called_once_with(
            host="storage-direct.googleapis.com",
            quota_project_id=None,
            attempt_direct_path=True,
            attempt_direct_path_xds_over_interconnect=True,
            credentials=mock_creds,
            options=expected_options,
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
        expected_options = (
            ("grpc.primary_user_agent", primary_user_agent),
        ) + _EXPECTED_KEEPALIVE_OPTIONS

        mock_transport_cls.create_channel.assert_called_once_with(
            host="custom.endpoint.com",
            quota_project_id="my-quota-proj",
            attempt_direct_path=True,
            attempt_direct_path_xds_over_interconnect=True,
            credentials=mock_creds,
            options=expected_options,
        )

    @pytest.mark.parametrize(
        "env,opts,expected_host",
        [
            (
                {"GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT": "true"},
                {"universe_domain": "example.com"},
                "storage.example.com",
            ),
            (
                {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "example.com"},
                None,
                "storage.example.com",
            ),
            (
                {},
                client_options.ClientOptions(
                    universe_domain="example.com", api_endpoint="custom.example.com:443"
                ),
                "custom.example.com:443",
            ),
        ],
    )
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_universe_domain_routing_and_direct_path_disabled(
        self, mock_async_storage_client, env, opts, expected_host
    ):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()
        mock_creds.universe_domain = "example.com"

        with mock.patch.dict("os.environ", env):
            client = async_grpc_client.AsyncGrpcClient(
                credentials=mock_creds,
                client_options=opts,
                attempt_direct_path=True,
                attempt_direct_path_xds_over_interconnect=True,
            )

        assert client.universe_domain == "example.com"
        primary_ua = mock_async_storage_client.call_args.kwargs[
            "client_info"
        ].to_user_agent()
        expected_options = (
            ("grpc.primary_user_agent", primary_ua),
        ) + _EXPECTED_KEEPALIVE_OPTIONS
        mock_transport_cls.create_channel.assert_called_once_with(
            host=expected_host,
            quota_project_id=None,
            attempt_direct_path=False,
            attempt_direct_path_xds_over_interconnect=False,
            credentials=mock_creds,
            options=expected_options,
        )
        mock_transport_cls.assert_called_once_with(
            host=expected_host,
            channel=mock_transport_cls.create_channel.return_value,
        )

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
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_universe_domain_validation_errors(
        self, mock_async_storage_client, mock_auth_default
    ):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        other_creds = _make_credentials()
        other_creds.universe_domain = "example.com"
        mock_auth_default.return_value = (other_creds, "test-project")

        with pytest.raises(ValueError, match="example.com"):
            async_grpc_client.AsyncGrpcClient(credentials=other_creds)
        with pytest.raises(ValueError, match="example.com"):
            async_grpc_client.AsyncGrpcClient()
        mock_transport_cls.create_channel.assert_not_called()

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
        primary_ua = mock_async_storage_client.call_args.kwargs[
            "client_info"
        ].to_user_agent()
        expected_options = (
            ("grpc.primary_user_agent", primary_ua),
        ) + _EXPECTED_KEEPALIVE_OPTIONS
        mock_transport_cls.create_channel.assert_called_once_with(
            host="storage.googleapis.com",
            quota_project_id=None,
            attempt_direct_path=True,
            credentials=mock_creds,
            options=expected_options,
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

    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_real_gapic_client_integration_interconnect(self, mock_create_channel):
        import grpc.aio

        mock_channel = mock.MagicMock(spec=grpc.aio.Channel)
        mock_channel._unary_unary_interceptors = []
        mock_create_channel.return_value = mock_channel
        client = async_grpc_client.AsyncGrpcClient(
            credentials=_make_credentials(),
            attempt_direct_path_xds_over_interconnect=True,
        )
        assert client.universe_domain == "googleapis.com"
        assert client.grpc_client.api_endpoint == "storage-direct.googleapis.com:443"
        assert mock_create_channel.call_args.args[0] == "storage-direct.googleapis.com"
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
        expected_options = (
            ("grpc.primary_user_agent", primary_ua),
        ) + _EXPECTED_KEEPALIVE_OPTIONS
        mock_transport_cls.create_channel.assert_called_once_with(
            host="storage.example.com",
            quota_project_id=None,
            attempt_direct_path=False,
            attempt_direct_path_xds_over_interconnect=False,
            credentials=creds,
            options=expected_options,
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

        # The resolved value is passed explicitly, so that google-api-core does
        # not read the variable itself.
        mock_transport_cls.create_channel.assert_called_once()
        channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert channel_kwargs["host"] == expected_host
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

        mock_transport_cls.create_channel.assert_called_once()
        channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert channel_kwargs["host"] == "storage-direct.googleapis.com"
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
        mock_transport_cls.create_channel.assert_called_once()
        channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert channel_kwargs["host"] == "storage.example.com"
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

        mock_transport_cls.create_channel.assert_called_once()
        channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert channel_kwargs["host"] == "storage.example.com"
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

        channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert channel_kwargs["host"] == "https://storage-direct.googleapis.com"
        assert channel_kwargs["attempt_direct_path_xds_over_interconnect"] is True

    @mock.patch("google.api_core.grpc_helpers_async.create_channel")
    def test_real_gapic_client_integration_non_default_universe(
        self, mock_create_channel
    ):
        import grpc.aio

        mock_channel = mock.MagicMock(spec=grpc.aio.Channel)
        mock_channel._unary_unary_interceptors = []
        mock_create_channel.return_value = mock_channel
        mock_creds = _make_credentials()
        mock_creds.universe_domain = "example.com"
        client = async_grpc_client.AsyncGrpcClient(
            credentials=mock_creds,
            client_options=client_options.ClientOptions(universe_domain="example.com"),
        )
        assert client.universe_domain == "example.com"
        assert client.grpc_client.universe_domain == "example.com"
        assert client.grpc_client.api_endpoint == "storage.example.com:443"
        assert mock_create_channel.call_args.args[0] == "storage.example.com"
        assert mock_create_channel.call_args.kwargs["attempt_direct_path"] is False

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_channel_options_include_keepalive(
        self,
        mock_async_storage_client,
    ):
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()

        async_grpc_client.AsyncGrpcClient(credentials=mock_creds)

        raw_options = mock_transport_cls.create_channel.call_args.kwargs["options"]
        # gRPC uses the first occurrence of a duplicated key; dict() keeps the last.
        assert len({key for key, _ in raw_options}) == len(raw_options)
        options = dict(raw_options)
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

    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    @pytest.mark.asyncio
    async def test_metrics_interceptors_and_client_lifecycle(
        self, mock_async_storage_client, monkeypatch
    ):
        monkeypatch.setattr(_opentelemetry_metrics, "HAS_OPENTELEMETRY_METRICS", True)
        monkeypatch.setattr(_opentelemetry_metrics, "_ENABLE_METRICS_DEV_GATE", True)

        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_gapic_client = mock.AsyncMock()
        mock_gapic_client.transport = mock.MagicMock()
        mock_gapic_client.transport.close = mock.AsyncMock()
        mock_async_storage_client.return_value = mock_gapic_client

        mock_provider = mock.MagicMock()
        client = async_grpc_client.AsyncGrpcClient(
            credentials=_make_credentials(),
            client_options={"api_endpoint": "custom.storage.googleapis.com:443"},
            enable_metrics=True,
            meter_provider=mock_provider,
        )
        assert client.metrics_enabled is True
        assert client._meter_provider is mock_provider
        assert client._metrics_recorder._meter_provider is mock_provider
        assert (
            client._metrics_recorder.server_address == "custom.storage.googleapis.com"
        )
        assert client._grpc_client._metrics_recorder is client._metrics_recorder

        create_channel_kwargs = mock_transport_cls.create_channel.call_args.kwargs
        assert "interceptors" in create_channel_kwargs
        assert len(create_channel_kwargs["interceptors"]) == 4

        mock_recorder = mock.MagicMock()
        mock_recorder.standard_enabled = True
        client._metrics_recorder = mock_recorder

        await client.delete_object("b", "o")
        mock_recorder.record_logical_operation.assert_called_once()
        _, del_kwargs = mock_recorder.record_logical_operation.call_args
        assert (
            del_kwargs["client_method"]
            == "storage.asyncio.AsyncGrpcClient.delete_object"
        )
        assert del_kwargs["operation"] == "DeleteObject"
        assert del_kwargs["rpc_method"] == "google.storage.v2.Storage/DeleteObject"
        assert del_kwargs["error_type"] == "OK"

        mock_recorder.record_logical_operation.reset_mock()
        await client.get_object("b", "o")
        mock_recorder.record_logical_operation.assert_called_once()
        _, get_kwargs = mock_recorder.record_logical_operation.call_args
        assert (
            get_kwargs["client_method"] == "storage.asyncio.AsyncGrpcClient.get_object"
        )
        assert get_kwargs["operation"] == "GetObject"
        assert get_kwargs["rpc_method"] == "google.storage.v2.Storage/GetObject"
        assert get_kwargs["error_type"] == "OK"

        async with client as entered:
            assert entered is client
        mock_gapic_client.transport.close.assert_awaited_once()
        mock_recorder.shutdown.assert_called_once()

    @mock.patch(
        "google.cloud._storage_v2.services.storage.transports.StorageGrpcAsyncIOTransport"
    )
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    @mock.patch("grpc.aio.insecure_channel")
    def test_anonymous_client_with_metrics_enabled(
        self,
        mock_insecure_channel,
        mock_async_storage_client,
        mock_transport,
        monkeypatch,
    ):
        monkeypatch.setattr(_opentelemetry_metrics, "HAS_OPENTELEMETRY_METRICS", True)
        monkeypatch.setattr(_opentelemetry_metrics, "_ENABLE_METRICS_DEV_GATE", True)
        opts = client_options.ClientOptions(api_endpoint="localhost:9000")
        client = async_grpc_client.AsyncGrpcClient(
            credentials=auth_credentials.AnonymousCredentials(),
            client_options=opts,
            enable_metrics=True,
        )
        assert client.metrics_enabled is True
        _, kwargs = mock_insecure_channel.call_args
        assert "interceptors" in kwargs
        assert len(kwargs["interceptors"]) == 4

    @pytest.mark.asyncio
    async def test_tracked_calls_and_interceptors(self):
        assert (
            async_grpc_client._extract_rpc_method(
                b"/google.storage.v2.Storage/GetObject"
            )
            == "google.storage.v2.Storage/GetObject"
        )
        assert async_grpc_client._extract_rpc_method(None) == "UNKNOWN"
        assert async_grpc_client._extract_rpc_method("/") == "UNKNOWN"

        status_code, err_type = async_grpc_client._resolve_status_and_error(
            asyncio.CancelledError()
        )
        assert (status_code, err_type) == ("CANCELLED", "CANCELLED")

        class _FakeRpcError(Exception):
            def code(self):
                return grpc.StatusCode.UNAVAILABLE

        assert async_grpc_client._resolve_status_and_error(_FakeRpcError()) == (
            "UNAVAILABLE",
            "UNAVAILABLE",
        )

        from google.api_core import exceptions as api_exceptions

        assert async_grpc_client._resolve_status_and_error(
            api_exceptions.NotFound("missing")
        ) == ("NOT_FOUND", "NOT_FOUND")
        assert async_grpc_client._resolve_status_and_error(
            api_exceptions.Conflict("conflict")
        ) == ("ABORTED", "ABORTED")

        recorder = mock.MagicMock()
        recorder.standard_enabled = True
        u_u, u_s, s_u, s_s = async_grpc_client._create_metrics_interceptors(recorder)

        details = mock.MagicMock(method="/google.storage.v2.Storage/GetObject")

        # 1. Unary-Unary success and methods delegation
        class _AwaitableCall:
            def __init__(self, result=None, exc=None):
                self._result = result
                self._exc = exc
                self._done_writing_flag = False
                self.wait_for_connection = mock.AsyncMock()
                self.cancel = mock.MagicMock(return_value=True)
                self.cancelled = mock.MagicMock(return_value=False)
                self.done = mock.MagicMock(return_value=True)
                self.add_done_callback = mock.MagicMock()
                self.time_remaining = mock.MagicMock(return_value=5.0)
                self.initial_metadata = mock.AsyncMock(return_value=(("k", "v"),))
                self.trailing_metadata = mock.AsyncMock(return_value=(("t", "v"),))
                self.code = mock.AsyncMock(return_value=grpc.StatusCode.OK)
                self.details = mock.AsyncMock(return_value="ok")
                self.debug_error_string = mock.AsyncMock(return_value="dbg")
                self.write = mock.AsyncMock()
                self.done_writing = mock.AsyncMock()

            async def _coro(self):
                if self._exc:
                    raise self._exc
                return self._result

            def __await__(self):
                return self._coro().__await__()

        raw_uu = _AwaitableCall(result="resp")
        raw_uu.custom_attr = "delegated_val"
        tracked_uu = await u_u.intercept_unary_unary(
            mock.AsyncMock(return_value=raw_uu), details, "req"
        )
        assert tracked_uu.custom_attr == "delegated_val"
        await tracked_uu.wait_for_connection()
        assert tracked_uu.cancelled() is False
        assert tracked_uu.done() is True
        tracked_uu.add_done_callback(lambda c: None)
        assert tracked_uu.time_remaining() == 5.0
        assert await tracked_uu.initial_metadata() == (("k", "v"),)
        assert await tracked_uu.trailing_metadata() == (("t", "v"),)
        assert await tracked_uu.code() == grpc.StatusCode.OK
        assert await tracked_uu.details() == "ok"
        assert await tracked_uu.debug_error_string() == "dbg"
        assert await tracked_uu == "resp"
        recorder.record_rpc_attempt.assert_called_once()
        assert recorder.record_rpc_attempt.call_args.kwargs["status_code"] == "OK"
        recorder.record_ttfb.assert_called_once()
        assert recorder.record_ttfb.call_args.kwargs["operation"] == "GetObject"

        # 2. Stream-Unary error and continuation error
        recorder.record_rpc_attempt.reset_mock()
        recorder.record_ttfb.reset_mock()
        raw_su = _AwaitableCall(exc=_FakeRpcError())
        tracked_su = await s_u.intercept_stream_unary(
            mock.AsyncMock(return_value=raw_su), details, iter([])
        )
        tracked_su._done_writing_flag = True
        assert tracked_su._done_writing_flag is True
        await tracked_su.write("chunk")
        await tracked_su.done_writing()
        with pytest.raises(_FakeRpcError):
            await tracked_su
        assert (
            recorder.record_rpc_attempt.call_args.kwargs["status_code"] == "UNAVAILABLE"
        )
        recorder.record_ttfb.assert_not_called()

        for interceptor, method_name in (
            (u_u, "intercept_unary_unary"),
            (u_s, "intercept_unary_stream"),
            (s_u, "intercept_stream_unary"),
            (s_s, "intercept_stream_stream"),
        ):
            recorder.record_rpc_attempt.reset_mock()
            with pytest.raises(_FakeRpcError):
                await getattr(interceptor, method_name)(
                    mock.AsyncMock(side_effect=_FakeRpcError()), details, "req"
                )
            recorder.record_rpc_attempt.assert_called_once()

        # 3. Unary-Stream __aiter__ and Stream-Stream read() + clean close
        class _StreamCall(_AwaitableCall):
            def __init__(self, items):
                super().__init__()
                self._items = list(items)

            def __aiter__(self):
                async def _gen():
                    for item in self._items:
                        if isinstance(item, BaseException):
                            raise item
                        yield item

                return _gen()

            async def read(self):
                if not self._items:
                    return grpc.aio.EOF
                item = self._items.pop(0)
                if isinstance(item, BaseException):
                    raise item
                return item

        recorder.record_rpc_attempt.reset_mock()
        recorder.record_ttfb.reset_mock()
        tracked_us = await u_s.intercept_unary_stream(
            mock.AsyncMock(return_value=_StreamCall(["a", "b"])), details, "req"
        )
        collected = [x async for x in tracked_us]
        assert collected == ["a", "b"]
        assert recorder.record_rpc_attempt.call_args.kwargs["status_code"] == "OK"
        recorder.record_ttfb.assert_called_once()

        recorder.record_rpc_attempt.reset_mock()
        recorder.record_ttfb.reset_mock()
        tracked_ss = await s_s.intercept_stream_stream(
            mock.AsyncMock(return_value=_StreamCall(["x", "y"])), details, iter([])
        )
        assert await tracked_ss.read() == "x"
        assert await tracked_ss.read() == "y"
        assert await tracked_ss.read() == grpc.aio.EOF
        assert recorder.record_rpc_attempt.call_args.kwargs["status_code"] == "OK"
        recorder.record_ttfb.assert_called_once()

        # Immediate EOF without messages records attempt OK without TTFB
        recorder.record_rpc_attempt.reset_mock()
        recorder.record_ttfb.reset_mock()
        tracked_empty = await s_s.intercept_stream_stream(
            mock.AsyncMock(return_value=_StreamCall([])), details, iter([])
        )
        assert await tracked_empty.read() == grpc.aio.EOF
        recorder.record_rpc_attempt.assert_called_once()
        recorder.record_ttfb.assert_not_called()

        # Clean close vs abnormal cancel (including _interceptors_task, cycle, and non-dict object)
        recorder.record_rpc_attempt.reset_mock()
        tracked_ss_clean = await s_s.intercept_stream_stream(
            mock.AsyncMock(return_value=_StreamCall([])), details, iter([])
        )
        done_fut = asyncio.get_running_loop().create_future()
        done_fut.set_result(tracked_ss_clean)
        wrapper = mock.MagicMock(_call=42, _interceptors_task=done_fut)
        wrapper._wrapped = wrapper  # cycle
        async_grpc_client._mark_call_closing_cleanly(None)
        async_grpc_client._mark_call_closing_cleanly(wrapper)
        assert tracked_ss_clean._closing_cleanly is True
        tracked_ss_clean.cancel()
        assert recorder.record_rpc_attempt.call_args.kwargs["status_code"] == "OK"

        # Error paths in wait_for_connection, read, write, done_writing
        err_call = _StreamCall([_FakeRpcError()])
        err_call.wait_for_connection = mock.AsyncMock(side_effect=_FakeRpcError())
        err_call.write = mock.AsyncMock(side_effect=_FakeRpcError())
        err_call.done_writing = mock.AsyncMock(side_effect=_FakeRpcError())

        for op_fn in (
            lambda c: c.wait_for_connection(),
            lambda c: c.read(),
            lambda c: c.write("x"),
            lambda c: c.done_writing(),
        ):
            recorder.record_rpc_attempt.reset_mock()
            c = await s_s.intercept_stream_stream(
                mock.AsyncMock(
                    return_value=_StreamCall([_FakeRpcError()]) if op_fn else err_call
                ),
                details,
                iter([]),
            )
            c._call = err_call
            err_call._items = [_FakeRpcError()]
            with pytest.raises(_FakeRpcError):
                await op_fn(c)
            recorder.record_rpc_attempt.assert_called_once()

        # CancelledError when _closing_cleanly is True records OK
        recorder.record_rpc_attempt.reset_mock()
        clean_cancel_call = await s_s.intercept_stream_stream(
            mock.AsyncMock(return_value=_StreamCall([asyncio.CancelledError()])),
            details,
            iter([]),
        )
        clean_cancel_call._closing_cleanly = True
        with pytest.raises(asyncio.CancelledError):
            await clean_cancel_call.read()
        assert recorder.record_rpc_attempt.call_args.kwargs["status_code"] == "OK"

        recorder.record_rpc_attempt.reset_mock()
        tracked_ss_cancel = await s_s.intercept_stream_stream(
            mock.AsyncMock(return_value=_StreamCall([])), details, iter([])
        )
        tracked_ss_cancel.cancel()
        tracked_ss_cancel.cancel()  # second call is a no-op
        assert (
            recorder.record_rpc_attempt.call_args.kwargs["status_code"] == "CANCELLED"
        )
        assert (
            async_grpc_client._resolve_network_path(
                mock.MagicMock(peer=lambda: 123),
                direct_path_attempted=False,
                received_server_response=True,
            )
            == "cloudpath"
        )
        assert (
            async_grpc_client._resolve_network_path(
                mock.MagicMock(peer=lambda: "unix:/tmp/sock"),
                direct_path_attempted=False,
                received_server_response=False,
            )
            == "unknown"
        )

        class _NoneCodeRpcErr(Exception):
            def code(self):
                return None

        assert async_grpc_client._resolve_status_and_error(_NoneCodeRpcErr()) == (
            "UNKNOWN",
            "UNKNOWN",
        )

        # Early break from __aiter__ (clean vs cancelled) and peer() network_path detection
        recorder.record_rpc_attempt.reset_mock()
        stream_with_peer = _StreamCall(["a", "b", "c"])
        stream_with_peer.peer = lambda: b"ipv6:[2001:4860:8040::1]:443"
        tracked_early = await u_s.intercept_unary_stream(
            mock.AsyncMock(return_value=stream_with_peer), details, "req"
        )
        ait = tracked_early.__aiter__()
        assert await ait.__anext__() == "a"
        await ait.aclose()
        assert (
            recorder.record_rpc_attempt.call_args.kwargs["status_code"] == "CANCELLED"
        )
        assert (
            recorder.record_rpc_attempt.call_args.kwargs["network_path"] == "directpath"
        )

        recorder.record_rpc_attempt.reset_mock()
        stream_cloud = _StreamCall(["a", "b"])
        stream_cloud.peer = lambda: "ipv4:142.250.1.1:443"
        tracked_early_clean = await u_s.intercept_unary_stream(
            mock.AsyncMock(return_value=stream_cloud), details, "req"
        )
        tracked_early_clean._closing_cleanly = True
        ait_clean = tracked_early_clean.__aiter__()
        assert await ait_clean.__anext__() == "a"
        await ait_clean.aclose()
        assert recorder.record_rpc_attempt.call_args.kwargs["status_code"] == "OK"
        assert (
            recorder.record_rpc_attempt.call_args.kwargs["network_path"] == "cloudpath"
        )

        # Mid-iteration exception in __aiter__
        recorder.record_rpc_attempt.reset_mock()
        tracked_err_iter = await u_s.intercept_unary_stream(
            mock.AsyncMock(return_value=_StreamCall(["a", _FakeRpcError()])),
            details,
            "req",
        )
        with pytest.raises(_FakeRpcError):
            _ = [x async for x in tracked_err_iter]
        assert (
            recorder.record_rpc_attempt.call_args.kwargs["status_code"] == "UNAVAILABLE"
        )

    def test_resolve_network_path_comprehensive(self):
        # 1. _inspect_metadata edge cases
        assert async_grpc_client._inspect_metadata(123) == (False, False)
        assert async_grpc_client._inspect_metadata(()) == (False, False)
        assert async_grpc_client._inspect_metadata([object()]) == (True, False)
        assert async_grpc_client._inspect_metadata([()]) == (True, False)

        # 2. GFE headers override direct_path_attempted=True -> "cloudpath"
        call_cy_init = types.SimpleNamespace(
            _cython_call=types.SimpleNamespace(
                _initial_metadata=(
                    types.SimpleNamespace(key="x-goog-gfe-service-time", value="10"),
                ),
                _trailing_metadata=None,
                _status=None,
            )
        )
        assert (
            async_grpc_client._resolve_network_path(
                call=call_cy_init, direct_path_attempted=True
            )
            == "cloudpath"
        )

        call_cy_status_fn = types.SimpleNamespace(
            _cython_call=types.SimpleNamespace(
                _initial_metadata=(),
                _trailing_metadata=None,
                _status=types.SimpleNamespace(
                    trailing_metadata=lambda: ((b"X-GUploader-UploadID", b"up1"),)
                ),
            )
        )
        assert (
            async_grpc_client._resolve_network_path(
                call=call_cy_status_fn, direct_path_attempted=True
            )
            == "cloudpath"
        )

        call_cy_status_attr = types.SimpleNamespace(
            _cython_call=types.SimpleNamespace(
                _initial_metadata=None,
                _trailing_metadata=None,
                _status=types.SimpleNamespace(
                    _trailing_metadata=(("x-goog-gfe-service-time", "1"),),
                    _debug_error_string="no ip here",
                ),
            )
        )
        assert (
            async_grpc_client._resolve_network_path(
                call=call_cy_status_attr, direct_path_attempted=True
            )
            == "cloudpath"
        )

        # Non-GFE server metadata sets has_server_metadata=True
        call_non_gfe = types.SimpleNamespace(
            _initial_metadata=[("x-custom-server", "ok")]
        )
        assert (
            async_grpc_client._resolve_network_path(
                call=call_non_gfe,
                direct_path_attempted=True,
                received_server_response=False,
            )
            == "directpath"
        )

        # GFE metadata on RpcError (grpc.aio.Metadata) overrides direct_path_attempted=True
        class _GfeRpcErr(Exception):
            def initial_metadata(self):
                return grpc.aio.Metadata()

            def trailing_metadata(self):
                return grpc.aio.Metadata(("x-goog-gfe-service-time", "5"))

        assert (
            async_grpc_client._resolve_network_path(
                exc=_GfeRpcErr(), direct_path_attempted=True
            )
            == "cloudpath"
        )

        class _NonGfeAttrErr(Exception):
            initial_metadata = None
            trailing_metadata = [("x-server", "1")]
            debug_error_string = "ipv4:142.250.10.1:443"

        assert (
            async_grpc_client._resolve_network_path(
                exc=_NonGfeAttrErr(), direct_path_attempted=True
            )
            == "cloudpath"
        )

        # Wrapped call + chained exception when peer IP already detected on outer layer
        inner_call = types.SimpleNamespace(peer=lambda: "ipv4:142.250.1.1:443")
        outer_call_with_peer = types.SimpleNamespace(
            peer=lambda: "ipv4:34.126.1.1:443", _call=inner_call
        )
        chained_exc = _NonGfeAttrErr("outer")
        chained_exc.__cause__ = RuntimeError("inner")
        assert (
            async_grpc_client._resolve_network_path(
                call=outer_call_with_peer, exc=chained_exc
            )
            == "directpath"
        )

        class _NonGfeNoIpErr(Exception):
            initial_metadata = None
            trailing_metadata = [("x-server", "1")]
            debug_error_string = None

        assert (
            async_grpc_client._resolve_network_path(
                exc=_NonGfeNoIpErr(), direct_path_attempted=True
            )
            == "directpath"
        )

        # 3. DirectPath IPv4 (/18) and IPv6 (/42) CIDR boundaries + IPv4-mapped IPv6
        for peer_uri, expected in (
            ("ipv4:34.126.0.1:443", "directpath"),
            ("ipv4:34.126.63.255:443", "directpath"),
            ("ipv4:34.126.64.1:443", "cloudpath"),
            ("ipv6:[2001:4860:8040::1]:443", "directpath"),
            ("ipv6:%5B2001:4860:8040:ffff::1%5D:443", "directpath"),
            ("ipv6:2001:4860:8040::2", "directpath"),
            ("ipv6:[2001:4860:8080::1]:443", "cloudpath"),
            ("ipv6:[::ffff:34.126.1.2]:443", "directpath"),
            ("ipv6:[::ffff:142.250.1.2]:443", "cloudpath"),
        ):
            c = types.SimpleNamespace(peer=lambda p=peer_uri: p)
            assert async_grpc_client._resolve_network_path(call=c) == expected

        # Invalid IP ignored -> falls back
        invalid_ip_call = types.SimpleNamespace(peer=lambda: "ipv4:999.999.999.999:443")
        assert (
            async_grpc_client._resolve_network_path(
                call=invalid_ip_call,
                direct_path_attempted=False,
                received_server_response=False,
            )
            == "unknown"
        )

        # 4. C-core debug_error_string (bytes & str, status & exc)
        call_dbg_bytes = types.SimpleNamespace(
            _cython_call=types.SimpleNamespace(
                _initial_metadata=(),
                _trailing_metadata=None,
                _status=types.SimpleNamespace(
                    trailing_metadata=lambda: (),
                    debug_error_string=lambda: b'{"peer":"ipv4:34.126.5.5:443"}',
                ),
            )
        )
        assert (
            async_grpc_client._resolve_network_path(call=call_dbg_bytes) == "directpath"
        )

        class _BytesDbgErr(Exception):
            def debug_error_string(self):
                return b"ipv6:%5b2001:4860:8040::9%5d:443"

        assert (
            async_grpc_client._resolve_network_path(exc=_BytesDbgErr()) == "directpath"
        )

        # 5. Fallback matrix & wrapped _TrackedCallBase discovery + >16 chain cap
        assert (
            async_grpc_client._resolve_network_path(
                direct_path_attempted=True, received_server_response=True
            )
            == "directpath"
        )
        assert (
            async_grpc_client._resolve_network_path(
                direct_path_attempted=True, received_server_response=False
            )
            == "unknown"
        )
        assert (
            async_grpc_client._resolve_network_path(
                direct_path_attempted=None, received_server_response=True
            )
            == "unknown"
        )

        tracked = async_grpc_client._TrackedUnaryUnaryCall(
            types.SimpleNamespace(),
            mock.MagicMock(),
            "google.storage.v2.Storage/GetObject",
            "GetObject",
            0.0,
            None,
            direct_path_attempted=True,
        )
        outer = types.SimpleNamespace(_call=tracked)
        assert (
            async_grpc_client._resolve_network_path(
                call=outer,
                direct_path_attempted=None,
                received_server_response=True,
            )
            == "directpath"
        )

        # Deep chain >16 steps terminates cleanly
        head = types.SimpleNamespace()
        cur = head
        for _ in range(20):
            nxt = types.SimpleNamespace()
            cur._call = nxt
            cur = nxt
        assert len(list(async_grpc_client._iter_wrapped_calls(head))) == 16

    @pytest.mark.asyncio
    async def test_unary_retry_and_bidi_active_operation_metrics(
        self, grpc_metrics_recorder
    ):
        from google.api_core import exceptions as api_exceptions
        from google.api_core.retry_async import AsyncRetry

        recorder = grpc_metrics_recorder
        u_u, _, _, s_s = async_grpc_client._create_metrics_interceptors(
            recorder, direct_path_attempted=True
        )
        details = mock.MagicMock(method="/google.storage.v2.Storage/GetObject")

        # 1. End-to-end Unary-Unary retry (UNAVAILABLE -> OK)
        calls_made = 0

        class _SimpleAwaitable:
            def __init__(self, val=None, exc=None):
                self._val = val
                self._exc = exc

            async def _run(self):
                if self._exc:
                    raise self._exc
                return self._val

            def __await__(self):
                return self._run().__await__()

        async def unary_continuation(_details, _req):
            nonlocal calls_made
            calls_made += 1
            if calls_made == 1:
                return _SimpleAwaitable(exc=api_exceptions.ServiceUnavailable("503"))
            return _SimpleAwaitable(val="object_meta")

        retry = AsyncRetry(
            predicate=lambda e: isinstance(e, api_exceptions.ServiceUnavailable),
            initial=0.001,
            maximum=0.001,
        )

        async def invoke_rpc():
            call = await u_u.intercept_unary_unary(unary_continuation, details, "req")
            return await call

        with _opentelemetry_metrics.start_operation(
            recorder,
            client_method="storage.asyncio.AsyncGrpcClient.get_object",
            operation="GetObject",
            rpc_method="google.storage.v2.Storage/GetObject",
        ):
            res = await retry(invoke_rpc)()

        assert res == "object_meta"
        assert recorder.attempts_counter.add.call_count == 2
        assert recorder.ttfb.record.call_count == 1
        assert recorder.errors_counter.add.call_count == 1
        assert recorder.retries_counter.add.call_count == 1
        assert (
            recorder.retries_counter.add.call_args.kwargs["attributes"]["error.type"]
            == "UNAVAILABLE"
        )
        assert (
            recorder.retries_counter.add.call_args.kwargs["attributes"][
                "gcp.storage.operation"
            ]
            == "GetObject"
        )
        assert recorder.operations_counter.add.call_count == 1
        assert (
            recorder.operations_counter.add.call_args.kwargs["attributes"]["error.type"]
            == "OK"
        )
        assert (
            recorder.client_request_duration.record.call_args.kwargs["attributes"][
                "rpc.method"
            ]
            == "google.storage.v2.Storage/GetObject"
        )

        # 2. Bidi stream opened in open() op and failing mid-stream in download_ranges() op
        bidi_details = mock.MagicMock(
            method="/google.storage.v2.Storage/BidiReadObject"
        )
        raw_bidi = mock.MagicMock()
        raw_bidi.read = mock.AsyncMock(
            side_effect=api_exceptions.Aborted("Idle stream closed")
        )

        with _opentelemetry_metrics.start_operation(
            recorder,
            client_method="storage.asyncio.AsyncMultiRangeDownloader.open",
            operation="ReadObject",
            rpc_method="google.storage.v2.Storage/BidiReadObject",
        ) as open_op:
            tracked_bidi = await s_s.intercept_stream_stream(
                mock.AsyncMock(return_value=raw_bidi), bidi_details, iter([])
            )
            # Simulate stream opened 100s ago
            tracked_bidi._start_time -= 100.0

        assert open_op.recorded_attempts == 0
        assert open_op.finished is True
        async_grpc_client._bind_call_to_operation(tracked_bidi, None)

        recorder.rpc_call_duration.record.reset_mock()
        with _opentelemetry_metrics.start_operation(
            recorder,
            client_method="storage.asyncio.AsyncMultiRangeDownloader.download_ranges",
            operation="ReadObject",
            rpc_method="google.storage.v2.Storage/BidiReadObject",
        ) as dl_op:
            with pytest.raises(api_exceptions.Aborted):
                await tracked_bidi.read()
            assert dl_op.recorded_attempts == 1
            assert dl_op.last_failure_error_type == "ABORTED"
        recorded_dur = recorder.rpc_call_duration.record.call_args.args[0]
        assert recorded_dur < 10.0

        # 3. _bind_call_to_operation preserves _start_time:
        #    - background recv failure uses bound op start_time
        #    - clean stream close records full physical stream lifetime from _start_time
        raw_bg_fail = mock.MagicMock()
        raw_bg_fail.read = mock.AsyncMock(
            side_effect=api_exceptions.Aborted("Background recv failed")
        )
        tracked_bg = await s_s.intercept_stream_stream(
            mock.AsyncMock(return_value=raw_bg_fail), bidi_details, iter([])
        )
        tracked_bg._start_time -= 100.0
        original_bg_start = tracked_bg._start_time
        wrapped_bg = types.SimpleNamespace(_call=tracked_bg)
        bg_op = _opentelemetry_metrics._OperationState(
            client_method="storage.asyncio.AsyncMultiRangeDownloader.download_ranges",
            operation="ReadObject",
            rpc_method="google.storage.v2.Storage/BidiReadObject",
        )
        async_grpc_client._bind_call_to_operation(wrapped_bg, bg_op)
        assert tracked_bg._op_state is bg_op
        assert tracked_bg._start_time == original_bg_start

        recorder.rpc_call_duration.record.reset_mock()
        with pytest.raises(api_exceptions.Aborted):
            await tracked_bg.read()
        assert recorder.rpc_call_duration.record.call_args.args[0] < 10.0

        # 4. Healthy Bidi stream closed after _bind_call_to_operation and inside finalize()
        #    records full physical stream lifetime (>= 100.0s)
        raw_healthy = mock.MagicMock()
        raw_healthy.cancel = mock.MagicMock(return_value=True)
        raw_healthy.read = mock.AsyncMock(return_value=grpc.aio.EOF)
        with _opentelemetry_metrics.start_operation(
            recorder,
            client_method="storage.asyncio.AsyncAppendableObjectWriter.open",
            operation="WriteObject",
            rpc_method="google.storage.v2.Storage/BidiWriteObject",
        ):
            tracked_healthy = await s_s.intercept_stream_stream(
                mock.AsyncMock(return_value=raw_healthy),
                mock.MagicMock(method="/google.storage.v2.Storage/BidiWriteObject"),
                iter([]),
            )
            tracked_healthy._start_time -= 100.0

        with _opentelemetry_metrics.start_operation(
            recorder,
            client_method="storage.asyncio.AsyncAppendableObjectWriter.append",
            operation="WriteObject",
            rpc_method="google.storage.v2.Storage/BidiWriteObject",
        ) as append_op:
            async_grpc_client._bind_call_to_operation(tracked_healthy, append_op)

        recorder.rpc_call_duration.record.reset_mock()
        with _opentelemetry_metrics.start_operation(
            recorder,
            client_method="storage.asyncio.AsyncAppendableObjectWriter.finalize",
            operation="WriteObject",
            rpc_method="google.storage.v2.Storage/BidiWriteObject",
        ):
            async_grpc_client._mark_call_closing_cleanly(tracked_healthy)
            tracked_healthy.cancel()
        assert recorder.rpc_call_duration.record.call_args.args[0] >= 100.0
        assert (
            async_grpc_client._record_call_exception(None, ValueError("unwrapped"))
            is False
        )
        assert (
            async_grpc_client._record_call_exception(
                tracked_healthy, ValueError("wrapped")
            )
            is True
        )

    @pytest.mark.asyncio
    async def test_server_unreached_suppression_and_started_after_failure_reset(
        self, grpc_metrics_recorder
    ):
        from google.api_core import exceptions as api_exceptions

        recorder = grpc_metrics_recorder

        # 1. _has_server_metadata & _should_record_server_unreached coverage
        assert async_grpc_client._has_server_metadata() is False
        assert async_grpc_client._has_server_metadata(call=42) is False
        call_with_cy_status = types.SimpleNamespace(
            _cython_call=types.SimpleNamespace(
                _initial_metadata=None,
                _trailing_metadata=None,
                _status=types.SimpleNamespace(
                    trailing_metadata=lambda: (("x-server", "1"),)
                ),
            )
        )
        assert async_grpc_client._has_server_metadata(call=call_with_cy_status) is True
        call_with_status_attr = types.SimpleNamespace(
            _cython_call=types.SimpleNamespace(
                _initial_metadata=None,
                _trailing_metadata=None,
                _status=types.SimpleNamespace(_trailing_metadata=(("x-server", "1"),)),
            )
        )
        assert (
            async_grpc_client._has_server_metadata(call=call_with_status_attr) is True
        )

        class _ErrWithMeta(Exception):
            def initial_metadata(self):
                return (("x-goog-gfe-service-time", "1"),)

            trailing_metadata = None

        assert async_grpc_client._has_server_metadata(exc=_ErrWithMeta()) is True
        assert (
            async_grpc_client._should_record_server_unreached(
                received_server_response=True, error_type="UNAVAILABLE"
            )
            is False
        )
        assert (
            async_grpc_client._should_record_server_unreached(
                received_server_response=False, error_type="NOT_FOUND"
            )
            is False
        )
        assert (
            async_grpc_client._should_record_server_unreached(
                call=call_with_cy_status,
                received_server_response=False,
                error_type="UNAVAILABLE",
            )
            is False
        )
        assert (
            async_grpc_client._should_record_server_unreached(
                exc=_ErrWithMeta(),
                received_server_response=False,
                error_type="UNAVAILABLE",
            )
            is False
        )
        assert (
            async_grpc_client._should_record_server_unreached(
                received_server_response=False, error_type="UNAVAILABLE"
            )
            is True
        )

        # Local validation errors never reach the network, so they are not "unreached".
        assert (
            async_grpc_client._should_record_server_unreached(
                received_server_response=False, error_type="CLIENT_VALIDATION_ERROR"
            )
            is False
        )

        # 2. All 4 interceptors bypass tracking inside suppress_metrics(), and record server_unreached on continuation failure
        u_u, u_s, s_u, s_s = async_grpc_client._create_metrics_interceptors(
            recorder, direct_path_attempted=False
        )
        details = mock.MagicMock(method="/google.storage.v2.Storage/GetBucket")

        with _opentelemetry_metrics.suppress_metrics():
            for interceptor, method_name in (
                (u_u, "intercept_unary_unary"),
                (u_s, "intercept_unary_stream"),
                (s_u, "intercept_stream_unary"),
                (s_s, "intercept_stream_stream"),
            ):
                sentinel = object()
                res = await getattr(interceptor, method_name)(
                    mock.AsyncMock(return_value=sentinel), details, "req"
                )
                assert res is sentinel
        recorder.attempts_counter.add.assert_not_called()

        # Continuation failure with NotFound does NOT record server_unreached
        for interceptor, method_name in (
            (u_u, "intercept_unary_unary"),
            (u_s, "intercept_unary_stream"),
            (s_u, "intercept_stream_unary"),
            (s_s, "intercept_stream_stream"),
        ):
            recorder.server_unreached_counter.add.reset_mock()
            with pytest.raises(api_exceptions.NotFound):
                await getattr(interceptor, method_name)(
                    mock.AsyncMock(side_effect=api_exceptions.NotFound("404")),
                    details,
                    "req",
                )
            recorder.server_unreached_counter.add.assert_not_called()

        # Continuation failure with ServiceUnavailable DOES record server_unreached
        for interceptor, method_name in (
            (u_u, "intercept_unary_unary"),
            (u_s, "intercept_unary_stream"),
            (s_u, "intercept_stream_unary"),
            (s_s, "intercept_stream_stream"),
        ):
            recorder.server_unreached_counter.add.reset_mock()
            with pytest.raises(api_exceptions.ServiceUnavailable):
                await getattr(interceptor, method_name)(
                    mock.AsyncMock(
                        side_effect=api_exceptions.ServiceUnavailable("503")
                    ),
                    details,
                    "req",
                )
            recorder.server_unreached_counter.add.assert_called_once()

        # 3. _started_after_failure reset on response across unary, __aiter__, and read()
        op = _opentelemetry_metrics._OperationState(
            client_method="storage.asyncio.AsyncMultiRangeDownloader.download_ranges",
            operation="ReadObject",
            rpc_method="google.storage.v2.Storage/BidiReadObject",
        )
        op.mark_attempt_failed("UNAVAILABLE")

        # (a) Unary _await_impl resets _started_after_failure
        class _SimpleUnary:
            async def _coro(self):
                return "ok"

            def __await__(self):
                return self._coro().__await__()

        tracked_u = async_grpc_client._TrackedUnaryUnaryCall(
            _SimpleUnary(),
            recorder,
            "google.storage.v2.Storage/GetObject",
            "GetObject",
            0.0,
            op,
        )
        assert tracked_u._started_after_failure is True
        assert await tracked_u == "ok"
        assert tracked_u._started_after_failure is False

        # (b) Stream __aiter__ resets _started_after_failure
        op.mark_attempt_failed("UNAVAILABLE")

        class _SimpleIterStream:
            def __aiter__(self):
                async def _g():
                    yield "chunk1"

                return _g()

        tracked_iter = async_grpc_client._TrackedUnaryStreamCall(
            _SimpleIterStream(),
            recorder,
            "google.storage.v2.Storage/ReadObject",
            "ReadObject",
            0.0,
            op,
        )
        assert tracked_iter._started_after_failure is True
        items = [x async for x in tracked_iter]
        assert items == ["chunk1"]
        assert tracked_iter._started_after_failure is False

        # (c) Stream read() resets _started_after_failure so a subsequent mid-stream failure
        # followed by cancel() preserves last_failure_error_type instead of overwriting with CANCELLED
        op.mark_attempt_failed("UNAVAILABLE")
        raw_reopened = mock.MagicMock()
        raw_reopened.read = mock.AsyncMock(return_value="first_msg")
        raw_reopened.cancel = mock.MagicMock(return_value=True)
        tracked_reopened = async_grpc_client._TrackedStreamStreamCall(
            raw_reopened,
            recorder,
            "google.storage.v2.Storage/BidiReadObject",
            "ReadObject",
            0.0,
            op,
        )
        assert tracked_reopened._started_after_failure is True
        # First open retry consumes the prior error and reads a message
        op.consume_retry_error()
        assert await tracked_reopened.read() == "first_msg"
        assert tracked_reopened._started_after_failure is False

        # Now a second mid-stream failure occurs (e.g. ABORTED), then stream is cancelled during reopen
        op.mark_attempt_failed("ABORTED")
        recorder.retries_counter.add.reset_mock()
        recorder.server_unreached_counter.add.reset_mock()
        tracked_reopened.cancel()
        # Because _started_after_failure was reset to False, cancel() is treated as stale teardown
        assert op.last_failure_error_type == "ABORTED"
        recorder.retries_counter.add.assert_not_called()
        recorder.server_unreached_counter.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_tracked_call_record_once_server_unreached(
        self, grpc_metrics_recorder
    ):
        from google.api_core import exceptions as api_exceptions

        recorder = grpc_metrics_recorder
        unreached = recorder.server_unreached_counter.add
        server_metadata = (("x-server", "1"),)

        class _UnavailableWithMetadata(api_exceptions.ServiceUnavailable):
            trailing_metadata = None

            def initial_metadata(self):
                return server_metadata

        class _FailingUnary:
            def __init__(self, exc):
                self._exc = exc

            async def _coro(self):
                raise self._exc

            def __await__(self):
                return self._coro().__await__()

        def _tracked_unary(exc):
            return async_grpc_client._TrackedUnaryUnaryCall(
                _FailingUnary(exc),
                recorder,
                "google.storage.v2.Storage/GetObject",
                "GetObject",
                0.0,
                None,
                direct_path_attempted=False,
            )

        def _tracked_stream(exc, initial_metadata=None):
            raw = types.SimpleNamespace(
                read=mock.AsyncMock(side_effect=exc),
                _cython_call=types.SimpleNamespace(
                    _initial_metadata=initial_metadata,
                    _trailing_metadata=None,
                    _status=None,
                ),
            )
            return async_grpc_client._TrackedStreamStreamCall(
                raw,
                recorder,
                "google.storage.v2.Storage/BidiReadObject",
                "ReadObject",
                0.0,
                None,
                direct_path_attempted=True,
            )

        # (a) ``await call`` fails without server metadata -> recorded once.
        with pytest.raises(api_exceptions.ServiceUnavailable):
            await _tracked_unary(api_exceptions.ServiceUnavailable("503"))
        unreached.assert_called_once()
        args, kwargs = unreached.call_args
        assert args == (1,)
        attrs = kwargs["attributes"]
        assert attrs["error.type"] == "UNAVAILABLE"
        assert attrs["gcp.storage.operation"] == "GetObject"
        assert attrs["network.path"] == "unknown"
        assert attrs["rpc.system.name"] == "grpc"
        assert "gcp.client.method" not in attrs
        assert "rpc.method" not in attrs
        recorder.attempts_counter.add.assert_called_once()

        # (b) ``await call`` fails with server metadata -> the server was reached.
        unreached.reset_mock()
        recorder.attempts_counter.add.reset_mock()
        with pytest.raises(api_exceptions.ServiceUnavailable):
            await _tracked_unary(_UnavailableWithMetadata("503"))
        unreached.assert_not_called()
        recorder.attempts_counter.add.assert_called_once()

        # (c) ``await call`` fails with a local validation error -> not recorded.
        recorder.attempts_counter.add.reset_mock()
        with pytest.raises(ValueError):
            await _tracked_unary(ValueError("bad argument"))
        unreached.assert_not_called()
        _, attempt_kwargs = recorder.attempts_counter.add.call_args
        assert attempt_kwargs["attributes"]["error.type"] == "CLIENT_VALIDATION_ERROR"

        # (d) ``call.read()`` fails without server metadata -> recorded once.
        with pytest.raises(api_exceptions.ServiceUnavailable):
            await _tracked_stream(api_exceptions.ServiceUnavailable("503")).read()
        unreached.assert_called_once()
        _, kwargs = unreached.call_args
        attrs = kwargs["attributes"]
        assert attrs["error.type"] == "UNAVAILABLE"
        assert attrs["gcp.storage.operation"] == "ReadObject"
        assert attrs["network.path"] == "unknown"
        assert "gcp.client.method" not in attrs
        assert "rpc.method" not in attrs

        # (e) ``call.read()`` fails after the call received server metadata.
        unreached.reset_mock()
        with pytest.raises(api_exceptions.ServiceUnavailable):
            await _tracked_stream(
                api_exceptions.ServiceUnavailable("503"),
                initial_metadata=server_metadata,
            ).read()
        unreached.assert_not_called()

    @pytest.mark.parametrize(
        "universe_domain,client_kwargs,expected",
        [
            ("googleapis.com", {}, True),
            ("googleapis.com", {"attempt_direct_path": False}, False),
            # DirectPath over Interconnect turns DirectPath on.
            (
                "googleapis.com",
                {
                    "attempt_direct_path": False,
                    "attempt_direct_path_xds_over_interconnect": True,
                },
                True,
            ),
            # DirectPath is never attempted outside the default universe.
            ("example.com", {}, False),
        ],
    )
    @mock.patch("google.cloud._storage_v2.StorageAsyncClient")
    def test_metrics_interceptors_use_resolved_direct_path(
        self,
        mock_async_storage_client,
        monkeypatch,
        universe_domain,
        client_kwargs,
        expected,
    ):
        monkeypatch.setattr(_opentelemetry_metrics, "HAS_OPENTELEMETRY_METRICS", True)
        monkeypatch.setattr(_opentelemetry_metrics, "_ENABLE_METRICS_DEV_GATE", True)
        mock_transport_cls = mock.MagicMock()
        mock_async_storage_client.get_transport_class.return_value = mock_transport_cls
        credentials = mock.Mock(
            spec=auth_credentials.Credentials, universe_domain=universe_domain
        )

        async_grpc_client.AsyncGrpcClient(
            credentials=credentials,
            client_options=client_options.ClientOptions(
                universe_domain=universe_domain
            ),
            enable_metrics=True,
            **client_kwargs,
        )

        interceptors = mock_transport_cls.create_channel.call_args.kwargs[
            "interceptors"
        ]
        assert len(interceptors) == 4
        assert {i._direct_path_attempted for i in interceptors} == {expected}
