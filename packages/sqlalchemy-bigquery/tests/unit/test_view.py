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
import sqlalchemy
from sqlalchemy.exc import NoSuchTableError

from . import fauxdbi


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


@pytest.mark.parametrize(
    "url,client_project,expected_ref",
    [
        pytest.param(
            "bigquery:///mydataset?user_supplied_client=true",
            "client-project",
            "client-project.mydataset.foo",
            id="falls_back_to_client_project",
        ),
        pytest.param(
            "bigquery://data-project/mydataset?user_supplied_client=true",
            "billing-project",
            "data-project.mydataset.foo",
            id="prefers_url_project_over_client_project",
        ),
    ],
)
def test_view_definition_user_supplied_client_project_resolution(
    faux_conn, url, client_project, expected_ref
):
    faux_conn.connection.cursor().execute("create view foo as select 1")
    custom_client = fauxdbi.FauxClient(project_id=client_project)
    engine = sqlalchemy.create_engine(url, connect_args={"client": custom_client})

    with (
        engine.connect() as conn,
        mock.patch.object(
            custom_client, "get_table", wraps=custom_client.get_table
        ) as get_table,
    ):
        result = engine.dialect.get_view_definition(conn, "foo")

    assert result == "select 1"
    assert str(get_table.call_args.args[0]) == expected_ref


def test_view_definition_without_default_dataset_raises_locally(faux_conn):
    faux_conn.dialect.dataset_id = None
    client = faux_conn.connection._client

    with (
        mock.patch.object(client, "get_table", wraps=client.get_table) as get_table,
        pytest.raises(ValueError, match="Could not determine dataset_id"),
    ):
        faux_conn.dialect.get_view_definition(faux_conn, "foo")

    get_table.assert_not_called()


def test_view_definition_without_project_raises_locally(faux_conn):
    custom_client = fauxdbi.FauxClient()
    # FauxClient.__init__ replaces None with "authproj".
    custom_client.project = None
    engine = sqlalchemy.create_engine(
        "bigquery:///mydataset?user_supplied_client=true",
        connect_args={"client": custom_client},
    )

    with (
        engine.connect() as conn,
        mock.patch.object(
            custom_client, "get_table", wraps=custom_client.get_table
        ) as get_table,
        pytest.raises(ValueError, match="Could not determine project_id"),
    ):
        engine.dialect.get_view_definition(conn, "foo")

    get_table.assert_not_called()
