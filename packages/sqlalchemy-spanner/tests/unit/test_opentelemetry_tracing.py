# Copyright 2021 Google LLC
#
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file or at
# https://developers.google.com/open-source/licenses/bsd

import importlib
import sys
import types
from types import MappingProxyType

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

    INCLUDE = _opentelemetry_tracing.INCLUDE_QUERY_PARAMETERS_ENV
    HIDE = _opentelemetry_tracing.HIDE_QUERY_PARAMETERS_ENV
    INCLUDE_ON = {INCLUDE: "true"}

    def _fake_env(env):
        fake_os = types.SimpleNamespace(environ=dict(env))
        return mock.patch.object(_opentelemetry_tracing, "os", fake_os)

    def _engine_context(hide_parameters):
        return types.SimpleNamespace(
            engine=types.SimpleNamespace(hide_parameters=hide_parameters)
        )

    def _mock_cursor():
        cursor = mock.MagicMock()
        cursor.connection.database.name = "database_name"
        return cursor

    class Unprintable:
        def __str__(self):
            raise ValueError("cannot print")

        __repr__ = __str__

    class CountingValue:
        count = 0

        def __str__(self):
            type(self).count += 1
            return "v"

        __repr__ = __str__

    class QueryParametersTracingTest(OpenTelemetryBase):
        def _record(self, params, executemany=False, env=INCLUDE_ON, context=None):
            self.ot_exporter.clear()
            with _fake_env(env):
                with _opentelemetry_tracing.trace_call(
                    "CloudSpannerSqlAlchemy.Test", {"db.statement": "SELECT 1"}
                ) as span:
                    _opentelemetry_tracing.record_query_parameters(
                        span, params, executemany=executemany, context=context
                    )
            span_list = self.ot_exporter.get_finished_spans()
            assert len(span_list) == 1
            return dict(span_list[0].attributes)

        # Switches.

        def test_not_recorded_by_default(self):
            attributes = self._record(("secret", 1), env={})
            assert "db.params" not in attributes
            assert attributes["db.statement"] == "SELECT 1"

        def test_include_accepted_values(self):
            for value in ("true", "1", " TRUE ", "True"):
                attributes = self._record(("u1",), env={INCLUDE: value})
                assert attributes["db.params"] == ("u1",), value

        def test_include_other_values_not_recorded(self):
            for value in ("", "   ", "false", "0", "yes", "on"):
                attributes = self._record(("u1",), env={INCLUDE: value})
                assert "db.params" not in attributes, value

        def test_non_empty_hide_overrides_include(self):
            for value in ("true", "false", "0", " "):
                attributes = self._record(("u1",), env={INCLUDE: "true", HIDE: value})
                assert "db.params" not in attributes, value

        def test_empty_hide_does_not_hide(self):
            attributes = self._record(("u1",), env={INCLUDE: "true", HIDE: ""})
            assert attributes["db.params"] == ("u1",)

        def test_engine_hide_parameters_vetoes_include(self):
            attributes = self._record(("u1",), context=_engine_context(True))
            assert "db.params" not in attributes

        def test_engine_hide_parameters_false_does_not_include(self):
            attributes = self._record(("u1",), env={}, context=_engine_context(False))
            assert "db.params" not in attributes
            attributes = self._record(("u1",), context=_engine_context(False))
            assert attributes["db.params"] == ("u1",)

        def test_non_recording_span_skips_formatting(self):
            span = trace_api.NonRecordingSpan(trace_api.INVALID_SPAN_CONTEXT)
            with (
                _fake_env(INCLUDE_ON),
                mock.patch.object(
                    _opentelemetry_tracing, "_format_query_parameters"
                ) as format_query_parameters,
            ):
                _opentelemetry_tracing.record_query_parameters(span, ("u1",))
            format_query_parameters.assert_not_called()

        def test_no_span(self):
            with _fake_env(INCLUDE_ON):
                _opentelemetry_tracing.record_query_parameters(None, ("u1",))

        def test_trace_call_without_extra_attributes(self):
            with _opentelemetry_tracing.trace_call("CloudSpannerSqlAlchemy.Test"):
                pass
            span = self.ot_exporter.get_finished_spans()[0]
            assert dict(span.attributes) == {
                "db.type": "spanner",
                "db.engine": "sqlalchemy_spanner",
                "db.url": SpannerClient.DEFAULT_ENDPOINT,
                "net.host.name": SpannerClient.DEFAULT_ENDPOINT,
            }

        # Single statement.

        def test_values(self):
            attributes = self._record(("u1", 1, None))
            assert attributes["db.params"] == ("u1", "1", "None")

        def test_list_values(self):
            attributes = self._record(["u1", 2])
            assert attributes["db.params"] == ("u1", "2")

        def test_value_length_limit(self):
            assert self._record(("x" * 300,))["db.params"] == ("x" * 300,)
            assert self._record(("x" * 301,))["db.params"] == (
                "x" * 300 + "... (1 more characters)",
            )
            assert self._record(("x" * 1000, "d42"))["db.params"] == (
                "x" * 300 + "... (700 more characters)",
                "d42",
            )

        def test_long_bytes_value(self):
            attributes = self._record((b"\x00" * 500,))
            assert attributes["db.params"] == (
                str(b"\x00" * 300) + "... (200 more bytes)",
            )

        def test_long_str_subclass_uses_its_own_str(self):
            class Redacted(str):
                def __str__(self):
                    return "***"

            attributes = self._record((Redacted("secret" * 100),))
            assert attributes["db.params"] == ("***",)

        def test_long_non_text_value(self):
            value = list(range(200))
            text = str(value)
            attributes = self._record((value,))
            assert attributes["db.params"] == (
                text[:300] + f"... ({len(text) - 300} more characters)",
            )

        def test_value_count_limit(self):
            params = tuple(f"v{i}" for i in range(250))
            assert self._record(params[:100])["db.params"] == params[:100]
            assert self._record(params[:101])["db.params"] == params[:100] + (
                "... 1 more",
            )
            assert self._record(params)["db.params"] == params[:100] + ("... 150 more",)

        def test_values_beyond_limit_not_converted(self):
            CountingValue.count = 0
            self._record(tuple(CountingValue() for _ in range(500)))
            assert CountingValue.count == 100

        # Named parameters.

        def test_named_values(self):
            attributes = self._record({"uid": "u1", "bio": "x" * 1000})
            assert attributes["db.params"] == (
                "uid=u1",
                "bio=" + "x" * 300 + "... (700 more characters)",
            )

        def test_long_name_does_not_shorten_value(self):
            attributes = self._record({"k" * 400: "v"})
            assert attributes["db.params"] == ("k" * 400 + "=v",)

        def test_non_dict_mapping(self):
            attributes = self._record(MappingProxyType({"id": "u1"}))
            assert attributes["db.params"] == ("id=u1",)

        def test_named_value_count_limit(self):
            params = {f"k{i}": i for i in range(150)}
            attributes = self._record(params)
            assert attributes["db.params"] == tuple(f"k{i}={i}" for i in range(100)) + (
                "... 50 more",
            )

        # executemany.

        def test_executemany_rows(self):
            for rows in (
                [("u1", "Alice"), ("u2", None)],
                (("u1", "Alice"), ("u2", None)),
            ):
                attributes = self._record(rows, executemany=True)
                assert attributes["db.params"] == ("('u1', 'Alice')", "('u2', None)")

        def test_executemany_row_count_limit(self):
            rows = [(f"u{i}",) for i in range(500)]
            expected = tuple(f"('u{i}')" for i in range(10))
            assert self._record(rows[:10], executemany=True)["db.params"] == expected
            assert self._record(rows[:11], executemany=True)["db.params"] == (
                expected + ("... 1 more",)
            )
            assert self._record(rows, executemany=True)["db.params"] == (
                expected + ("... 490 more",)
            )

        def test_executemany_rows_beyond_limit_not_converted(self):
            CountingValue.count = 0
            self._record([(CountingValue(),) for _ in range(500)], executemany=True)
            assert CountingValue.count == 10

        def test_executemany_wide_row(self):
            row = ["x" * 1000] + list(range(149))
            attributes = self._record([row], executemany=True)
            expected = (
                "('"
                + "x" * 300
                + "'... (700 more characters), "
                + ", ".join(str(i) for i in range(99))
                + ", ... 50 more)"
            )
            assert attributes["db.params"] == (expected,)

        def test_executemany_named_rows(self):
            rows = [{"uid": "u1", "name": "Alice"}, {"bio": "x" * 1000}]
            attributes = self._record(rows, executemany=True)
            assert attributes["db.params"] == (
                "(uid='u1', name='Alice')",
                "(bio='" + "x" * 300 + "'... (700 more characters))",
            )

        def test_executemany_wide_named_row(self):
            row = {f"k{i}": i for i in range(150)}
            attributes = self._record([row], executemany=True)
            expected = (
                "(" + ", ".join(f"k{i}={i}" for i in range(100)) + ", ... 50 more)"
            )
            assert attributes["db.params"] == (expected,)

        def test_executemany_unsupported_row(self):
            attributes = self._record(["x" * 1000], executemany=True)
            assert attributes["db.params"] == ("x" * 300 + "... (700 more characters)",)

        def test_executemany_long_bytes_row_sliced_before_conversion(self):
            attributes = self._record([b"\x00" * 1000], executemany=True)
            assert attributes["db.params"] == (
                str(b"\x00" * 300) + "... (700 more bytes)",
            )

        # Unsupported shapes and empty inputs.

        def test_unsupported_params_not_recorded(self):
            for params, executemany in (
                ("abc", False),
                (b"abc", False),
                (None, False),
                ({"id": "u1"}, True),
                ("abc", True),
            ):
                attributes = self._record(params, executemany=executemany)
                assert "db.params" not in attributes, (params, executemany)

        def test_iterators_not_consumed(self):
            for executemany in (False, True):
                params = iter([("u1",), ("u2",)])
                attributes = self._record(params, executemany=executemany)
                assert "db.params" not in attributes
                assert list(params) == [("u1",), ("u2",)]

        def test_empty_params(self):
            for params in ((), [], {}):
                assert self._record(params)["db.params"] == (), params
            for rows in ([()], [{}]):
                assert self._record(rows, executemany=True)["db.params"] == ("()",)

        # Formatting errors.

        def test_formatting_errors_skip_params(self):
            class BadLength(list):
                def __len__(self):
                    raise ValueError("no length")

            class BadMapping(dict):
                def items(self):
                    raise KeyError("no items")

            for params, executemany in (
                (("u1", Unprintable()), False),
                ([("u1", Unprintable())], True),
                (BadLength(["u1"]), False),
                ([BadLength(["u1"])], True),
                (BadMapping(id="u1"), False),
                ([BadMapping(id="u1")], True),
            ):
                attributes = self._record(params, executemany=executemany)
                assert "db.params" not in attributes, params

    class DialectQueryParametersTracingTest(OpenTelemetryBase):
        def _span(self):
            span_list = self.ot_exporter.get_finished_spans()
            assert len(span_list) == 1
            return span_list[0]

        def test_do_execute_hides_params_by_default(self):
            cursor = _mock_cursor()
            with _fake_env({}):
                SpannerDialect().do_execute(cursor, "SELECT %s", ("secret",))
            cursor.execute.assert_called_once_with("SELECT %s", ("secret",))
            span = self._span()
            assert span.name == "SpannerSqlAlchemy.Execute"
            assert "db.params" not in span.attributes
            assert span.attributes["db.statement"] == "SELECT %s"

        def test_do_execute_includes_params(self):
            cursor = _mock_cursor()
            with _fake_env(INCLUDE_ON):
                SpannerDialect().do_execute(cursor, "SELECT %s", ("secret",))
            cursor.execute.assert_called_once_with("SELECT %s", ("secret",))
            assert self._span().attributes["db.params"] == ("secret",)

        def test_do_execute_respects_engine_hide_parameters(self):
            cursor = _mock_cursor()
            with _fake_env(INCLUDE_ON):
                SpannerDialect().do_execute(
                    cursor, "SELECT %s", ("secret",), _engine_context(True)
                )
            cursor.execute.assert_called_once_with("SELECT %s", ("secret",))
            assert "db.params" not in self._span().attributes

        def test_do_executemany_hides_params_by_default(self):
            cursor = _mock_cursor()
            rows = [("u1",), ("u2",)]
            with _fake_env({}):
                SpannerDialect().do_executemany(cursor, "INSERT", rows)
            cursor.executemany.assert_called_once_with("INSERT", rows)
            span = self._span()
            assert span.name == "SpannerSqlAlchemy.ExecuteMany"
            assert "db.params" not in span.attributes

        def test_do_executemany_includes_params(self):
            cursor = _mock_cursor()
            rows = [(f"u{i}",) for i in range(20)]
            with _fake_env(INCLUDE_ON):
                SpannerDialect().do_executemany(cursor, "INSERT", rows)
            cursor.executemany.assert_called_once_with("INSERT", rows)
            assert self._span().attributes["db.params"] == tuple(
                f"('u{i}')" for i in range(10)
            ) + ("... 10 more",)

        def test_do_execute_no_params(self):
            cursor = _mock_cursor()
            with _fake_env(INCLUDE_ON):
                SpannerDialect().do_execute_no_params(cursor, "SELECT 1")
            cursor.execute.assert_called_once_with("SELECT 1")
            span = self._span()
            assert span.name == "SpannerSqlAlchemy.ExecuteNoParams"
            assert "db.params" not in span.attributes

        def test_formatting_error_does_not_fail_query(self):
            cursor = _mock_cursor()
            params = ("u1", Unprintable())
            rows = [params]
            with _fake_env(INCLUDE_ON):
                SpannerDialect().do_execute(cursor, "SELECT %s, %s", params)
                SpannerDialect().do_executemany(cursor, "INSERT", rows)
            cursor.execute.assert_called_once_with("SELECT %s, %s", params)
            cursor.executemany.assert_called_once_with("INSERT", rows)
            for span in self.ot_exporter.get_finished_spans():
                assert "db.params" not in span.attributes

        def test_query_error_with_params_hidden_and_included(self):
            from google.api_core.exceptions import InvalidArgument

            for env, expected in (({}, None), (INCLUDE_ON, ("secret",))):
                self.ot_exporter.clear()
                cursor = _mock_cursor()
                cursor.execute.side_effect = _make_rpc_error(InvalidArgument)
                with _fake_env(env), pytest.raises(InvalidArgument):
                    SpannerDialect().do_execute(cursor, "SELECT %s", ("secret",))
                span = self._span()
                assert span.status.status_code == StatusCode.ERROR
                assert span.attributes.get("db.params") == expected
