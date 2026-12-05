# Copyright 2021 Google LLC All rights reserved.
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

"""Manages OpenTelemetry trace creation and handling"""

import collections.abc
import os
from contextlib import contextmanager

from google.api_core.exceptions import GoogleAPICallError
from google.cloud.spanner_v1 import SpannerClient

try:
    from opentelemetry import trace
    from opentelemetry.trace.status import Status, StatusCode

    HAS_OPENTELEMETRY_INSTALLED = True
    tracer = trace.get_tracer(__name__)
except ImportError:
    HAS_OPENTELEMETRY_INSTALLED = False
    tracer = None

INCLUDE_QUERY_PARAMETERS_ENV = "SQLALCHEMY_SPANNER_TRACE_INCLUDE_QUERY_PARAMETERS"
HIDE_QUERY_PARAMETERS_ENV = "SQLALCHEMY_SPANNER_TRACE_HIDE_QUERY_PARAMETERS"

# Same limits that SQLAlchemy uses when it logs bound parameters.
MAX_PARAM_CHARS = 300
MAX_PARAMS = 100
MAX_PARAM_SETS = 10


def _include_query_parameters():
    if os.environ.get(HIDE_QUERY_PARAMETERS_ENV):
        return False
    value = os.environ.get(INCLUDE_QUERY_PARAMETERS_ENV, "")
    return value.strip().lower() in ("true", "1")


def _truncate(text):
    if len(text) <= MAX_PARAM_CHARS:
        return text
    half = MAX_PARAM_CHARS // 2
    truncated = len(text) - MAX_PARAM_CHARS
    return f"{text[:half]} ... ({truncated} characters truncated) ... {text[-half:]}"


def _split(items, head, tail):
    if len(items) <= head + tail:
        return items, [], 0
    return items[:head], items[-tail:], len(items) - head - tail


def _format_param_set(params):
    if isinstance(params, collections.abc.Mapping):
        values = list(params.items())
        open_char, close_char = "{", "}"

        def format_value(item):
            return f"{item[0]!r}: {_truncate(repr(item[1]))}"

    elif isinstance(params, (list, tuple)):
        values = params
        open_char, close_char = ("[", "]") if isinstance(params, list) else ("(", ")")

        def format_value(value):
            return _truncate(repr(value))

    else:
        return _truncate(repr(params))

    head, tail, omitted = _split(values, MAX_PARAMS // 2, MAX_PARAMS // 2)
    parts = [format_value(v) for v in head]
    if omitted:
        parts.append(f"... {omitted} parameters truncated ...")
        parts.extend(format_value(v) for v in tail)
    return open_char + ", ".join(parts) + close_char


def _format_query_parameters(params, executemany):
    if not isinstance(params, (list, tuple)):
        return None
    if executemany:
        head, tail, omitted = _split(params, MAX_PARAM_SETS - 2, 2)
        format_value = _format_param_set
        marker = (
            f"... displaying {MAX_PARAM_SETS} of {len(params)} "
            "total bound parameter sets ..."
        )
    else:
        head, tail, omitted = _split(params, MAX_PARAMS // 2, MAX_PARAMS // 2)

        def format_value(value):
            return _truncate(str(value))

        marker = f"... {omitted} parameters truncated ..."
    result = [format_value(v) for v in head]
    if omitted:
        result.append(marker)
        result.extend(format_value(v) for v in tail)
    return result


@contextmanager
def trace_call(name, extra_attributes=None, executemany=False):
    if not HAS_OPENTELEMETRY_INSTALLED:
        # Empty context manager. Users will have to check if the generated value
        # is None or a span
        yield None
        return

    # Set base attributes that we know for every trace created
    attributes = {
        "db.type": "spanner",
        "db.engine": "sqlalchemy_spanner",
        "db.url": SpannerClient.DEFAULT_ENDPOINT,
        "net.host.name": SpannerClient.DEFAULT_ENDPOINT,
    }

    if extra_attributes:
        if "db.params" in extra_attributes:
            params = extra_attributes.pop("db.params")
            if _include_query_parameters():
                formatted = _format_query_parameters(params, executemany)
                if formatted is not None:
                    extra_attributes["db.params"] = formatted

        attributes.update(extra_attributes)

    with tracer.start_as_current_span(
        name, kind=trace.SpanKind.CLIENT, attributes=attributes
    ) as span:
        try:
            yield span
        except GoogleAPICallError as error:
            span.set_status(Status(StatusCode.ERROR))
            span.record_exception(error)
            raise
        span.set_status(Status(StatusCode.OK))
