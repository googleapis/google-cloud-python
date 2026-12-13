# Copyright 2026 Google LLC All rights reserved.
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

"""End-to-end mock-server tests for per-client MetricsTracerFactory and Spanner-owned MeterProvider."""

import os
from unittest import mock

import grpc
from google.api_core.client_options import ClientOptions
from google.auth.credentials import AnonymousCredentials, Credentials
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader

from google.cloud.spanner_v1 import (
    Client,
    FixedSizePool,
    ResultSetStats,
)
from google.cloud.spanner_v1._async.client import Client as AsyncClient
from google.cloud.spanner_v1._async.pool import FixedSizePool as AsyncFixedSizePool
from google.cloud.spanner_v1.metrics import builtin_metrics
from google.cloud.spanner_v1.metrics.constants import (
    METRIC_NAME_ATTEMPT_COUNT,
    METRIC_NAME_OPERATION_COUNT,
)
from google.cloud.spanner_v1.metrics.spanner_metrics_tracer_factory import (
    SpannerMetricsTracerFactory,
)
from google.cloud.spanner_v1.services.spanner.transports.grpc import (
    SpannerGrpcTransport,
)
from google.cloud.spanner_v1.services.spanner.transports.grpc_asyncio import (
    SpannerGrpcAsyncIOTransport,
)
from google.cloud.spanner_v1.types import PartialResultSet, ResultSetMetadata
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    add_execute_streaming_sql_results,
    add_select1_result,
)


def _extract_metric_points(reader, metric_name: str, method: str | None = None):
    metric_data = reader.get_metrics_data()
    if not metric_data:
        return []
    points = []
    for resource_metric in metric_data.resource_metrics:
        for scope_metric in resource_metric.scope_metrics:
            for metric in scope_metric.metrics:
                if metric.name != metric_name:
                    continue
                for point in metric.data.data_points:
                    if method is None or point.attributes.get("method") == method:
                        points.append(point)
    return points


def _make_credentials():
    creds = mock.Mock(spec=Credentials)
    creds.universe_domain = "googleapis.com"
    return creds


def _make_pdml_result(row_count: int = 3):
    return [
        PartialResultSet(
            metadata=ResultSetMetadata(),
            stats=ResultSetStats(row_count_lower_bound=row_count),
        )
    ]


class TestPerClientMetricsMockServer(MockServerTestBase):
    def setUp(self):
        super().setUp()
        self._orig_disable = os.environ.get("SPANNER_DISABLE_BUILTIN_METRICS")
        self._orig_monitoring_host = os.environ.get("SPANNER_MONITORING_HOST")
        os.environ["SPANNER_DISABLE_BUILTIN_METRICS"] = "false"
        os.environ["SPANNER_MONITORING_HOST"] = "localhost:1"
        builtin_metrics._reset_builtin_metrics()
        SpannerMetricsTracerFactory._metrics_tracer_factory = None
        SpannerMetricsTracerFactory._current_metrics_tracer_ctx.set(None)

    def tearDown(self):
        super().tearDown()
        if self._orig_disable is None:
            os.environ.pop("SPANNER_DISABLE_BUILTIN_METRICS", None)
        else:
            os.environ["SPANNER_DISABLE_BUILTIN_METRICS"] = self._orig_disable
        if self._orig_monitoring_host is None:
            os.environ.pop("SPANNER_MONITORING_HOST", None)
        else:
            os.environ["SPANNER_MONITORING_HOST"] = self._orig_monitoring_host
        builtin_metrics._reset_builtin_metrics()
        SpannerMetricsTracerFactory._metrics_tracer_factory = None
        SpannerMetricsTracerFactory._current_metrics_tracer_ctx.set(None)

    def _create_database(self, client, instance_id: str, database_id: str):
        instance = client.instance(instance_id)
        database = instance.database(
            database_id,
            pool=FixedSizePool(size=2),
        )

        def _cleanup():
            try:
                database.close()
            finally:
                spanner_api = getattr(database, "_spanner_api", None)
                transport = getattr(spanner_api, "transport", None)
                if transport is not None:
                    transport.close()

        self.addCleanup(_cleanup)
        database._pool.bind(database)
        session = database._pool.get()
        database._pool.put(session)
        return database

    def test_builtin_metrics_isolated_from_app_global_meter_provider(self):
        """Spanner built-in metrics record to the Spanner-owned provider, not the app's global provider."""
        app_reader = InMemoryMetricReader()
        app_provider = MeterProvider(metric_readers=[app_reader])
        spanner_reader = InMemoryMetricReader()
        spanner_provider = MeterProvider(metric_readers=[spanner_reader])
        self.addCleanup(app_provider.shutdown)
        self.addCleanup(spanner_provider.shutdown)

        add_select1_result()

        with (
            mock.patch(
                "google.cloud.spanner_v1.metrics.metrics_tracer_factory.get_meter_provider",
                return_value=app_provider,
            ),
            mock.patch.object(metrics, "set_meter_provider") as mock_set_global,
            mock.patch.object(
                builtin_metrics,
                "get_or_create_builtin_meter_provider",
                return_value=spanner_provider,
            ),
            mock.patch.object(
                SpannerGrpcTransport,
                "create_channel",
                side_effect=lambda host, **kwargs: grpc.insecure_channel(
                    host, options=kwargs.get("options")
                ),
            ),
        ):
            client = Client(
                project="enabled-project",
                credentials=_make_credentials(),
                client_options=ClientOptions(
                    api_endpoint=f"localhost:{MockServerTestBase.port}"
                ),
            )
            database = self._create_database(client, "inst-1", "db-1")
            with database.snapshot() as snapshot:
                rows = list(snapshot.execute_sql("SELECT 1"))

        self.assertEqual(rows, [[1]])
        mock_set_global.assert_not_called()
        # App's global MeterProvider received zero Spanner metrics.
        self.assertEqual(
            _extract_metric_points(app_reader, METRIC_NAME_OPERATION_COUNT), []
        )
        # Spanner's own built-in MeterProvider recorded the query.
        op_points = _extract_metric_points(
            spanner_reader,
            METRIC_NAME_OPERATION_COUNT,
            method="Spanner.ExecuteStreamingSql",
        )
        self.assertEqual(len(op_points), 1)
        self.assertEqual(op_points[0].value, 1)
        self.assertEqual(op_points[0].attributes["database"], "db-1")

    def test_cross_client_isolation_and_nested_disabled_client_no_leak(self):
        """Disabled client never leaks RPCs into an enclosing enabled client's transaction tracer."""
        spanner_reader = InMemoryMetricReader()
        spanner_provider = MeterProvider(metric_readers=[spanner_reader])
        self.addCleanup(spanner_provider.shutdown)

        add_select1_result()

        with (
            mock.patch.object(
                builtin_metrics,
                "get_or_create_builtin_meter_provider",
                return_value=spanner_provider,
            ),
            mock.patch.object(
                SpannerGrpcTransport,
                "create_channel",
                side_effect=lambda host, **kwargs: grpc.insecure_channel(
                    host, options=kwargs.get("options")
                ),
            ),
        ):
            # Create disabled client first, then enabled client (verifies disabled does not block enabled).
            disabled_client = Client(
                project="disabled-project",
                credentials=AnonymousCredentials(),
                client_options=ClientOptions(
                    api_endpoint=f"localhost:{MockServerTestBase.port}"
                ),
            )
            enabled_client = Client(
                project="enabled-project",
                credentials=_make_credentials(),
                client_options=ClientOptions(
                    api_endpoint=f"localhost:{MockServerTestBase.port}"
                ),
            )

            self.assertFalse(disabled_client._metrics_tracer_factory.enabled)
            self.assertTrue(enabled_client._metrics_tracer_factory.enabled)

            disabled_db = self._create_database(
                disabled_client, "disabled-inst", "disabled-db"
            )
            enabled_db = self._create_database(
                enabled_client, "enabled-inst", "enabled-db"
            )

            def _txn_callback(transaction):
                rows_enabled = list(transaction.execute_sql("SELECT 1"))
                # Nested call to disabled client inside active transaction MetricsCapture.
                with disabled_db.snapshot() as snap:
                    rows_disabled = list(snap.execute_sql("SELECT 1"))
                return rows_enabled, rows_disabled

            rows_enabled, rows_disabled = enabled_db.run_in_transaction(_txn_callback)

        self.assertEqual(rows_enabled, [[1]])
        self.assertEqual(rows_disabled, [[1]])

        # Only enabled_db's ExecuteStreamingSql attempt should be recorded; disabled_db must not leak.
        attempt_points = _extract_metric_points(
            spanner_reader,
            METRIC_NAME_ATTEMPT_COUNT,
            method="Spanner.ExecuteStreamingSql",
        )
        self.assertEqual(len(attempt_points), 1)
        self.assertEqual(attempt_points[0].value, 1)
        self.assertEqual(attempt_points[0].attributes["database"], "enabled-db")

    def test_execute_partitioned_dml_uses_client_factory(self):
        """Database.execute_partitioned_dml routes streaming SQL metrics through the client's factory."""
        spanner_reader = InMemoryMetricReader()
        spanner_provider = MeterProvider(metric_readers=[spanner_reader])
        self.addCleanup(spanner_provider.shutdown)

        dml = "UPDATE singers SET active = true WHERE active = false"
        add_execute_streaming_sql_results(dml, _make_pdml_result(row_count=5))

        with (
            mock.patch.object(
                builtin_metrics,
                "get_or_create_builtin_meter_provider",
                return_value=spanner_provider,
            ),
            mock.patch.object(
                SpannerGrpcTransport,
                "create_channel",
                side_effect=lambda host, **kwargs: grpc.insecure_channel(
                    host, options=kwargs.get("options")
                ),
            ),
        ):
            enabled_client = Client(
                project="enabled-project",
                credentials=_make_credentials(),
                client_options=ClientOptions(
                    api_endpoint=f"localhost:{MockServerTestBase.port}"
                ),
            )
            disabled_client = Client(
                project="disabled-project",
                credentials=_make_credentials(),
                disable_builtin_metrics=True,
                client_options=ClientOptions(
                    api_endpoint=f"localhost:{MockServerTestBase.port}"
                ),
            )

            enabled_db = self._create_database(enabled_client, "inst-1", "pdml-enabled")
            disabled_db = self._create_database(
                disabled_client, "inst-2", "pdml-disabled"
            )

            count_enabled = enabled_db.execute_partitioned_dml(dml)
            count_disabled = disabled_db.execute_partitioned_dml(dml)

        self.assertEqual(count_enabled, 5)
        self.assertEqual(count_disabled, 5)

        op_points = _extract_metric_points(
            spanner_reader,
            METRIC_NAME_OPERATION_COUNT,
            method="Spanner.ExecuteStreamingSql",
        )
        self.assertEqual(len(op_points), 1)
        self.assertEqual(op_points[0].attributes["database"], "pdml-enabled")

    def test_distinct_projects_isolate_builtin_meter_providers(self):
        """Clients targeting distinct projects receive isolated Spanner-owned MeterProviders."""
        reader_a = InMemoryMetricReader()
        provider_a = MeterProvider(metric_readers=[reader_a])
        reader_b = InMemoryMetricReader()
        provider_b = MeterProvider(metric_readers=[reader_b])
        self.addCleanup(provider_a.shutdown)
        self.addCleanup(provider_b.shutdown)

        add_select1_result()

        with (
            mock.patch.object(
                builtin_metrics, "CloudMonitoringMetricsExporter"
            ) as mock_exporter,
            mock.patch.object(builtin_metrics, "PeriodicExportingMetricReader"),
            mock.patch.object(
                builtin_metrics,
                "MeterProvider",
                side_effect=[provider_a, provider_b],
            ),
            mock.patch.object(
                SpannerGrpcTransport,
                "create_channel",
                side_effect=lambda host, **kwargs: grpc.insecure_channel(
                    host, options=kwargs.get("options")
                ),
            ),
        ):
            client_a = Client(
                project="project-a",
                credentials=_make_credentials(),
                client_options=ClientOptions(
                    api_endpoint=f"localhost:{MockServerTestBase.port}"
                ),
            )
            client_b = Client(
                project="project-b",
                credentials=_make_credentials(),
                client_options=ClientOptions(
                    api_endpoint=f"localhost:{MockServerTestBase.port}"
                ),
            )
            db_a = self._create_database(client_a, "inst-a", "db-a")
            db_b = self._create_database(client_b, "inst-b", "db-b")

            with db_a.snapshot() as snap_a:
                rows_a = list(snap_a.execute_sql("SELECT 1"))
            with db_b.snapshot() as snap_b:
                rows_b = list(snap_b.execute_sql("SELECT 1"))

        self.assertEqual(rows_a, [[1]])
        self.assertEqual(rows_b, [[1]])
        self.assertEqual(mock_exporter.call_count, 2)
        points_a = _extract_metric_points(
            reader_a,
            METRIC_NAME_OPERATION_COUNT,
            method="Spanner.ExecuteStreamingSql",
        )
        points_b = _extract_metric_points(
            reader_b,
            METRIC_NAME_OPERATION_COUNT,
            method="Spanner.ExecuteStreamingSql",
        )
        self.assertEqual(len(points_a), 1)
        self.assertEqual(points_a[0].attributes["database"], "db-a")
        self.assertEqual(len(points_b), 1)
        self.assertEqual(points_b[0].attributes["database"], "db-b")


class TestAsyncPerClientMetricsMockServer(AsyncMockServerTestBase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._orig_disable = os.environ.get("SPANNER_DISABLE_BUILTIN_METRICS")
        self._orig_monitoring_host = os.environ.get("SPANNER_MONITORING_HOST")
        os.environ["SPANNER_DISABLE_BUILTIN_METRICS"] = "false"
        os.environ["SPANNER_MONITORING_HOST"] = "localhost:1"
        builtin_metrics._reset_builtin_metrics()
        SpannerMetricsTracerFactory._metrics_tracer_factory = None
        SpannerMetricsTracerFactory._current_metrics_tracer_ctx.set(None)

    async def asyncTearDown(self):
        await super().asyncTearDown()
        if self._orig_disable is None:
            os.environ.pop("SPANNER_DISABLE_BUILTIN_METRICS", None)
        else:
            os.environ["SPANNER_DISABLE_BUILTIN_METRICS"] = self._orig_disable
        if self._orig_monitoring_host is None:
            os.environ.pop("SPANNER_MONITORING_HOST", None)
        else:
            os.environ["SPANNER_MONITORING_HOST"] = self._orig_monitoring_host
        builtin_metrics._reset_builtin_metrics()
        SpannerMetricsTracerFactory._metrics_tracer_factory = None
        SpannerMetricsTracerFactory._current_metrics_tracer_ctx.set(None)

    async def _create_async_database(self, client, instance_id: str, database_id: str):
        instance = client.instance(instance_id)
        database = await instance.database(
            database_id,
            pool=AsyncFixedSizePool(size=2),
        )

        async def _cleanup():
            try:
                await database.close()
            finally:
                spanner_api = getattr(database, "_spanner_api", None)
                transport = getattr(spanner_api, "transport", None)
                if transport is not None:
                    await transport.close()

        self.addAsyncCleanup(_cleanup)
        await database._pool.bind(database)
        session = await database._pool.get()
        await database._pool.put(session)
        return database

    async def test_async_and_sync_clients_share_single_builtin_provider_and_isolate_disabled(
        self,
    ):
        """Sync and async Cloud clients share one Spanner-owned provider; disabled async client does not leak."""
        spanner_reader = InMemoryMetricReader()
        spanner_provider = MeterProvider(metric_readers=[spanner_reader])
        self.addCleanup(spanner_provider.shutdown)

        add_select1_result()
        dml = "UPDATE singers SET active = true WHERE active = false"
        add_execute_streaming_sql_results(dml, _make_pdml_result(row_count=4))

        with (
            mock.patch.object(
                builtin_metrics, "CloudMonitoringMetricsExporter"
            ) as mock_exporter,
            mock.patch.object(builtin_metrics, "PeriodicExportingMetricReader"),
            mock.patch.object(
                builtin_metrics, "MeterProvider", return_value=spanner_provider
            ),
            mock.patch.object(
                SpannerGrpcAsyncIOTransport,
                "create_channel",
                side_effect=lambda host, **kwargs: grpc.aio.insecure_channel(
                    host,
                    options=kwargs.get("options"),
                    interceptors=kwargs.get("interceptors"),
                ),
            ),
        ):
            sync_client = Client(
                project="shared-project",
                credentials=_make_credentials(),
                client_options=ClientOptions(
                    api_endpoint=f"localhost:{AsyncMockServerTestBase.port}"
                ),
            )
            async_enabled = AsyncClient(
                project="shared-project",
                credentials=_make_credentials(),
                client_options=ClientOptions(
                    api_endpoint=f"localhost:{AsyncMockServerTestBase.port}"
                ),
            )
            async_disabled = AsyncClient(
                project="disabled-project",
                credentials=_make_credentials(),
                disable_builtin_metrics=True,
                client_options=ClientOptions(
                    api_endpoint=f"localhost:{AsyncMockServerTestBase.port}"
                ),
            )

            # Sync + async Cloud clients initialized the built-in exporter only once!
            mock_exporter.assert_called_once()
            self.assertIsNot(
                sync_client._metrics_tracer_factory,
                async_enabled._metrics_tracer_factory,
            )
            self.assertTrue(async_enabled._metrics_tracer_factory.enabled)
            self.assertFalse(async_disabled._metrics_tracer_factory.enabled)

            enabled_db = await self._create_async_database(
                async_enabled, "inst-a", "async-enabled-db"
            )
            disabled_db = await self._create_async_database(
                async_disabled, "inst-b", "async-disabled-db"
            )

            async def _txn_callback(transaction):
                result_set = await transaction.execute_sql("SELECT 1")
                rows_enabled = [row async for row in result_set]
                async with disabled_db.snapshot() as snap:
                    disabled_rs = await snap.execute_sql("SELECT 1")
                    rows_disabled = [row async for row in disabled_rs]
                return rows_enabled, rows_disabled

            rows_enabled, rows_disabled = await enabled_db.run_in_transaction(
                _txn_callback
            )
            pdml_enabled = await enabled_db.execute_partitioned_dml(dml)
            pdml_disabled = await disabled_db.execute_partitioned_dml(dml)

        self.assertEqual(rows_enabled, [[1]])
        self.assertEqual(rows_disabled, [[1]])
        self.assertEqual(pdml_enabled, 4)
        self.assertEqual(pdml_disabled, 4)

        op_points = _extract_metric_points(
            spanner_reader,
            METRIC_NAME_OPERATION_COUNT,
            method="Spanner.ExecuteStreamingSql",
        )
        # Only async-enabled-db recorded ExecuteStreamingSql (SELECT 1 + PDML = 2); async-disabled-db recorded 0.
        self.assertEqual(len(op_points), 1)
        self.assertEqual(op_points[0].attributes["database"], "async-enabled-db")
        self.assertEqual(op_points[0].value, 2)
