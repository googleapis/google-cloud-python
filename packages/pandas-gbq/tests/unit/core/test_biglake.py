# Copyright (c) 2017 pandas-gbq Authors All rights reserved.
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file.

import collections
from unittest import mock

import google.cloud.bigquery
import pytest

from pandas_gbq.core import biglake, resource_references


def test_get_table_metadata(mock_bigquery_client):
    reference = resource_references.BigLakeTableId(
        "my-project", "my-catalog", ("my-schema",), "my-table"
    )
    schema = [
        google.cloud.bigquery.SchemaField("col1", "STRING"),
    ]
    job_mock = mock.create_autospec(google.cloud.bigquery.QueryJob)
    job_mock.schema = schema
    mock_bigquery_client.query.return_value = job_mock
    Row = collections.namedtuple("Row", ["total_rows"])
    mock_bigquery_client.query_and_wait.return_value = [Row(total_rows=123)]

    metadata = biglake.get_table_metadata(
        reference=reference, bqclient=mock_bigquery_client
    )

    assert metadata.schema == schema
    assert metadata.num_rows == 123
    mock_bigquery_client.query.assert_called_once()
    mock_bigquery_client.query_and_wait.assert_called_once()


def test_get_table_metadata_no_schema(mock_bigquery_client):
    reference = resource_references.BigLakeTableId(
        "my-project", "my-catalog", ("my-schema",), "my-table"
    )
    job_mock = mock.create_autospec(google.cloud.bigquery.QueryJob)
    job_mock.schema = None
    mock_bigquery_client.query.return_value = job_mock
    Row = collections.namedtuple("Row", ["total_rows"])
    mock_bigquery_client.query_and_wait.return_value = [Row(total_rows=456)]

    metadata = biglake.get_table_metadata(
        reference=reference, bqclient=mock_bigquery_client
    )

    assert metadata.schema == []
    assert metadata.num_rows == 456
    mock_bigquery_client.query.assert_called_once()
    mock_bigquery_client.query_and_wait.assert_called_once()


@pytest.mark.parametrize(
    "num_result_rows",
    [
        pytest.param(0, id="empty-result"),
        pytest.param(2, id="multiple-rows"),
    ],
)
def test_get_table_metadata_unexpected_count_rows(
    mock_bigquery_client, num_result_rows
):
    reference = resource_references.BigLakeTableId(
        "my-project", "my-catalog", ("my-schema",), "my-table"
    )
    job_mock = mock.create_autospec(google.cloud.bigquery.QueryJob)
    job_mock.schema = [google.cloud.bigquery.SchemaField("col1", "STRING")]
    mock_bigquery_client.query.return_value = job_mock
    mock_bigquery_client.query_and_wait.return_value = [
        mock.Mock(total_rows=i) for i in range(num_result_rows)
    ]

    with pytest.raises(RuntimeError, match=f"expected 1 row, got {num_result_rows}"):
        biglake.get_table_metadata(reference=reference, bqclient=mock_bigquery_client)
