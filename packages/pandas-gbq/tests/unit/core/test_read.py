# Copyright (c) 2026 pandas-gbq Authors All rights reserved.
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file.

import datetime

import db_dtypes
import pandas
import pandas.api.types

from pandas_gbq.core import read


def _date_frame():
    return pandas.DataFrame(
        {
            "d": pandas.Series(
                [datetime.date(2020, 1, 2), datetime.date(2021, 3, 4)], dtype="object"
            ),
            "e": pandas.Series(
                [datetime.date(2020, 1, 2), datetime.date(2021, 3, 4)], dtype="object"
            ),
        }
    )


SCHEMA = [
    {"name": "d", "type": "DATE", "mode": "NULLABLE"},
    {"name": "e", "type": "DATE", "mode": "NULLABLE"},
]


def test_finalize_dtypes_converts_object_columns():
    df = read._finalize_dtypes(_date_frame(), SCHEMA)

    assert df["d"].dtype == db_dtypes.DateDtype()
    assert df["e"].dtype == db_dtypes.DateDtype()


def test_finalize_dtypes_keeps_user_requested_dtype():
    df = read._finalize_dtypes(_date_frame(), SCHEMA, user_dtypes={"d": "object"})

    assert pandas.api.types.is_object_dtype(df["d"])
    assert df["e"].dtype == db_dtypes.DateDtype()


def test_finalize_dtypes_does_not_localize_user_requested_timestamp_column():
    df = pandas.DataFrame(
        {
            "ts": pandas.to_datetime(["2020-01-02 03:04:05"]).astype("datetime64[ns]"),
            "other": pandas.to_datetime(["2020-01-02 03:04:05"]).astype(
                "datetime64[ns]"
            ),
        }
    )
    schema = [
        {"name": "ts", "type": "TIMESTAMP", "mode": "NULLABLE"},
        {"name": "other", "type": "TIMESTAMP", "mode": "NULLABLE"},
    ]

    df = read._finalize_dtypes(df, schema, user_dtypes={"ts": "datetime64[ns]"})

    assert df["ts"].dt.tz is None
    assert str(df["other"].dt.tz) == "UTC"


def test_download_results_keeps_user_requested_dtype():
    from unittest import mock

    import google.cloud.bigquery

    results = mock.create_autospec(
        google.cloud.bigquery.table.RowIterator, instance=True
    )
    results.schema = [
        google.cloud.bigquery.SchemaField("d", "DATE"),
        google.cloud.bigquery.SchemaField("e", "DATE"),
    ]
    results._table = None
    results.total_rows = 2
    results.to_dataframe.return_value = _date_frame()

    df = read.download_results(
        results,
        bqclient=mock.Mock(),
        progress_bar_type=None,
        max_results=None,
        user_dtypes={"d": "object"},
        use_bqstorage_api=False,
    )

    assert pandas.api.types.is_object_dtype(df["d"])
    assert df["e"].dtype == db_dtypes.DateDtype()
