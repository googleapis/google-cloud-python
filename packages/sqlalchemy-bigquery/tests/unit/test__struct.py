# Copyright (c) 2017 The sqlalchemy-bigquery Authors
#
# Permission is hereby granted, free of charge, to any person obtaining a copy of
# this software and associated documentation files (the "Software"), to deal in
# the Software without restriction, including without limitation the rights to
# use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
# the Software, and to permit persons to whom the Software is furnished to do so,
# subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
# FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
# COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
# IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
# CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

import datetime

import pytest
import sqlalchemy
import sqlalchemy.exc
from sqlalchemy.schema import CreateTable

import sqlalchemy_bigquery
from sqlalchemy_bigquery import STRUCT


def _test_struct():
    from sqlalchemy_bigquery import STRUCT

    return STRUCT(
        name=sqlalchemy.String,
        children=sqlalchemy.ARRAY(
            STRUCT(name=sqlalchemy.String, bdate=sqlalchemy.DATE)
        ),
    )


def test_struct_colspec():
    assert _test_struct().get_col_spec() == (
        "STRUCT<`name` STRING, `children` ARRAY<STRUCT<`name` STRING, `bdate` DATE>>>"
    )


def test_struct_repr():
    assert repr(_test_struct()) == (
        "STRUCT(name=String(), children=ARRAY(STRUCT(name=String(), bdate=DATE())))"
    )


def test_bind_processor():
    assert _test_struct().bind_processor(None) is dict


def _col():
    return sqlalchemy.Table(
        "t",
        sqlalchemy.MetaData(),
        sqlalchemy.Column("person", _test_struct()),
    ).c.person


@pytest.mark.parametrize(
    "expr,sql",
    [
        (_col()["name"], "`t`.`person`.`name`"),
        (_col()["Name"], "`t`.`person`.`Name`"),
        (_col().NAME, "`t`.`person`.`NAME`"),
        (_col().children, "`t`.`person`.`children`"),
        (
            # SQLAlchemy doesn't add the label in this case for some reason.
            # TODO: why?
            # https://github.com/googleapis/python-bigquery-sqlalchemy/issues/336
            _col().children[0].label("anon_1"),
            "(`t`.`person`.`children`)[OFFSET(%(param_1:INT64)s)]",
        ),
        (
            _col().children[0]["bdate"],
            "((`t`.`person`.`children`)[OFFSET(%(param_1:INT64)s)]).`bdate`",
        ),
        (
            _col().children[0].bdate,
            "((`t`.`person`.`children`)[OFFSET(%(param_1:INT64)s)]).`bdate`",
        ),
    ],
)
def test_struct_traversal_project(faux_conn, expr, sql):
    sql = f"SELECT {sql} AS `anon_1` \nFROM `t`"
    assert str(sqlalchemy.select(expr).compile(faux_conn.engine)) == sql


@pytest.mark.parametrize(
    "expr,sql",
    [
        (
            _col()["name"] == "bob",
            "`t`.`person`.`name` = %(param_1:STRING)s",
        ),
        (
            _col()["Name"] == "bob",
            "`t`.`person`.`Name` = %(param_1:STRING)s",
        ),
        (
            _col()["NAME"] == "bob",
            "`t`.`person`.`NAME` = %(param_1:STRING)s",
        ),
        (
            _col().children[0] == dict(name="foo", bdate=datetime.date(2020, 1, 1)),
            "(`t`.`person`.`children`)[OFFSET(%(param_1:INT64)s)]"
            " = %(param_2:STRUCT<name STRING, bdate DATE>)s",
        ),
        (
            _col().children[0] == dict(name="foo", bdate=datetime.date(2020, 1, 1)),
            "(`t`.`person`.`children`)[OFFSET(%(param_1:INT64)s)]"
            " = %(param_2:STRUCT<name STRING, bdate DATE>)s",
        ),
        (
            _col().children[0]["bdate"] == datetime.date(2021, 8, 30),
            "((`t`.`person`.`children`)[OFFSET(%(param_1:INT64)s)]).`bdate`"
            " = %(param_2:DATE)s",
        ),
        (
            _col().children[0].bdate == datetime.date(2021, 8, 30),
            "((`t`.`person`.`children`)[OFFSET(%(param_1:INT64)s)]).`bdate`"
            " = %(param_2:DATE)s",
        ),
    ],
)
def test_struct_traversal_filter(faux_conn, expr, sql, param=1):
    want = f"SELECT `t`.`person` \nFROM `t`, `t` \nWHERE {sql}"
    got = str(sqlalchemy.select(_col()).where(expr).compile(faux_conn.engine))
    assert got == want


def test_struct_insert_type_info(faux_conn, metadata):
    t = sqlalchemy.Table("t", metadata, sqlalchemy.Column("person", _test_struct()))
    got = str(
        t.insert()
        .values(
            person=dict(
                name="bob",
                children=[dict(name="billy", bdate=datetime.date(2020, 1, 1))],
            )
        )
        .compile(faux_conn.engine)
    )

    assert got == (
        "INSERT INTO `t` (`person`) VALUES (%(person:"
        "STRUCT<name STRING, children ARRAY<STRUCT<name STRING, bdate DATE>>>"
        ")s)"
    )


def test_struct_non_string_field_access(faux_conn):
    with pytest.raises(
        TypeError,
        match="STRUCT fields can only be accessed with strings field names, not 42",
    ):
        _col()[42]


def test_struct_bad_name(faux_conn):
    with pytest.raises(KeyError, match="42"):
        _col()["42"]


def test_struct_compiler_rejects_invalid_direct_json_getitem_op(faux_conn):
    from sqlalchemy.sql import operators
    from sqlalchemy.sql.elements import BinaryExpression

    col = _col()
    bad_field_expr = BinaryExpression(
        col, sqlalchemy.bindparam("field", "not_a_field"), operators.json_getitem_op
    )
    with pytest.raises(
        sqlalchemy.exc.CompileError,
        match="Invalid STRUCT field name: 'not_a_field'",
    ):
        sqlalchemy.select(bad_field_expr).compile(faux_conn.engine)

    non_str_expr = BinaryExpression(
        col, sqlalchemy.bindparam("field", 123), operators.json_getitem_op
    )
    with pytest.raises(
        sqlalchemy.exc.CompileError,
        match="Invalid STRUCT field name: 123",
    ):
        sqlalchemy.select(non_str_expr).compile(faux_conn.engine)


def test_struct_type_decorator_and_identifier_escaping(faux_conn):
    from sqlalchemy.sql import operators
    from sqlalchemy.sql.elements import BinaryExpression

    from sqlalchemy_bigquery import STRUCT

    class WrappedStruct(sqlalchemy.types.TypeDecorator):
        impl = STRUCT(("a`b\\c%d", sqlalchemy.String))
        cache_ok = True

    t = sqlalchemy.Table(
        "t",
        sqlalchemy.MetaData(),
        sqlalchemy.Column("s", WrappedStruct()),
    )

    expr = BinaryExpression(
        t.c.s, sqlalchemy.bindparam("field", "a`b\\c%d"), operators.json_getitem_op
    )
    got = str(sqlalchemy.select(expr).compile(faux_conn.engine))
    assert got == "SELECT `t`.`s`.`a\\`b\\\\c%%d` AS `anon_1` \nFROM `t`"


def test_struct_ddl_quotes_and_escapes_field_names():
    dialect = sqlalchemy_bigquery.BigQueryDialect(paramstyle="pyformat")
    nested = STRUCT(
        ("first name", sqlalchemy.String),
        ("a INT64> NOT NULL #", sqlalchemy.String),
        ("a`b\\c%d", sqlalchemy.String),
        (
            "nested struct",
            STRUCT(("inner field", sqlalchemy.Integer)),
        ),
        (
            "item list",
            sqlalchemy.ARRAY(STRUCT(("item name", sqlalchemy.String))),
        ),
    )
    table = sqlalchemy.Table("t", sqlalchemy.MetaData(), sqlalchemy.Column("s", nested))

    ddl = str(CreateTable(table).compile(dialect=dialect)).strip()

    assert ddl == (
        "CREATE TABLE `t` (\n"
        "\t`s` STRUCT<"
        "`first name` STRING, "
        "`a INT64> NOT NULL #` STRING, "
        "`a\\`b\\\\c%%d` STRING, "
        "`nested struct` STRUCT<`inner field` INT64>, "
        "`item list` ARRAY<STRUCT<`item name` STRING>>>\n"
        ")"
    )


def test_struct_cast_quotes_field_names():
    dialect = sqlalchemy_bigquery.BigQueryDialect(paramstyle="pyformat")
    struct_type = STRUCT(("first name", sqlalchemy.String))
    stmt = sqlalchemy.select(
        sqlalchemy.cast(sqlalchemy.literal_column("x"), struct_type)
    )

    compiled = str(stmt.compile(dialect=dialect))

    assert compiled == "SELECT CAST(x AS STRUCT<`first name` STRING>) AS `x`"


def test_struct_ddl_rejects_control_characters_in_field_name():
    dialect = sqlalchemy_bigquery.BigQueryDialect(paramstyle="pyformat")
    table = sqlalchemy.Table(
        "t",
        sqlalchemy.MetaData(),
        sqlalchemy.Column("s", STRUCT(("bad\nfield", sqlalchemy.String))),
    )

    with pytest.raises(
        sqlalchemy.exc.CompileError,
        match="Identifier cannot contain control characters",
    ):
        CreateTable(table).compile(dialect=dialect)


def test_struct_type_decorator_ddl_quotes_field_names():
    class WrappedStruct(sqlalchemy.types.TypeDecorator):
        impl = STRUCT(("first name", sqlalchemy.String))
        cache_ok = True

    dialect = sqlalchemy_bigquery.BigQueryDialect(paramstyle="pyformat")
    table = sqlalchemy.Table(
        "t",
        sqlalchemy.MetaData(),
        sqlalchemy.Column("s", WrappedStruct()),
    )

    ddl = str(CreateTable(table).compile(dialect=dialect)).strip()

    assert ddl == "CREATE TABLE `t` (\n\t`s` STRUCT<`first name` STRING>\n)"


def test_nested_struct_bindparam_omits_backticks():
    dialect = sqlalchemy_bigquery.BigQueryDialect(paramstyle="pyformat")
    table = sqlalchemy.Table(
        "t",
        sqlalchemy.MetaData(),
        sqlalchemy.Column(
            "outer",
            STRUCT(("inner", STRUCT(("name", sqlalchemy.String)))),
        ),
    )
    stmt = table.insert().values(outer={"inner": {"name": "alice"}})

    compiled = str(stmt.compile(dialect=dialect))

    assert compiled == (
        "INSERT INTO `t` (`outer`) VALUES (%(outer:STRUCT<inner STRUCT<name STRING>>)s)"
    )


@pytest.mark.parametrize(
    "bad_field",
    [
        "first name",
        "x STRING>)s OR 1=1 -- ",
        "a>b",
        "a\n",
        "",
    ],
)
def test_struct_bindparam_rejects_unsafe_field_names(bad_field):
    dialect = sqlalchemy_bigquery.BigQueryDialect(paramstyle="pyformat")
    table = sqlalchemy.Table(
        "t",
        sqlalchemy.MetaData(),
        sqlalchemy.Column("s", STRUCT((bad_field, sqlalchemy.String))),
    )
    stmt = sqlalchemy.select(table).where(table.c.s == {bad_field: "v"})

    with pytest.raises(
        sqlalchemy.exc.CompileError,
        match="Invalid STRUCT field name for query parameter",
    ):
        stmt.compile(dialect=dialect)


def test_nested_array_struct_bindparam_rejects_unsafe_field_name():
    dialect = sqlalchemy_bigquery.BigQueryDialect(paramstyle="pyformat")
    bad_field = "x STRING>)s OR 1=1 -- "
    table = sqlalchemy.Table(
        "t",
        sqlalchemy.MetaData(),
        sqlalchemy.Column(
            "items",
            sqlalchemy.ARRAY(STRUCT((bad_field, sqlalchemy.String))),
        ),
    )
    stmt = table.insert().values(items=[{bad_field: "v"}])

    with pytest.raises(
        sqlalchemy.exc.CompileError,
        match="Invalid STRUCT field name for query parameter",
    ):
        stmt.compile(dialect=dialect)


def test_nested_struct_bindparam_rejects_unsafe_field_name():
    dialect = sqlalchemy_bigquery.BigQueryDialect(paramstyle="pyformat")
    bad_field = "x STRING>)s OR 1=1 -- "
    table = sqlalchemy.Table(
        "t",
        sqlalchemy.MetaData(),
        sqlalchemy.Column(
            "outer",
            STRUCT(("inner", STRUCT((bad_field, sqlalchemy.String)))),
        ),
    )
    stmt = table.insert().values(outer={"inner": {bad_field: "v"}})

    with pytest.raises(
        sqlalchemy.exc.CompileError,
        match="Invalid STRUCT field name for query parameter",
    ):
        stmt.compile(dialect=dialect)


def test_struct_type_decorator_bindparam_rejects_unsafe_field_name():
    class WrappedStruct(sqlalchemy.types.TypeDecorator):
        impl = STRUCT(("first name", sqlalchemy.String))
        cache_ok = True

    dialect = sqlalchemy_bigquery.BigQueryDialect(paramstyle="pyformat")
    table = sqlalchemy.Table(
        "t",
        sqlalchemy.MetaData(),
        sqlalchemy.Column("s", WrappedStruct()),
    )
    stmt = sqlalchemy.select(table).where(table.c.s == {"first name": "v"})

    with pytest.raises(
        sqlalchemy.exc.CompileError,
        match="Invalid STRUCT field name for query parameter",
    ):
        stmt.compile(dialect=dialect)


def test_custom_user_defined_type_ignores_internal_bindparam_flag():
    class StrictCustomType(sqlalchemy.types.UserDefinedType):
        def get_col_spec(self) -> str:
            return "STRING"

    dialect = sqlalchemy_bigquery.BigQueryDialect(paramstyle="pyformat")
    table = sqlalchemy.Table(
        "t",
        sqlalchemy.MetaData(),
        sqlalchemy.Column("c", StrictCustomType()),
    )
    stmt = sqlalchemy.select(table).where(table.c.c == "hello")

    compiled = str(stmt.compile(dialect=dialect))

    assert compiled == "SELECT `t`.`c` \nFROM `t` \nWHERE `t`.`c` = %(c_1:STRING)s"
