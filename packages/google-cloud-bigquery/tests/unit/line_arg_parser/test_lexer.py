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

IPython = pytest.importorskip("IPython")


@pytest.fixture(scope="session")
def lexer_class():
    from google.cloud.bigquery.magics.line_arg_parser.lexer import Lexer

    return Lexer


@pytest.fixture(scope="session")
def token_cls():
    from google.cloud.bigquery.magics.line_arg_parser.lexer import Token

    return Token


@pytest.fixture(scope="session")
def token_type():
    from google.cloud.bigquery.magics.line_arg_parser import TokenType

    return TokenType


def test_empy_input(lexer_class, token_cls, token_type):
    lexer = lexer_class("")

    tokens = list(lexer)

    assert tokens == [token_cls(token_type.EOL, lexeme="", pos=0)]


@pytest.mark.parametrize(
    "raw_string",
    [
        r"'it\'s'",
        r'"say \"hi\""',
        r"'a\\b'",
        r"'trailing\\'",
        r'"trailing\\"',
    ],
)
def test_py_string_tokenizes_escaped_characters(
    lexer_class, token_cls, token_type, raw_string
):
    lexer = lexer_class(f"--params {{'k': {raw_string}}}")

    tokens = list(lexer)

    assert token_cls(token_type.PY_STRING, lexeme=raw_string, pos=15) in tokens


@pytest.mark.parametrize(
    "bad_string,expected_quote_token,expected_quote",
    [
        (r"'unterminated\'", "SQUOTE", "'"),
        (r'"unterminated\"', "DQUOTE", '"'),
    ],
)
def test_py_string_does_not_match_unterminated_escaped_quote(
    lexer_class, token_cls, token_type, bad_string, expected_quote_token, expected_quote
):
    lexer = lexer_class(f"--params {{'k': {bad_string}}}")

    tokens = list(lexer)

    assert (
        token_cls(
            getattr(token_type, expected_quote_token), lexeme=expected_quote, pos=15
        )
        in tokens
    )
