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
from typing import Any, Callable, Optional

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


def _include_query_parameters() -> bool:
    """Return True if query parameters should be added to spans.

    ``SQLALCHEMY_SPANNER_TRACE_HIDE_QUERY_PARAMETERS`` set to any non-empty value
    always wins. Otherwise ``SQLALCHEMY_SPANNER_TRACE_INCLUDE_QUERY_PARAMETERS``
    must be ``true`` or ``1`` (case-insensitive, surrounding spaces ignored).

    Example:
        ``INCLUDE=" TRUE "`` returns ``True``; ``INCLUDE="true", HIDE="false"``
        returns ``False``.
    """
    if os.environ.get(HIDE_QUERY_PARAMETERS_ENV):
        return False
    value = os.environ.get(INCLUDE_QUERY_PARAMETERS_ENV, "")
    return value.strip().lower() in ("true", "1")


def _truncate(text: str) -> str:
    """Shorten ``text`` to ``MAX_PARAM_CHARS`` characters.

    Longer text keeps its first ``MAX_PARAM_CHARS`` characters, followed by the
    number of characters that were removed.

    Example:
        ``_truncate("x" * 1000)`` -> ``"xxx...x... (700 more characters)"``
        (300 ``x`` characters before the suffix).
    """
    if len(text) <= MAX_PARAM_CHARS:
        return text
    extra = len(text) - MAX_PARAM_CHARS
    return f"{text[:MAX_PARAM_CHARS]}... ({extra} more characters)"


def _value_to_text(value: Any, to_text: Callable[[Any], str]) -> str:
    """Convert one parameter value to truncated text.

    Large ``str`` and ``bytes`` values are sliced to their first
    ``MAX_PARAM_CHARS`` characters or bytes before they are converted, so a
    multi-megabyte value does not produce a multi-megabyte temporary string.

    Example:
        ``_value_to_text("x" * 1000, repr)`` ->
        ``"'xxx...x'... (700 more characters)"`` (300 ``x`` characters).
    """
    if isinstance(value, (str, bytes)) and len(value) > MAX_PARAM_CHARS:
        unit = "bytes" if isinstance(value, bytes) else "characters"
        extra = len(value) - MAX_PARAM_CHARS
        return f"{to_text(value[:MAX_PARAM_CHARS])}... ({extra} more {unit})"
    return _truncate(to_text(value))


def _format_values(values: Any, to_text: Callable[[Any], str]) -> Optional[list[str]]:
    """Format a sequence or mapping of parameter values as a list of strings.

    Each value is converted with ``to_text`` and truncated. Mapping entries are
    formatted as ``name=value``, where only the value is truncated. At most
    ``MAX_PARAMS`` values are formatted,
    followed by a ``... N more`` entry. Returns ``None`` for any other type, so
    nothing is recorded and iterators are not consumed.

    Example:
        ``_format_values(("u1", None), str)`` -> ``["u1", "None"]``
        ``_format_values({"id": "u1"}, str)`` -> ``["id=u1"]``
    """
    if isinstance(values, collections.abc.Mapping):
        items = values.items()

        def format_item(item):
            return f"{item[0]}={_value_to_text(item[1], to_text)}"

    elif isinstance(values, (list, tuple)):
        items = values

        def format_item(item):
            return _value_to_text(item, to_text)

    else:
        return None
    parts = [format_item(item) for item in itertools.islice(items, MAX_PARAMS)]
    if len(values) > MAX_PARAMS:
        parts.append(f"... {len(values) - MAX_PARAMS} more")
    return parts


def _format_row(row: Any) -> str:
    """Format one ``executemany`` row as a single string.

    Values are converted with ``repr`` and limited like ``_format_values``. A row
    that is not a sequence or mapping is converted with ``str`` and truncated.

    Example:
        ``_format_row(("u1", None))`` -> ``"('u1', None)"``
        ``_format_row({"id": "u1"})`` -> ``"(id='u1')"``
    """
    parts = _format_values(row, repr)
    if parts is None:
        return _truncate(str(row))
    return "(" + ", ".join(parts) + ")"


def _format_query_parameters(params: Any, executemany: bool) -> Optional[list[str]]:
    """Format query parameters for the ``db.params`` span attribute.

    For ``executemany``, at most ``MAX_ROWS`` rows are formatted with
    ``_format_row``, followed by a ``... N more`` entry. Returns ``None`` if the
    parameters cannot be formatted.

    Example:
        ``_format_query_parameters(("u1",), False)`` -> ``["u1"]``
        ``_format_query_parameters([("u1",), ("u2",)], True)`` ->
        ``["('u1')", "('u2')"]``
    """
    if not executemany:
        return _format_values(params, str)
    if not isinstance(params, (list, tuple)):
        return None
    rows = [_format_row(row) for row in params[:MAX_ROWS]]
    if len(params) > MAX_ROWS:
        rows.append(f"... {len(params) - MAX_ROWS} more")
    return rows


def record_query_parameters(
    span: Any,
    parameters: Any,
    executemany: bool = False,
    context: Any = None,
) -> None:
    """Add the query parameters to ``span`` as the ``db.params`` attribute.

    Nothing is added when the span is not recording, when the engine was
    created with ``hide_parameters=True``, or unless
    ``SQLALCHEMY_SPANNER_TRACE_INCLUDE_QUERY_PARAMETERS`` is enabled (see
    ``_include_query_parameters``). Errors while formatting the parameters are
    ignored, so tracing never makes a query fail.

    Example:
        With ``SQLALCHEMY_SPANNER_TRACE_INCLUDE_QUERY_PARAMETERS=true``,
        ``record_query_parameters(span, ("u1", 5))`` sets ``db.params`` to
        ``["u1", "5"]``.
    """
    try:
        if span is None or not span.is_recording():
            return
        engine = getattr(context, "engine", None)
        if engine is not None and engine.hide_parameters:
            return
        if not _include_query_parameters():
            return
        formatted = _format_query_parameters(parameters, executemany)
        if formatted is not None:
            span.set_attribute("db.params", formatted)
    except Exception:
        pass


@contextmanager
def trace_call(name, extra_attributes=None):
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
