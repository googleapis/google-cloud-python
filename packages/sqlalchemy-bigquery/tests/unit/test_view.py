# Copyright (c) 2021 The sqlalchemy-bigquery Authors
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


from unittest import mock

import pytest
from sqlalchemy.exc import NoSuchTableError


def test_view_definition(faux_conn):
    cursor = faux_conn.connection.cursor()
    cursor.execute("create view foo as select 1")

    # pass the connection:
    assert faux_conn.dialect.get_view_definition(faux_conn, "foo") == "select 1"

    # pass the engine:
    assert faux_conn.dialect.get_view_definition(faux_conn.engine, "foo") == "select 1"

    # remove dataset id from dialect:
    faux_conn.dialect.dataset_id = None
    assert (
        faux_conn.dialect.get_view_definition(faux_conn, "mydataset.foo") == "select 1"
    )


@pytest.mark.parametrize(
    "view_name,schema,expected_ref",
    [
        pytest.param(
            "foo",
            "other_dataset",
            "myproject.other_dataset.foo",
            id="dataset_schema",
        ),
        pytest.param(
            "foo",
            "other_proj.other_dataset",
            "other_proj.other_dataset.foo",
            id="project_and_dataset_schema",
        ),
        pytest.param(
            "other_dataset.foo",
            None,
            "myproject.other_dataset.foo",
            id="qualified_view_name_with_default_dataset",
        ),
    ],
)
def test_view_definition_resolves_schema_and_project(
    faux_conn, view_name, schema, expected_ref
):
    cursor = faux_conn.connection.cursor()
    cursor.execute("create view foo as select 1")
    client = faux_conn.connection._client

    with mock.patch.object(client, "get_table", wraps=client.get_table) as get_table:
        result = faux_conn.dialect.get_view_definition(
            faux_conn, view_name, schema=schema
        )

    assert result == "select 1"
    assert str(get_table.call_args.args[0]) == expected_ref


def test_view_definition_missing_view_raises_no_such_table_error(faux_conn):
    with pytest.raises(NoSuchTableError):
        faux_conn.dialect.get_view_definition(
            faux_conn, "missing_view", schema="other_dataset"
        )
