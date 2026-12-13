# Copyright 2024 Google LLC All rights reserved.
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

from google.cloud.spanner_v1._async.client import Client
from google.cloud.spanner_v1.transaction import DefaultTransactionOptions
from tests._builders import build_scoped_credentials


class TestClientExtra(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.project = "project-id"
        self.credentials = build_scoped_credentials()

    def test_experimental_host_ctor(self):
        # coverage for lines 293-300
        client = Client(
            project=self.project,
            credentials=self.credentials,
            experimental_host="experimental.host",
            use_plain_text=True,
        )
        self.assertEqual(client.project, "default")
        self.assertEqual(client.instance_type, "omni")
        self.assertEqual(client._host, "experimental.host")
        self.assertTrue(client._use_plain_text)

    async def test_experimental_host_apis(self):
        # coverage for lines 400-425 and 454-479
        client = Client(
            project=self.project,
            credentials=self.credentials,
            experimental_host="experimental.host",
            use_plain_text=True,
        )
        with mock.patch(
            "google.cloud.spanner_admin_instance_v1.services.instance_admin.async_client.InstanceAdminAsyncClient"
        ) as _:
            with mock.patch(
                "google.cloud.spanner_admin_database_v1.services.database_admin.async_client.DatabaseAdminAsyncClient"
            ) as _:
                ia_api = client.instance_admin_api
                da_api = client.database_admin_api
                # We just verify that they were called or they are not None
                self.assertIsNotNone(ia_api)
                self.assertIsNotNone(da_api)

    async def test_emulator_host_apis(self):
        # coverage for lines 388-398 and 442-452
        with mock.patch(
            "google.cloud.spanner_v1._async.client._get_spanner_emulator_host",
            return_value="localhost:9010",
        ):
            client = Client(project=self.project, credentials=self.credentials)
            self.assertEqual(client._emulator_host, "localhost:9010")

            with mock.patch(
                "google.cloud.spanner_v1._async.client.InstanceAdminClient"
            ) as ia_mock:
                with mock.patch(
                    "google.cloud.spanner_v1._async.client.DatabaseAdminClient"
                ) as da_mock:
                    ia_api = client.instance_admin_api
                    da_api = client.database_admin_api
                    self.assertIs(ia_api, ia_mock.return_value)
                    self.assertIs(da_api, da_mock.return_value)

    async def test_sync_branches_admin_apis(self):
        # coverage for lines 392, 417, 446, 471
        client = Client(
            project=self.project,
            credentials=self.credentials,
            experimental_host="experimental.host",
            use_plain_text=True,
        )
        # Mock the transports to be simple callables to avoid GAPIC transport init failures
        with mock.patch(
            "google.cloud.spanner_v1._async.client.InstanceAdminGrpcTransport",
            return_value=mock.Mock(),
        ):
            with mock.patch(
                "google.cloud.spanner_v1._async.client.DatabaseAdminGrpcTransport",
                return_value=mock.Mock(),
            ):
                with mock.patch(
                    "google.cloud.spanner_v1._async.client.CrossSync.is_async", False
                ):
                    # Test experimental host sync branch
                    with mock.patch(
                        "google.cloud.spanner_v1._async.client.InstanceAdminClient"
                    ) as _:
                        with mock.patch(
                            "google.cloud.spanner_v1._async.client.DatabaseAdminClient"
                        ) as _:
                            ia_api = client.instance_admin_api
                            da_api = client.database_admin_api
                            self.assertIsNotNone(ia_api)
                            self.assertIsNotNone(da_api)

                    # Reset for emulator test
                    client._instance_admin_api = None
                    client._database_admin_api = None
                    with mock.patch(
                        "google.cloud.spanner_v1._async.client._get_spanner_emulator_host",
                        return_value="localhost:9010",
                    ):
                        client_emu = Client(
                            project=self.project, credentials=self.credentials
                        )
                        with mock.patch(
                            "google.cloud.spanner_v1._async.client.InstanceAdminClient"
                        ) as _:
                            with mock.patch(
                                "google.cloud.spanner_v1._async.client.DatabaseAdminClient"
                            ) as _:
                                ia_api = client_emu.instance_admin_api
                                da_api = client_emu.database_admin_api
                                self.assertIsNotNone(ia_api)
                                self.assertIsNotNone(da_api)

    def test_default_transaction_options_validation(self):
        # coverage for line 344
        with self.assertRaises(TypeError):
            Client(
                project=self.project,
                credentials=self.credentials,
                default_transaction_options="invalid",
            )

    def test_directed_read_options_setter(self):
        # coverage for line 668
        client = Client(project=self.project, credentials=self.credentials)
        dro = {"include_replicas": {}}
        client.directed_read_options = dro
        self.assertEqual(client.directed_read_options, dro)

    def test_default_transaction_options_setter(self):
        # coverage for lines 679-686
        client = Client(project=self.project, credentials=self.credentials)
        dto = DefaultTransactionOptions(isolation_level="SERIALIZABLE")
        client.default_transaction_options = dto
        self.assertEqual(client.default_transaction_options, dto)

        # branch for None
        client.default_transaction_options = None
        self.assertIsInstance(
            client.default_transaction_options, DefaultTransactionOptions
        )

        # branch for TypeError
        with self.assertRaises(TypeError):
            client.default_transaction_options = "invalid"

    def test_instance_factory(self):
        # coverage for line 616
        client = Client(project=self.project, credentials=self.credentials)
        inst = client.instance("inst-id")
        self.assertEqual(inst.instance_id, "inst-id")
        self.assertIs(inst._client, client)

    def test_client_custom_api_endpoint_skips_metrics_exporter(self):
        import os

        from google.cloud.spanner_v1._async import client as MUT
        from google.cloud.spanner_v1.metrics import builtin_metrics

        creds = build_scoped_credentials()
        builtin_metrics._reset_builtin_metrics()
        try:
            with (
                mock.patch.dict(
                    os.environ, {"SPANNER_DISABLE_BUILTIN_METRICS": "false"}
                ),
                mock.patch(
                    "google.cloud.spanner_v1.metrics.builtin_metrics.CloudMonitoringMetricsExporter"
                ) as mock_exporter,
            ):
                client = MUT.Client(
                    project="my-project",
                    credentials=creds,
                    client_options={"api_endpoint": "private-psc.internal:443"},
                )
                mock_exporter.assert_not_called()
                self.assertFalse(client._metrics_tracer_factory.enabled)
        finally:
            builtin_metrics._reset_builtin_metrics()

    def test_client_custom_api_endpoint_with_monitoring_host_env(self):
        import os

        from google.cloud.spanner_v1._async import client as MUT
        from google.cloud.spanner_v1.metrics import builtin_metrics

        creds = build_scoped_credentials()
        builtin_metrics._reset_builtin_metrics()
        try:
            with (
                mock.patch.dict(
                    os.environ,
                    {
                        "SPANNER_DISABLE_BUILTIN_METRICS": "false",
                        "SPANNER_MONITORING_HOST": "monitoring-psc.internal:443",
                    },
                ),
                mock.patch(
                    "google.cloud.spanner_v1.metrics.builtin_metrics.CloudMonitoringMetricsExporter"
                ) as mock_exporter,
                mock.patch(
                    "google.cloud.spanner_v1.metrics.builtin_metrics.PeriodicExportingMetricReader"
                ),
                mock.patch(
                    "google.cloud.spanner_v1.metrics.builtin_metrics.MeterProvider"
                ),
            ):
                client = MUT.Client(
                    project="my-project",
                    credentials=creds,
                    client_options={
                        "api_endpoint": "spanner.us-central1.rep.googleapis.com",
                        "universe_domain": "async.universe",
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
                    "async.universe",
                )
                self.assertTrue(client._metrics_tracer_factory.enabled)
        finally:
            builtin_metrics._reset_builtin_metrics()

    def test_client_passes_resolved_project_credentials_and_universe_domain(self):
        import os

        from google.cloud.spanner_v1._async import client as MUT
        from google.cloud.spanner_v1.metrics import builtin_metrics

        creds = build_scoped_credentials()
        creds.project_id = "resolved-async-project"
        builtin_metrics._reset_builtin_metrics()
        try:
            with (
                mock.patch.dict(
                    os.environ, {"SPANNER_DISABLE_BUILTIN_METRICS": "false"}
                ),
                mock.patch(
                    "google.cloud.spanner_v1.metrics.builtin_metrics.CloudMonitoringMetricsExporter"
                ) as mock_exporter,
                mock.patch(
                    "google.cloud.spanner_v1.metrics.builtin_metrics.PeriodicExportingMetricReader"
                ),
                mock.patch(
                    "google.cloud.spanner_v1.metrics.builtin_metrics.MeterProvider"
                ),
            ):
                os.environ.pop("GOOGLE_CLOUD_PROJECT", None)
                os.environ.pop("GCLOUD_PROJECT", None)
                client = MUT.Client(
                    project=None,
                    credentials=creds,
                    client_options={
                        "universe_domain": "async.universe",
                        "api_audience": "https://spanner.async.universe",
                    },
                )
                mock_exporter.assert_called_once()
                _, kwargs = mock_exporter.call_args
                self.assertEqual(kwargs["project_id"], "resolved-async-project")
                self.assertIs(kwargs["credentials"], client._credentials)
                self.assertEqual(
                    kwargs["client_options"].universe_domain, "async.universe"
                )
                self.assertIsNone(kwargs["client_options"].api_audience)
                self.assertTrue(client._metrics_tracer_factory.enabled)
        finally:
            builtin_metrics._reset_builtin_metrics()
