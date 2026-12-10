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

import types
import uuid
from unittest import mock

import google.cloud.spanner_v1.types.result_set as result_set
import google.cloud.spanner_v1.types.type as spanner_type
from google.cloud.spanner_v1 import ExecuteBatchDmlRequest, ExecuteSqlRequest
from sqlalchemy import create_engine, insert
from sqlalchemy.orm import Session
from sqlalchemy.testing import eq_

from google.cloud.sqlalchemy_spanner import _opentelemetry_tracing
from tests._helpers import (
    HAS_OPENTELEMETRY_INSTALLED,
    get_test_ot_exporter,
    use_test_ot_exporter,
)
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    add_result,
    add_update_count,
)

INCLUDE_ON = {_opentelemetry_tracing.INCLUDE_QUERY_PARAMETERS_ENV: "true"}


def _env(env):
    fake_os = types.SimpleNamespace(environ=dict(env))
    return mock.patch.object(_opentelemetry_tracing, "os", fake_os)


if HAS_OPENTELEMETRY_INSTALLED:

    class TestQueryParameterTracing(MockServerTestBase):
        @classmethod
        def setup_class(cls):
            super().setup_class()
            use_test_ot_exporter()

        def setup_method(self):
            super().setup_method()
            get_test_ot_exporter().clear()

        def teardown_method(self):
            super().teardown_method()
            get_test_ot_exporter().clear()

        def _spans(self, name):
            return [
                span
                for span in get_test_ot_exporter().get_finished_spans()
                if span.name == name
            ]

        def _requests(self, request_type):
            return [
                request
                for request in self.spanner_service.requests
                if isinstance(request, request_type)
            ]

        def _engine(self, **kwargs):
            return create_engine(
                "spanner:///projects/p/instances/i/databases/d",
                connect_args={"client": self.client, "logger": self.logger},
                **kwargs,
            )

        def _insert_singer(self, engine, env):
            from tests.mockserver_tests.query_parameter_tracing_model import Singer

            with _env(env), Session(engine) as session:
                session.add(Singer(id=1, name="Alice"))
                session.commit()

        def test_params_hidden_by_default(self):
            add_update_count("INSERT INTO singers (id, name) VALUES (@a0, @a1)", 1)

            self._insert_singer(self._engine(), {})

            (span,) = self._spans("SpannerSqlAlchemy.Execute")
            assert "db.params" not in span.attributes
            eq_(
                "INSERT INTO singers (id, name) VALUES (%s, %s)",
                span.attributes["db.statement"],
            )
            (request,) = self._requests(ExecuteSqlRequest)
            eq_("Alice", request.params["a1"])

        def test_params_included(self):
            add_update_count("INSERT INTO singers (id, name) VALUES (@a0, @a1)", 1)

            self._insert_singer(self._engine(), INCLUDE_ON)

            (span,) = self._spans("SpannerSqlAlchemy.Execute")
            eq_(("1", "Alice"), span.attributes["db.params"])
            (request,) = self._requests(ExecuteSqlRequest)
            eq_("Alice", request.params["a1"])

        def test_engine_hide_parameters_vetoes_include(self):
            add_update_count("INSERT INTO singers (id, name) VALUES (@a0, @a1)", 1)

            self._insert_singer(self._engine(hide_parameters=True), INCLUDE_ON)

            (span,) = self._spans("SpannerSqlAlchemy.Execute")
            assert "db.params" not in span.attributes
            (request,) = self._requests(ExecuteSqlRequest)
            eq_("Alice", request.params["a1"])

        def test_named_params(self):
            add_update_count("INSERT INTO singers (id, name) VALUES (@a0, @a1)", 1)

            self._insert_singer(self._engine(paramstyle="pyformat"), INCLUDE_ON)

            (span,) = self._spans("SpannerSqlAlchemy.Execute")
            eq_(
                "INSERT INTO singers (id, name) VALUES (%(id)s, %(name)s)",
                span.attributes["db.statement"],
            )
            eq_(("id=1", "name=Alice"), span.attributes["db.params"])
            (request,) = self._requests(ExecuteSqlRequest)
            eq_("Alice", request.params["a1"])

        def test_executemany(self):
            from tests.mockserver_tests.query_parameter_tracing_model import Singer

            add_update_count("INSERT INTO singers (id, name) VALUES (@a0, @a1)", 1)
            rows = [{"id": i, "name": f"singer{i}"} for i in range(12)]

            with _env(INCLUDE_ON), self._engine().begin() as connection:
                connection.execute(insert(Singer), rows)

            (span,) = self._spans("SpannerSqlAlchemy.ExecuteMany")
            eq_(
                tuple(f"({i}, 'singer{i}')" for i in range(10)) + ("... 2 more",),
                span.attributes["db.params"],
            )
            (request,) = self._requests(ExecuteBatchDmlRequest)
            eq_(12, len(request.statements))
            eq_("singer11", request.statements[11].params["a1"])

        def test_executemany_hidden_by_default(self):
            from tests.mockserver_tests.query_parameter_tracing_model import Singer

            add_update_count("INSERT INTO singers (id, name) VALUES (@a0, @a1)", 1)
            rows = [{"id": i, "name": f"singer{i}"} for i in range(3)]

            with _env({}), self._engine().begin() as connection:
                connection.execute(insert(Singer), rows)

            (span,) = self._spans("SpannerSqlAlchemy.ExecuteMany")
            assert "db.params" not in span.attributes
            (request,) = self._requests(ExecuteBatchDmlRequest)
            eq_(3, len(request.statements))

        @mock.patch.object(uuid, "uuid4", mock.MagicMock(side_effect=["a", "b"]))
        def test_insertmanyvalues(self):
            from tests.mockserver_tests.query_parameter_tracing_model import SingerUUID

            add_uuid_insert_result(
                "INSERT INTO singers_uuid (id, name) "
                "VALUES (@a0, @a1), (@a2, @a3) "
                "THEN RETURN inserted_at, id"
            )

            with _env(INCLUDE_ON), Session(self._engine()) as session:
                session.add(SingerUUID(name="first"))
                session.add(SingerUUID(name="second"))
                session.commit()

            # SQLAlchemy's insertmanyvalues sends both rows as one statement,
            # so the values are recorded as one flat list.
            (span,) = self._spans("SpannerSqlAlchemy.Execute")
            eq_(("a", "first", "b", "second"), span.attributes["db.params"])
            (request,) = self._requests(ExecuteSqlRequest)
            eq_("second", request.params["a3"])


def add_uuid_insert_result(sql):
    result = result_set.ResultSet(
        dict(
            metadata=result_set.ResultSetMetadata(
                dict(
                    row_type=spanner_type.StructType(
                        dict(
                            fields=[
                                spanner_type.StructType.Field(
                                    dict(
                                        name="inserted_at",
                                        type=spanner_type.Type(
                                            dict(code=spanner_type.TypeCode.TIMESTAMP)
                                        ),
                                    )
                                ),
                                spanner_type.StructType.Field(
                                    dict(
                                        name="id",
                                        type=spanner_type.Type(
                                            dict(code=spanner_type.TypeCode.STRING)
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
    result.rows.extend([("2020-06-02T23:58:40Z", "a"), ("2020-06-02T23:58:41Z", "b")])
    add_result(sql, result)
