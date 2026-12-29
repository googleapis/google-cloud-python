# Copyright (c) 2026 pandas-gbq Authors All rights reserved.
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file.

import pytest

from pandas_gbq.core import resource_references


@pytest.mark.parametrize(
    ["table_id", "expected"],
    [
        (
            "my-project.my_dataset.my_table",
            resource_references.BigQueryTableId(
                project_id="my-project",
                dataset_id="my_dataset",
                table_id="my_table",
            ),
        ),
        (
            "google.com:my-project.my_dataset.my_table",
            resource_references.BigQueryTableId(
                project_id="google.com:my-project",
                dataset_id="my_dataset",
                table_id="my_table",
            ),
        ),
        (
            "my-project.my_catalog.my_table",
            resource_references.BigQueryTableId(
                project_id="my-project",
                dataset_id="my_catalog",
                table_id="my_table",
            ),
        ),
        (
            "my-project.my_catalog.my_namespace.my_table",
            resource_references.BigLakeTableId(
                project="my-project",
                catalog="my_catalog",
                namespace=("my_namespace",),
                table="my_table",
            ),
        ),
        (
            "my-project.my_catalog.my_namespace1.my_namespace2.my_table",
            resource_references.BigLakeTableId(
                project="my-project",
                catalog="my_catalog",
                namespace=("my_namespace1", "my_namespace2"),
                table="my_table",
            ),
        ),
        (
            "google.com:my-project.my_catalog.my_namespace.my_table",
            resource_references.BigLakeTableId(
                project="google.com:my-project",
                catalog="my_catalog",
                namespace=("my_namespace",),
                table="my_table",
            ),
        ),
    ],
)
def test_parse_table_id_valid(table_id, expected):
    result = resource_references.parse_table_id(table_id)
    assert result == expected


@pytest.mark.parametrize("table", ["my table", "my\N{IDEOGRAPHIC SPACE}table"])
def test_parse_table_id_bigquery_space_separators(table):
    assert resource_references.parse_table_id(
        f"my-project.my_dataset.{table}"
    ) == resource_references.BigQueryTableId("my-project", "my_dataset", table)


@pytest.mark.parametrize(
    "table_id",
    [
        pytest.param("my-project", id="project_only"),
        pytest.param("my-project.my_dataset", id="project_and_dataset_only"),
        pytest.param(".my_dataset.my_table", id="leading_dot"),
        pytest.param("my-project.my_dataset.", id="trailing_dot"),
        pytest.param("my-project..my_table", id="empty_inner_part"),
        # A backtick would close the identifier quoting in the generated SQL and
        # let the rest of the string run as SQL, so it must be rejected here.
        pytest.param(
            "my-project.my_dataset.my_table` ORDER BY (SELECT 1) -- ",
            id="backtick_order_by_injection",
        ),
        pytest.param(
            "my-project.my_catalog.my_namespace.evil` UNION ALL SELECT 1 -- ",
            id="backtick_union_injection",
        ),
        pytest.param("my-project.my_dataset.`", id="backtick_only_table"),
        pytest.param("my-project.my_dataset.my_table\\", id="trailing_backslash"),
        pytest.param("my-project.my_dataset.my_table\n", id="trailing_newline"),
        pytest.param("my-project.my_dataset.my\ttable", id="embedded_tab"),
        pytest.param("my-project.my_dataset.a b\tc", id="tab_after_space"),
        pytest.param("my-project.my_dataset.my\u2028table", id="line_separator"),
        pytest.param("my-project.my dataset.my_table", id="dataset_space"),
        pytest.param("my-project.catalog.namespace.my table", id="biglake_space"),
        pytest.param("my-project.my_dataset.my_table/extra", id="forward_slash"),
        pytest.param("my-project.my_dataset.my_table?foo=bar", id="question_mark"),
        pytest.param("my-project.my_dataset.my_table#frag", id="hash_fragment"),
        pytest.param("my-project.my_dataset.my_table\x00", id="null_byte"),
    ],
)
def test_parse_table_id_invalid(table_id):
    with pytest.raises(ValueError):
        resource_references.parse_table_id(table_id)
