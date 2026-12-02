# Copyright 2016 Google LLC All rights reserved.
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

import os
import unittest

import mock
from google.auth.credentials import AnonymousCredentials

from google.cloud.spanner_v1 import DefaultTransactionOptions, DirectedReadOptions
from tests._builders import build_scoped_credentials, hermetic_endpoint_env


@mock.patch.dict(os.environ, {"SPANNER_DISABLE_BUILTIN_METRICS": "true"})
class TestClient(unittest.TestCase):
    PROJECT = "PROJECT"
    PATH = "projects/%s" % (PROJECT,)
    CONFIGURATION_NAME = "config-name"
    INSTANCE_ID = "instance-id"
    INSTANCE_NAME = "%s/instances/%s" % (PATH, INSTANCE_ID)
    DISPLAY_NAME = "display-name"
    NODE_COUNT = 5
    PROCESSING_UNITS = 5000
    LABELS = {"test": "true"}
    TIMEOUT_SECONDS = 80
    LEADER_OPTIONS = ["leader1", "leader2"]
    DIRECTED_READ_OPTIONS = {
        "include_replicas": {
            "replica_selections": [
                {
                    "location": "us-west1",
                    "type_": DirectedReadOptions.ReplicaSelection.Type.READ_ONLY,
                },
            ],
            "auto_failover_disabled": True,
        },
    }
    DEFAULT_TRANSACTION_OPTIONS = DefaultTransactionOptions(
        isolation_level="SERIALIZABLE",
        read_lock_mode="PESSIMISTIC",
    )

    def _get_target_class(self):
        from google.cloud import spanner

        return spanner.Client

    def _make_one(self, *args, **kwargs):
        return self._get_target_class()(*args, **kwargs)

    @staticmethod
    def _make_instance_admin_api():
        from google.cloud.spanner_admin_instance_v1 import InstanceAdminClient
        from google.cloud.spanner_admin_instance_v1.services.instance_admin.transports.base import (
            InstanceAdminTransport,
        )

        mock_transport = mock.create_autospec(InstanceAdminTransport, instance=True)
        mock_transport._wrapped_methods = {}
        return InstanceAdminClient(transport=mock_transport)

    def _constructor_test_helper(
        self,
        expected_scopes,
        creds,
        expected_creds=None,
        client_info=None,
        client_options=None,
        query_options=None,
        expected_query_options=None,
        route_to_leader_enabled=True,
        directed_read_options=None,
        default_transaction_options=None,
    ):
        import google.api_core.client_options

        from google.cloud.spanner_v1 import client as MUT

        kwargs = {}

        if client_info is not None:
            kwargs["client_info"] = expected_client_info = client_info
        else:
            expected_client_info = MUT._CLIENT_INFO

        kwargs["client_options"] = client_options
        if type(client_options) is dict:
            expected_client_options = google.api_core.client_options.from_dict(
                client_options
            )
        else:
            expected_client_options = client_options
        if route_to_leader_enabled is not None:
            kwargs["route_to_leader_enabled"] = route_to_leader_enabled

        client = self._make_one(
            project=self.PROJECT,
            credentials=creds,
            query_options=query_options,
            directed_read_options=directed_read_options,
            default_transaction_options=default_transaction_options,
            **kwargs,
        )

        expected_creds = expected_creds or creds.with_scopes.return_value
        self.assertIs(client._credentials, expected_creds)

        self.assertIs(client._credentials, expected_creds)
        if expected_scopes is not None:
            creds.with_scopes.assert_called_once_with(
                expected_scopes, default_scopes=None
            )

        self.assertEqual(client.project, self.PROJECT)
        self.assertIs(client._client_info, expected_client_info)
        if expected_client_options is not None:
            self.assertIsInstance(
                client._client_options, google.api_core.client_options.ClientOptions
            )
            self.assertEqual(
                client._client_options.api_endpoint,
                expected_client_options.api_endpoint,
            )
        if expected_query_options is not None:
            self.assertEqual(client._query_options, expected_query_options)
        if route_to_leader_enabled is not None:
            self.assertEqual(client.route_to_leader_enabled, route_to_leader_enabled)
        else:
            self.assertFalse(client.route_to_leader_enabled)
        if directed_read_options is not None:
            self.assertEqual(client.directed_read_options, directed_read_options)
        if default_transaction_options is not None:
            self.assertEqual(
                client.default_transaction_options, default_transaction_options
            )

    @mock.patch("google.cloud.spanner_v1.client._get_spanner_emulator_host")
    @mock.patch("warnings.warn")
    def test_constructor_emulator_host_warning(self, mock_warn, mock_em):
        from google.auth.credentials import AnonymousCredentials

        from google.cloud.spanner_v1 import client as MUT

        expected_scopes = None
        creds = build_scoped_credentials()
        mock_em.return_value = "http://emulator.host.com"
        with mock.patch("google.cloud.spanner_v1.client.AnonymousCredentials") as patch:
            expected_creds = patch.return_value = AnonymousCredentials()
            self._constructor_test_helper(expected_scopes, creds, expected_creds)
        mock_warn.assert_called_once_with(MUT._EMULATOR_HOST_HTTP_SCHEME)

    def test_constructor_default_scopes(self):
        from google.cloud.spanner_v1 import client as MUT

        expected_scopes = (MUT.SPANNER_ADMIN_SCOPE,)
        creds = build_scoped_credentials()
        self._constructor_test_helper(expected_scopes, creds)

    def test_constructor_custom_client_info(self):
        from google.cloud.spanner_v1 import client as MUT

        client_info = mock.Mock()
        expected_scopes = (MUT.SPANNER_ADMIN_SCOPE,)
        creds = build_scoped_credentials()
        self._constructor_test_helper(expected_scopes, creds, client_info=client_info)

    # Metrics are disabled by default for tests in this class
    def test_constructor_implicit_credentials(self):
        from google.cloud.spanner_v1 import client as MUT

        creds = build_scoped_credentials()

        patch = mock.patch("google.auth.default", return_value=(creds, None))
        with patch as default:
            self._constructor_test_helper(
                None, None, expected_creds=creds.with_scopes.return_value
            )

        default.assert_called_once_with(scopes=(MUT.SPANNER_ADMIN_SCOPE,))

    def test_constructor_credentials_wo_create_scoped(self):
        creds = build_scoped_credentials()
        expected_scopes = None
        self._constructor_test_helper(expected_scopes, creds)

    def test_constructor_custom_client_options_obj(self):
        from google.api_core.client_options import ClientOptions

        from google.cloud.spanner_v1 import client as MUT

        expected_scopes = (MUT.SPANNER_ADMIN_SCOPE,)
        creds = build_scoped_credentials()
        self._constructor_test_helper(
            expected_scopes,
            creds,
            client_options=ClientOptions(api_endpoint="endpoint"),
        )

    def test_constructor_custom_client_options_dict(self):
        from google.cloud.spanner_v1 import client as MUT

        expected_scopes = (MUT.SPANNER_ADMIN_SCOPE,)
        creds = build_scoped_credentials()
        self._constructor_test_helper(
            expected_scopes, creds, client_options={"api_endpoint": "endpoint"}
        )

    def test_constructor_custom_query_options_client_config(self):
        from google.cloud.spanner_v1 import ExecuteSqlRequest
        from google.cloud.spanner_v1 import client as MUT

        expected_scopes = (MUT.SPANNER_ADMIN_SCOPE,)
        creds = build_scoped_credentials()
        query_options = expected_query_options = ExecuteSqlRequest.QueryOptions(
            optimizer_version="1",
            optimizer_statistics_package="auto_20191128_14_47_22UTC",
        )
        self._constructor_test_helper(
            expected_scopes,
            creds,
            query_options=query_options,
            expected_query_options=expected_query_options,
        )

    @mock.patch(
        "google.cloud.spanner_v1.client._get_spanner_optimizer_statistics_package"
    )
    @mock.patch("google.cloud.spanner_v1.client._get_spanner_optimizer_version")
    def test_constructor_custom_query_options_env_config(self, mock_ver, mock_stats):
        from google.cloud.spanner_v1 import ExecuteSqlRequest
        from google.cloud.spanner_v1 import client as MUT

        expected_scopes = (MUT.SPANNER_ADMIN_SCOPE,)
        creds = build_scoped_credentials()
        mock_ver.return_value = "2"
        mock_stats.return_value = "auto_20191128_14_47_22UTC"
        query_options = ExecuteSqlRequest.QueryOptions(
            optimizer_version="1",
            optimizer_statistics_package="auto_20191128_10_47_22UTC",
        )
        expected_query_options = ExecuteSqlRequest.QueryOptions(
            optimizer_version="2",
            optimizer_statistics_package="auto_20191128_14_47_22UTC",
        )
        self._constructor_test_helper(
            expected_scopes,
            creds,
            query_options=query_options,
            expected_query_options=expected_query_options,
        )

    def test_constructor_w_directed_read_options(self):
        from google.cloud.spanner_v1 import client as MUT

        expected_scopes = (MUT.SPANNER_ADMIN_SCOPE,)
        creds = build_scoped_credentials()
        self._constructor_test_helper(
            expected_scopes, creds, directed_read_options=self.DIRECTED_READ_OPTIONS
        )

    @mock.patch("google.cloud.spanner_v1.client.metrics")
    @mock.patch("google.cloud.spanner_v1.client.CloudMonitoringMetricsExporter")
    @mock.patch("google.cloud.spanner_v1.client.PeriodicExportingMetricReader")
    @mock.patch("google.cloud.spanner_v1.client.MeterProvider")
    @mock.patch("google.cloud.spanner_v1.client.SpannerMetricsTracerFactory")
    @mock.patch.dict(os.environ, {"SPANNER_DISABLE_BUILTIN_METRICS": "false"})
    def test_constructor_w_metrics_initialization_error(
        self,
        mock_spanner_metrics_factory,
        mock_meter_provider,
        mock_periodic_reader,
        mock_exporter,
        mock_metrics,
    ):
        """
        Test that Client constructor handles exceptions during metrics
        initialization and logs a warning.
        """
        from google.cloud.spanner_v1 import client as MUT
        from google.cloud.spanner_v1.client import Client

        MUT._metrics_monitor_initialized = False
        mock_spanner_metrics_factory.side_effect = Exception("Metrics init failed")
        creds = build_scoped_credentials()
        try:
            with self.assertLogs(
                "google.cloud.spanner_v1.client", level="WARNING"
            ) as log:
                client = Client(project=self.PROJECT, credentials=creds)
                self.assertIsNotNone(client)
                self.assertIn(
                    "Failed to initialize Spanner built-in metrics. Error: Metrics init failed",
                    log.output[0],
                )
            mock_spanner_metrics_factory.assert_called_once()
            mock_metrics.set_meter_provider.assert_called_once()
        finally:
            MUT._metrics_monitor_initialized = False

    @mock.patch("google.cloud.spanner_v1.client.SpannerMetricsTracerFactory")
    @mock.patch.dict(os.environ, {"SPANNER_DISABLE_BUILTIN_METRICS": "true"})
    def test_constructor_w_disable_builtin_metrics_using_env(
        self, mock_spanner_metrics_factory
    ):
        """
        Test that Client constructor disable metrics using Spanner Option.
        """
        from google.cloud.spanner_v1.client import Client

        creds = build_scoped_credentials()
        client = Client(project=self.PROJECT, credentials=creds)
        self.assertIsNotNone(client)
        mock_spanner_metrics_factory.assert_called_once_with(enabled=False)

    @mock.patch("google.cloud.spanner_v1.client.metrics")
    @mock.patch("google.cloud.spanner_v1.client.CloudMonitoringMetricsExporter")
    @mock.patch("google.cloud.spanner_v1.client.PeriodicExportingMetricReader")
    @mock.patch("google.cloud.spanner_v1.client.MeterProvider")
    @mock.patch("google.cloud.spanner_v1.client.SpannerMetricsTracerFactory")
    @mock.patch.dict(os.environ, {"SPANNER_DISABLE_BUILTIN_METRICS": "false"})
    def test_constructor_metrics_singleton_behavior(
        self,
        mock_spanner_metrics_factory,
        mock_meter_provider,
        mock_periodic_reader,
        mock_exporter,
        mock_metrics,
    ):
        """
        Test that metrics are only initialized once.
        """
        from google.cloud.spanner_v1 import client as MUT

        # Reset global state for this test
        MUT._metrics_monitor_initialized = False
        try:
            creds = build_scoped_credentials()

            # First client initialization
            client1 = MUT.Client(project=self.PROJECT, credentials=creds)
            self.assertIsNotNone(client1)
            mock_metrics.set_meter_provider.assert_called_once()
            mock_spanner_metrics_factory.assert_called_once()

            # Verify MeterProvider chain was created
            mock_meter_provider.assert_called_once()
            mock_periodic_reader.assert_called_once()
            mock_exporter.assert_called_once()

            self.assertTrue(MUT._metrics_monitor_initialized)

            # Reset mocks to verify they are NOT called again
            mock_metrics.set_meter_provider.reset_mock()
            mock_spanner_metrics_factory.reset_mock()
            mock_meter_provider.reset_mock()

            # Second client initialization
            client2 = MUT.Client(project=self.PROJECT, credentials=creds)
            self.assertIsNotNone(client2)
            mock_metrics.set_meter_provider.assert_not_called()
            mock_spanner_metrics_factory.assert_not_called()
            mock_meter_provider.assert_not_called()
            self.assertTrue(MUT._metrics_monitor_initialized)
        finally:
            MUT._metrics_monitor_initialized = False

    @mock.patch("google.cloud.spanner_v1.client.SpannerMetricsTracerFactory")
    def test_constructor_w_disable_builtin_metrics_using_option(
        self, mock_spanner_metrics_factory
    ):
        """
        Test that Client constructor disable metrics using Spanner Option.
        """
        from google.cloud.spanner_v1.client import Client

        creds = build_scoped_credentials()
        client = Client(
            project=self.PROJECT, credentials=creds, disable_builtin_metrics=True
        )
        self.assertIsNotNone(client)
        mock_spanner_metrics_factory.assert_called_once_with(enabled=False)

    def test_constructor_route_to_leader_disbled(self):
        from google.cloud.spanner_v1 import client as MUT

        expected_scopes = (MUT.SPANNER_ADMIN_SCOPE,)
        creds = build_scoped_credentials()
        self._constructor_test_helper(
            expected_scopes, creds, route_to_leader_enabled=False
        )

    def test_constructor_w_default_transaction_options(self):
        from google.cloud.spanner_v1 import client as MUT

        expected_scopes = (MUT.SPANNER_ADMIN_SCOPE,)
        creds = build_scoped_credentials()
        self._constructor_test_helper(
            expected_scopes,
            creds,
            default_transaction_options=self.DEFAULT_TRANSACTION_OPTIONS,
        )

    @mock.patch("google.cloud.spanner_v1.client._get_spanner_emulator_host")
    def test_instance_admin_api(self, mock_em):
        from google.api_core.client_options import ClientOptions

        from google.cloud.spanner_v1.client import SPANNER_ADMIN_SCOPE

        mock_em.return_value = None

        credentials = build_scoped_credentials()
        client_info = mock.Mock()
        client_options = ClientOptions(quota_project_id="QUOTA-PROJECT")
        client = self._make_one(
            project=self.PROJECT,
            credentials=credentials,
            client_info=client_info,
            client_options=client_options,
        )
        expected_scopes = (SPANNER_ADMIN_SCOPE,)

        inst_module = "google.cloud.spanner_v1.client.InstanceAdminClient"
        with mock.patch(inst_module) as instance_admin_client:
            api = client.instance_admin_api

        self.assertIs(api, instance_admin_client.return_value)

        # API instance is cached
        again = client.instance_admin_api
        self.assertIs(again, api)

        instance_admin_client.assert_called_once_with(
            credentials=mock.ANY, client_info=client_info, client_options=client_options
        )

        credentials.with_scopes.assert_called_once_with(
            expected_scopes, default_scopes=None
        )

    @mock.patch("google.cloud.spanner_v1.client._get_spanner_emulator_host")
    def test_instance_admin_api_emulator_env(self, mock_em):
        from google.api_core.client_options import ClientOptions

        mock_em.return_value = "emulator.host"
        credentials = build_scoped_credentials()
        client_info = mock.Mock()
        client_options = ClientOptions(api_endpoint="endpoint")
        client = self._make_one(
            project=self.PROJECT,
            credentials=credentials,
            client_info=client_info,
            client_options=client_options,
        )

        inst_module = "google.cloud.spanner_v1.client.InstanceAdminClient"
        with mock.patch(inst_module) as instance_admin_client:
            api = client.instance_admin_api

        self.assertIs(api, instance_admin_client.return_value)

        # API instance is cached
        again = client.instance_admin_api
        self.assertIs(again, api)

        self.assertEqual(len(instance_admin_client.call_args_list), 1)
        called_args, called_kw = instance_admin_client.call_args
        self.assertEqual(called_args, ())
        self.assertEqual(called_kw["client_info"], client_info)
        self.assertEqual(called_kw["client_options"], client_options)
        self.assertIn("transport", called_kw)
        self.assertNotIn("credentials", called_kw)

    def test_instance_admin_api_emulator_code(self):
        from google.api_core.client_options import ClientOptions
        from google.auth.credentials import AnonymousCredentials

        credentials = AnonymousCredentials()
        client_info = mock.Mock()
        client_options = ClientOptions(api_endpoint="emulator.host")
        client = self._make_one(
            project=self.PROJECT,
            credentials=credentials,
            client_info=client_info,
            client_options=client_options,
        )

        inst_module = "google.cloud.spanner_v1.client.InstanceAdminClient"
        with mock.patch(inst_module) as instance_admin_client:
            api = client.instance_admin_api

        self.assertIs(api, instance_admin_client.return_value)

        # API instance is cached
        again = client.instance_admin_api
        self.assertIs(again, api)

        self.assertEqual(len(instance_admin_client.call_args_list), 1)
        called_args, called_kw = instance_admin_client.call_args
        self.assertEqual(called_args, ())
        self.assertEqual(called_kw["client_info"], client_info)
        self.assertEqual(called_kw["client_options"], client_options)
        self.assertIn("transport", called_kw)
        self.assertNotIn("credentials", called_kw)

    @mock.patch("google.cloud.spanner_v1.client._get_spanner_emulator_host")
    def test_database_admin_api(self, mock_em):
        from google.api_core.client_options import ClientOptions

        from google.cloud.spanner_v1.client import SPANNER_ADMIN_SCOPE

        mock_em.return_value = None
        credentials = build_scoped_credentials()
        client_info = mock.Mock()
        client_options = ClientOptions(quota_project_id="QUOTA-PROJECT")
        client = self._make_one(
            project=self.PROJECT,
            credentials=credentials,
            client_info=client_info,
            client_options=client_options,
        )
        expected_scopes = (SPANNER_ADMIN_SCOPE,)

        db_module = "google.cloud.spanner_v1.client.DatabaseAdminClient"
        with mock.patch(db_module) as database_admin_client:
            api = client.database_admin_api

        self.assertIs(api, database_admin_client.return_value)

        # API instance is cached
        again = client.database_admin_api
        self.assertIs(again, api)

        database_admin_client.assert_called_once_with(
            credentials=mock.ANY, client_info=client_info, client_options=client_options
        )

        credentials.with_scopes.assert_called_once_with(
            expected_scopes, default_scopes=None
        )

    @mock.patch("google.cloud.spanner_v1.client._get_spanner_emulator_host")
    def test_database_admin_api_emulator_env(self, mock_em):
        from google.api_core.client_options import ClientOptions

        mock_em.return_value = "host:port"
        credentials = build_scoped_credentials()
        client_info = mock.Mock()
        client_options = ClientOptions(api_endpoint="endpoint")
        client = self._make_one(
            project=self.PROJECT,
            credentials=credentials,
            client_info=client_info,
            client_options=client_options,
        )

        db_module = "google.cloud.spanner_v1.client.DatabaseAdminClient"
        with mock.patch(db_module) as database_admin_client:
            api = client.database_admin_api

        self.assertIs(api, database_admin_client.return_value)

        # API instance is cached
        again = client.database_admin_api
        self.assertIs(again, api)

        self.assertEqual(len(database_admin_client.call_args_list), 1)
        called_args, called_kw = database_admin_client.call_args
        self.assertEqual(called_args, ())
        self.assertEqual(called_kw["client_info"], client_info)
        self.assertEqual(called_kw["client_options"], client_options)
        self.assertIn("transport", called_kw)
        self.assertNotIn("credentials", called_kw)

    def test_database_admin_api_emulator_code(self):
        from google.api_core.client_options import ClientOptions
        from google.auth.credentials import AnonymousCredentials

        credentials = AnonymousCredentials()
        client_info = mock.Mock()
        client_options = ClientOptions(api_endpoint="emulator.host")
        client = self._make_one(
            project=self.PROJECT,
            credentials=credentials,
            client_info=client_info,
            client_options=client_options,
        )

        db_module = "google.cloud.spanner_v1.client.DatabaseAdminClient"
        with mock.patch(db_module) as database_admin_client:
            api = client.database_admin_api

        self.assertIs(api, database_admin_client.return_value)

        # API instance is cached
        again = client.database_admin_api
        self.assertIs(again, api)

        self.assertEqual(len(database_admin_client.call_args_list), 1)
        called_args, called_kw = database_admin_client.call_args
        self.assertEqual(called_args, ())
        self.assertEqual(called_kw["client_info"], client_info)
        self.assertEqual(called_kw["client_options"], client_options)
        self.assertIn("transport", called_kw)
        self.assertNotIn("credentials", called_kw)

    def test_copy(self):
        credentials = build_scoped_credentials()
        # Make sure it "already" is scoped.
        credentials.requires_scopes = False

        client = self._make_one(project=self.PROJECT, credentials=credentials)

        new_client = client.copy()
        self.assertIs(new_client._credentials, client._credentials)
        self.assertEqual(new_client.project, client.project)

    def _make_credentials(self):
        from google.auth import credentials as ga_credentials

        class _TestCredentials(ga_credentials.Credentials):
            def refresh(self, request):
                self.token = "token"

            def with_quota_project(self, quota_project_id):
                return self

        return _TestCredentials()

    def test_copy_preserves_client_options_and_configuration_without_mutating_original(
        self,
    ):
        from google.api_core.client_options import ClientOptions
        from google.api_core.gapic_v1 import client_info as client_info_lib

        from google.cloud.spanner_v1 import client as MUT
        from google.cloud.spanner_v1.types import RequestOptions

        credentials = self._make_credentials()
        custom_info = client_info_lib.ClientInfo(user_agent="custom-agent/1.0")
        original_options = ClientOptions(
            universe_domain="custom.example",
            api_endpoint="spanner.custom.example:443",
            quota_project_id="quota-proj",
        )
        original_observability_options = {"enable_extended_tracing": False}
        original_directed_read_options = {
            "include_replicas": {
                "replica_selections": [{"location": "us-east1"}],
                "auto_failover_disabled": True,
            }
        }
        client_context = RequestOptions.ClientContext(secure_context={"key": "value"})

        with (
            mock.patch.dict(
                os.environ,
                {"SPANNER_DISABLE_BUILTIN_METRICS": "false"},
                clear=False,
            ),
            mock.patch.object(MUT, "_initialize_metrics") as mock_initialize_metrics,
        ):
            os.environ.pop("GOOGLE_CLOUD_UNIVERSE_DOMAIN", None)
            os.environ.pop("SPANNER_EMULATOR_HOST", None)
            client = self._make_one(
                project=self.PROJECT,
                credentials=credentials,
                client_info=custom_info,
                client_options=original_options,
                query_options={"optimizer_version": "4"},
                route_to_leader_enabled=False,
                directed_read_options=original_directed_read_options,
                observability_options=original_observability_options,
                default_transaction_options=self.DEFAULT_TRANSACTION_OPTIONS,
                disable_builtin_metrics=True,
                client_context=client_context,
                use_plain_text=True,
                ca_certificate="/tmp/ca.pem",
                client_certificate="/tmp/cert.pem",
                client_key="/tmp/key.pem",
            )
            client._instance_admin_api = mock.Mock()
            client._database_admin_api = mock.Mock()
            copied = client.copy()
            mock_initialize_metrics.assert_not_called()

        self.assertIsNot(copied, client)
        self.assertIsNot(copied._client_options, original_options)
        self.assertEqual(copied._client_options.universe_domain, "custom.example")
        self.assertEqual(
            copied._client_options.api_endpoint, "spanner.custom.example:443"
        )
        self.assertEqual(copied._client_options.quota_project_id, "quota-proj")
        self.assertEqual(copied._host, "spanner.custom.example:443")
        self.assertIs(copied._client_info, custom_info)
        self.assertEqual(copied._query_options, client._query_options)
        self.assertFalse(copied.route_to_leader_enabled)
        self.assertEqual(copied.directed_read_options, original_directed_read_options)
        self.assertIsNot(copied.directed_read_options, original_directed_read_options)
        self.assertEqual(copied._observability_options, original_observability_options)
        self.assertIsNot(copied._observability_options, original_observability_options)
        self.assertEqual(
            copied.default_transaction_options, self.DEFAULT_TRANSACTION_OPTIONS
        )
        self.assertTrue(copied._disable_builtin_metrics)
        self.assertEqual(copied._client_context, client._client_context)
        self.assertTrue(copied._use_plain_text)
        self.assertEqual(copied._ca_certificate, "/tmp/ca.pem")
        self.assertEqual(copied._client_certificate, "/tmp/cert.pem")
        self.assertEqual(copied._client_key, "/tmp/key.pem")
        self.assertIsNone(copied._instance_admin_api)
        self.assertIsNone(copied._database_admin_api)

        # Empty dict client_options copies cleanly without error.
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GOOGLE_CLOUD_UNIVERSE_DOMAIN", None)
            os.environ.pop("SPANNER_EMULATOR_HOST", None)
            empty_options_client = self._make_one(
                project=self.PROJECT, credentials=credentials, client_options={}
            )
            copied_empty = empty_options_client.copy()
            self.assertIsNone(copied_empty._client_options)

    def test_copy_clears_credential_options_without_mutating_original(self):
        from google.api_core.client_options import ClientOptions

        credentials = self._make_credentials()
        with (
            mock.patch.dict(os.environ, {}, clear=False),
            mock.patch(
                "google.auth.load_credentials_from_file",
                return_value=(credentials, self.PROJECT),
            ),
        ):
            os.environ.pop("GOOGLE_CLOUD_UNIVERSE_DOMAIN", None)
            os.environ.pop("SPANNER_EMULATOR_HOST", None)
            file_options = ClientOptions(
                credentials_file="/tmp/fake-credentials.json",
                api_endpoint="spanner.custom.example",
            )
            client_from_file = self._make_one(
                project=self.PROJECT, client_options=file_options
            )
            copied_file = client_from_file.copy()
            self.assertIsNone(copied_file._client_options.credentials_file)
            self.assertEqual(
                file_options.credentials_file, "/tmp/fake-credentials.json"
            )
            self.assertEqual(copied_file._host, "spanner.custom.example")

        # api_key in client_options is cleared on copy to avoid DuplicateCredentialArgs.
        with (
            mock.patch.dict(os.environ, {}, clear=False),
            mock.patch("google.auth.default", return_value=(credentials, self.PROJECT)),
        ):
            os.environ.pop("GOOGLE_CLOUD_UNIVERSE_DOMAIN", None)
            os.environ.pop("SPANNER_EMULATOR_HOST", None)
            api_key_options = ClientOptions(
                api_key="test-api-key",
                api_endpoint="spanner.custom.example",
            )
            client_api_key = self._make_one(
                project=self.PROJECT, client_options=api_key_options
            )
            copied_api_key = client_api_key.copy()
            self.assertIsNone(copied_api_key._client_options.api_key)
            self.assertEqual(api_key_options.api_key, "test-api-key")

    def test_copy_preserves_omni_configuration(self):
        import warnings

        from google.api_core.client_options import ClientOptions

        from google.cloud.spanner_v1.client import InstanceType
        from google.cloud.spanner_v1.omni.credentials import (
            SpannerOmniCredentials,
        )

        # Standard Omni client with api_endpoint, username/password, and TLS certs.
        standard_omni_client = self._make_one(
            project=self.PROJECT,
            instance_type=InstanceType.OMNI,
            client_options={"api_endpoint": "omni.host:15000"},
            username="omni_user",
            password="omni_password",
            ca_certificate="/tmp/omni-ca.pem",
            client_certificate="/tmp/omni-cert.pem",
            client_key="/tmp/omni-key.pem",
        )
        copied_standard_omni = standard_omni_client.copy()
        self.assertEqual(copied_standard_omni.instance_type, InstanceType.OMNI)
        self.assertEqual(copied_standard_omni._host, "omni.host:15000")
        self.assertEqual(
            copied_standard_omni._client_options.api_endpoint, "omni.host:15000"
        )
        self.assertIsInstance(copied_standard_omni._credentials, SpannerOmniCredentials)
        self.assertIs(
            copied_standard_omni._credentials, standard_omni_client._credentials
        )
        self.assertEqual(copied_standard_omni._ca_certificate, "/tmp/omni-ca.pem")
        self.assertEqual(copied_standard_omni._client_certificate, "/tmp/omni-cert.pem")
        self.assertEqual(copied_standard_omni._client_key, "/tmp/omni-key.pem")

        # Omni via deprecated experimental_host with client_options=None.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            omni_client = self._make_one(
                project=self.PROJECT,
                experimental_host="omni.host:15000",
                use_plain_text=True,
            )
        copied_omni = omni_client.copy()
        self.assertEqual(copied_omni.instance_type, InstanceType.OMNI)
        self.assertEqual(copied_omni._host, "omni.host:15000")
        self.assertEqual(copied_omni._client_options.api_endpoint, "omni.host:15000")
        self.assertTrue(copied_omni._use_plain_text)

        # Omni via experimental_host with endpoint-less ClientOptions.
        original_omni_options = ClientOptions()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            omni_client_options = self._make_one(
                project=self.PROJECT,
                experimental_host="omni.host:15000",
                client_options=original_omni_options,
                use_plain_text=True,
            )
        copied_omni_options = omni_client_options.copy()
        self.assertEqual(copied_omni_options.instance_type, InstanceType.OMNI)
        self.assertEqual(copied_omni_options._host, "omni.host:15000")
        self.assertEqual(
            copied_omni_options._client_options.api_endpoint, "omni.host:15000"
        )
        self.assertIsNone(original_omni_options.api_endpoint)

        # experimental_host takes precedence over client_options.api_endpoint on copy.
        conflicting_omni_options = ClientOptions(api_endpoint="other.host:443")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            conflicting_omni_client = self._make_one(
                project=self.PROJECT,
                experimental_host="omni.host:15000",
                client_options=conflicting_omni_options,
                use_plain_text=True,
            )
        copied_conflicting_omni = conflicting_omni_client.copy()
        self.assertEqual(copied_conflicting_omni._host, "omni.host:15000")
        self.assertEqual(
            copied_conflicting_omni._client_options.api_endpoint,
            "omni.host:15000",
        )
        self.assertEqual(conflicting_omni_options.api_endpoint, "other.host:443")

    def test_copy_preserves_anonymous_credentials_client(self):
        anonymous_client = self._make_one(
            project=self.PROJECT,
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": "localhost:9010"},
        )
        copied_anonymous = anonymous_client.copy()
        self.assertEqual(copied_anonymous._emulator_host, "localhost:9010")
        self.assertEqual(copied_anonymous._host, "localhost:9010")

    def _assert_gapic_universe(self, api, expected_universe):
        self.assertEqual(api.api_endpoint, f"spanner.{expected_universe}")
        self.assertEqual(api.universe_domain, expected_universe)

    def test_copy_preserves_universe_domain_for_gapic_endpoints(self):
        from google.api_core.client_options import ClientOptions

        cases = [
            (
                "dict_universe_domain",
                {"universe_domain": "custom.example"},
                {},
                "custom.example",
            ),
            (
                "client_options_object",
                ClientOptions(universe_domain="custom.example"),
                {},
                "custom.example",
            ),
            (
                "default_unset",
                None,
                {},
                "googleapis.com",
            ),
            (
                "env_only",
                None,
                {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "custom.example"},
                "custom.example",
            ),
            (
                "explicit_overrides_env",
                {"universe_domain": "custom-explicit.example"},
                {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "env-universe.example"},
                "custom-explicit.example",
            ),
        ]

        for case_name, client_options, row_env, expected_universe in cases:
            with self.subTest(case=case_name):
                transports = []
                with hermetic_endpoint_env(row_env):
                    try:
                        client = self._make_one(
                            project=self.PROJECT,
                            credentials=self._make_credentials(),
                            client_options=client_options,
                        )
                        copied = client.copy()
                        apis = [
                            copied.instance_admin_api,
                            copied.database_admin_api,
                            copied.instance(self.INSTANCE_ID)
                            .database("db-id")
                            .spanner_api,
                        ]
                        transports.extend(api.transport for api in apis)
                        for api in apis:
                            self._assert_gapic_universe(api, expected_universe)
                    finally:
                        for transport in transports:
                            transport.close()

    def test_credentials_property(self):
        credentials = build_scoped_credentials()
        client = self._make_one(project=self.PROJECT, credentials=credentials)
        self.assertIs(client.credentials, credentials.with_scopes.return_value)

    def test_project_name_property(self):
        credentials = build_scoped_credentials()
        client = self._make_one(project=self.PROJECT, credentials=credentials)
        project_name = "projects/" + self.PROJECT
        self.assertEqual(client.project_name, project_name)

    def test_list_instance_configs(self):
        from google.cloud.spanner_admin_instance_v1 import (
            InstanceConfig as InstanceConfigPB,
        )
        from google.cloud.spanner_admin_instance_v1 import (
            ListInstanceConfigsRequest,
            ListInstanceConfigsResponse,
        )

        api = self._make_instance_admin_api()
        credentials = build_scoped_credentials()
        client = self._make_one(project=self.PROJECT, credentials=credentials)
        client._instance_admin_api = api

        instance_config_pbs = ListInstanceConfigsResponse(
            instance_configs=[
                InstanceConfigPB(
                    name=self.CONFIGURATION_NAME,
                    display_name=self.DISPLAY_NAME,
                    leader_options=self.LEADER_OPTIONS,
                )
            ]
        )

        lic_api = api._transport._wrapped_methods[
            api._transport.list_instance_configs
        ] = mock.Mock(return_value=instance_config_pbs)

        response = client.list_instance_configs()
        instance_configs = list(response)

        instance_config = instance_configs[0]
        self.assertIsInstance(instance_config, InstanceConfigPB)
        self.assertEqual(instance_config.name, self.CONFIGURATION_NAME)
        self.assertEqual(instance_config.display_name, self.DISPLAY_NAME)
        self.assertEqual(instance_config.leader_options, self.LEADER_OPTIONS)

        expected_metadata = (
            ("google-cloud-resource-prefix", client.project_name),
            ("x-goog-request-params", "parent={}".format(client.project_name)),
        )
        lic_api.assert_called_once_with(
            ListInstanceConfigsRequest(parent=self.PATH),
            metadata=expected_metadata,
            retry=mock.ANY,
            timeout=mock.ANY,
        )

    def test_list_instance_configs_w_options(self):
        from google.cloud.spanner_admin_instance_v1 import (
            InstanceConfig as InstanceConfigPB,
        )
        from google.cloud.spanner_admin_instance_v1 import (
            ListInstanceConfigsRequest,
            ListInstanceConfigsResponse,
        )

        credentials = build_scoped_credentials()
        api = self._make_instance_admin_api()
        client = self._make_one(project=self.PROJECT, credentials=credentials)
        client._instance_admin_api = api

        instance_config_pbs = ListInstanceConfigsResponse(
            instance_configs=[
                InstanceConfigPB(
                    name=self.CONFIGURATION_NAME, display_name=self.DISPLAY_NAME
                )
            ]
        )

        lic_api = api._transport._wrapped_methods[
            api._transport.list_instance_configs
        ] = mock.Mock(return_value=instance_config_pbs)

        page_size = 42
        list(client.list_instance_configs(page_size=42))

        expected_metadata = (
            ("google-cloud-resource-prefix", client.project_name),
            ("x-goog-request-params", "parent={}".format(client.project_name)),
        )
        lic_api.assert_called_once_with(
            ListInstanceConfigsRequest(parent=self.PATH, page_size=page_size),
            metadata=expected_metadata,
            retry=mock.ANY,
            timeout=mock.ANY,
        )

    def test_instance_factory_defaults(self):
        from google.cloud.spanner_v1.instance import DEFAULT_NODE_COUNT, Instance

        credentials = build_scoped_credentials()
        client = self._make_one(project=self.PROJECT, credentials=credentials)

        instance = client.instance(self.INSTANCE_ID)

        self.assertIsInstance(instance, Instance)
        self.assertEqual(instance.instance_id, self.INSTANCE_ID)
        self.assertIsNone(instance.configuration_name)
        self.assertEqual(instance.display_name, self.INSTANCE_ID)
        self.assertEqual(instance.node_count, DEFAULT_NODE_COUNT)
        self.assertEqual(instance.labels, {})
        self.assertIs(instance._client, client)

    def test_instance_factory_explicit(self):
        from google.cloud.spanner_v1.instance import Instance

        credentials = build_scoped_credentials()
        client = self._make_one(project=self.PROJECT, credentials=credentials)

        instance = client.instance(
            self.INSTANCE_ID,
            self.CONFIGURATION_NAME,
            display_name=self.DISPLAY_NAME,
            node_count=self.NODE_COUNT,
            labels=self.LABELS,
        )

        self.assertIsInstance(instance, Instance)
        self.assertEqual(instance.instance_id, self.INSTANCE_ID)
        self.assertEqual(instance.configuration_name, self.CONFIGURATION_NAME)
        self.assertEqual(instance.display_name, self.DISPLAY_NAME)
        self.assertEqual(instance.node_count, self.NODE_COUNT)
        self.assertEqual(instance.labels, self.LABELS)
        self.assertIs(instance._client, client)

    def test_list_instances(self):
        from google.cloud.spanner_admin_instance_v1 import (
            Instance as InstancePB,
        )
        from google.cloud.spanner_admin_instance_v1 import (
            ListInstancesRequest,
            ListInstancesResponse,
        )

        api = self._make_instance_admin_api()
        credentials = build_scoped_credentials()
        client = self._make_one(project=self.PROJECT, credentials=credentials)
        client._instance_admin_api = api

        instance_pbs = ListInstancesResponse(
            instances=[
                InstancePB(
                    name=self.INSTANCE_NAME,
                    config=self.CONFIGURATION_NAME,
                    display_name=self.DISPLAY_NAME,
                    node_count=self.NODE_COUNT,
                    processing_units=self.PROCESSING_UNITS,
                )
            ]
        )

        li_api = api._transport._wrapped_methods[api._transport.list_instances] = (
            mock.Mock(return_value=instance_pbs)
        )

        response = client.list_instances()
        instances = list(response)

        instance = instances[0]
        self.assertIsInstance(instance, InstancePB)
        self.assertEqual(instance.name, self.INSTANCE_NAME)
        self.assertEqual(instance.config, self.CONFIGURATION_NAME)
        self.assertEqual(instance.display_name, self.DISPLAY_NAME)
        self.assertEqual(instance.node_count, self.NODE_COUNT)
        self.assertEqual(instance.processing_units, self.PROCESSING_UNITS)

        expected_metadata = (
            ("google-cloud-resource-prefix", client.project_name),
            ("x-goog-request-params", "parent={}".format(client.project_name)),
        )
        li_api.assert_called_once_with(
            ListInstancesRequest(parent=self.PATH),
            metadata=expected_metadata,
            retry=mock.ANY,
            timeout=mock.ANY,
        )

    def test_list_instances_w_options(self):
        from google.cloud.spanner_admin_instance_v1 import (
            ListInstancesRequest,
            ListInstancesResponse,
        )

        api = self._make_instance_admin_api()
        credentials = build_scoped_credentials()
        client = self._make_one(project=self.PROJECT, credentials=credentials)
        client._instance_admin_api = api

        instance_pbs = ListInstancesResponse(instances=[])

        li_api = api._transport._wrapped_methods[api._transport.list_instances] = (
            mock.Mock(return_value=instance_pbs)
        )

        page_size = 42
        filter_ = "name:instance"
        list(client.list_instances(filter_=filter_, page_size=42))

        expected_metadata = (
            ("google-cloud-resource-prefix", client.project_name),
            ("x-goog-request-params", "parent={}".format(client.project_name)),
        )
        li_api.assert_called_once_with(
            ListInstancesRequest(parent=self.PATH, filter=filter_, page_size=page_size),
            metadata=expected_metadata,
            retry=mock.ANY,
            timeout=mock.ANY,
        )

    @mock.patch.dict(
        os.environ, {"GOOGLE_CLOUD_SPANNER_ENABLE_LOG_CLIENT_OPTIONS": "false"}
    )
    def test_constructor_logs_options_disabled_by_default(self):
        from google.cloud.spanner_v1 import client as MUT

        logger = MUT.log
        creds = build_scoped_credentials()

        with mock.patch.object(logger, "info") as info_logger:
            client = self._make_one(
                project=self.PROJECT,
                credentials=creds,
            )
            self.assertIsNotNone(client)
            # Assert that no logs are emitted when the environment variable is explicitly false
            info_logger.assert_not_called()

        # Also test when the environment variable is not set at all
        with mock.patch.dict(
            os.environ, {"SPANNER_DISABLE_BUILTIN_METRICS": "true"}, clear=True
        ):
            with mock.patch.object(logger, "info") as info_logger:
                client = self._make_one(project=self.PROJECT, credentials=creds)
                self.assertIsNotNone(client)
                # Assert that no logs are emitted when the environment variable is not set
                info_logger.assert_not_called()

    def test_constructor_logs_options(self):
        from google.cloud.spanner_v1 import client as MUT

        creds = build_scoped_credentials()
        observability_options = {"enable_extended_tracing": True}
        with self.assertLogs(MUT.__name__, level="INFO") as cm:
            with mock.patch.dict(
                os.environ, {"GOOGLE_CLOUD_SPANNER_ENABLE_LOG_CLIENT_OPTIONS": "true"}
            ):
                client = self._make_one(
                    project=self.PROJECT,
                    credentials=creds,
                    route_to_leader_enabled=False,
                    directed_read_options=self.DIRECTED_READ_OPTIONS,
                    default_transaction_options=self.DEFAULT_TRANSACTION_OPTIONS,
                    observability_options=observability_options,
                )
                self.assertIsNotNone(client)

        # Assert that logs are emitted when the environment variable is true
        # and verify their content.
        self.assertEqual(len(cm.output), 1)
        log_output = cm.output[0]
        self.assertIn("Spanner options:", log_output)
        self.assertIn(f"\n  Project ID: {self.PROJECT}", log_output)
        self.assertIn("\n  Host: spanner.googleapis.com", log_output)
        self.assertIn("\n  Route to leader enabled: False", log_output)
        self.assertIn(
            f"\n  Directed read options: {self.DIRECTED_READ_OPTIONS}", log_output
        )
        self.assertIn(
            f"\n  Default transaction options: {self.DEFAULT_TRANSACTION_OPTIONS}",
            log_output,
        )
        self.assertIn(f"\n  Observability options: {observability_options}", log_output)
        # SPANNER_DISABLE_BUILTIN_METRICS is "true" from class-level patch
        self.assertIn("\n  Built-in metrics enabled: False", log_output)
        # Test with custom host
        endpoint = "test.googleapis.com"
        with self.assertLogs(MUT.__name__, level="INFO") as cm:
            with mock.patch.dict(
                os.environ, {"GOOGLE_CLOUD_SPANNER_ENABLE_LOG_CLIENT_OPTIONS": "true"}
            ):
                self._make_one(
                    project=self.PROJECT,
                    credentials=creds,
                    client_options={"api_endpoint": endpoint},
                )
        self.assertEqual(len(cm.output), 1)
        log_output = cm.output[0]
        self.assertIn(f"\n  Host: {endpoint}", log_output)

        # Test with emulator host
        emulator_host = "localhost:9010"
        with mock.patch.dict(
            os.environ,
            {
                MUT.EMULATOR_ENV_VAR: emulator_host,
                "GOOGLE_CLOUD_SPANNER_ENABLE_LOG_CLIENT_OPTIONS": "true",
            },
        ):
            with self.assertLogs(MUT.__name__, level="INFO") as cm:
                self._make_one(project=self.PROJECT, credentials=creds)
        self.assertEqual(len(cm.output), 1)
        log_output = cm.output[0]
        self.assertIn(f"\n  Host: {emulator_host}", log_output)

        # Test with experimental host
        experimental_host = "exp.googleapis.com"
        with mock.patch.dict(
            os.environ, {"GOOGLE_CLOUD_SPANNER_ENABLE_LOG_CLIENT_OPTIONS": "true"}
        ):
            with self.assertLogs(MUT.__name__, level="INFO") as cm:
                self._make_one(
                    project=self.PROJECT,
                    credentials=creds,
                    experimental_host=experimental_host,
                )
        self.assertEqual(len(cm.output), 1)
        log_output = cm.output[0]
        self.assertIn(f"\n  Host: {experimental_host}", log_output)

    def test_constructor_w_instance_type_omni(self):
        from google.cloud.spanner_v1.client import InstanceType

        creds = build_scoped_credentials()
        client = self._make_one(
            project=self.PROJECT,
            credentials=creds,
            client_options={"api_endpoint": "omni-host:15000"},
            instance_type=InstanceType.OMNI,
        )
        self.assertEqual(client.project, "default")
        self.assertEqual(client.instance_type, InstanceType.OMNI)
        self.assertEqual(client._host, "omni-host:15000")
        self.assertIsInstance(client._credentials, AnonymousCredentials)

    def test_constructor_w_instance_type_omni_no_host_raises_value_error(self):
        from google.cloud.spanner_v1.client import InstanceType

        creds = build_scoped_credentials()
        with self.assertRaises(ValueError) as ctx:
            self._make_one(
                project=self.PROJECT,
                credentials=creds,
                instance_type=InstanceType.OMNI,
            )
        self.assertIn(
            "Host must be set for connecting to Spanner Omni instances",
            str(ctx.exception),
        )

    def test_constructor_w_invalid_instance_type_raises_value_error(self):
        creds = build_scoped_credentials()
        with self.assertRaises(ValueError) as ctx:
            self._make_one(
                project=self.PROJECT,
                credentials=creds,
                instance_type="invalid-type",
            )
        self.assertIn(
            "instance_type must be one of 'cloud' or 'omni'", str(ctx.exception)
        )

    def test_constructor_w_omni_username_password(self):
        from google.cloud.spanner_v1.client import InstanceType
        from google.cloud.spanner_v1.omni.credentials import (
            SpannerOmniCredentials,
        )

        client = self._make_one(
            project=self.PROJECT,
            client_options={"api_endpoint": "omni-host:15000"},
            instance_type=InstanceType.OMNI,
            username="test_user",
            password="test_password",
        )
        self.assertEqual(client.project, "default")
        self.assertEqual(client.instance_type, InstanceType.OMNI)
        self.assertEqual(client._host, "omni-host:15000")
        self.assertIsInstance(client._credentials, SpannerOmniCredentials)
        self.assertEqual(client._credentials.username, "test_user")
        self.assertEqual(client._credentials.target, "omni-host:15000")

    def test_constructor_w_omni_partial_credentials_raises_value_error(self):
        from google.cloud.spanner_v1.client import InstanceType

        with self.assertRaises(ValueError) as ctx:
            self._make_one(
                project=self.PROJECT,
                client_options={"api_endpoint": "omni-host:15000"},
                instance_type=InstanceType.OMNI,
                username="test_user",
            )
        self.assertIn(
            "Both username and password must be specified for Omni authentication",
            str(ctx.exception),
        )

        with self.assertRaises(ValueError) as ctx:
            self._make_one(
                project=self.PROJECT,
                client_options={"api_endpoint": "omni-host:15000"},
                instance_type=InstanceType.OMNI,
                password="test_password",
            )
        self.assertIn(
            "Both username and password must be specified for Omni authentication",
            str(ctx.exception),
        )

    def test_constructor_w_username_password_on_cloud_raises_value_error(self):
        creds = build_scoped_credentials()
        with self.assertRaises(ValueError) as ctx:
            self._make_one(
                project=self.PROJECT,
                credentials=creds,
                username="test_user",
                password="test_password",
            )
        self.assertIn(
            "username and password can only be used when instance_type='omni'.",
            str(ctx.exception),
        )

    def test_instance_admin_api_omni(self):
        from google.cloud.spanner_v1.client import InstanceType

        client = self._make_one(
            project=self.PROJECT,
            client_options={"api_endpoint": "omni-host:15000"},
            instance_type=InstanceType.OMNI,
            username="test_user",
            password="test_password",
            use_plain_text=True,
        )

        inst_module = "google.cloud.spanner_v1.client.InstanceAdminClient"
        with mock.patch(inst_module) as instance_admin_client:
            api = client.instance_admin_api
            self.assertIs(api, instance_admin_client.return_value)
            instance_admin_client.assert_called_once()
            called_kw = instance_admin_client.call_args[1]
            self.assertIn("transport", called_kw)

    def test_database_admin_api_omni(self):
        from google.cloud.spanner_v1.client import InstanceType

        client = self._make_one(
            project=self.PROJECT,
            client_options={"api_endpoint": "omni-host:15000"},
            instance_type=InstanceType.OMNI,
            username="test_user",
            password="test_password",
            use_plain_text=True,
        )

        db_module = "google.cloud.spanner_v1.client.DatabaseAdminClient"
        with mock.patch(db_module) as database_admin_client:
            api = client.database_admin_api
            self.assertIs(api, database_admin_client.return_value)
            database_admin_client.assert_called_once()
            called_kw = database_admin_client.call_args[1]
            self.assertIn("transport", called_kw)

    def test_constructor_w_omni_explicit_credentials_instance(self):
        from google.cloud.spanner_v1.client import InstanceType
        from google.cloud.spanner_v1.omni.credentials import SpannerOmniCredentials

        creds = SpannerOmniCredentials("user", "pass", "omni-host:15000")
        client = self._make_one(
            project=self.PROJECT,
            client_options={"api_endpoint": "omni-host:15000"},
            instance_type=InstanceType.OMNI,
            credentials=creds,
        )
        self.assertIs(client._credentials, creds)


class TestInitializeMetrics(unittest.TestCase):
    def test_initialize_metrics_emulator_branch(self):
        from google.cloud.spanner_v1 import client as MUT

        with mock.patch(
            "google.cloud.spanner_v1.client._get_spanner_emulator_host",
            return_value="localhost",
        ):
            with mock.patch(
                "google.cloud.spanner_v1.client._metrics_monitor_initialized",
                False,
            ):
                with mock.patch(
                    "google.cloud.spanner_v1.client.metrics.set_meter_provider"
                ) as set_mock:
                    MUT._initialize_metrics("project", mock.Mock())
                    set_mock.assert_called_once()

    def test_initialize_metrics_emulator_host_parameter(self):
        from google.cloud.spanner_v1 import client as MUT

        with mock.patch(
            "google.cloud.spanner_v1.client._metrics_monitor_initialized",
            False,
        ):
            with mock.patch(
                "google.cloud.spanner_v1.client.metrics.set_meter_provider"
            ) as set_mock:
                MUT._initialize_metrics(
                    "project",
                    mock.Mock(),
                    emulator_host="localhost:9010",
                )
                set_mock.assert_called_once()

    def test_initialize_metrics_anonymous_credentials(self):
        from google.auth.credentials import AnonymousCredentials

        from google.cloud.spanner_v1 import client as MUT

        with mock.patch(
            "google.cloud.spanner_v1.client._metrics_monitor_initialized",
            False,
        ):
            with mock.patch(
                "google.cloud.spanner_v1.client.metrics.set_meter_provider"
            ) as set_mock:
                MUT._initialize_metrics(
                    "project",
                    AnonymousCredentials(),
                )
                set_mock.assert_called_once()

    def test_initialize_metrics_custom_api_endpoint_skips_exporter(self):
        from google.api_core.client_options import ClientOptions

        from google.cloud.spanner_v1 import client as MUT

        custom_endpoints = [
            {"api_endpoint": "private-spanner.internal:443"},
            ClientOptions(api_endpoint="spanner.us-central1.rep.googleapis.com"),
            ClientOptions(
                api_endpoint="spanner.googleapis.com",
                universe_domain="my-universe.com",
            ),
            ClientOptions(api_endpoint="spanner.googleapis.com@evil.example"),
        ]
        for client_options in custom_endpoints:
            with (
                mock.patch(
                    "google.cloud.spanner_v1.client._metrics_monitor_initialized",
                    False,
                ),
                mock.patch(
                    "google.cloud.spanner_v1.client._get_spanner_emulator_host",
                    return_value=None,
                ),
                mock.patch(
                    "google.cloud.spanner_v1.client.CloudMonitoringMetricsExporter"
                ) as mock_exporter,
                mock.patch(
                    "google.cloud.spanner_v1.client.metrics.set_meter_provider"
                ) as mock_set_provider,
                mock.patch(
                    "google.cloud.spanner_v1.client.SpannerMetricsTracerFactory"
                ),
            ):
                MUT._initialize_metrics(
                    "project",
                    mock.Mock(),
                    client_options=client_options,
                )
                mock_exporter.assert_not_called()
                mock_set_provider.assert_called_once()
                self.assertIsInstance(
                    mock_set_provider.call_args[0][0],
                    MUT.metrics.NoOpMeterProvider,
                )

    def test_initialize_metrics_universe_propagation_and_option_filtering(self):
        from google.api_core.client_options import ClientOptions

        from google.cloud.spanner_v1 import client as MUT

        creds = mock.Mock()
        client_options = ClientOptions(
            universe_domain="my-universe.com",
            quota_project_id="quota-proj",
            scopes=["https://www.googleapis.com/auth/spanner.admin"],
            api_audience="https://spanner.my-universe.com",
            credentials_file="/tmp/fake-creds.json",
        )
        with (
            mock.patch(
                "google.cloud.spanner_v1.client._metrics_monitor_initialized",
                False,
            ),
            mock.patch(
                "google.cloud.spanner_v1.client._get_spanner_emulator_host",
                return_value=None,
            ),
            mock.patch(
                "google.cloud.spanner_v1.client.CloudMonitoringMetricsExporter"
            ) as mock_exporter,
            mock.patch("google.cloud.spanner_v1.client.PeriodicExportingMetricReader"),
            mock.patch("google.cloud.spanner_v1.client.MeterProvider"),
            mock.patch("google.cloud.spanner_v1.client.metrics.set_meter_provider"),
            mock.patch("google.cloud.spanner_v1.client.SpannerMetricsTracerFactory"),
        ):
            MUT._initialize_metrics(
                "my-project",
                creds,
                client_options=client_options,
            )

        mock_exporter.assert_called_once()
        _, kwargs = mock_exporter.call_args
        self.assertEqual(kwargs["project_id"], "my-project")
        self.assertIs(kwargs["credentials"], creds)
        monitoring_opts = kwargs["client_options"]
        self.assertIsInstance(monitoring_opts, ClientOptions)
        self.assertEqual(monitoring_opts.universe_domain, "my-universe.com")
        self.assertIsNone(monitoring_opts.api_endpoint)
        self.assertIsNone(monitoring_opts.scopes)
        self.assertIsNone(monitoring_opts.api_audience)
        self.assertIsNone(monitoring_opts.credentials_file)
        self.assertIsNone(monitoring_opts.api_key)

    @mock.patch("google.cloud.spanner_v1.client.metrics")
    @mock.patch("google.cloud.spanner_v1.client.CloudMonitoringMetricsExporter")
    @mock.patch("google.cloud.spanner_v1.client.PeriodicExportingMetricReader")
    @mock.patch("google.cloud.spanner_v1.client.MeterProvider")
    @mock.patch("google.cloud.spanner_v1.client.SpannerMetricsTracerFactory")
    @mock.patch.dict(os.environ, {"SPANNER_DISABLE_BUILTIN_METRICS": "false"})
    def test_client_passes_resolved_project_credentials_and_options_to_metrics(
        self,
        mock_spanner_metrics_factory,
        mock_meter_provider,
        mock_periodic_reader,
        mock_exporter,
        mock_metrics,
    ):
        from google.cloud.spanner_v1 import client as MUT

        creds = build_scoped_credentials()
        creds.project_id = "resolved-from-creds"
        MUT._metrics_monitor_initialized = False
        try:
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("GOOGLE_CLOUD_PROJECT", None)
                os.environ.pop("GCLOUD_PROJECT", None)
                client = MUT.Client(
                    project=None,
                    credentials=creds,
                    client_options={"universe_domain": "custom.universe"},
                )
            mock_exporter.assert_called_once()
            _, kwargs = mock_exporter.call_args
            self.assertEqual(kwargs["project_id"], "resolved-from-creds")
            self.assertIs(kwargs["credentials"], client._credentials)
            self.assertEqual(
                kwargs["client_options"].universe_domain, "custom.universe"
            )
        finally:
            MUT._metrics_monitor_initialized = False

    @mock.patch("google.cloud.spanner_v1.client.metrics")
    @mock.patch("google.cloud.spanner_v1.client.CloudMonitoringMetricsExporter")
    @mock.patch("google.cloud.spanner_v1.client.SpannerMetricsTracerFactory")
    @mock.patch.dict(os.environ, {"SPANNER_DISABLE_BUILTIN_METRICS": "false"})
    def test_client_custom_api_endpoint_skips_metrics_exporter(
        self,
        mock_spanner_metrics_factory,
        mock_exporter,
        mock_metrics,
    ):
        from google.cloud.spanner_v1 import client as MUT

        creds = build_scoped_credentials()
        MUT._metrics_monitor_initialized = False
        try:
            MUT.Client(
                project="my-project",
                credentials=creds,
                client_options={"api_endpoint": "private-psc.internal:443"},
            )
            mock_exporter.assert_not_called()
        finally:
            MUT._metrics_monitor_initialized = False

    @mock.patch("google.cloud.spanner_v1.client.metrics")
    @mock.patch("google.cloud.spanner_v1.client.CloudMonitoringMetricsExporter")
    @mock.patch("google.cloud.spanner_v1.client.PeriodicExportingMetricReader")
    @mock.patch("google.cloud.spanner_v1.client.MeterProvider")
    @mock.patch("google.cloud.spanner_v1.client.SpannerMetricsTracerFactory")
    @mock.patch.dict(
        os.environ,
        {
            "SPANNER_DISABLE_BUILTIN_METRICS": "false",
            "SPANNER_MONITORING_HOST": "monitoring-psc.internal:443",
        },
    )
    def test_client_custom_api_endpoint_with_monitoring_host_env(
        self,
        mock_spanner_metrics_factory,
        mock_meter_provider,
        mock_periodic_reader,
        mock_exporter,
        mock_metrics,
    ):
        from google.cloud.spanner_v1 import client as MUT

        creds = build_scoped_credentials()
        MUT._metrics_monitor_initialized = False
        try:
            MUT.Client(
                project="my-project",
                credentials=creds,
                client_options={
                    "api_endpoint": "spanner.us-central1.rep.googleapis.com",
                    "universe_domain": "custom.universe",
                },
            )
            mock_exporter.assert_called_once()
            _, kwargs = mock_exporter.call_args
            self.assertEqual(
                kwargs["client_options"].api_endpoint,
                "monitoring-psc.internal:443",
            )
            self.assertEqual(
                kwargs["client_options"].universe_domain,
                "custom.universe",
            )
        finally:
            MUT._metrics_monitor_initialized = False
