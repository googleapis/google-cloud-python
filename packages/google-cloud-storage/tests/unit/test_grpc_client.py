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

import linecache
import unittest
import warnings
from unittest import mock

import pytest
from google.api_core import client_info as api_core_client_info
from google.api_core import client_options as client_options_lib
from google.api_core.gapic_v1 import client_info as gapic_client_info
from google.auth import credentials as auth_credentials

from google.cloud.storage import grpc_client

_INTERCONNECT_ENV = "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT"
_ARGUMENT_SOURCE = "The attempt_direct_path_xds_over_interconnect argument"
_ENV_SOURCE = f"The {_INTERCONNECT_ENV} environment variable"


@pytest.fixture(autouse=True)
def _hermetic_env(monkeypatch):
    """Keeps the runner's environment from changing host, mTLS, metrics, or DirectPath resolution."""
    monkeypatch.delenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", raising=False)
    monkeypatch.delenv("GOOGLE_API_CERTIFICATE_CONFIG", raising=False)
    monkeypatch.delenv("GOOGLE_API_USE_MTLS_ENDPOINT", raising=False)
    monkeypatch.delenv(
        "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT", raising=False
    )
    monkeypatch.setenv("GOOGLE_API_USE_CLIENT_CERTIFICATE", "false")
    monkeypatch.delenv("GCP_STORAGE_PYTHON_ENABLE_OTEL_METRICS", raising=False)
    monkeypatch.delenv("GCP_STORAGE_PYTHON_ENABLE_OTEL_DEBUG_METRICS", raising=False)


def _make_credentials(spec=None):
    if spec is None:
        return mock.Mock(
            spec=auth_credentials.Credentials, universe_domain="googleapis.com"
        )
    return mock.Mock(spec=spec)


_DEFAULT_CHANNEL_OPTIONS = [
    ("grpc.max_send_message_length", -1),
    ("grpc.max_receive_message_length", -1),
]


def _invoke_factories(
    mock_storage_client,
    mock_transport_cls,
    ssl_credentials=None,
    **transport_kwargs,
):
    """Invokes transport and channel factories using StorageGrpcTransport's call shape."""
    transport_factory = mock_storage_client.call_args.kwargs["transport"]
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
        ssl_credentials=ssl_credentials,
        quota_project_id=transport_kwargs.get("quota_project_id"),
        options=_DEFAULT_CHANNEL_OPTIONS,
    )
    return transport


class TestGrpcClient(unittest.TestCase):
    @mock.patch("google.cloud.client.ClientWithProject.__init__")
    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_constructor_defaults_and_options(
        self, mock_storage_client, mock_base_client
    ):
        mock_transport_cls = mock.MagicMock()
        mock_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials(spec=["_base", "_get_project_id"])
        mock_client_info = mock.Mock()
        client_options_dict = {"api_endpoint": "test.endpoint"}

        mock_base_instance = mock_base_client.return_value
        mock_base_instance._credentials = mock_creds

        client = grpc_client.GrpcClient(
            project="test-project",
            credentials=mock_creds,
            client_info=mock_client_info,
            client_options=client_options_dict,
        )

        # 1. Assert that the base class was initialized correctly.
        mock_base_client.assert_called_once_with(
            project="test-project", credentials=mock_creds
        )

        # 2. Assert DirectPath is ON by default and factories are forwarded.
        mock_storage_client.get_transport_class.assert_called_once_with("grpc")
        kwargs = mock_storage_client.call_args.kwargs
        self.assertIs(kwargs["credentials"], mock_creds)
        self.assertIs(kwargs["client_info"], mock_client_info)
        self.assertEqual(kwargs["client_options"], client_options_dict)
        transport = _invoke_factories(
            mock_storage_client,
            mock_transport_cls,
            host="test.endpoint",
            credentials=mock_creds,
        )
        self.assertIs(transport, mock_transport_cls.return_value)
        mock_transport_cls.create_channel.assert_called_once_with(
            "test.endpoint",
            credentials=mock_creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id=None,
            options=_DEFAULT_CHANNEL_OPTIONS,
            attempt_direct_path=True,
        )

        # 3. Assert the client instance holds the mocked GAPIC client.
        self.assertIs(client.grpc_client, mock_storage_client.return_value)

    @mock.patch("google.cloud.storage.grpc_client.ClientWithProject")
    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_constructor_disables_direct_path(
        self, mock_storage_client, mock_base_client
    ):
        mock_transport_cls = mock.MagicMock()
        mock_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()
        mock_base_instance = mock_base_client.return_value
        mock_base_instance._credentials = mock_creds

        grpc_client.GrpcClient(
            project="test-project",
            credentials=mock_creds,
            attempt_direct_path=False,
        )

        _invoke_factories(
            mock_storage_client, mock_transport_cls, credentials=mock_creds
        )
        mock_transport_cls.create_channel.assert_called_once_with(
            "storage.googleapis.com",
            credentials=mock_creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id=None,
            options=_DEFAULT_CHANNEL_OPTIONS,
            attempt_direct_path=False,
        )

    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_constructor_initialize_with_api_key(self, mock_storage_client):
        # Instantiate with just the api_key.
        grpc_client.GrpcClient(project="test-project", api_key="test-api-key")

        # Assert that the GAPIC client was called with client_options
        # that contains the api_key.
        kwargs = mock_storage_client.call_args.kwargs
        self.assertIsNone(kwargs["credentials"])
        self.assertTrue(callable(kwargs["transport"]))
        self.assertNotIn("client_info", kwargs)
        self.assertEqual(kwargs["client_options"], {"api_key": "test-api-key"})

    @mock.patch("google.cloud.storage.grpc_client.ClientWithProject")
    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_grpc_client_property(self, mock_storage_client, mock_base_client):
        mock_creds = _make_credentials()
        mock_base_client.return_value._credentials = mock_creds

        client = grpc_client.GrpcClient(project="test-project", credentials=mock_creds)

        retrieved_client = client.grpc_client

        self.assertIs(retrieved_client, mock_storage_client.return_value)

    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_constructor_with_api_key_and_client_options(self, mock_storage_client):
        client_options_obj = client_options_lib.ClientOptions(
            api_endpoint="test.endpoint"
        )
        self.assertIsNone(client_options_obj.api_key)

        grpc_client.GrpcClient(
            project="test-project",
            client_options=client_options_obj,
            api_key="new-test-key",
        )

        kwargs = mock_storage_client.call_args.kwargs
        self.assertIsNone(kwargs["credentials"])
        self.assertTrue(callable(kwargs["transport"]))
        self.assertNotIn("client_info", kwargs)
        self.assertIs(kwargs["client_options"], client_options_obj)
        self.assertEqual(client_options_obj.api_key, "new-test-key")

    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_constructor_with_api_key_and_dict_options(self, mock_storage_client):
        client_options_dict = {"api_endpoint": "test.endpoint"}

        grpc_client.GrpcClient(
            project="test-project",
            client_options=client_options_dict,
            api_key="new-test-key",
        )

        expected_options = {
            "api_endpoint": "test.endpoint",
            "api_key": "new-test-key",
        }
        kwargs = mock_storage_client.call_args.kwargs
        self.assertIsNone(kwargs["credentials"])
        self.assertTrue(callable(kwargs["transport"]))
        self.assertNotIn("client_info", kwargs)
        self.assertEqual(kwargs["client_options"], expected_options)

    @mock.patch("google.cloud.storage.grpc_client.ClientWithProject")
    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_grpc_client_attempt_direct_path_xds_over_interconnect(
        self, mock_storage_client, mock_base_client
    ):
        mock_transport_cls = mock.MagicMock()
        mock_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()
        mock_base_client.return_value._credentials = mock_creds

        grpc_client.GrpcClient(
            project="test-project",
            credentials=mock_creds,
            attempt_direct_path_xds_over_interconnect=True,
        )

        _invoke_factories(
            mock_storage_client, mock_transport_cls, credentials=mock_creds
        )
        mock_transport_cls.create_channel.assert_called_once_with(
            "storage-direct.googleapis.com",
            credentials=mock_creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id=None,
            options=_DEFAULT_CHANNEL_OPTIONS,
            attempt_direct_path=True,
            attempt_direct_path_xds_over_interconnect=True,
        )

    @mock.patch("google.cloud.storage.grpc_client.ClientWithProject")
    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_create_gapic_client_custom_client_options_with_interconnect(
        self, mock_storage_client, mock_base_client
    ):
        mock_transport_cls = mock.MagicMock()
        mock_storage_client.get_transport_class.return_value = mock_transport_cls
        mock_creds = _make_credentials()
        mock_base_client.return_value._credentials = mock_creds

        client_options_obj = client_options_lib.ClientOptions(
            api_endpoint="custom.endpoint.com",
            quota_project_id="my-quota-proj",
        )
        grpc_client.GrpcClient(
            project="test-project",
            credentials=mock_creds,
            client_options=client_options_obj,
            attempt_direct_path_xds_over_interconnect=True,
        )

        _invoke_factories(
            mock_storage_client,
            mock_transport_cls,
            host="custom.endpoint.com",
            credentials=mock_creds,
            quota_project_id="my-quota-proj",
        )
        mock_transport_cls.create_channel.assert_called_once_with(
            "custom.endpoint.com",
            credentials=mock_creds,
            credentials_file=None,
            scopes=None,
            ssl_credentials=None,
            quota_project_id="my-quota-proj",
            options=_DEFAULT_CHANNEL_OPTIONS,
            attempt_direct_path=True,
            attempt_direct_path_xds_over_interconnect=True,
        )

    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_universe_domain_routing_and_direct_path_disabled(
        self, mock_create_channel
    ):
        import grpc

        mock_create_channel.return_value = mock.MagicMock(spec=grpc.Channel)
        other_creds = _make_credentials()
        other_creds.universe_domain = "example.com"
        anon_creds = auth_credentials.AnonymousCredentials()
        cases = [
            (
                {"GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT": "true"},
                other_creds,
                {"universe_domain": "example.com", "quota_project_id": "qp"},
                "storage.example.com",
                "storage.example.com:443",
                "qp",
            ),
            (
                {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "example.com"},
                other_creds,
                None,
                "storage.example.com",
                "storage.example.com:443",
                None,
            ),
            (
                {},
                other_creds,
                client_options_lib.ClientOptions(
                    universe_domain="example.com", api_endpoint="custom.example.com:443"
                ),
                "custom.example.com:443",
                "custom.example.com:443",
                None,
            ),
            (
                {},
                anon_creds,
                {"universe_domain": "example.com", "api_endpoint": "localhost:8888"},
                "localhost:8888",
                "localhost:8888",
                None,
            ),
        ]
        for (
            env,
            creds,
            opts,
            expected_api_endpoint,
            expected_target,
            expected_quota_project,
        ) in cases:
            mock_create_channel.reset_mock()
            with (
                self.subTest(expected_target=expected_target, opts=opts),
                mock.patch.dict("os.environ", env, clear=False),
                pytest.warns(UserWarning, match="is ignored for the universe domain"),
            ):
                client = grpc_client.GrpcClient(
                    project="test-project",
                    credentials=creds,
                    client_options=opts,
                    attempt_direct_path=True,
                    attempt_direct_path_xds_over_interconnect=True,
                )
            self.assertEqual(client.universe_domain, "example.com")
            self.assertEqual(client.grpc_client.universe_domain, "example.com")
            self.assertEqual(client.grpc_client.api_endpoint, expected_api_endpoint)
            mock_create_channel.assert_called_once()
            self.assertEqual(mock_create_channel.call_args.args[0], expected_target)
            kwargs = mock_create_channel.call_args.kwargs
            self.assertIs(kwargs["credentials"], creds)
            self.assertEqual(kwargs["quota_project_id"], expected_quota_project)
            self.assertFalse(kwargs["attempt_direct_path"])
            self.assertFalse(kwargs["attempt_direct_path_xds_over_interconnect"])

    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_empty_universe_domain_error(self, mock_storage_client):
        mock_transport_cls = mock.MagicMock()
        mock_storage_client.get_transport_class.return_value = mock_transport_cls

        with self.assertRaisesRegex(
            ValueError, "Universe Domain cannot be an empty string"
        ):
            grpc_client.GrpcClient(
                project="test-project",
                credentials=_make_credentials(),
                client_options={"universe_domain": ""},
            )
        mock_transport_cls.create_channel.assert_not_called()

    @mock.patch("google.auth.default")
    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_universe_domain_validation_errors(
        self, mock_storage_client, mock_auth_default
    ):
        mock_transport_cls = mock.MagicMock()
        mock_storage_client.get_transport_class.return_value = mock_transport_cls
        other_creds = _make_credentials()
        other_creds.universe_domain = "example.com"
        mock_auth_default.return_value = (other_creds, "test-project")

        with self.assertRaisesRegex(ValueError, "example.com"):
            grpc_client.GrpcClient(project="test-project", credentials=other_creds)
        with self.assertRaisesRegex(ValueError, "example.com"):
            grpc_client.GrpcClient(project="test-project")
        mock_transport_cls.create_channel.assert_not_called()

    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_real_gapic_client_integration_non_default_universe(
        self, mock_create_channel
    ):
        import grpc

        mock_create_channel.return_value = mock.MagicMock(spec=grpc.Channel)
        mock_creds = _make_credentials()
        mock_creds.universe_domain = "example.com"
        client = grpc_client.GrpcClient(
            project="test-project",
            credentials=mock_creds,
            client_options={"universe_domain": "example.com"},
        )
        self.assertEqual(client.universe_domain, "example.com")
        self.assertEqual(client.grpc_client.universe_domain, "example.com")
        self.assertEqual(client.grpc_client.api_endpoint, "storage.example.com")
        self.assertEqual(
            mock_create_channel.call_args.args[0], "storage.example.com:443"
        )
        self.assertFalse(mock_create_channel.call_args.kwargs["attempt_direct_path"])

    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_real_gapic_client_integration_interconnect(self, mock_create_channel):
        import grpc

        mock_create_channel.return_value = mock.MagicMock(spec=grpc.Channel)
        client = grpc_client.GrpcClient(
            project="test-project",
            credentials=_make_credentials(),
            attempt_direct_path_xds_over_interconnect=True,
        )
        self.assertEqual(client.universe_domain, "googleapis.com")
        self.assertEqual(client.grpc_client.api_endpoint, "storage.googleapis.com")
        self.assertEqual(
            mock_create_channel.call_args.args[0],
            "storage-direct.googleapis.com:443",
        )
        kwargs = mock_create_channel.call_args.kwargs
        self.assertTrue(kwargs["attempt_direct_path"])
        self.assertTrue(kwargs["attempt_direct_path_xds_over_interconnect"])

    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_universe_domain_and_interconnect_from_env(self, mock_storage_client):
        mock_transport_cls = mock.MagicMock()
        mock_storage_client.get_transport_class.return_value = mock_transport_cls
        creds = _make_credentials()
        creds.universe_domain = "example.com"
        env = {
            "GOOGLE_CLOUD_UNIVERSE_DOMAIN": "example.com",
            "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT": "true",
        }

        with mock.patch.dict("os.environ", env):
            with pytest.warns(UserWarning, match="is ignored for the universe domain"):
                client = grpc_client.GrpcClient(
                    project="test-project", credentials=creds
                )

        self.assertEqual(client.universe_domain, "example.com")
        _invoke_factories(
            mock_storage_client,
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
            options=_DEFAULT_CHANNEL_OPTIONS,
            attempt_direct_path=False,
            attempt_direct_path_xds_over_interconnect=False,
        )

    @mock.patch("grpc.ssl_channel_credentials")
    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_init_applies_client_cert_source_for_mtls(
        self, mock_create_channel, mock_ssl_creds
    ):
        import grpc

        mock_create_channel.return_value = mock.MagicMock(spec=grpc.Channel)
        mock_creds = _make_credentials()
        cert_source = mock.Mock(return_value=(b"example-cert", b"example-key"))

        with mock.patch.dict(
            "os.environ", {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "true"}, clear=False
        ):
            client = grpc_client.GrpcClient(
                project="test-project",
                credentials=mock_creds,
                client_options=client_options_lib.ClientOptions(
                    client_cert_source=cert_source
                ),
            )

        mock_ssl_creds.assert_called_once_with(
            certificate_chain=b"example-cert", private_key=b"example-key"
        )
        self.assertEqual(client.grpc_client.api_endpoint, "storage.mtls.googleapis.com")
        self.assertEqual(
            mock_create_channel.call_args.args[0], "storage.mtls.googleapis.com:443"
        )
        self.assertIs(
            mock_create_channel.call_args.kwargs["ssl_credentials"],
            mock_ssl_creds.return_value,
        )
        self.assertFalse(mock_create_channel.call_args.kwargs["attempt_direct_path"])

    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_init_disables_direct_path_for_mtls_endpoint(self, mock_create_channel):
        import grpc

        mock_create_channel.return_value = mock.MagicMock(spec=grpc.Channel)
        cases = [
            (
                "env_always",
                {"GOOGLE_API_USE_MTLS_ENDPOINT": "always"},
                None,
                "storage.mtls.googleapis.com",
                "storage.mtls.googleapis.com:443",
            ),
            (
                "api_endpoint",
                {},
                {"api_endpoint": "storage.mtls.googleapis.com"},
                "storage.mtls.googleapis.com",
                "storage.mtls.googleapis.com:443",
            ),
            (
                "trailing_dot_api_endpoint",
                {},
                {"api_endpoint": "storage.mtls.googleapis.com."},
                "storage.mtls.googleapis.com.",
                "storage.mtls.googleapis.com.:443",
            ),
            (
                "sandbox_mtls_api_endpoint",
                {},
                {"api_endpoint": "storage.mtls.sandbox.googleapis.com"},
                "storage.mtls.sandbox.googleapis.com",
                "storage.mtls.sandbox.googleapis.com:443",
            ),
            (
                "https_api_endpoint",
                {},
                {"api_endpoint": "https://storage.mtls.googleapis.com"},
                "https://storage.mtls.googleapis.com",
                "https://storage.mtls.googleapis.com",
            ),
            (
                "dns_api_endpoint",
                {},
                {"api_endpoint": "dns:///storage.mtls.googleapis.com:443"},
                "dns:///storage.mtls.googleapis.com:443",
                "dns:///storage.mtls.googleapis.com:443",
            ),
        ]
        for name, env, options, expected_api_endpoint, expected_target in cases:
            with self.subTest(name), mock.patch.dict("os.environ", env):
                mock_create_channel.reset_mock()
                client = grpc_client.GrpcClient(
                    project="test-project",
                    credentials=_make_credentials(),
                    client_options=options,
                )
                self.assertEqual(client.grpc_client.api_endpoint, expected_api_endpoint)
                self.assertEqual(mock_create_channel.call_args.args[0], expected_target)
                kwargs = mock_create_channel.call_args.kwargs
                self.assertIsNone(kwargs["ssl_credentials"])
                self.assertFalse(kwargs["attempt_direct_path"])

    @mock.patch("grpc.ssl_channel_credentials")
    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_mtls_disables_interconnect(self, mock_create_channel, mock_ssl_creds):
        import grpc

        mock_create_channel.return_value = mock.MagicMock(spec=grpc.Channel)
        cert_source = mock.Mock(return_value=(b"example-cert", b"example-key"))
        cases = [
            (
                "cert_source_w_default_endpoint_and_arg",
                {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "true"},
                client_options_lib.ClientOptions(
                    api_endpoint="storage.googleapis.com",
                    client_cert_source=cert_source,
                ),
                True,
                "storage.googleapis.com:443",
                True,
                _ARGUMENT_SOURCE,
            ),
            (
                "cert_source_w_interconnect_env",
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    _INTERCONNECT_ENV: "true",
                },
                client_options_lib.ClientOptions(client_cert_source=cert_source),
                None,
                "storage.mtls.googleapis.com:443",
                True,
                _ENV_SOURCE,
            ),
            (
                "cert_source_w_arg_and_env",
                {
                    "GOOGLE_API_USE_CLIENT_CERTIFICATE": "true",
                    _INTERCONNECT_ENV: "true",
                },
                client_options_lib.ClientOptions(client_cert_source=cert_source),
                True,
                "storage.mtls.googleapis.com:443",
                True,
                _ARGUMENT_SOURCE,
            ),
            (
                "env_mtls_always_and_interconnect_arg",
                {"GOOGLE_API_USE_MTLS_ENDPOINT": "always"},
                None,
                True,
                "storage.mtls.googleapis.com:443",
                False,
                _ARGUMENT_SOURCE,
            ),
            (
                "env_mtls_always_and_interconnect_env",
                {
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "always",
                    _INTERCONNECT_ENV: "true",
                },
                None,
                None,
                "storage.mtls.googleapis.com:443",
                False,
                _ENV_SOURCE,
            ),
            (
                "sandbox_mtls_endpoint_and_interconnect_arg",
                {},
                {"api_endpoint": "storage.mtls.sandbox.googleapis.com"},
                True,
                "storage.mtls.sandbox.googleapis.com:443",
                False,
                _ARGUMENT_SOURCE,
            ),
        ]
        for (
            name,
            env,
            options,
            interconnect_opt,
            expected_target,
            expect_ssl,
            expected_source,
        ) in cases:
            with self.subTest(name), mock.patch.dict("os.environ", env):
                mock_create_channel.reset_mock()
                with pytest.warns(UserWarning) as record:
                    grpc_client.GrpcClient(
                        project="test-project",
                        credentials=_make_credentials(),
                        client_options=options,
                        attempt_direct_path_xds_over_interconnect=interconnect_opt,
                    )
                self.assertEqual(len(record), 1)
                message = str(record[0].message)
                self.assertTrue(message.startswith(expected_source))
                self.assertIn("mutual TLS", message)
                self.assertEqual(record[0].filename, __file__)
                source_line = linecache.getline(__file__, record[0].lineno)
                self.assertIn("grpc_client.GrpcClient(", source_line)

                mock_create_channel.assert_called_once()
                self.assertEqual(mock_create_channel.call_args.args[0], expected_target)
                kwargs = mock_create_channel.call_args.kwargs
                self.assertFalse(kwargs["attempt_direct_path"])
                self.assertFalse(kwargs["attempt_direct_path_xds_over_interconnect"])
                if expect_ssl:
                    self.assertIs(
                        kwargs["ssl_credentials"], mock_ssl_creds.return_value
                    )
                else:
                    self.assertIsNone(kwargs["ssl_credentials"])

    @mock.patch("grpc.ssl_channel_credentials")
    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_no_interconnect_request_with_mtls_is_silent(
        self, mock_create_channel, mock_ssl_creds
    ):
        import grpc

        mock_create_channel.return_value = mock.MagicMock(spec=grpc.Channel)
        cert_source = mock.Mock(return_value=(b"example-cert", b"example-key"))
        cases = [
            (
                "cert_source_defaults",
                {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "true"},
                client_options_lib.ClientOptions(client_cert_source=cert_source),
                None,
                False,
            ),
            (
                "mtls_always_env_false",
                {
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "always",
                    _INTERCONNECT_ENV: "false",
                },
                None,
                None,
                True,
            ),
            (
                "mtls_always_arg_false_over_env_true",
                {
                    "GOOGLE_API_USE_MTLS_ENDPOINT": "always",
                    _INTERCONNECT_ENV: "true",
                },
                None,
                False,
                True,
            ),
        ]
        for name, env, options, interconnect_opt, expect_interconnect_kwarg in cases:
            with (
                self.subTest(name),
                mock.patch.dict("os.environ", env),
                warnings.catch_warnings(),
            ):
                warnings.simplefilter("error")
                mock_create_channel.reset_mock()
                grpc_client.GrpcClient(
                    project="test-project",
                    credentials=_make_credentials(),
                    client_options=options,
                    attempt_direct_path_xds_over_interconnect=interconnect_opt,
                )
                mock_create_channel.assert_called_once()
                kwargs = mock_create_channel.call_args.kwargs
                self.assertFalse(kwargs["attempt_direct_path"])
                if expect_interconnect_kwarg:
                    self.assertFalse(
                        kwargs["attempt_direct_path_xds_over_interconnect"]
                    )
                else:
                    self.assertNotIn(
                        "attempt_direct_path_xds_over_interconnect", kwargs
                    )

    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_mtls_warning_direct_channel_factory_invocation_stacklevel_fallback(
        self, mock_storage_client
    ):
        _, mock_transport_cls = _make_client_w_mock_transport(
            mock_storage_client, attempt_direct_path_xds_over_interconnect=True
        )
        mock_ssl_creds = mock.Mock()
        with pytest.warns(UserWarning) as record:
            _invoke_factories(
                mock_storage_client,
                mock_transport_cls,
                ssl_credentials=mock_ssl_creds,
                credentials=mock_storage_client.call_args.kwargs["credentials"],
            )

        self.assertEqual(len(record), 1)
        self.assertTrue(str(record[0].message).startswith(_ARGUMENT_SOURCE))
        self.assertEqual(record[0].filename, __file__)
        source_line = linecache.getline(__file__, record[0].lineno)
        self.assertIn("channel_factory(", source_line)
        mock_transport_cls.create_channel.assert_called_once_with(
            "storage.googleapis.com",
            credentials=mock.ANY,
            credentials_file=None,
            scopes=None,
            ssl_credentials=mock_ssl_creds,
            quota_project_id=None,
            options=_DEFAULT_CHANNEL_OPTIONS,
            attempt_direct_path=False,
            attempt_direct_path_xds_over_interconnect=False,
        )

    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_init_accepts_api_core_and_gapic_client_info(self, mock_create_channel):
        import grpc

        from google.cloud._storage_v2.services.storage.transports import (
            base as storage_transports_base,
        )
        from google.cloud._storage_v2.types import storage

        mock_channel = mock.MagicMock(spec=grpc.Channel)
        mock_channel.unary_unary.return_value.with_call.return_value = (
            storage.Bucket(),
            mock.MagicMock(),
        )
        mock_create_channel.return_value = mock_channel
        mock_creds = _make_credentials()
        default_gapic_token = (
            f"gapic/{storage_transports_base.DEFAULT_CLIENT_INFO.gapic_version}"
        )
        default_pb_token = (
            f"pb/{storage_transports_base.DEFAULT_CLIENT_INFO.protobuf_runtime_version}"
        )

        api_core_user_agent_only = api_core_client_info.ClientInfo(
            user_agent="my-app/1.0"
        )
        gapic_user_agent_only = gapic_client_info.ClientInfo(
            user_agent="my-gapic-app/2.0"
        )
        api_core_explicit = api_core_client_info.ClientInfo(
            python_version="3.13.0",
            grpc_version="1.70.0",
            api_core_version="2.45.0",
            gapic_version="1.2.3",
            client_library_version="3.18.0",
            user_agent="my-app-explicit/1.0",
            rest_version="2.33.0",
            protobuf_runtime_version="6.33.5",
        )
        gapic_explicit = gapic_client_info.ClientInfo(
            user_agent="my-gapic-explicit/3.0",
            gapic_version="1.2.3",
            protobuf_runtime_version="6.33.5",
        )
        gapic_partial = gapic_client_info.ClientInfo(
            user_agent="my-gapic-partial/4.0",
            gapic_version="1.2.3",
        )

        self.assertIs(
            grpc_client._normalize_grpc_client_info(gapic_explicit), gapic_explicit
        )

        cases = [
            (
                "api_core_user_agent_only",
                api_core_user_agent_only,
                ["my-app/1.0", default_gapic_token, default_pb_token],
                [default_gapic_token, default_pb_token],
                None,
                None,
            ),
            (
                "gapic_user_agent_only",
                gapic_user_agent_only,
                ["my-gapic-app/2.0", default_gapic_token, default_pb_token],
                [default_gapic_token, default_pb_token],
                None,
                None,
            ),
            (
                "api_core_explicit",
                api_core_explicit,
                [
                    "my-app-explicit/1.0",
                    "gl-python/3.13.0",
                    "grpc/1.70.0",
                    "rest/2.33.0",
                    "gax/2.45.0",
                    "gapic/1.2.3",
                    "gccl/3.18.0",
                    "pb/6.33.5",
                ],
                [],
                "1.2.3",
                "6.33.5",
            ),
            (
                "gapic_explicit",
                gapic_explicit,
                ["my-gapic-explicit/3.0", "gapic/1.2.3", "pb/6.33.5"],
                [],
                "1.2.3",
                "6.33.5",
            ),
            (
                "gapic_partial",
                gapic_partial,
                ["my-gapic-partial/4.0", "gapic/1.2.3", default_pb_token],
                [default_pb_token],
                "1.2.3",
                None,
            ),
        ]

        for (
            name,
            info,
            expected_tokens,
            extra_default_tokens,
            orig_gapic_version,
            orig_pb_version,
        ) in cases:
            mock_channel.reset_mock()
            with self.subTest(name):
                client = grpc_client.GrpcClient(
                    project="test-project",
                    credentials=mock_creds,
                    client_info=info,
                )
                client.grpc_client.get_bucket(name="projects/_/buckets/test-bucket")
                call_metadata = (
                    mock_channel.unary_unary.return_value.with_call.call_args.kwargs[
                        "metadata"
                    ]
                )
                api_client_headers = [
                    value
                    for key, value in call_metadata
                    if key == gapic_client_info.METRICS_METADATA_KEY
                ]
                self.assertEqual(len(api_client_headers), 1)
                tokens = api_client_headers[0].split()
                self.assertEqual(
                    list(dict.fromkeys(tokens)),
                    list(
                        dict.fromkeys(
                            info.to_user_agent().split() + extra_default_tokens
                        )
                    ),
                )
                for expected_token in expected_tokens:
                    self.assertIn(expected_token, tokens)
                # Caller-provided ClientInfo must not be mutated.
                self.assertEqual(info.gapic_version, orig_gapic_version)
                self.assertEqual(info.protobuf_runtime_version, orig_pb_version)

    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_init_propagates_client_options_and_default_client_info(
        self, mock_create_channel
    ):
        import grpc

        from google.cloud._storage_v2.services.storage.transports import (
            base as storage_transports_base,
        )
        from google.cloud._storage_v2.types import storage

        mock_channel = mock.MagicMock(spec=grpc.Channel)
        mock_channel.unary_unary.return_value.with_call.return_value = (
            storage.Bucket(),
            mock.MagicMock(),
        )
        mock_create_channel.return_value = mock_channel
        mock_creds = _make_credentials()
        scopes = ["https://www.googleapis.com/auth/devstorage.read_only"]
        cases = [
            (
                {
                    "scopes": scopes,
                    "quota_project_id": "example-quota-project",
                },
                "storage.googleapis.com",
                "storage.googleapis.com:443",
                scopes,
                "example-quota-project",
            ),
            (
                {"api_endpoint": "example.endpoint.invalid:443"},
                "example.endpoint.invalid:443",
                "example.endpoint.invalid:443",
                None,
                None,
            ),
        ]

        for (
            opts,
            expected_api_endpoint,
            expected_target,
            expected_scopes,
            expected_quota_project,
        ) in cases:
            mock_create_channel.reset_mock()
            mock_channel.reset_mock()
            with self.subTest(opts=opts):
                client = grpc_client.GrpcClient(
                    project="test-project",
                    credentials=mock_creds,
                    client_options=opts,
                )

                self.assertEqual(client.grpc_client.api_endpoint, expected_api_endpoint)
                self.assertEqual(mock_create_channel.call_args.args[0], expected_target)
                self.assertEqual(
                    mock_create_channel.call_args.kwargs["scopes"], expected_scopes
                )
                self.assertEqual(
                    mock_create_channel.call_args.kwargs["quota_project_id"],
                    expected_quota_project,
                )
                self.assertIs(
                    mock_create_channel.call_args.kwargs["credentials"], mock_creds
                )
                self.assertTrue(
                    mock_create_channel.call_args.kwargs["attempt_direct_path"]
                )
                self.assertEqual(
                    mock_create_channel.call_args.kwargs["options"],
                    _DEFAULT_CHANNEL_OPTIONS,
                )
                client.grpc_client.get_bucket(name="projects/_/buckets/test-bucket")
                call_metadata = (
                    mock_channel.unary_unary.return_value.with_call.call_args.kwargs[
                        "metadata"
                    ]
                )
                expected_key, expected_user_agent = (
                    storage_transports_base.DEFAULT_CLIENT_INFO.to_grpc_metadata()
                )
                api_client_headers = [
                    value for key, value in call_metadata if key == expected_key
                ]
                self.assertEqual(len(api_client_headers), 1)
                # Newer google-api-core normalizes whitespace and deduplicates tokens.
                self.assertEqual(
                    list(dict.fromkeys(api_client_headers[0].split())),
                    list(dict.fromkeys(expected_user_agent.split())),
                )

    @mock.patch("google.auth.default")
    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_init_resolves_adc_once(self, mock_create_channel, mock_auth_default):
        import grpc

        mock_creds = _make_credentials()
        mock_auth_default.return_value = (mock_creds, "test-project")
        mock_create_channel.return_value = mock.MagicMock(spec=grpc.Channel)
        scopes = ["https://www.googleapis.com/auth/devstorage.read_only"]

        for opts in (None, {"scopes": scopes, "quota_project_id": "example-qp"}):
            mock_auth_default.reset_mock()
            mock_create_channel.reset_mock()
            with self.subTest(opts=opts):
                client = grpc_client.GrpcClient(
                    project="test-project", client_options=opts
                )

                self.assertEqual(mock_auth_default.call_count, 1)
                expected_creds = client._credentials
                self.assertIs(
                    mock_create_channel.call_args.kwargs["credentials"], expected_creds
                )

    @mock.patch("google.auth.default")
    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_init_applies_api_key_without_credentials(
        self, mock_create_channel, mock_auth_default
    ):
        import grpc
        from google.auth import api_key as auth_api_key
        from google.auth import exceptions as auth_exceptions

        mock_auth_default.side_effect = auth_exceptions.DefaultCredentialsError(
            "no adc"
        )
        mock_create_channel.return_value = mock.MagicMock(spec=grpc.Channel)

        client = grpc_client.GrpcClient(
            project="test-project", api_key="example-api-key"
        )

        mock_auth_default.assert_not_called()
        self.assertIsInstance(client._credentials, auth_api_key.Credentials)
        self.assertEqual(client._credentials.token, "example-api-key")
        channel_creds = mock_create_channel.call_args.kwargs["credentials"]
        self.assertIsInstance(channel_creds, auth_api_key.Credentials)
        self.assertEqual(channel_creds.token, "example-api-key")

        with self.assertRaisesRegex(ValueError, "mutually exclusive"):
            grpc_client.GrpcClient(
                project="test-project",
                credentials=_make_credentials(),
                api_key="example-api-key",
            )

    @mock.patch("google.auth.load_credentials_from_file")
    @mock.patch("google.auth.default")
    @mock.patch("google.api_core.grpc_helpers.create_channel")
    def test_init_applies_credentials_file_and_validates_universe(
        self, mock_create_channel, mock_auth_default, mock_load_creds
    ):
        import grpc
        from google.auth import exceptions as auth_exceptions

        mock_auth_default.side_effect = auth_exceptions.DefaultCredentialsError(
            "no adc"
        )
        client_creds = _make_credentials()
        channel_creds = _make_credentials()
        mock_load_creds.side_effect = [
            (client_creds, "test-project"),
            (channel_creds, "test-project"),
            (client_creds, "test-project"),
        ]
        mock_create_channel.return_value = mock.MagicMock(spec=grpc.Channel)
        scopes = ["https://www.googleapis.com/auth/devstorage.read_only"]

        # ClientWithProject loads credentials_file for universe validation while
        # StorageTransport reloads it because credentials and credentials_file are
        # mutually exclusive in StorageTransport.__init__.
        client = grpc_client.GrpcClient(
            project="test-project",
            client_options={
                "credentials_file": "example-credentials.json",
                "scopes": scopes,
            },
        )

        mock_auth_default.assert_not_called()
        self.assertEqual(mock_load_creds.call_count, 2)
        self.assertIs(client._credentials, client_creds)
        self.assertIs(
            mock_create_channel.call_args.kwargs["credentials"], channel_creds
        )
        self.assertEqual(mock_create_channel.call_args.kwargs["scopes"], scopes)

        mock_create_channel.reset_mock()
        with self.assertRaisesRegex(ValueError, "example.com"):
            grpc_client.GrpcClient(
                project="test-project",
                client_options={
                    "credentials_file": "example-credentials.json",
                    "universe_domain": "example.com",
                },
            )
        mock_create_channel.assert_not_called()

    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_metrics_properties(self, mock_storage_client):
        from google.cloud.storage import _opentelemetry_metrics

        mock_creds = _make_credentials()

        with mock.patch.multiple(
            _opentelemetry_metrics,
            HAS_OPENTELEMETRY_METRICS=True,
            _ENABLE_METRICS_DEV_GATE=True,
        ):
            client = grpc_client.GrpcClient(
                project="test-project",
                credentials=mock_creds,
                enable_metrics=True,
                enable_debug_metrics=True,
            )
            self.assertTrue(client.metrics_enabled)
            self.assertTrue(client.debug_metrics_enabled)

            client_base_false = grpc_client.GrpcClient(
                project="test-project",
                credentials=mock_creds,
                enable_metrics=False,
                enable_debug_metrics=True,
            )
            self.assertFalse(client_base_false.metrics_enabled)
            self.assertTrue(client_base_false.debug_metrics_enabled)

            client_both_false = grpc_client.GrpcClient(
                project="test-project",
                credentials=mock_creds,
                enable_metrics=False,
                enable_debug_metrics=False,
            )
            self.assertFalse(client_both_false.metrics_enabled)
            self.assertFalse(client_both_false.debug_metrics_enabled)

        with mock.patch.multiple(
            _opentelemetry_metrics,
            HAS_OPENTELEMETRY_METRICS=True,
            _ENABLE_METRICS_DEV_GATE=False,
        ):
            client = grpc_client.GrpcClient(
                project="test-project",
                credentials=mock_creds,
                enable_metrics=True,
                enable_debug_metrics=True,
            )
            self.assertFalse(client.metrics_enabled)
            self.assertFalse(client.debug_metrics_enabled)

    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_ctor_w_invalid_enable_metrics_raises_type_error(self, mock_storage_client):
        mock_creds = _make_credentials()
        with self.assertRaises(TypeError):
            grpc_client.GrpcClient(
                project="test-project",
                credentials=mock_creds,
                enable_metrics="true",
            )
        with self.assertRaises(TypeError):
            grpc_client.GrpcClient(
                project="test-project",
                credentials=mock_creds,
                enable_debug_metrics="true",
            )

    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_ctor_metrics_defaults_and_env_fallback(self, mock_storage_client):
        from google.cloud.storage import _opentelemetry_metrics

        mock_creds = _make_credentials()

        with mock.patch.multiple(
            _opentelemetry_metrics,
            HAS_OPENTELEMETRY_METRICS=True,
            _ENABLE_METRICS_DEV_GATE=True,
        ):
            with mock.patch.dict("os.environ", {}, clear=True):
                client = grpc_client.GrpcClient(
                    project="test-project",
                    credentials=mock_creds,
                )
                self.assertIsNone(client._enable_metrics)
                self.assertIsNone(client._enable_debug_metrics)
                self.assertFalse(client.metrics_enabled)
                self.assertFalse(client.debug_metrics_enabled)

            with mock.patch.dict(
                "os.environ",
                {
                    "GCP_STORAGE_PYTHON_ENABLE_OTEL_METRICS": "true",
                    "GCP_STORAGE_PYTHON_ENABLE_OTEL_DEBUG_METRICS": "true",
                },
                clear=True,
            ):
                client = grpc_client.GrpcClient(
                    project="test-project",
                    credentials=mock_creds,
                )
                self.assertTrue(client.metrics_enabled)
                self.assertTrue(client.debug_metrics_enabled)


@pytest.mark.parametrize("creds_universe", ["__missing__", None, 123])
@mock.patch("google.cloud._storage_v2.StorageClient")
def test_grpc_client_universe_domain_validation_unusable_creds(
    mock_storage_client, creds_universe
):
    mock_transport_cls = mock.MagicMock()
    mock_storage_client.get_transport_class.return_value = mock_transport_cls
    creds = _make_credentials()
    if creds_universe == "__missing__":
        del creds.universe_domain
    else:
        creds.universe_domain = creds_universe

    with pytest.raises(ValueError, match="does not match"):
        grpc_client.GrpcClient(
            project="test-project",
            credentials=creds,
            client_options={"universe_domain": "example.com"},
        )
    mock_transport_cls.create_channel.assert_not_called()


@mock.patch("google.cloud._storage_v2.StorageClient")
def test_grpc_client_unconfigured_mock_credentials_allowed(mock_storage_client):
    mock_transport_cls = mock.MagicMock()
    mock_storage_client.get_transport_class.return_value = mock_transport_cls
    mock_creds = mock.Mock(spec=auth_credentials.Credentials)

    client = grpc_client.GrpcClient(project="test-project", credentials=mock_creds)

    assert client.universe_domain == "googleapis.com"
    assert mock_storage_client.call_args.kwargs["credentials"] is mock_creds
    _invoke_factories(mock_storage_client, mock_transport_cls, credentials=mock_creds)
    mock_transport_cls.create_channel.assert_called_once_with(
        "storage.googleapis.com",
        credentials=mock_creds,
        credentials_file=None,
        scopes=None,
        ssl_credentials=None,
        quota_project_id=None,
        options=_DEFAULT_CHANNEL_OPTIONS,
        attempt_direct_path=True,
    )


@mock.patch("google.cloud.client.ClientWithProject.__init__", return_value=None)
@mock.patch("google.cloud._storage_v2.StorageClient")
def test_grpc_client_none_effective_credentials(mock_storage_client, mock_base_init):
    mock_transport_cls = mock.MagicMock()
    mock_storage_client.get_transport_class.return_value = mock_transport_cls

    client = grpc_client.GrpcClient(project="test-project")

    assert client.universe_domain == "googleapis.com"
    assert mock_storage_client.call_args.kwargs["credentials"] is None
    _invoke_factories(mock_storage_client, mock_transport_cls)
    mock_transport_cls.create_channel.assert_called_once_with(
        "storage.googleapis.com",
        credentials=None,
        credentials_file=None,
        scopes=None,
        ssl_credentials=None,
        quota_project_id=None,
        options=_DEFAULT_CHANNEL_OPTIONS,
        attempt_direct_path=True,
    )


def _make_client_w_mock_transport(mock_storage_client, universe_domain=None, **kwargs):
    """Builds a ``GrpcClient`` and returns it with the mocked transport class."""
    mock_transport_cls = mock.MagicMock()
    mock_storage_client.get_transport_class.return_value = mock_transport_cls
    creds = _make_credentials()
    if universe_domain is not None:
        creds.universe_domain = universe_domain
        kwargs["client_options"] = {"universe_domain": universe_domain}

    client = grpc_client.GrpcClient(project="test-project", credentials=creds, **kwargs)
    return client, mock_transport_cls


@pytest.mark.parametrize("value", ["true", "t", "yes", "y", "on", "1", " TRUE "])
def test_resolve_direct_path_interconnect_w_true_env_value(monkeypatch, value):
    monkeypatch.setenv(_INTERCONNECT_ENV, value)

    assert grpc_client._resolve_direct_path_interconnect(None) == (True, _ENV_SOURCE)


@pytest.mark.parametrize("value", ["false", "f", "no", "n", "off", "0", " FALSE "])
def test_resolve_direct_path_interconnect_w_false_env_value(monkeypatch, value):
    monkeypatch.setenv(_INTERCONNECT_ENV, value)

    assert grpc_client._resolve_direct_path_interconnect(None) == (False, _ENV_SOURCE)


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
        pytest.param(False, {}, False, "storage.googleapis.com", id="argument_false"),
    ],
)
@mock.patch("google.cloud._storage_v2.StorageClient")
def test_interconnect_argument_takes_precedence_over_env_var(
    mock_storage_client, option, env, expected_enabled, expected_host
):
    with mock.patch.dict("os.environ", env):
        _, mock_transport_cls = _make_client_w_mock_transport(
            mock_storage_client, attempt_direct_path_xds_over_interconnect=option
        )

    _invoke_factories(
        mock_storage_client,
        mock_transport_cls,
        credentials=mock_storage_client.call_args.kwargs["credentials"],
    )
    # The resolved value is passed explicitly, so that google-api-core does not
    # read the variable itself.
    mock_transport_cls.create_channel.assert_called_once_with(
        expected_host,
        credentials=mock.ANY,
        credentials_file=None,
        scopes=None,
        ssl_credentials=None,
        quota_project_id=None,
        options=_DEFAULT_CHANNEL_OPTIONS,
        attempt_direct_path=True,
        attempt_direct_path_xds_over_interconnect=expected_enabled,
    )


@mock.patch("google.cloud._storage_v2.StorageClient")
def test_non_bool_interconnect_argument_raises(mock_storage_client):
    with pytest.raises(TypeError, match="must be a boolean or None"):
        _make_client_w_mock_transport(
            mock_storage_client, attempt_direct_path_xds_over_interconnect="false"
        )

    transport_cls = mock_storage_client.get_transport_class.return_value
    transport_cls.create_channel.assert_not_called()


class _FakeCredentials(auth_credentials.Credentials):
    """Credentials that google-api-core accepts and that are never refreshed."""

    def __init__(self):
        super().__init__()
        self.token = "token"

    def refresh(self, request):
        raise AssertionError("The test must not refresh the credentials.")


@pytest.mark.parametrize(
    "option, expected_host, expected_force_xds",
    [
        # google-api-core reads the variable itself unless the client passes
        # an explicit value.
        pytest.param(
            False,
            "storage.googleapis.com",
            False,
            id="argument_false_over_env_var_true",
        ),
        pytest.param(True, "storage-direct.googleapis.com", True, id="argument_true"),
    ],
)
@mock.patch("grpc.secure_channel", autospec=True)
def test_interconnect_w_google_api_core_create_channel(
    mock_secure_channel, option, expected_host, expected_force_xds
):
    # Only the gRPC channel constructor is replaced, so the keyword reaches
    # ``create_channel`` of the installed google-api-core.
    import grpc

    mock_secure_channel.return_value = mock.MagicMock(spec=grpc.Channel)

    with mock.patch.dict("os.environ", {_INTERCONNECT_ENV: "true"}):
        grpc_client.GrpcClient(
            project="test-project",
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
@mock.patch("google.cloud._storage_v2.StorageClient")
def test_interconnect_turns_direct_path_on(mock_storage_client, kwargs, env):
    with mock.patch.dict("os.environ", env):
        _, mock_transport_cls = _make_client_w_mock_transport(
            mock_storage_client, attempt_direct_path=False, **kwargs
        )

    _invoke_factories(
        mock_storage_client,
        mock_transport_cls,
        credentials=mock_storage_client.call_args.kwargs["credentials"],
    )
    mock_transport_cls.create_channel.assert_called_once_with(
        "storage-direct.googleapis.com",
        credentials=mock.ANY,
        credentials_file=None,
        scopes=None,
        ssl_credentials=None,
        quota_project_id=None,
        options=_DEFAULT_CHANNEL_OPTIONS,
        attempt_direct_path=True,
        attempt_direct_path_xds_over_interconnect=True,
    )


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
        # The variable is not read when the argument is passed, so it is not
        # named as the source.
        pytest.param(
            {"attempt_direct_path_xds_over_interconnect": True},
            {_INTERCONNECT_ENV: "true"},
            _ARGUMENT_SOURCE,
            id="argument_w_env_var_true",
        ),
    ],
)
@mock.patch("google.cloud._storage_v2.StorageClient")
def test_interconnect_outside_default_universe_warns(
    mock_storage_client, kwargs, env, expected_source
):
    with mock.patch.dict("os.environ", env):
        with pytest.warns(UserWarning) as record:
            client, mock_transport_cls = _make_client_w_mock_transport(
                mock_storage_client, universe_domain="example.com", **kwargs
            )

    assert len(record) == 1
    message = str(record[0].message)
    assert message.startswith(expected_source)
    assert "'example.com'" in message
    # The warning points at the line that builds the client.
    assert record[0].filename == __file__
    source_line = linecache.getline(__file__, record[0].lineno)
    assert "grpc_client.GrpcClient(" in source_line
    assert client.universe_domain == "example.com"
    _invoke_factories(
        mock_storage_client,
        mock_transport_cls,
        host="storage.example.com",
        credentials=mock_storage_client.call_args.kwargs["credentials"],
    )
    mock_transport_cls.create_channel.assert_called_once_with(
        "storage.example.com",
        credentials=mock.ANY,
        credentials_file=None,
        scopes=None,
        ssl_credentials=None,
        quota_project_id=None,
        options=_DEFAULT_CHANNEL_OPTIONS,
        attempt_direct_path=False,
        attempt_direct_path_xds_over_interconnect=False,
    )


@pytest.mark.parametrize(
    "kwargs, env, expected_interconnect_kwargs",
    [
        # Neither the argument nor the variable is set, so the keyword is left
        # out. google-api-core then has no variable to read.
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
@mock.patch("google.cloud._storage_v2.StorageClient")
def test_no_interconnect_request_outside_default_universe_is_silent(
    mock_storage_client, kwargs, env, expected_interconnect_kwargs
):
    with mock.patch.dict("os.environ", env), warnings.catch_warnings():
        warnings.simplefilter("error")
        _, mock_transport_cls = _make_client_w_mock_transport(
            mock_storage_client, universe_domain="example.com", **kwargs
        )

    _invoke_factories(
        mock_storage_client,
        mock_transport_cls,
        host="storage.example.com",
        credentials=mock_storage_client.call_args.kwargs["credentials"],
    )
    mock_transport_cls.create_channel.assert_called_once_with(
        "storage.example.com",
        credentials=mock.ANY,
        credentials_file=None,
        scopes=None,
        ssl_credentials=None,
        quota_project_id=None,
        options=_DEFAULT_CHANNEL_OPTIONS,
        attempt_direct_path=False,
        **expected_interconnect_kwargs,
    )


@pytest.mark.parametrize("universe_domain", [None, "example.com"])
@pytest.mark.parametrize("value", ["invalid", ""])
@mock.patch("google.cloud._storage_v2.StorageClient")
def test_invalid_interconnect_env_raises_in_every_universe(
    mock_storage_client, value, universe_domain
):
    with mock.patch.dict("os.environ", {_INTERCONNECT_ENV: value}):
        with pytest.raises(ValueError, match=_INTERCONNECT_ENV):
            _make_client_w_mock_transport(
                mock_storage_client, universe_domain=universe_domain
            )

    transport_cls = mock_storage_client.get_transport_class.return_value
    transport_cls.create_channel.assert_not_called()


@pytest.mark.parametrize(
    "host, expected",
    [
        ("", "storage-direct.googleapis.com"),
        ("storage.googleapis.com", "storage-direct.googleapis.com"),
        ("storage.googleapis.com:443", "storage-direct.googleapis.com:443"),
        ("storage.googleapis.com/path", "storage-direct.googleapis.com/path"),
        ("storage.googleapis.com?query=val", "storage-direct.googleapis.com?query=val"),
        ("storage.googleapis.com#section", "storage-direct.googleapis.com#section"),
        ("https://storage.googleapis.com", "https://storage-direct.googleapis.com"),
        (
            "https://storage.googleapis.com:443?q=1",
            "https://storage-direct.googleapis.com:443?q=1",
        ),
        (
            "dns:///storage.googleapis.com:443",
            "dns:///storage-direct.googleapis.com:443",
        ),
        # The scheme and the host are matched without regard to case. The rest
        # of the string is kept as given.
        ("STORAGE.GOOGLEAPIS.COM", "storage-direct.googleapis.com"),
        ("Storage.GoogleApis.Com:443", "storage-direct.googleapis.com:443"),
        ("https://STORAGE.GOOGLEAPIS.COM", "https://storage-direct.googleapis.com"),
        ("HTTPS://storage.googleapis.com", "https://storage-direct.googleapis.com"),
        (
            "HTTPS://Storage.Googleapis.com/Path?Q=A",
            "https://storage-direct.googleapis.com/Path?Q=A",
        ),
        (
            "DNS:///STORAGE.googleapis.com:443",
            "dns:///storage-direct.googleapis.com:443",
        ),
        # Other hosts are not rewritten.
        ("storage.googleapis.com.evil.com", "storage.googleapis.com.evil.com"),
        ("STORAGE.GOOGLEAPIS.COM.evil.com", "STORAGE.GOOGLEAPIS.COM.evil.com"),
        ("mystorage.googleapis.com", "mystorage.googleapis.com"),
        ("storage.googleapis.co", "storage.googleapis.co"),
        ("storage.example.com", "storage.example.com"),
        (
            "google-c2p:///storage-direct.googleapis.com",
            "google-c2p:///storage-direct.googleapis.com",
        ),
    ],
)
def test_rewrite_host_for_interconnect(host, expected):
    assert grpc_client._rewrite_host_for_interconnect(host) == expected


@pytest.mark.parametrize(
    "host, expected",
    [
        ("storage.mtls.googleapis.com", True),
        ("storage.mtls.googleapis.com:443", True),
        ("storage.mtls.googleapis.com.", True),
        ("storage.mtls.googleapis.com.:443", True),
        ("https://storage.mtls.googleapis.com./", True),
        ("dns:///storage.mtls.googleapis.com:443", True),
        ("google-c2p:///storage.mtls.googleapis.com", True),
        ("STORAGE.MTLS.GOOGLEAPIS.COM.:443", True),
        ("us-east1-storage.mtls.googleapis.com:443", True),
        ("storage.mtls.sandbox.googleapis.com", True),
        ("storage.mtls.sandbox.googleapis.com:443", True),
        ("https://storage.mtls.sandbox.googleapis.com.", True),
        ("us-east1-storage.mtls.sandbox.googleapis.com:443", True),
        ("", False),
        ("storage.googleapis.com", False),
        ("storage.sandbox.googleapis.com", False),
        ("storage-direct.googleapis.com", False),
        ("storage.mtls.googleapis.com..", False),
        (".mtls.googleapis.com", False),
        ("storage..mtls.googleapis.com", False),
        ("storage.mtls.googleapis.com.example.com", False),
        ("storage.mtls.example.com", False),
    ],
)
def test_is_mtls_endpoint(host, expected):
    assert grpc_client._is_mtls_endpoint(host) is expected


@mock.patch("google.cloud._storage_v2.StorageClient")
def test_interconnect_w_mixed_case_api_endpoint(mock_storage_client):
    _, mock_transport_cls = _make_client_w_mock_transport(
        mock_storage_client,
        client_options={"api_endpoint": "https://STORAGE.GOOGLEAPIS.COM"},
        attempt_direct_path_xds_over_interconnect=True,
    )

    _invoke_factories(
        mock_storage_client,
        mock_transport_cls,
        host="https://STORAGE.GOOGLEAPIS.COM",
        credentials=mock_storage_client.call_args.kwargs["credentials"],
    )
    mock_transport_cls.create_channel.assert_called_once_with(
        "https://storage-direct.googleapis.com",
        credentials=mock.ANY,
        credentials_file=None,
        scopes=None,
        ssl_credentials=None,
        quota_project_id=None,
        options=_DEFAULT_CHANNEL_OPTIONS,
        attempt_direct_path=True,
        attempt_direct_path_xds_over_interconnect=True,
    )
