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

import unittest
from unittest import mock

import pytest
from google.api_core import client_options as client_options_lib
from google.auth import credentials as auth_credentials

from google.cloud.storage import grpc_client


@pytest.fixture(autouse=True)
def _hermetic_env(monkeypatch):
    """Keeps the runner's environment from changing host, mTLS, or DirectPath resolution."""
    monkeypatch.delenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", raising=False)
    monkeypatch.delenv("GOOGLE_API_CERTIFICATE_CONFIG", raising=False)
    monkeypatch.delenv("GOOGLE_API_USE_MTLS_ENDPOINT", raising=False)
    monkeypatch.delenv(
        "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT", raising=False
    )
    monkeypatch.setenv("GOOGLE_API_USE_CLIENT_CERTIFICATE", "false")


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
        ssl_credentials=None,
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

    @mock.patch("google.cloud._storage_v2.StorageClient")
    def test_universe_domain_routing_and_direct_path_disabled(
        self, mock_storage_client
    ):
        other_creds = _make_credentials()
        other_creds.universe_domain = "example.com"
        anon_creds = auth_credentials.AnonymousCredentials()
        cases = [
            (
                {},
                other_creds,
                {"universe_domain": "example.com", "quota_project_id": "qp"},
                "storage.example.com",
            ),
            (
                {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "example.com"},
                other_creds,
                None,
                "storage.example.com",
            ),
            (
                {},
                other_creds,
                client_options_lib.ClientOptions(
                    universe_domain="example.com", api_endpoint="custom.example.com:443"
                ),
                "custom.example.com:443",
            ),
            (
                {},
                anon_creds,
                {"universe_domain": "example.com", "api_endpoint": "localhost:8888"},
                "localhost:8888",
            ),
        ]
        for env, creds, opts, expected_host in cases:
            mock_storage_client.reset_mock()
            mock_transport_cls = mock.MagicMock()
            mock_storage_client.get_transport_class.return_value = mock_transport_cls
            with (
                self.subTest(expected_host=expected_host, opts=opts),
                mock.patch.dict("os.environ", env, clear=False),
            ):
                client = grpc_client.GrpcClient(
                    project="test-project",
                    credentials=creds,
                    client_options=opts,
                    attempt_direct_path=True,
                )
            self.assertEqual(client.universe_domain, "example.com")
            kwargs = mock_storage_client.call_args.kwargs
            self.assertIs(kwargs["credentials"], creds)
            _invoke_factories(
                mock_storage_client,
                mock_transport_cls,
                host=expected_host,
                credentials=creds,
            )
            mock_transport_cls.create_channel.assert_called_once_with(
                expected_host,
                credentials=creds,
                credentials_file=None,
                scopes=None,
                ssl_credentials=None,
                quota_project_id=None,
                options=_DEFAULT_CHANNEL_OPTIONS,
                attempt_direct_path=False,
            )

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
