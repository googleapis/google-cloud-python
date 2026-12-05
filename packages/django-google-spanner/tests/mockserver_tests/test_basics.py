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
from decimal import Decimal
from unittest import mock

import google.cloud.spanner_v1.types.result_set as result_set
import google.cloud.spanner_v1.types.type as spanner_type
from django.db import connection, connections, models
from google.auth.credentials import AnonymousCredentials
from google.cloud.spanner_v1 import (
    BatchCreateSessionsRequest,
    CommitRequest,
    CreateSessionRequest,
    ExecuteSqlRequest,
    PingingPool,
    TypeCode,
)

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
            "SELECT `tests_singer`.`id`, `tests_singer`.`first_name`, `tests_singer`.`last_name` FROM `tests_singer`"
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
            "SELECT `tests_singer`.`id`, `tests_singer`.`first_name`, `tests_singer`.`last_name` FROM `tests_singer`"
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
            "INSERT INTO `tests_singer` "
            "(`id`, `first_name`, `last_name`) "
            "VALUES (@a0, @a1, @a2) "
            "THEN RETURN `id`",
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
                "INSERT INTO `tests_localsinger` "
                "(`first_name`, `last_name`) "
                "VALUES (@a0, @a1) "
                "THEN RETURN `id`",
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
            add_update_count("UPDATE `tests_singer` SET `last_name` = @a0 WHERE 1=1", 1)
            Singer.objects.all().update(last_name="Test")

            requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(requests), 1)
            self.assertEqual(
                requests[0].sql,
                "UPDATE `tests_singer` SET `last_name` = @a0 WHERE 1=1",
            )

    def test_delete_all_without_dbapi_intervention(self):
        """Verify Django generates WHERE 1=1 even when DB-API injection is disabled."""
        with mock.patch(
            "google.cloud.spanner_dbapi.parse_utils.ensure_where_clause",
            side_effect=lambda sql: sql,
        ):
            add_update_count("DELETE FROM `tests_singer` WHERE 1=1", 1)
            Singer.objects.all().delete()

            requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(requests), 1)
            self.assertEqual(
                requests[0].sql,
                "DELETE FROM `tests_singer` WHERE 1=1",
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
            "INSERT INTO `tests_detail` (`id`, `value`) VALUES (@a0, @a1) THEN RETURN `id`",
            "id",
            TypeCode.INT64,
            [("1",)],
        )
        add_result(
            "INSERT INTO `tests_detail` (`id`, `value`) VALUES (@a0, @a1) THEN RETURN `id`, `value`",
            self._make_detail_result_set([("1", "null")]),
        )
        add_single_result(
            "INSERT INTO `tests_detail` (`id`, `value`) VALUES (@a0, @a1), (@a2, @a3)",
            "id",
            TypeCode.INT64,
            [("10",), ("11",)],
        )
        add_single_result(
            "UPDATE `tests_detail` SET `value` = @a0 WHERE `tests_detail`.`id` = @a1",
            "id",
            TypeCode.INT64,
            [("1",)],
        )
        add_result(
            "SELECT `tests_detail`.`id`, `tests_detail`.`value` FROM `tests_detail`",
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
            "SELECT `tests_detail`.`id`, `tests_detail`.`value` FROM `tests_detail` WHERE JSON_QUERY(`tests_detail`.`value`, '$.\"name\"') = @a0",
            self._make_detail_result_set([("1", '{"age": "26", "name": "Jakob"}')]),
        )
        add_result(
            "SELECT `tests_detail`.`id`, `tests_detail`.`value` FROM `tests_detail` WHERE JSON_QUERY(`tests_detail`.`value`, '$.\"name\"') IS NOT NULL",
            self._make_detail_result_set([("1", '{"age": "26", "name": "Jakob"}')]),
        )
        add_result(
            "SELECT `tests_detail`.`id`, `tests_detail`.`value` FROM `tests_detail` WHERE `tests_detail`.`value` = @a0",
            self._make_detail_result_set([("8", "null")]),
        )
        add_result(
            "SELECT `tests_detail`.`id`, `tests_detail`.`value` FROM `tests_detail` WHERE `tests_detail`.`value` IS NULL",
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
            "SELECT @a0 AS `_check`  FROM UNNEST([1]) WHERE COALESCE((@a1 = @a2), @a3)"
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
            "SELECT @a0 AS `_check`  FROM UNNEST([1]) "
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
                "SELECT @a0 AS `_check`  FROM UNNEST([1]) "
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
