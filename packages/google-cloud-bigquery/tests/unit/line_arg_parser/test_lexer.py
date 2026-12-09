# Copyright 2020 Google LLC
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

import pytest

pytest.importorskip("IPython")

from google.cloud.bigquery.magics.line_arg_parser import TokenType  # noqa: E402
from google.cloud.bigquery.magics.line_arg_parser.lexer import (  # noqa: E402
    Lexer,
    Token,
)


def test_empy_input():
    lexer = Lexer("")

    tokens = list(lexer)

    assert tokens == [Token(TokenType.EOL, lexeme="", pos=0)]


@pytest.mark.parametrize(
    "raw_string",
    [
        pytest.param(r"'it\'s'", id="escaped_single_quote"),
        pytest.param(r'"say \"hi\""', id="escaped_double_quote"),
        pytest.param(r"'a\\b'", id="escaped_backslash"),
        pytest.param(r"'trailing\\'", id="trailing_backslash_single_quoted"),
        pytest.param(r'"trailing\\"', id="trailing_backslash_double_quoted"),
    ],
)
def test_py_string_tokenizes_escaped_characters(raw_string):
    lexer = Lexer(f"--params {{'k': {raw_string}}}")

    tokens = list(lexer)

    assert Token(TokenType.PY_STRING, lexeme=raw_string, pos=15) in tokens


@pytest.mark.parametrize(
    "bad_string,expected_quote_token,expected_quote",
    [
        pytest.param(r"'unterminated\'", TokenType.SQUOTE, "'", id="single_quoted"),
        pytest.param(r'"unterminated\"', TokenType.DQUOTE, '"', id="double_quoted"),
    ],
)
def test_py_string_does_not_match_unterminated_escaped_quote(
    bad_string, expected_quote_token, expected_quote
):
    lexer = Lexer(f"--params {{'k': {bad_string}}}")

    tokens = list(lexer)

    assert Token(expected_quote_token, lexeme=expected_quote, pos=15) in tokens
