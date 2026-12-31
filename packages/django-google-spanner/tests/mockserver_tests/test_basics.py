# Copyright 2025 Google LLC All rights reserved.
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
import datetime
import uuid
import warnings
from contextlib import contextmanager
from decimal import Decimal
from unittest import mock

import django
import google.cloud.spanner_v1.types.result_set as result_set
import google.cloud.spanner_v1.types.type as spanner_type
from django.core.management.commands.migrate import Command as MigrateCommand
from django.db import connection, connections, models, transaction
from django.db.migrations.migration import Migration
from django.db.migrations.operations.models import CreateModel
from django.db.migrations.operations.special import RunPython
from django.db.migrations.state import ProjectState
from google.auth.credentials import AnonymousCredentials
from google.cloud.spanner_dbapi.connection import CLIENT_TRANSACTION_NOT_STARTED_WARNING
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from google.cloud.spanner_dbapi.parsed_statement import AutocommitDmlMode
from google.cloud.spanner_v1 import (
    BatchCreateSessionsRequest,
    BeginTransactionRequest,
    BurstyPool,
    CommitRequest,
    CreateSessionRequest,
    DeleteSessionRequest,
    ExecuteSqlRequest,
    FixedSizePool,
    PartitionQueryRequest,
    PingingPool,
    ResultSet,
    RollbackRequest,
    TransactionOptions,
    TypeCode,
)
from google.cloud.spanner_v1.types import spanner as spanner_types

from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    add_result,
    add_select1_result,
    add_singer_query_result,
    add_single_result,
    add_update_count,
)
from tests.mockserver_tests.mock_spanner import start_mock_server
from tests.mockserver_tests.models import Detail, Singer
from tests.settings import DATABASES

_REMOVE = object()
_CONFIGURED_TIMEOUT_SECONDS = 15.0
# gRPC pads serialized deadlines slightly (observed ~100 ms) for clock granularity.
_MAX_OBSERVED_DEADLINE_SECONDS = 16.0


class TestBasics(MockServerTestBase):
    def verify_select1(self, results):
        result_list = list(results)
        for row in result_list:
            self.assertEqual(row[0], 1)
        self.assertEqual(len(result_list), 1)
        requests = self.spanner_service.requests
        self.assertEqual(len(requests), 3)
        self.assertIsInstance(requests[0], BatchCreateSessionsRequest)
        self.assertIsInstance(requests[1], CreateSessionRequest)
        self.assertIsInstance(requests[2], ExecuteSqlRequest)

    def test_select1(self):
        add_select1_result()
        with self.database.snapshot() as snapshot:
            results = snapshot.execute_sql("select 1")
            self.verify_select1(results)

    def test_django_select1(self):
        add_select1_result()
        with connection.cursor() as cursor:
            cursor.execute("select 1")
            self.verify_select1(cursor.fetchall())

    def test_django_select_singer(self):
        add_singer_query_result(
            "SELECT tests_singer.id, tests_singer.first_name, tests_singer.last_name FROM tests_singer"
        )
        singers = Singer.objects.all()
        self.assertEqual(len(singers), 2)
        requests = self.spanner_service.requests
        self.assertEqual(len(requests), 3)
        self.assertIsInstance(requests[0], BatchCreateSessionsRequest)
        self.assertIsInstance(requests[1], CreateSessionRequest)
        self.assertIsInstance(requests[2], ExecuteSqlRequest)

    def test_django_select_singer_using_other_db(self):
        add_singer_query_result(
            "SELECT tests_singer.id, tests_singer.first_name, tests_singer.last_name FROM tests_singer"
        )
        singers = Singer.objects.using("secondary").all()
        self.assertEqual(len(singers), 2)
        requests = self.spanner_service.requests
        self.assertEqual(len(requests), 3)
        self.assertIsInstance(requests[0], BatchCreateSessionsRequest)
        self.assertIsInstance(requests[1], CreateSessionRequest)
        self.assertIsInstance(requests[2], ExecuteSqlRequest)

    def test_insert_singer(self):
        add_single_result(
            "INSERT INTO tests_singer "
            "(id, first_name, last_name) "
            "VALUES (@a0, @a1, @a2) "
            "THEN RETURN id",
            "id",
            TypeCode.INT64,
            [("1",)],
        )
        singer = Singer(first_name="test", last_name="test")
        singer.save()
        requests = self.spanner_service.requests
        self.assertEqual(len(requests), 4)
        self.assertIsInstance(requests[0], BatchCreateSessionsRequest)
        self.assertIsInstance(requests[1], CreateSessionRequest)
        self.assertIsInstance(requests[2], ExecuteSqlRequest)
        self.assertIsInstance(requests[3], CommitRequest)
        # The ExecuteSqlRequest should have 3 parameters:
        # 1. first_name
        # 2. last_name
        # 3. client-side auto-generated primary key
        self.assertEqual(len(requests[2].params), 3)

    def test_insert_singer_with_disabled_random_primary_key(self):
        for db, config in DATABASES.items():
            if config["ENGINE"] == "django_spanner":
                config["RANDOM_ID_GENERATION_ENABLED"] = "false"

        # Define a class locally in this test method to ensure that
        # it is initialized after disabling random ID generation.
        class LocalSinger(models.Model):
            first_name = models.CharField(max_length=200)
            last_name = models.CharField(max_length=200)

        try:
            add_single_result(
                "INSERT INTO tests_localsinger "
                "(first_name, last_name) "
                "VALUES (@a0, @a1) "
                "THEN RETURN id",
                "id",
                TypeCode.INT64,
                [("1",)],
            )
            singer = LocalSinger(first_name="test", last_name="test")
            singer.save()
            requests = self.spanner_service.requests
            self.assertEqual(len(requests), 4)
            self.assertIsInstance(requests[0], BatchCreateSessionsRequest)
            self.assertIsInstance(requests[1], CreateSessionRequest)
            self.assertIsInstance(requests[2], ExecuteSqlRequest)
            self.assertIsInstance(requests[3], CommitRequest)
            # The ExecuteSqlRequest should have 2 parameters:
            # 1. first_name
            # 2. last_name
            # There should be no client-side auto-generated primary key.
            self.assertEqual(len(requests[2].params), 2)
        finally:
            for db, config in DATABASES.items():
                if config["ENGINE"] == "django_spanner":
                    config.pop("DISABLE_RANDOM_ID_GENERATION", None)

    def test_update_all_without_dbapi_intervention(self):
        """Verify Django generates WHERE 1=1 even when DB-API injection is disabled."""
        with mock.patch(
            "google.cloud.spanner_dbapi.parse_utils.ensure_where_clause",
            side_effect=lambda sql: sql,
        ):
            add_update_count("UPDATE tests_singer SET last_name = @a0 WHERE 1=1", 1)
            Singer.objects.all().update(last_name="Test")

            requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(requests), 1)
            self.assertEqual(
                requests[0].sql,
                "UPDATE tests_singer SET last_name = @a0 WHERE 1=1",
            )

    def test_delete_all_without_dbapi_intervention(self):
        """Verify Django generates WHERE 1=1 even when DB-API injection is disabled."""
        with mock.patch(
            "google.cloud.spanner_dbapi.parse_utils.ensure_where_clause",
            side_effect=lambda sql: sql,
        ):
            add_update_count("DELETE FROM tests_singer WHERE 1=1", 1)
            Singer.objects.all().delete()

            requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(requests), 1)
            self.assertEqual(
                requests[0].sql,
                "DELETE FROM tests_singer WHERE 1=1",
            )

    def _make_detail_result_set(self, rows):
        select_result = result_set.ResultSet(
            dict(
                metadata=result_set.ResultSetMetadata(
                    dict(
                        row_type=spanner_type.StructType(
                            dict(
                                fields=[
                                    spanner_type.StructType.Field(
                                        dict(
                                            name="id",
                                            type=spanner_type.Type(
                                                dict(code=TypeCode.INT64)
                                            ),
                                        )
                                    ),
                                    spanner_type.StructType.Field(
                                        dict(
                                            name="value",
                                            type=spanner_type.Type(
                                                dict(code=TypeCode.JSON)
                                            ),
                                        )
                                    ),
                                ]
                            )
                        )
                    )
                ),
            )
        )
        select_result.rows.extend(rows)
        return select_result

    def test_insert_and_fetch_json_field(self):
        add_single_result(
            "INSERT INTO tests_detail (id, value) VALUES (@a0, @a1) THEN RETURN id",
            "id",
            TypeCode.INT64,
            [("1",)],
        )
        add_result(
            "INSERT INTO tests_detail (id, value) VALUES (@a0, @a1) THEN RETURN id, value",
            self._make_detail_result_set([("1", "null")]),
        )
        add_single_result(
            "INSERT INTO tests_detail (id, value) VALUES (@a0, @a1), (@a2, @a3)",
            "id",
            TypeCode.INT64,
            [("10",), ("11",)],
        )
        add_single_result(
            "UPDATE tests_detail SET value = @a0 WHERE tests_detail.id = @a1",
            "id",
            TypeCode.INT64,
            [("1",)],
        )
        add_result(
            "SELECT tests_detail.id, tests_detail.value FROM tests_detail",
            self._make_detail_result_set(
                [
                    ("1", '{"age": "26", "name": "Jakob"}'),
                    ("2", "[1, 2, 3]"),
                    ("3", None),
                    ("4", '"hello"'),
                    ("5", "42"),
                    ("6", "true"),
                    ("7", "3.14"),
                    ("8", "null"),
                ]
            ),
        )
        add_result(
            "SELECT tests_detail.id, tests_detail.value FROM tests_detail WHERE JSON_QUERY(tests_detail.value, '$.\"name\"') = @a0",
            self._make_detail_result_set([("1", '{"age": "26", "name": "Jakob"}')]),
        )
        add_result(
            "SELECT tests_detail.id, tests_detail.value FROM tests_detail WHERE JSON_QUERY(tests_detail.value, '$.\"name\"') IS NOT NULL",
            self._make_detail_result_set([("1", '{"age": "26", "name": "Jakob"}')]),
        )
        add_result(
            "SELECT tests_detail.id, tests_detail.value FROM tests_detail WHERE tests_detail.value = @a0",
            self._make_detail_result_set([("8", "null")]),
        )
        add_result(
            "SELECT tests_detail.id, tests_detail.value FROM tests_detail WHERE tests_detail.value IS NULL",
            self._make_detail_result_set([("3", None)]),
        )

        # 1. Dict insert
        detail = Detail(value={"name": "Jakob", "age": "26"})
        detail.save()
        self.assertEqual(1, detail.id)

        # 2. SQL NULL insert
        detail_sql_null = Detail(value=None)
        detail_sql_null.save()

        # 3. JSON null insert via Value(None, JSONField())
        detail_json_null = Detail(value=models.Value(None, models.JSONField()))
        detail_json_null.save()

        # 4. Primitives insert (str, int, bool, float)
        for primitive in ("hello", 42, True, 3.14):
            Detail(value=primitive).save()

        # 5. Custom encoder (DjangoJSONEncoder) insert with UUID, Decimal, date
        custom_uuid = uuid.UUID("12345678-1234-5678-1234-567812345678")
        Detail(
            value={
                "uuid": custom_uuid,
                "amount": Decimal("19.99"),
                "date": datetime.date(2026, 4, 8),
            }
        ).save()

        # 6. bulk_create and QuerySet.update
        Detail.objects.bulk_create(
            [
                Detail(id=10, value={"bulk": 1}),
                Detail(id=11, value=None),
            ]
        )
        Detail.objects.filter(id=1).update(value={"name": "Updated"})

        # 7. Fetch all (dict, list, SQL NULL, primitives, JSON null)
        details = list(Detail.objects.all())
        self.assertEqual(len(details), 8)
        self.assertEqual(details[0].value, {"name": "Jakob", "age": "26"})
        self.assertIs(type(details[0].value), dict)
        self.assertEqual(details[1].value, [1, 2, 3])
        self.assertIs(type(details[1].value), list)
        self.assertIsNone(details[2].value)
        self.assertEqual(details[3].value, "hello")
        self.assertEqual(details[4].value, 42)
        self.assertIs(details[5].value, True)
        self.assertEqual(details[6].value, 3.14)
        self.assertIsNone(details[7].value)

        # 8. Filter by JSON key, has_key, JSON null (Value(None, JSONField()) & None), and SQL NULL (value__isnull=True)
        by_key = list(Detail.objects.filter(value__name="Jakob"))
        self.assertEqual(len(by_key), 1)
        self.assertEqual(by_key[0].value, {"name": "Jakob", "age": "26"})

        by_has_key = list(Detail.objects.filter(value__has_key="name"))
        self.assertEqual(len(by_has_key), 1)

        by_json_null_expr = list(
            Detail.objects.filter(value=models.Value(None, models.JSONField()))
        )
        self.assertEqual(len(by_json_null_expr), 1)
        self.assertIsNone(by_json_null_expr[0].value)

        by_json_null_direct = list(Detail.objects.filter(value=None))
        self.assertEqual(len(by_json_null_direct), 1)
        self.assertIsNone(by_json_null_direct[0].value)

        by_sql_null = list(Detail.objects.filter(value__isnull=True))
        self.assertEqual(len(by_sql_null), 1)
        self.assertIsNone(by_sql_null[0].value)

        exec_requests = [
            req
            for req in self.spanner_service.requests
            if isinstance(req, ExecuteSqlRequest)
        ]

        # Dict insert -> JSON string
        self.assertEqual(exec_requests[0].param_types["a1"].code, TypeCode.JSON)
        self.assertEqual(
            exec_requests[0].params["a1"],
            '{"name": "Jakob", "age": "26"}',
        )

        # SQL NULL insert -> None (NULL_VALUE in proto Struct)
        self.assertIsNone(exec_requests[1].params["a1"])

        # JSON null insert -> "null" with TypeCode.JSON
        self.assertEqual(exec_requests[2].param_types["a1"].code, TypeCode.JSON)
        self.assertEqual(exec_requests[2].params["a1"], "null")

        # Primitives insert
        self.assertEqual(exec_requests[3].params["a1"], '"hello"')
        self.assertEqual(exec_requests[4].params["a1"], "42")
        self.assertEqual(exec_requests[5].params["a1"], "true")
        self.assertEqual(exec_requests[6].params["a1"], "3.14")

        # Custom encoder insert
        self.assertEqual(
            exec_requests[7].params["a1"],
            '{"uuid": "12345678-1234-5678-1234-567812345678", "amount": "19.99", "date": "2026-04-08"}',
        )

        # bulk_create request
        self.assertEqual(exec_requests[8].params["a1"], '{"bulk": 1}')
        self.assertIsNone(exec_requests[8].params["a3"])

        # update request
        self.assertEqual(
            exec_requests[9].params["a0"],
            '{"name": "Updated"}',
        )

        # filter(value__name="Jakob") request (JSONPath is inlined as a literal, @a0 is JSON "Jakob")
        self.assertEqual(exec_requests[11].param_types["a0"].code, TypeCode.JSON)
        self.assertEqual(exec_requests[11].params["a0"], '"Jakob"')

        # filter(value=Value(None, JSONField())) request
        self.assertEqual(exec_requests[13].param_types["a0"].code, TypeCode.JSON)
        self.assertEqual(exec_requests[13].params["a0"], "null")

        # filter(value=None) request -> also queries JSON null ("null", TypeCode.JSON)
        self.assertEqual(exec_requests[14].param_types["a0"].code, TypeCode.JSON)
        self.assertEqual(exec_requests[14].params["a0"], "null")

    def test_check_constraint_validate(self):
        from django.core.exceptions import ValidationError

        constraint = models.CheckConstraint(
            condition=models.Q(first_name="Alice"),
            name="first_name_alice",
        )
        sql_non_null = (
            "SELECT @a0 AS _check  FROM UNNEST([1]) WHERE COALESCE((@a1 = @a2), @a3)"
        )

        # Valid instance -> returns 1 row -> passes
        add_single_result(sql_non_null, "_check", TypeCode.INT64, [("1",)])
        constraint.validate(Singer, Singer(first_name="Alice", last_name="Smith"))

        # Invalid instance -> returns 0 rows -> raises ValidationError
        add_single_result(sql_non_null, "_check", TypeCode.INT64, [])
        with self.assertRaisesRegex(ValidationError, "first_name_alice"):
            constraint.validate(Singer, Singer(first_name="Bob", last_name="Smith"))

        # Null field -> emits typed CAST(NULL AS STRING) -> returns 1 row -> passes
        sql_null = (
            "SELECT @a0 AS _check  FROM UNNEST([1]) "
            "WHERE COALESCE((CAST(NULL AS STRING) = @a1), @a2)"
        )
        add_single_result(sql_null, "_check", TypeCode.INT64, [("1",)])
        constraint.validate(Singer, Singer(first_name=None, last_name="Smith"))

        exec_requests = [
            req
            for req in self.spanner_service.requests
            if isinstance(req, ExecuteSqlRequest)
        ]
        self.assertEqual(len(exec_requests), 3)
        self.assertEqual(exec_requests[0].sql, sql_non_null)
        self.assertEqual(exec_requests[0].params["a0"], "1")
        self.assertEqual(exec_requests[0].params["a1"], "Alice")
        self.assertEqual(exec_requests[0].params["a2"], "Alice")
        self.assertEqual(exec_requests[0].params["a3"], True)
        self.assertEqual(exec_requests[0].param_types["a0"].code, TypeCode.INT64)
        self.assertEqual(exec_requests[0].param_types["a1"].code, TypeCode.STRING)
        self.assertEqual(exec_requests[0].param_types["a2"].code, TypeCode.STRING)
        self.assertEqual(exec_requests[0].param_types["a3"].code, TypeCode.BOOL)

        self.assertEqual(exec_requests[1].sql, sql_non_null)
        self.assertEqual(exec_requests[1].params["a1"], "Bob")
        self.assertEqual(exec_requests[1].params["a2"], "Alice")

        self.assertEqual(exec_requests[2].sql, sql_null)
        self.assertEqual(exec_requests[2].params["a0"], "1")
        self.assertEqual(exec_requests[2].params["a1"], "Alice")
        self.assertEqual(exec_requests[2].params["a2"], True)
        self.assertEqual(exec_requests[2].param_types["a0"].code, TypeCode.INT64)
        self.assertEqual(exec_requests[2].param_types["a1"].code, TypeCode.STRING)
        self.assertEqual(exec_requests[2].param_types["a2"].code, TypeCode.BOOL)

    def test_check_constraint_validate_float(self):
        from django.core.exceptions import ValidationError
        from django.test.utils import isolate_apps

        with isolate_apps("tests"):

            class FloatSample(models.Model):
                rating = models.FloatField(null=True)

                class Meta:
                    app_label = "tests"

            constraint = models.CheckConstraint(
                condition=models.Q(rating__gt=0.0),
                name="positive_rating",
            )
            sql_float = (
                "SELECT @a0 AS _check  FROM UNNEST([1]) "
                "WHERE COALESCE((CAST(@a1 AS FLOAT64) > @a2), @a3)"
            )
            add_single_result(sql_float, "_check", TypeCode.INT64, [("1",)])
            constraint.validate(FloatSample, FloatSample(rating=1.5))

            add_single_result(sql_float, "_check", TypeCode.INT64, [])
            with self.assertRaisesRegex(ValidationError, "positive_rating"):
                constraint.validate(FloatSample, FloatSample(rating=-1.5))

            exec_requests = [
                req
                for req in self.spanner_service.requests
                if isinstance(req, ExecuteSqlRequest)
            ]
            self.assertEqual(len(exec_requests), 2)
            self.assertEqual(exec_requests[0].sql, sql_float)
            self.assertEqual(exec_requests[0].params["a1"], 1.5)
            self.assertEqual(exec_requests[0].params["a2"], 0.0)
            self.assertNotIn("a1", exec_requests[0].param_types)
            self.assertNotIn("a2", exec_requests[0].param_types)
            self.assertEqual(exec_requests[1].params["a1"], -1.5)

    def test_per_alias_project_and_client_options_without_prebuilt_client(self):
        server_2 = None
        connections["default"].close()
        connections["secondary"].close()
        try:
            server_2, spanner_service_2, _, port_2 = start_mock_server()
            endpoint_1 = f"localhost:{MockServerTestBase.port}"
            endpoint_2 = f"localhost:{port_2}"

            connections["default"].settings_dict["PROJECT"] = "mockserver-project-a"
            connections["default"].settings_dict["OPTIONS"] = {
                "credentials": AnonymousCredentials(),
                "client_options": {"api_endpoint": endpoint_1},
                "pool": PingingPool(size=2),
            }
            connections["secondary"].settings_dict["PROJECT"] = "mockserver-project-b"
            connections["secondary"].settings_dict["OPTIONS"] = {
                "credentials": AnonymousCredentials(),
                "client_options": {"api_endpoint": endpoint_2},
                "pool": PingingPool(size=2),
            }

            add_select1_result()
            add_single_result(
                "select 1",
                "c",
                TypeCode.INT64,
                [("2",)],
                spanner_service=spanner_service_2,
            )

            with connections["default"].cursor() as cursor_default:
                cursor_default.execute("select 1")
                self.assertEqual(cursor_default.fetchall(), [(1,)])

            execute_requests_1 = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(execute_requests_1), 1)
            self.assertIn(
                "projects/mockserver-project-a/instances/",
                execute_requests_1[0].session,
            )
            self.assertEqual(len(spanner_service_2.requests), 0)

            with connections["secondary"].cursor() as cursor_secondary:
                cursor_secondary.execute("select 1")
                self.assertEqual(cursor_secondary.fetchall(), [(2,)])

            self.assertIsNot(
                connections["default"].instance._client,
                connections["secondary"].instance._client,
            )
            execute_requests_2 = [
                request
                for request in spanner_service_2.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(execute_requests_2), 1)
            self.assertIn(
                "projects/mockserver-project-b/instances/",
                execute_requests_2[0].session,
            )

            # Mutating default's settings and reconnecting switches traffic to server_2.
            connections["default"].close()
            connections["default"].settings_dict["PROJECT"] = (
                "mockserver-project-rebound"
            )
            connections["default"].settings_dict["OPTIONS"] = {
                "credentials": AnonymousCredentials(),
                "client_options": {"api_endpoint": endpoint_2},
                "pool": PingingPool(size=2),
            }
            with connections["default"].cursor() as cursor_rebound:
                cursor_rebound.execute("select 1")
                self.assertEqual(cursor_rebound.fetchall(), [(2,)])

            execute_requests_1_after = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(execute_requests_1_after), 1)
            execute_requests_2_after = [
                request
                for request in spanner_service_2.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(execute_requests_2_after), 2)
            self.assertIn(
                "projects/mockserver-project-rebound/instances/",
                execute_requests_2_after[1].session,
            )
        finally:
            connections["default"].close()
            connections["secondary"].close()
            if server_2 is not None:
                server_2.stop(grace=None).wait()

    def test_instance_after_close_uses_configured_project_and_endpoint(self):
        server_2 = None
        connections["default"].close()
        try:
            server_2, _, database_admin_service_2, port_2 = start_mock_server()
            endpoint_1 = f"localhost:{MockServerTestBase.port}"
            endpoint_2 = f"localhost:{port_2}"

            connections["default"].settings_dict["PROJECT"] = "mockserver-ddl-project"
            connections["default"].settings_dict["OPTIONS"] = {
                "credentials": AnonymousCredentials(),
                "client_options": {"api_endpoint": endpoint_1},
                "pool": PingingPool(size=2),
            }

            add_select1_result()
            with connections["default"].cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])

            # Close connection, mutate both PROJECT and endpoint, and run DDL via .instance.
            connections["default"].close()
            connections["default"].settings_dict["PROJECT"] = "mockserver-ddl-rebound"
            connections["default"].settings_dict["OPTIONS"]["client_options"] = {
                "api_endpoint": endpoint_2
            }
            operation = (
                connections["default"]
                .instance.database("test-database")
                .update_ddl(["CREATE TABLE Dummy (id INT64) PRIMARY KEY (id)"])
            )
            operation.result()

            self.assertEqual(len(self.database_admin_service.requests), 0)
            ddl_requests = database_admin_service_2.requests
            self.assertEqual(len(ddl_requests), 1)
            self.assertIn(
                "projects/mockserver-ddl-rebound/instances/",
                ddl_requests[0].database,
            )
        finally:
            connections["default"].close()
            if server_2 is not None:
                server_2.stop(grace=None).wait()

    def _requests_of_type(self, request_type):
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, request_type)
        ]

    def _assert_execute_deadlines(self, expected_count):
        deadlines = self.spanner_service.execute_streaming_sql_deadlines
        self.assertEqual(len(deadlines), expected_count)
        for deadline in deadlines:
            self.assertGreater(deadline, 0.0)
            self.assertLessEqual(deadline, _MAX_OBSERVED_DEADLINE_SECONDS)

    @contextmanager
    def _override_connection_settings(self, alias, options=None, autocommit=None):
        settings_dict = connections[alias].settings_dict
        original_options = settings_dict["OPTIONS"]
        original_autocommit = settings_dict["AUTOCOMMIT"]
        original_results = self.spanner_service.mock_spanner.results.copy()
        original_partition_results = (
            self.spanner_service.mock_spanner.partition_results.copy()
        )
        connections[alias].close()
        updated_options = original_options.copy()
        if options is not None:
            for key, value in options.items():
                if value is _REMOVE:
                    updated_options.pop(key, None)
                else:
                    updated_options[key] = value
        settings_dict["OPTIONS"] = updated_options
        if autocommit is not None:
            settings_dict["AUTOCOMMIT"] = autocommit
        try:
            yield
        finally:
            try:
                connections[alias].close()
            finally:
                settings_dict["OPTIONS"] = original_options
                settings_dict["AUTOCOMMIT"] = original_autocommit
                self.spanner_service.mock_spanner.results = original_results
                self.spanner_service.mock_spanner.partition_results = (
                    original_partition_results
                )

    def test_read_only_and_timeout_options_preserved_across_connect(self):
        update_sql = "UPDATE tests_singer SET last_name = @a0 WHERE id = @a1"
        ddl_sql = "CREATE TABLE blocked_table (id INT64) PRIMARY KEY (id)"
        with self._override_connection_settings(
            "default",
            options={"read_only": True, "timeout": _CONFIGURED_TIMEOUT_SECONDS},
        ):
            add_update_count(update_sql, 0)
            add_result(ddl_sql, ResultSet())

            connections["default"].ensure_connection()
            dbapi_connection = connections["default"].connection
            self.assertTrue(dbapi_connection.read_only)
            self.assertEqual(dbapi_connection.timeout, _CONFIGURED_TIMEOUT_SECONDS)
            self.assertFalse(dbapi_connection._own_pool)
            self.assertTrue(dbapi_connection.autocommit)

            with connections["default"].cursor() as cursor:
                cursor.execute(
                    "UPDATE tests_singer SET last_name = %s WHERE id = %s",
                    ["Blocked", 1],
                )
                cursor.execute(ddl_sql)

            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 2)
            for request in execute_requests:
                self.assertIn("read_only", request.transaction.single_use)
                self.assertNotIn("read_write", request.transaction.begin)
            self.assertEqual(self._requests_of_type(CommitRequest), [])
            self.assertEqual(self.database_admin_service.requests, [])

            self._assert_execute_deadlines(2)

            with dbapi_connection.cursor() as raw_cursor:
                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Cannot start a DML batch when the connection is in read-only mode",
                ):
                    dbapi_connection.start_batch_dml(raw_cursor)

            with self.assertRaisesRegex(
                ProgrammingError,
                "Cannot set autocommit DML mode for a read-only connection.",
            ):
                dbapi_connection.set_autocommit_dml_mode(
                    AutocommitDmlMode.PARTITIONED_NON_ATOMIC
                )

    def test_read_only_non_autocommit_uses_read_only_transaction(self):
        with self._override_connection_settings(
            "default", options={"read_only": True}, autocommit=False
        ):
            add_select1_result()

            with connections["default"].cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])

            self.assertTrue(connections["default"].connection.read_only)
            self.assertFalse(connections["default"].connection.autocommit)
            begin_requests = self._requests_of_type(BeginTransactionRequest)
            self.assertEqual(len(begin_requests), 1)
            self.assertIn("read_only", begin_requests[0].options)
            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 1)
            self.assertTrue(execute_requests[0].transaction.id)
            self.assertEqual(self._requests_of_type(CommitRequest), [])

    def test_auto_partition_mode_and_data_boost_enabled_preserved(self):
        shared_pool = FixedSizePool(size=2)
        for data_boost_enabled in (True, False):
            with self.subTest(data_boost_enabled=data_boost_enabled):
                self.spanner_service.clear_requests()
                with self._override_connection_settings(
                    "default",
                    options={
                        "pool": shared_pool,
                        "read_only": True,
                        "auto_partition_mode": True,
                        "data_boost_enabled": data_boost_enabled,
                    },
                ):
                    partition_response = spanner_types.PartitionResponse(
                        partitions=[
                            spanner_types.Partition(
                                partition_token=b"mock-token-auto-1"
                            )
                        ]
                    )
                    self.spanner_service.mock_spanner.add_partition_result(
                        "select 1", partition_response
                    )
                    add_select1_result()

                    with connections["default"].cursor() as cursor:
                        cursor.execute("select 1")
                        self.assertEqual(cursor.fetchall(), [[1]])

                    dbapi_connection = connections["default"].connection
                    self.assertTrue(dbapi_connection.auto_partition_mode)
                    self.assertIs(
                        dbapi_connection.data_boost_enabled, data_boost_enabled
                    )

                    partition_requests = self._requests_of_type(PartitionQueryRequest)
                    self.assertEqual(len(partition_requests), 1)
                    self.assertEqual(partition_requests[0].sql, "select 1")

                    execute_requests = self._requests_of_type(ExecuteSqlRequest)
                    self.assertEqual(len(execute_requests), 1)
                    self.assertIs(
                        execute_requests[0].data_boost_enabled, data_boost_enabled
                    )
                    self.assertEqual(
                        execute_requests[0].partition_token, b"mock-token-auto-1"
                    )

    def test_ignore_transaction_warnings_preserved_in_autocommit_mode(self):
        shared_pool = FixedSizePool(size=2)
        cases = (
            ("omitted", {}, True),
            ("false", {"ignore_transaction_warnings": False}, True),
            ("true", {"ignore_transaction_warnings": True}, False),
        )
        for label, options, expect_warning in cases:
            with self.subTest(case=label):
                with self._override_connection_settings(
                    "default",
                    options={"pool": shared_pool, **options},
                    autocommit=True,
                ):
                    connections["default"].ensure_connection()
                    dbapi_connection = connections["default"].connection
                    self.assertTrue(dbapi_connection.autocommit)
                    for method_name in ("commit", "rollback"):
                        with warnings.catch_warnings(record=True) as recorded_warnings:
                            warnings.simplefilter("always")
                            getattr(dbapi_connection, method_name)()
                        if expect_warning:
                            self.assertEqual(len(recorded_warnings), 1)
                            self.assertIs(recorded_warnings[0].category, UserWarning)
                            self.assertEqual(
                                str(recorded_warnings[0].message),
                                CLIENT_TRANSACTION_NOT_STARTED_WARNING,
                            )
                        else:
                            self.assertEqual(recorded_warnings, [])

    def test_shared_pool_preserved_when_one_alias_closes(self):
        shared_pool = BurstyPool(target_size=2)
        with (
            self._override_connection_settings(
                "default", options={"pool": shared_pool}
            ),
            self._override_connection_settings(
                "secondary", options={"pool": shared_pool}
            ),
            mock.patch(
                "google.cloud.spanner_v1.database_sessions_manager.getenv",
                return_value="false",
            ),
        ):
            add_select1_result()

            with connections["default"].cursor() as cursor_default:
                cursor_default.execute("select 1")
                self.assertEqual(cursor_default.fetchall(), [(1,)])

            self.assertFalse(connections["default"].connection._own_pool)
            self.assertEqual(shared_pool._sessions.qsize(), 1)
            session_request_types = (BatchCreateSessionsRequest, CreateSessionRequest)
            sessions_created_before_close = len(
                self._requests_of_type(session_request_types)
            )
            self.assertEqual(sessions_created_before_close, 1)

            with mock.patch.object(
                shared_pool, "clear", wraps=shared_pool.clear
            ) as mock_pool_clear:
                connections["default"].close()
                mock_pool_clear.assert_not_called()

            self.assertEqual(shared_pool._sessions.qsize(), 1)
            self.assertEqual(self._requests_of_type(DeleteSessionRequest), [])

            with connections["secondary"].cursor() as cursor_secondary:
                cursor_secondary.execute("select 1")
                self.assertEqual(cursor_secondary.fetchall(), [(1,)])

            self.assertFalse(connections["secondary"].connection._own_pool)
            sessions_created_after_close = len(
                self._requests_of_type(session_request_types)
            )
            self.assertEqual(
                sessions_created_after_close, sessions_created_before_close
            )

    def test_owned_pool_cleared_on_close_not_on_connect(self):
        original_clear = BurstyPool.clear
        for autocommit in (True, False):
            for pool_case, pool_value in (("omitted", _REMOVE), ("none", None)):
                with self.subTest(autocommit=autocommit, pool_case=pool_case):
                    self.spanner_service.clear_requests()
                    with (
                        self._override_connection_settings(
                            "default",
                            options={"pool": pool_value},
                            autocommit=autocommit,
                        ),
                        mock.patch(
                            "google.cloud.spanner_v1.database_sessions_manager.getenv",
                            return_value="false",
                        ),
                        mock.patch.object(
                            BurstyPool,
                            "clear",
                            autospec=True,
                            side_effect=original_clear,
                        ) as mock_pool_clear,
                    ):
                        add_select1_result()
                        with connections["default"].cursor() as cursor:
                            cursor.execute("select 1")
                            self.assertEqual(cursor.fetchall(), [(1,)])
                        if not autocommit:
                            connections["default"].commit()

                        dbapi_connection = connections["default"].connection
                        owned_pool = dbapi_connection.database._sessions_manager._pool
                        self.assertTrue(dbapi_connection._own_pool)
                        mock_pool_clear.assert_not_called()
                        self.assertEqual(
                            self._requests_of_type(DeleteSessionRequest), []
                        )
                        self.assertEqual(owned_pool._sessions.qsize(), 1)

                        connections["default"].close()
                        mock_pool_clear.assert_called_once_with(owned_pool)
                        self.assertEqual(
                            len(self._requests_of_type(DeleteSessionRequest)), 1
                        )
                        self.assertEqual(owned_pool._sessions.qsize(), 0)

    def test_non_autocommit_connection_variables_timeout_and_autocommit_preserved(self):
        update_sql = "UPDATE tests_singer SET last_name = @a0 WHERE id = @a1"
        with self._override_connection_settings(
            "default",
            options={
                "transaction_tag": "django-tx-tag",
                "isolation_level": TransactionOptions.IsolationLevel.REPEATABLE_READ,
                "timeout": _CONFIGURED_TIMEOUT_SECONDS,
            },
            autocommit=False,
        ):
            add_update_count(update_sql, 1)

            for updated_name in ("First", "Second"):
                with connections["default"].cursor() as cursor:
                    cursor.execute(
                        "UPDATE tests_singer SET last_name = %s WHERE id = %s",
                        [updated_name, 1],
                    )
                self.assertFalse(connections["default"].connection.autocommit)
                connections["default"].commit()

            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 2)
            self.assertEqual(
                execute_requests[0].transaction.begin.isolation_level,
                TransactionOptions.IsolationLevel.REPEATABLE_READ,
            )
            self.assertEqual(
                execute_requests[0].request_options.transaction_tag,
                "django-tx-tag",
            )
            self.assertEqual(
                execute_requests[1].transaction.begin.isolation_level,
                TransactionOptions.IsolationLevel.REPEATABLE_READ,
            )
            self.assertEqual(execute_requests[1].request_options.transaction_tag, "")

            commit_requests = self._requests_of_type(CommitRequest)
            self.assertEqual(len(commit_requests), 2)
            self.assertEqual(
                commit_requests[0].request_options.transaction_tag,
                "django-tx-tag",
            )
            self.assertEqual(commit_requests[1].request_options.transaction_tag, "")

            self._assert_execute_deadlines(2)

    def test_transaction_atomic_and_reconnect_preserve_startup_options(self):
        shared_pool = FixedSizePool(size=2)
        update_sql = "UPDATE tests_singer SET last_name = @a0 WHERE id = @a1"
        with self._override_connection_settings(
            "default",
            options={
                "pool": shared_pool,
                "isolation_level": TransactionOptions.IsolationLevel.REPEATABLE_READ,
                "transaction_tag": "atomic-tx-tag",
                "timeout": _CONFIGURED_TIMEOUT_SECONDS,
            },
            autocommit=True,
        ):
            add_update_count(update_sql, 1)

            with transaction.atomic(using="default"):
                with connections["default"].cursor() as cursor:
                    cursor.execute(
                        "UPDATE tests_singer SET last_name = %s WHERE id = %s",
                        ["Atomic", 1],
                    )

            first_connection = connections["default"].connection
            self.assertTrue(first_connection.autocommit)
            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 1)
            self.assertEqual(
                execute_requests[0].transaction.begin.isolation_level,
                TransactionOptions.IsolationLevel.REPEATABLE_READ,
            )
            self.assertEqual(
                execute_requests[0].request_options.transaction_tag,
                "atomic-tx-tag",
            )
            commit_requests = self._requests_of_type(CommitRequest)
            self.assertEqual(len(commit_requests), 1)
            self.assertEqual(
                commit_requests[0].request_options.transaction_tag,
                "atomic-tx-tag",
            )
            self._assert_execute_deadlines(1)

            # Mutate runtime properties, reconnect, and verify startup OPTIONS and pool survive on the wire.
            first_connection.isolation_level = (
                TransactionOptions.IsolationLevel.SERIALIZABLE
            )
            first_connection.timeout = 42.0
            first_connection.read_only = True
            connections["default"].close()
            connections["default"].ensure_connection()

            reconnected = connections["default"].connection
            self.assertIsNot(reconnected, first_connection)
            self.assertTrue(reconnected.autocommit)
            self.assertFalse(reconnected.read_only)
            self.assertEqual(reconnected.timeout, _CONFIGURED_TIMEOUT_SECONDS)
            self.assertEqual(
                reconnected.isolation_level,
                TransactionOptions.IsolationLevel.REPEATABLE_READ,
            )
            self.assertEqual(reconnected.transaction_tag, "atomic-tx-tag")
            self.assertFalse(reconnected._own_pool)
            self.assertEqual(len(self._requests_of_type(BatchCreateSessionsRequest)), 1)
            self.assertEqual(self._requests_of_type(DeleteSessionRequest), [])

            with transaction.atomic(using="default"):
                with connections["default"].cursor() as cursor:
                    cursor.execute(
                        "UPDATE tests_singer SET last_name = %s WHERE id = %s",
                        ["Reconnected", 1],
                    )

            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 2)
            self.assertEqual(
                execute_requests[1].transaction.begin.isolation_level,
                TransactionOptions.IsolationLevel.REPEATABLE_READ,
            )
            self.assertEqual(
                execute_requests[1].request_options.transaction_tag,
                "atomic-tx-tag",
            )
            commit_requests = self._requests_of_type(CommitRequest)
            self.assertEqual(len(commit_requests), 2)
            self.assertEqual(
                commit_requests[1].request_options.transaction_tag,
                "atomic-tx-tag",
            )
            self._assert_execute_deadlines(2)

    def test_falsy_default_options_preserved_across_connect(self):
        update_sql = "UPDATE tests_singer SET last_name = @a0 WHERE id = @a1"
        with self._override_connection_settings(
            "default",
            options={
                "read_only": False,
                "data_boost_enabled": False,
                "auto_partition_mode": False,
                "timeout": None,
            },
            autocommit=True,
        ):
            add_update_count(update_sql, 1)

            with connections["default"].cursor() as cursor:
                cursor.execute(
                    "UPDATE tests_singer SET last_name = %s WHERE id = %s",
                    ["Writable", 1],
                )

            dbapi_connection = connections["default"].connection
            self.assertFalse(dbapi_connection.read_only)
            self.assertFalse(dbapi_connection.data_boost_enabled)
            self.assertFalse(dbapi_connection.auto_partition_mode)
            self.assertIsNone(dbapi_connection.timeout)

            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 1)
            self.assertIn("read_write", execute_requests[0].transaction.begin)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)
            deadlines = self.spanner_service.execute_streaming_sql_deadlines
            self.assertEqual(len(deadlines), 1)
            self.assertGreater(deadlines[0], 60.0)

    def test_sync_apps_batches_ddl_when_batch_ddl_option_enabled(self):
        cmd = MigrateCommand()
        cmd.verbosity = 0
        connection.close()
        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with mock.patch.object(
                connection.introspection, "table_names", return_value=[]
            ):
                cmd.sync_apps(connection, ["auth", "contenttypes", "sessions", "sites"])
            self.assertNotIn("batch_ddl", connection.connection._connection_variables)
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        ddl_requests = self.database_admin_service.requests
        self.assertEqual(len(ddl_requests), 1)
        self.assertEqual(len(ddl_requests[0].statements), 32)
        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)

    def test_default_schema_editor_executes_ddl_per_statement(self):
        class LocalAuthor(models.Model):
            name = models.CharField(max_length=100, unique=True)

            class Meta:
                app_label = "tests"

        with connection.schema_editor() as editor:
            editor.create_model(LocalAuthor)

        # Without OPTIONS["batch_ddl"], CREATE TABLE and CREATE UNIQUE INDEX
        # execute as 2 separate UpdateDatabaseDdlRequest calls.
        ddl_requests = self.database_admin_service.requests
        self.assertEqual(len(ddl_requests), 2)
        self.assertTrue(transaction.get_autocommit())

    def test_migration_with_runpython_and_deferred_sql_with_batch_ddl_option(self):
        add_select1_result()

        def run_query(apps, schema_editor):
            with schema_editor.connection.cursor() as cursor:
                cursor.execute("select 1")

        mig = Migration("0001_batch_runpython", "tests")
        mig.operations = [
            CreateModel(
                name="BatchModelOne",
                fields=[
                    ("id", models.BigAutoField(primary_key=True)),
                    ("code", models.CharField(max_length=50, unique=True)),
                ],
            ),
            RunPython(run_query),
            CreateModel(
                name="BatchModelTwo",
                fields=[
                    ("id", models.BigAutoField(primary_key=True)),
                    ("title", models.CharField(max_length=50, unique=True)),
                ],
            ),
        ]
        state = ProjectState()

        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with connection.schema_editor(atomic=mig.atomic) as editor:
                mig.apply(state, editor)
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        ddl_requests = self.database_admin_service.requests
        self.assertEqual(len(ddl_requests), 2)
        self.assertEqual(len(ddl_requests[0].statements), 1)
        self.assertEqual(len(ddl_requests[1].statements), 3)
        self.assertTrue(
            any(isinstance(r, CommitRequest) for r in self.spanner_service.requests)
        )
        self.assertTrue(transaction.get_autocommit())

    def test_schema_editor_exception_discards_queued_ddl_when_batching(self):
        class BrokenModel(models.Model):
            name = models.CharField(max_length=100)

            class Meta:
                app_label = "tests"

        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with self.assertRaisesRegex(RuntimeError, "abort schema block"):
                with connection.schema_editor() as editor:
                    editor.create_model(BrokenModel)
                    raise RuntimeError("abort schema block")
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        self.assertEqual(len(self.database_admin_service.requests), 0)
        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)

    def test_create_test_db_end_to_end_batches_syncdb_ddls_when_batch_ddl_enabled(self):
        orig_name = connection.settings_dict["NAME"]
        connection.settings_dict["OPTIONS"]["batch_ddl"] = True

        def fake_migrate_syncdb(*args, **kwargs):
            cmd = MigrateCommand()
            cmd.verbosity = 0
            with mock.patch.object(
                connection.introspection, "table_names", return_value=[]
            ):
                cmd.sync_apps(connection, ["sites", "sessions"])

        def fake_call_command(name, *args, **kwargs):
            if name == "migrate":
                fake_migrate_syncdb(*args, **kwargs)

        try:
            with (
                mock.patch.object(
                    connection.creation,
                    "_create_test_db",
                    return_value="test_django_test_db",
                ),
                mock.patch(
                    "django.core.management.call_command",
                    side_effect=fake_call_command,
                ),
            ):
                create_kwargs = {"verbosity": 0, "autoclobber": True}
                if django.VERSION < (6, 0):
                    create_kwargs["serialize"] = False
                connection.creation.create_test_db(**create_kwargs)

            ddl_requests = self.database_admin_service.requests
            self.assertEqual(len(ddl_requests), 1)
            # sites (table + unique index) + sessions (table + expire_date index) = 4 DDLs
            self.assertEqual(len(ddl_requests[0].statements), 4)
            self.assertTrue(transaction.get_autocommit())
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)
            connection.settings_dict["NAME"] = orig_name

    def test_schema_editor_deferred_sql_exception_discards_queued_ddl(self):
        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with self.assertRaisesRegex(ValueError, r"\S"):
                with connection.schema_editor() as editor:
                    editor.create_model(Singer)
                    editor.deferred_sql.append(
                        "CREATE INDEX idx_s ON tests_singer (first_name); SELECT 1"
                    )
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        self.assertEqual(len(self.database_admin_service.requests), 0)
        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)

    def test_schema_editor_server_side_ddl_error_restores_autocommit(self):
        from django.db import IntegrityError, ProgrammingError
        from google.api_core.exceptions import FailedPrecondition, InvalidArgument

        connection.ensure_connection()
        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with mock.patch.object(
                connection.connection.database,
                "update_ddl",
                side_effect=InvalidArgument("400 Invalid DDL syntax"),
            ):
                with self.assertRaisesRegex(ProgrammingError, "Invalid DDL syntax"):
                    with connection.schema_editor() as editor:
                        editor.create_model(Singer)

            self.assertTrue(transaction.get_autocommit())
            self.assertTrue(connection.connection.autocommit)

            with mock.patch.object(
                connection.connection.database,
                "update_ddl",
                side_effect=FailedPrecondition("400 Duplicate name in schema"),
            ):
                with self.assertRaisesRegex(IntegrityError, "Duplicate name in schema"):
                    with connection.schema_editor() as editor:
                        editor.create_model(Singer)
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)

    def test_schema_editor_add_field_with_default_commits_rw_tx_before_alter_column(
        self,
    ):
        add_update_count("UPDATE tests_singer SET stage_name=@a0 WHERE 1=1", 2)
        field = models.CharField(max_length=100, default="anon")
        field.set_attributes_from_name("stage_name")

        event_log = []
        orig_update_ddl = self.database_admin_service.UpdateDatabaseDdl

        def logged_update_ddl(request, context):
            event_log.append(("ddl", list(request.statements)))
            return orig_update_ddl(request, context)

        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with connection.schema_editor() as editor:
                editor.add_field(Singer, field)
                self.assertFalse(connection.connection._spanner_transaction_started)
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        ddl_requests = self.database_admin_service.requests
        self.assertEqual(len(ddl_requests), 2)
        self.assertTrue(
            any(isinstance(r, CommitRequest) for r in self.spanner_service.requests)
        )
        self.assertTrue(transaction.get_autocommit())

    def test_schema_editor_atomic_false_skips_batch_ddl(self):
        class NonAtomicModel(models.Model):
            code = models.CharField(max_length=50, unique=True)

            class Meta:
                app_label = "tests"

        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with connection.schema_editor(atomic=False) as editor:
                self.assertTrue(transaction.get_autocommit())
                editor.create_model(NonAtomicModel)
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        self.assertEqual(len(self.database_admin_service.requests), 2)
        self.assertTrue(transaction.get_autocommit())

    def test_schema_editor_nested_atomic_integrity_error_rolls_back_and_recovers(self):
        import grpc
        from django.db import IntegrityError
        from google.api_core.exceptions import AlreadyExists
        from google.cloud.spanner_dbapi import exceptions as spanner_dbapi_exceptions

        add_select1_result()
        failing_sql = "UPDATE tests_singer SET first_name=@a0 WHERE id=@a1"
        self.spanner_service.mock_spanner.add_error(
            failing_sql,
            grpc.StatusCode.ALREADY_EXISTS,
            "UNIQUE violation on index",
        )

        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with connection.schema_editor():
                self.assertTrue(transaction.get_autocommit())
                with self.assertRaises(IntegrityError) as cm:
                    with transaction.atomic():
                        with connection.cursor() as cursor:
                            cursor.execute(
                                "UPDATE tests_singer SET first_name=%s WHERE id=%s",
                                ["dup", 1],
                            )
                dbapi_error = cm.exception.__cause__
                self.assertIsInstance(
                    dbapi_error, spanner_dbapi_exceptions.IntegrityError
                )
                self.assertIsInstance(dbapi_error.__cause__, AlreadyExists)
                self.assertIn("UNIQUE violation on index", str(dbapi_error.__cause__))
                self.assertFalse(connection.needs_rollback)
                with connection.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchone()[0], 1)
        finally:
            self.spanner_service.mock_spanner.errors.pop(failing_sql.lower(), None)
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        self.assertTrue(
            any(isinstance(r, RollbackRequest) for r in self.spanner_service.requests)
        )
        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)

    def test_migration_create_model_then_runpython_flushes_ddl_before_atomic(self):
        add_update_count("UPDATE tests_singer SET first_name=@a0 WHERE id=@a1", 1)
        events = []

        def run_atomic_dml(apps, schema_editor):
            with schema_editor.connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE tests_singer SET first_name=%s WHERE id=%s",
                    ["updated", 1],
                )
            events.append(
                (
                    "runpython_state",
                    schema_editor.connection.in_atomic_block,
                    schema_editor.connection.commit_on_exit,
                    len(self.database_admin_service.requests),
                )
            )

        mig = Migration("0001_create_then_runpython", "tests")
        mig.operations = [
            CreateModel(
                name="BatchModelBeforeRunPython",
                fields=[
                    ("id", models.BigAutoField(primary_key=True)),
                    ("code", models.CharField(max_length=50, unique=True)),
                ],
            ),
            RunPython(run_atomic_dml),
        ]
        state = ProjectState()

        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with connection.schema_editor(atomic=mig.atomic) as editor:
                mig.apply(state, editor)
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        # CreateModel's CREATE TABLE was flushed before RunPython's atomic() block began,
        # and RunPython ran inside a real outermost atomic block (commit_on_exit=True).
        self.assertEqual(events, [("runpython_state", True, True, 1)])
        # Deferred CREATE UNIQUE INDEX flushed on schema_editor.__exit__.
        ddl_requests = self.database_admin_service.requests
        self.assertEqual(len(ddl_requests), 2)
        self.assertEqual(len(ddl_requests[0].statements), 1)
        self.assertEqual(len(ddl_requests[1].statements), 1)
        self.assertTrue(
            any(isinstance(r, CommitRequest) for r in self.spanner_service.requests)
        )
        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)

    def test_schema_editor_orm_insert_between_create_model_and_add_field(self):
        """Flushes buffered DDL and runs ORM insert in autocommit=True before subsequent add_field DDL."""
        add_single_result(
            "INSERT INTO tests_singer "
            "(id, first_name, last_name) "
            "VALUES (@a0, @a1, @a2) "
            "THEN RETURN id",
            "id",
            TypeCode.INT64,
            [("1",)],
        )
        add_update_count("UPDATE tests_singer SET stage_name=@a0 WHERE 1=1", 1)

        field = models.CharField(max_length=100, default="anon")
        field.set_attributes_from_name("stage_name")

        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with connection.schema_editor() as editor:
                editor.create_model(Singer)
                # Direct ORM insert inside schema_editor block bypasses editor.execute()
                # and must flush CREATE TABLE and commit its own insert in autocommit=True.
                Singer.objects.create(first_name="Jane", last_name="Doe")
                self.assertTrue(connection.connection.autocommit)
                self.assertFalse(connection.connection._spanner_transaction_started)
                editor.add_field(Singer, field)
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        ddl_requests = self.database_admin_service.requests
        self.assertEqual(len(ddl_requests), 3)
        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)

    def test_schema_editor_atomic_rollback_after_create_model_preserves_flushed_ddl(
        self,
    ):
        """Flushes buffered DDL on entering transaction.atomic() so an atomic() rollback does not discard prior DDL."""
        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with connection.schema_editor() as editor:
                editor.create_model(Singer)
                # Entering transaction.atomic() must flush CREATE TABLE before BEGIN,
                # so rolling back the atomic block before any SQL runs does not wipe out
                # CREATE TABLE.
                with self.assertRaisesRegex(
                    RuntimeError, "abort atomic block before any SQL"
                ):
                    with transaction.atomic():
                        self.assertEqual(len(self.database_admin_service.requests), 1)
                        raise RuntimeError("abort atomic block before any SQL")
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        ddl_requests = self.database_admin_service.requests
        self.assertEqual(len(ddl_requests), 1)
        self.assertEqual(len(ddl_requests[0].statements), 1)
        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)

    def test_schema_editor_manual_set_autocommit_false_after_create_model_flushes_ddl(
        self,
    ):
        """Flushes buffered DDL on transaction.set_autocommit(False) so subsequent rollback() preserves prior DDL."""
        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with connection.schema_editor() as editor:
                editor.create_model(Singer)
                transaction.set_autocommit(False)
                try:
                    self.assertEqual(len(self.database_admin_service.requests), 1)
                    transaction.rollback()
                finally:
                    transaction.set_autocommit(True)
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        ddl_requests = self.database_admin_service.requests
        self.assertEqual(len(ddl_requests), 1)
        self.assertEqual(len(ddl_requests[0].statements), 1)
        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)

    def test_schema_editor_inside_outer_atomic_block_skips_batch_ddl(self):
        """Disables batch_ddl when schema_editor is entered inside an outer transaction.atomic() block."""
        add_select1_result()
        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with transaction.atomic():
                with connection.schema_editor() as editor:
                    self.assertFalse(editor.batch_ddl)
                with connection.cursor() as cursor:
                    cursor.execute("select 1")
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        self.assertTrue(
            any(isinstance(r, CommitRequest) for r in self.spanner_service.requests)
        )
        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)

    def test_schema_editor_collect_sql_skips_batch_ddl(self):
        """Disables batch_ddl and collects SQL without RPCs when collect_sql=True."""
        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with connection.schema_editor(collect_sql=True) as editor:
                self.assertFalse(editor.batch_ddl)
                editor.create_model(Singer)
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        self.assertEqual(len(self.database_admin_service.requests), 0)
        self.assertEqual(len(editor.collected_sql), 1)

    def test_manual_set_autocommit_false_twice_does_not_commit(self):
        """Calling transaction.set_autocommit(False) twice in manual transaction mode must not commit active DML."""
        add_single_result(
            "INSERT INTO tests_singer "
            "(id, first_name, last_name) "
            "VALUES (@a0, @a1, @a2) "
            "THEN RETURN id",
            "id",
            TypeCode.INT64,
            [("1",)],
        )
        transaction.set_autocommit(False)
        try:
            Singer.objects.create(first_name="Alice", last_name="Smith")
            # Calling set_autocommit(False) again while already in manual transaction mode
            transaction.set_autocommit(False)
            transaction.rollback()
        finally:
            transaction.set_autocommit(True)

        self.assertFalse(
            any(isinstance(r, CommitRequest) for r in self.spanner_service.requests)
        )
        self.assertTrue(
            any(isinstance(r, RollbackRequest) for r in self.spanner_service.requests)
        )

    def test_schema_editor_server_ddl_error_on_atomic_flush_raises_programming_error(
        self,
    ):
        """Maps server DDL errors flushed on entering atomic() or set_autocommit(False) to Django DatabaseErrors."""
        from django.db import IntegrityError, ProgrammingError
        from google.api_core.exceptions import FailedPrecondition, InvalidArgument

        connection.ensure_connection()
        connection.settings_dict["OPTIONS"]["batch_ddl"] = True
        try:
            with mock.patch.object(
                connection.connection.database,
                "update_ddl",
                side_effect=InvalidArgument("400 Invalid DDL syntax"),
            ):
                with self.assertRaisesRegex(ProgrammingError, "Invalid DDL syntax"):
                    with connection.schema_editor() as editor:
                        editor.create_model(Singer)
                        with transaction.atomic():
                            pass

            self.assertTrue(transaction.get_autocommit())
            self.assertTrue(connection.connection.autocommit)

            with mock.patch.object(
                connection.connection.database,
                "update_ddl",
                side_effect=FailedPrecondition("400 Duplicate name in schema"),
            ):
                with self.assertRaisesRegex(IntegrityError, "Duplicate name in schema"):
                    with connection.schema_editor() as editor:
                        editor.create_model(Singer)
                        transaction.set_autocommit(False)
        finally:
            connection.settings_dict["OPTIONS"].pop("batch_ddl", None)

        self.assertTrue(transaction.get_autocommit())
        self.assertTrue(connection.connection.autocommit)
