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
import itertools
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
MAX_ROWS = 10


def _include_query_parameters():
    if os.environ.get(HIDE_QUERY_PARAMETERS_ENV):
        return False
    value = os.environ.get(INCLUDE_QUERY_PARAMETERS_ENV, "")
    return value.strip().lower() in ("true", "1")


def _truncate(text):
    if len(text) <= MAX_PARAM_CHARS:
        return text
    extra = len(text) - MAX_PARAM_CHARS
    return f"{text[:MAX_PARAM_CHARS]}... ({extra} more characters)"


def _format_values(values, to_text):
    if isinstance(values, collections.abc.Mapping):
        items = values.items()

        def format_item(item):
            return _truncate(f"{item[0]}={to_text(item[1])}")

    elif isinstance(values, (list, tuple)):
        items = values

        def format_item(item):
            return _truncate(to_text(item))

    else:
        return None
    parts = [format_item(item) for item in itertools.islice(items, MAX_PARAMS)]
    if len(values) > MAX_PARAMS:
        parts.append(f"... {len(values) - MAX_PARAMS} more")
    return parts


def _format_row(row):
    parts = _format_values(row, repr)
    if parts is None:
        return _truncate(str(row))
    return "(" + ", ".join(parts) + ")"


def _format_query_parameters(params, executemany):
    if not executemany:
        return _format_values(params, str)
    if not isinstance(params, (list, tuple)):
        return None
    rows = [_format_row(row) for row in params[:MAX_ROWS]]
    if len(params) > MAX_ROWS:
        rows.append(f"... {len(params) - MAX_ROWS} more")
    return rows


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
                try:
                    formatted = _format_query_parameters(params, executemany)
                except Exception:
                    formatted = None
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
