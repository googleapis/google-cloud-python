# Copyright 2021 Google LLC
#
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file or at
# https://developers.google.com/open-source/licenses/bsd

import importlib
import os
import sys

import mock
import pytest

try:
    from opentelemetry import trace as trace_api
    from opentelemetry.trace.status import StatusCode
except ImportError:
    pass

from google.api_core.exceptions import GoogleAPICallError
from google.cloud.spanner_v1 import SpannerClient

from google.cloud.sqlalchemy_spanner import _opentelemetry_tracing
from google.cloud.sqlalchemy_spanner.sqlalchemy_spanner import SpannerDialect
from tests._helpers import HAS_OPENTELEMETRY_INSTALLED, OpenTelemetryBase


def _make_rpc_error(error_cls, trailing_metadata=None):
    import grpc

    grpc_error = mock.create_autospec(grpc.Call, instance=True)
    grpc_error.trailing_metadata.return_value = trailing_metadata
    return error_cls("error", errors=(grpc_error,))


# Skip all of these tests if we don't have OpenTelemetry
if HAS_OPENTELEMETRY_INSTALLED:

    class NoTracingTest(OpenTelemetryBase):
        def setup_method(self):
            self._temp_opentelemetry = sys.modules["opentelemetry"]

            sys.modules["opentelemetry"] = None
            importlib.reload(_opentelemetry_tracing)

        def teardown_method(self):
            super(NoTracingTest, self).teardown_method()
            sys.modules["opentelemetry"] = self._temp_opentelemetry
            importlib.reload(_opentelemetry_tracing)

        def test_no_trace_call(self):
            with _opentelemetry_tracing.trace_call("Test") as no_span:
                assert no_span is None

    class TracingTest(OpenTelemetryBase):
        def test_trace_call(self):
            extra_attributes = {
                "attribute1": "value1",
                # Since our database is mocked, we have to override the
                # db.instance parameter so it is a string.
                "db.instance": "database_name",
            }

            expected_attributes = {
                "db.type": "spanner",
                "db.engine": "sqlalchemy_spanner",
                "db.url": SpannerClient.DEFAULT_ENDPOINT,
                "net.host.name": SpannerClient.DEFAULT_ENDPOINT,
            }
            expected_attributes.update(extra_attributes)

            with _opentelemetry_tracing.trace_call(
                "CloudSpannerSqlAlchemy.Test", extra_attributes
            ) as span:
                span.set_attribute("after_setup_attribute", 1)

            expected_attributes["after_setup_attribute"] = 1

            span_list = self.ot_exporter.get_finished_spans()
            assert len(span_list) == 1

            span = span_list[0]
            assert span.kind == trace_api.SpanKind.CLIENT
            span_attr = dict(span.attributes)
            for key in expected_attributes:
                assert key in span_attr
                assert span_attr[key] == expected_attributes[key]
            assert span.name == "CloudSpannerSqlAlchemy.Test"
            assert span.status.status_code == StatusCode.OK

        def test_trace_error(self):
            extra_attributes = {"db.instance": "database_name"}

            expected_attributes = {
                "db.type": "spanner",
                "db.engine": "sqlalchemy_spanner",
                "db.url": SpannerClient.DEFAULT_ENDPOINT,
                "net.host.name": SpannerClient.DEFAULT_ENDPOINT,
            }
            expected_attributes.update(extra_attributes)

            with pytest.raises(GoogleAPICallError):
                with _opentelemetry_tracing.trace_call(
                    "CloudSpannerSqlAlchemy.Test",
                    extra_attributes,
                ) as span:
                    from google.api_core.exceptions import InvalidArgument

                    raise _make_rpc_error(InvalidArgument)

            span_list = self.ot_exporter.get_finished_spans()
            assert len(span_list) == 1
            span = span_list[0]
            assert span.kind == trace_api.SpanKind.CLIENT
            span_attr = dict(span.attributes)
            for key in expected_attributes:
                assert key in span_attr
                assert span_attr[key] == expected_attributes[key]
            assert span.name == "CloudSpannerSqlAlchemy.Test"
            assert span.status.status_code == StatusCode.ERROR

    class QueryParametersTracingTest(OpenTelemetryBase):
        def _trace(self, params, executemany=False, env=None):
            env = env or {}
            with mock.patch.dict(os.environ, env):
                for name in (
                    _opentelemetry_tracing.INCLUDE_QUERY_PARAMETERS_ENV,
                    _opentelemetry_tracing.HIDE_QUERY_PARAMETERS_ENV,
                ):
                    if name not in env:
                        os.environ.pop(name, None)
                with _opentelemetry_tracing.trace_call(
                    "CloudSpannerSqlAlchemy.Test",
                    {
                        "db.statement": "SELECT 1",
                        "db.params": params,
                        "db.instance": "database_name",
                    },
                    executemany=executemany,
                ):
                    pass
            span_list = self.ot_exporter.get_finished_spans()
            assert len(span_list) == 1
            return dict(span_list[0].attributes)

        def _include(self):
            return {_opentelemetry_tracing.INCLUDE_QUERY_PARAMETERS_ENV: "true"}

        def test_params_not_recorded_by_default(self):
            attributes = self._trace(("secret", 1))
            assert "db.params" not in attributes
            assert attributes["db.statement"] == "SELECT 1"

        def test_params_recorded_when_included(self):
            attributes = self._trace(("u1", 1, None), env=self._include())
            assert attributes["db.params"] == ("u1", "1", "None")

        def test_include_false_does_not_record(self):
            attributes = self._trace(
                ("u1",),
                env={_opentelemetry_tracing.INCLUDE_QUERY_PARAMETERS_ENV: "false"},
            )
            assert "db.params" not in attributes

        def test_include_accepts_one_and_ignores_case(self):
            for value in ("1", " TRUE "):
                self.ot_exporter.clear()
                attributes = self._trace(
                    ("u1",),
                    env={_opentelemetry_tracing.INCLUDE_QUERY_PARAMETERS_ENV: value},
                )
                assert attributes["db.params"] == ("u1",)

        def test_hide_overrides_include(self):
            for value in ("true", "false"):
                self.ot_exporter.clear()
                env = self._include()
                env[_opentelemetry_tracing.HIDE_QUERY_PARAMETERS_ENV] = value
                attributes = self._trace(("u1",), env=env)
                assert "db.params" not in attributes

        def test_long_value_truncated(self):
            attributes = self._trace(("x" * 1000, "d42"), env=self._include())
            assert attributes["db.params"] == (
                "x" * 300 + "... (700 more characters)",
                "d42",
            )

        def test_value_at_limit_not_truncated(self):
            value = "x" * _opentelemetry_tracing.MAX_PARAM_CHARS
            attributes = self._trace((value,), env=self._include())
            assert attributes["db.params"] == (value,)

        def test_many_values_truncated(self):
            params = tuple(f"v{i}" for i in range(250))
            attributes = self._trace(params, env=self._include())
            assert attributes["db.params"] == params[:100] + ("... 150 more",)

        def test_exact_limits_not_truncated(self):
            params = tuple(f"v{i}" for i in range(_opentelemetry_tracing.MAX_PARAMS))
            attributes = self._trace(params, env=self._include())
            assert attributes["db.params"] == params

            self.ot_exporter.clear()
            rows = [(f"u{i}",) for i in range(_opentelemetry_tracing.MAX_ROWS)]
            attributes = self._trace(rows, executemany=True, env=self._include())
            assert attributes["db.params"] == tuple(f"('u{i}')" for i in range(10))

        def test_unsupported_params_not_recorded(self):
            params = iter(["u1"])
            attributes = self._trace(params, env=self._include())
            assert "db.params" not in attributes
            assert list(params) == ["u1"]

            self.ot_exporter.clear()
            attributes = self._trace(None, env=self._include())
            assert "db.params" not in attributes

        def test_dict_params_recorded_when_included(self):
            params = {"uid": "u1", "bio": "x" * 1000}
            attributes = self._trace(params, env=self._include())
            assert attributes["db.params"] == (
                "uid=u1",
                "bio=" + "x" * 296 + "... (704 more characters)",
            )

        def test_executemany_rows(self):
            rows = [("u1", "Alice"), ("u2", None)]
            attributes = self._trace(rows, executemany=True, env=self._include())
            assert attributes["db.params"] == ("('u1', 'Alice')", "('u2', None)")

        def test_executemany_many_rows_truncated(self):
            rows = [(f"u{i}", "Alice") for i in range(10000)]
            attributes = self._trace(rows, executemany=True, env=self._include())
            assert attributes["db.params"] == tuple(
                f"('u{i}', 'Alice')" for i in range(10)
            ) + ("... 9990 more",)

        def test_executemany_row_values_truncated(self):
            row = ["x" * 1000] + list(range(149))
            attributes = self._trace([row], executemany=True, env=self._include())
            expected = (
                "('"
                + "x" * 299
                + "... (702 more characters), "
                + ", ".join(str(i) for i in range(99))
                + ", ... 50 more)"
            )
            assert attributes["db.params"] == (expected,)

        def test_executemany_dict_rows(self):
            rows = [{"uid": "u1", "name": "Alice"}]
            attributes = self._trace(rows, executemany=True, env=self._include())
            assert attributes["db.params"] == ("(uid='u1', name='Alice')",)

        def test_executemany_wide_dict_row_truncated(self):
            row = {f"k{i}": i for i in range(150)}
            attributes = self._trace([row], executemany=True, env=self._include())
            expected = (
                "(" + ", ".join(f"k{i}={i}" for i in range(100)) + ", ... 50 more)"
            )
            assert attributes["db.params"] == (expected,)

        def test_executemany_unsupported_row_truncated(self):
            attributes = self._trace(
                ["x" * 1000], executemany=True, env=self._include()
            )
            assert attributes["db.params"] == ("x" * 300 + "... (700 more characters)",)

        def test_formatting_error_skips_params(self):
            class Unprintable:
                def __str__(self):
                    raise ValueError("cannot print")

            attributes = self._trace(("u1", Unprintable()), env=self._include())
            assert "db.params" not in attributes
            assert attributes["db.statement"] == "SELECT 1"

        def test_non_sequence_params_not_consumed(self):
            params = iter([("u1",), ("u2",)])
            attributes = self._trace(params, executemany=True, env=self._include())
            assert "db.params" not in attributes
            assert list(params) == [("u1",), ("u2",)]

        def test_dialect_do_executemany_truncates(self):
            cursor = mock.MagicMock()
            cursor.connection.database.name = "database_name"
            rows = [(f"u{i}",) for i in range(20)]
            with mock.patch.dict(os.environ, self._include()):
                os.environ.pop(_opentelemetry_tracing.HIDE_QUERY_PARAMETERS_ENV, None)
                SpannerDialect().do_executemany(cursor, "INSERT", rows)
            cursor.executemany.assert_called_once_with("INSERT", rows)
            span = self.ot_exporter.get_finished_spans()[0]
            assert span.name == "SpannerSqlAlchemy.ExecuteMany"
            assert len(span.attributes["db.params"]) == 11

        def test_dialect_do_execute_hides_params_by_default(self):
            cursor = mock.MagicMock()
            cursor.connection.database.name = "database_name"
            with mock.patch.dict(os.environ, {}):
                os.environ.pop(
                    _opentelemetry_tracing.INCLUDE_QUERY_PARAMETERS_ENV, None
                )
                SpannerDialect().do_execute(cursor, "SELECT %s", ("secret",))
            span = self.ot_exporter.get_finished_spans()[0]
            assert span.name == "SpannerSqlAlchemy.Execute"
            assert "db.params" not in span.attributes
            assert span.attributes["db.statement"] == "SELECT %s"
