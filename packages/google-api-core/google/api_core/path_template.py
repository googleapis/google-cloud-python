# Copyright 2017 Google LLC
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

"""Work with Google API resource names and HTTP paths.

Both gRPC and REST clients use `path templates`_ to construct
`resource names`_. Use :func:`expand` to substitute values without
percent-encoding them and :func:`validate` to check whether a path
matches a template.

For HTTP requests, :func:`transcode` percent-encodes path variables.

.. _path templates: https://github.com/googleapis/googleapis/blob
    /57e2d376ac7ef48681554204a3ba78a414f2c533/google/api/http.proto#L212
.. _resource names: https://cloud.google.com/apis/design/resource_names
"""

from __future__ import unicode_literals

import copy
import functools
import re
import urllib.parse
from collections import deque

# Regular expression for extracting variable parts from a path template.
# The variables can be expressed as:
#
# - "*": a single-segment positional variable, for example: "books/*"
# - "**": a multi-segment positional variable, for example: "shelf/**/book/*"
# - "{name}": a single-segment wildcard named variable, for example
#   "books/{name}"
# - "{name=*}: same as above.
# - "{name=**}": a multi-segment wildcard named variable, for example
#   "shelf/{name=**}"
# - "{name=/path/*/**}": a multi-segment named variable with a sub-template.
_VARIABLE_RE = re.compile(
    r"""
    (  # Capture the entire variable expression
        (?P<positional>\*\*?)  # Match & capture * and ** positional variables.
        |
        # Match & capture named variables {name}
        {
            (?P<name>[^/]+?)
            # Optionally match and capture the named variable's template.
            (?:=(?P<template>.+?))?
        }
    )
    """,
    re.VERBOSE,
)

# Segment expressions used for validating paths against a template.
_SINGLE_SEGMENT_PATTERN = r"([^/]+)"
_MULTI_SEGMENT_PATTERN = r"(.+)"
_PATH_SEPARATOR_RE = re.compile(r"[/\\]")


def _contains_dot_segment(value: str) -> bool:
    """Return True if ``value`` contains a ``.`` or ``..`` path segment.

    Checks both raw and single-percent-decoded forms across ``/`` and ``\\``
    separators to catch literal dot segments, percent-encoded dot segments
    (e.g., ``%2e``, ``%2e%2e``, ``%2E%2E``), percent-encoded separators
    (e.g., ``..%2f..``, ``..%5c..``), and backslash separators (e.g., ``..\\..``).
    """
    if "." not in value and "%2e" not in value and "%2E" not in value:
        return False
    if any(seg in (".", "..") for seg in _PATH_SEPARATOR_RE.split(value)):
        return True
    if "%" in value:
        decoded = urllib.parse.unquote(value)
        if any(seg in (".", "..") for seg in _PATH_SEPARATOR_RE.split(decoded)):
            return True
    return False


def _extract_and_validate_wildcards(
    val: str, template_str: str | None, property_name: str = "property"
) -> None:
    """Extract and validate wildcard variables against path traversal.

    Ensures that values matched against single-segment wildcards ('*') are
    not '.' or '..', and values matched against multi-segment wildcards ('**')
    do not contain '.' or '..' segments (including percent-encoded dot
    segments/separators and backslash separators).

    If the value does not match the sub-template structure and contains no
    dot segments, validation is deferred to allow subsequent bindings to be
    evaluated.

    Args:
        val (str): The raw string value to validate.
        template_str (str | None): The template string of the variable (e.g.
            'projects/*/locations/*').
        property_name (str): The name of the property being validated, for use
            in error messages.

    Raises:
        ValueError: If a wildcard value contains invalid dot segments.
    """
    tmpl = template_str or "*"
    m = re.fullmatch(_generate_pattern_for_template(tmpl), val)
    if m is not None:
        groups = m.groups()
        for g in groups:
            if _contains_dot_segment(g):
                if "**" in tmpl or "/" in tmpl:
                    raise ValueError(
                        f"Value for {property_name} must not contain segments that are exactly . or .. ."
                    )
                raise ValueError(f"Invalid value {g} for {property_name}.")
    elif _contains_dot_segment(val):
        raise ValueError(
            f"Value for {property_name} must not contain segments that are exactly . or .. ."
        )


def _expand_variable_match(positional_vars, named_vars, match):
    """Expand a matched variable with its value.

    Args:
        positional_vars (list): A list of positional variables. This list will
            be modified.
        named_vars (dict): A dictionary of named variables.
        match (re.Match): A regular expression match.

    Returns:
        str: The expanded variable to replace the match.

    Raises:
        ValueError: If a positional or named variable is required by the
            template but not specified or if an unexpected template expression
            is encountered.
    """
    positional = match.group("positional")
    name = match.group("name")
    template = match.group("template")

    if name is not None:
        try:
            val = str(named_vars[name])
            _extract_and_validate_wildcards(val, template, name)
            return val
        except KeyError:
            raise ValueError(
                "Named variable '{}' not specified and needed by template "
                "`{}` at position {}".format(name, match.string, match.start())
            )
    elif positional is not None:
        try:
            val = str(positional_vars.pop(0))
            _extract_and_validate_wildcards(val, positional, "positional variable")
            return val
        except IndexError:
            raise ValueError(
                "Positional variable not specified and needed by template "
                "`{}` at position {}".format(match.string, match.start())
            )
    else:
        raise ValueError("Unknown template expression {}".format(match.group(0)))


def expand(tmpl, *args, **kwargs):
    """Expand a path template with the given variables.

    This function is used by both gRPC and REST clients. HTTP-specific
    percent-encoding is handled by :func:`transcode` before expansion.

    .. code-block:: python

        >>> expand('projects/{project}/databases/{database}',
        ...        project='my-project', database='(default)')
        'projects/my-project/databases/(default)'
        >>> expand('users/*/messages/*', 'me', '123')
        'users/me/messages/123'
        >>> expand('/v1/{name=shelves/*/books/*}', name='shelves/1/books/3')
        '/v1/shelves/1/books/3'

    Args:
        tmpl (str): The path template.
        args: The positional variables for the path.
        kwargs: The named variables for the path.

    Returns:
        str: The expanded path.

    Raises:
        ValueError: If a required variable is missing, a template expression
            is unexpected, or a wildcard matches a ``.`` or ``..`` path segment.
    """
    replacer = functools.partial(_expand_variable_match, list(args), kwargs)
    return _VARIABLE_RE.sub(replacer, tmpl)


def _replace_variable_with_pattern(match):
    """Replace a variable match with a pattern that can be used to validate it.

    Args:
        match (re.Match): A regular expression match

    Returns:
        str: A regular expression pattern that can be used to validate the
            variable in an expanded path.

    Raises:
        ValueError: If an unexpected template expression is encountered.
    """
    positional = match.group("positional")
    name = match.group("name")
    template = match.group("template")
    if name is not None:
        if not template:
            return _SINGLE_SEGMENT_PATTERN.format(name)
        elif template == "**":
            return _MULTI_SEGMENT_PATTERN.format(name)
        else:
            return _generate_pattern_for_template(template)
    elif positional == "*":
        return _SINGLE_SEGMENT_PATTERN
    elif positional == "**":
        return _MULTI_SEGMENT_PATTERN
    else:
        raise ValueError("Unknown template expression {}".format(match.group(0)))


@functools.lru_cache(maxsize=256)
def _generate_pattern_for_template(tmpl):
    """Generate a pattern that can validate a path template.

    Args:
        tmpl (str): The path template

    Returns:
        str: A regular expression pattern that can be used to validate an
            expanded path template.
    """
    parts = []
    last = 0
    for match in _VARIABLE_RE.finditer(tmpl):
        if match.start() > last:
            parts.append(re.escape(tmpl[last : match.start()]))
        parts.append(_replace_variable_with_pattern(match))
        last = match.end()
    if last < len(tmpl):
        parts.append(re.escape(tmpl[last:]))
    return "".join(parts)


def get_field(request, field, encode=False):
    """Get the value of a field from a given dictionary.

    Args:
        request (dict | Message): A dictionary or a Message object.
        field (str): The key to the request in dot notation.
        encode (bool): Whether to percent-encode the field value. If enabled,
            will encode all characters except `[-_.~/0-9a-zA-Z]` for URI path
            variable parts per
            https://github.com/googleapis/googleapis/blob/master/google/api/http.proto#L44-L312.
            Defaults to False.

    Returns:
        The value of the field.
    """
    parts = field.split(".")
    value = request

    for part in parts:
        if not isinstance(value, dict):
            value = getattr(value, part, None)
        else:
            value = value.get(part)
    if isinstance(value, dict):
        return
    if encode and value is not None:
        return urllib.parse.quote(str(value), safe="/")
    return value


def delete_field(request, field):
    """Delete the value of a field from a given dictionary.

    Args:
        request (dict | Message): A dictionary object or a Message.
        field (str): The key to the request in dot notation.
    """
    parts = deque(field.split("."))
    while len(parts) > 1:
        part = parts.popleft()
        if not isinstance(request, dict):
            if hasattr(request, part):
                request = getattr(request, part, None)
            else:
                return
        else:
            request = request.get(part)
    part = parts.popleft()
    if not isinstance(request, dict):
        if hasattr(request, part):
            request.ClearField(part)
        else:
            return
    else:
        request.pop(part, None)


def validate(tmpl, path):
    """Validate a path against the path template.

    .. code-block:: python

        >>> validate('users/*/messages/*', 'users/me/messages/123')
        True
        >>> validate('users/*/messages/*', 'users/me/drafts/123')
        False
        >>> validate('/v1/{name=shelves/*/books/*}', /v1/shelves/1/books/3)
        True
        >>> validate('/v1/{name=shelves/*/books/*}', /v1/shelves/1/tapes/3)
        False

    Args:
        tmpl (str): The path template.
        path (str): The expanded path.

    Returns:
        bool: True if the path matches.
    """
    pattern = _generate_pattern_for_template(tmpl) + "$"
    return True if re.match(pattern, path) is not None else False


def transcode(http_options, message=None, **request_kwargs):
    """Transcodes a grpc request pattern into a proper HTTP request following the rules outlined here,
    https://github.com/googleapis/googleapis/blob/master/google/api/http.proto#L44-L312

     Args:
         http_options (list(dict)): A list of dicts which consist of these keys,
             'method'    (str): The http method
             'uri'       (str): The path template
             'body'      (str): The body field name (optional)
             (This is a simplified representation of the proto option `google.api.http`)

         message (Message) : A request object (optional)
         request_kwargs (dict) : A dict representing the request object

     Returns:
         dict: The transcoded request with these keys,
             'method'        (str)   : The http method
             'uri'           (str)   : The expanded uri
             'body'          (dict | Message)  : A dict or a Message representing the body (optional)
             'query_params'  (dict | Message)  : A dict or Message mapping query parameter variables and values

     Raises:
         ValueError: If the request does not match the given template.
    """
    transcoded_value = message or request_kwargs
    bindings = []
    for http_option in http_options:
        request = {}

        # Assign path
        uri_template = http_option["uri"]
        fields = [
            (m.group("name"), m.group("template"))
            for m in _VARIABLE_RE.finditer(uri_template)
        ]
        bindings.append((uri_template, fields))

        # Keep HTTP encoding here because gRPC clients also use expand().
        path_args = {
            field: get_field(transcoded_value, field, encode=True)
            for field, _ in fields
        }
        request["uri"] = expand(uri_template, **path_args)

        if not validate(uri_template, request["uri"]) or not all(path_args.values()):
            continue

        # Remove fields used in uri path from request
        leftovers = copy.deepcopy(transcoded_value)
        for path_field, _ in fields:
            delete_field(leftovers, path_field)

        # Assign body and query params
        body = http_option.get("body")

        if body:
            if body == "*":
                request["body"] = leftovers
                if message:
                    request["query_params"] = message.__class__()
                else:
                    request["query_params"] = {}
            else:
                try:
                    if message:
                        request["body"] = getattr(leftovers, body)
                        delete_field(leftovers, body)
                    else:
                        request["body"] = leftovers.pop(body)
                except (KeyError, AttributeError):
                    continue
                request["query_params"] = leftovers
        else:
            request["query_params"] = leftovers
        request["method"] = http_option["method"]
        return request

    bindings_description = [
        '\n\tURI: "{}"\n\tRequired request fields:\n\t\t{}'.format(
            uri,
            "\n\t\t".join(
                [
                    'field: "{}", pattern: "{}"'.format(n, p if p else "*")
                    for n, p in fields
                ]
            ),
        )
        for uri, fields in bindings
    ]

    raise ValueError(
        "Invalid request."
        "\nSome of the fields of the request message are either not initialized or "
        "initialized with an invalid value."
        "\nPlease make sure your request matches at least one accepted HTTP binding."
        "\nTo match a binding the request message must have all the required fields "
        "initialized with values matching their patterns as listed below:{}".format(
            "\n".join(bindings_description)
        )
    )
