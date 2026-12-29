# Copyright (c) 2017 pandas-gbq Authors All rights reserved.
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file.

# -*- coding: utf-8 -*-

from unittest import mock

import google.auth.credentials
import google.cloud.bigquery
import google.cloud.bigquery.table
import pandas
import pytest

import pandas_gbq
from pandas_gbq import auth

pytestmark = pytest.mark.filterwarnings(
    "error:This call reuses credentials:FutureWarning"
)


@pytest.fixture(autouse=True)
def default_bigquery_client(mock_bigquery_client):
    mock_query = mock.create_autospec(google.cloud.bigquery.QueryJob)
    mock_query.job_id = "some-random-id"
    mock_query.state = "DONE"
    mock_rows = mock.create_autospec(google.cloud.bigquery.table.RowIterator)
    mock_rows.total_rows = 1
    mock_rows.__iter__.return_value = [(1,)]
    mock_query.result.return_value = mock_rows
    mock_bigquery_client.list_rows.return_value = mock_rows
    mock_bigquery_client.query.return_value = mock_query
    return mock_bigquery_client


@pytest.fixture(autouse=True)
def mock_get_credentials(monkeypatch):
    mock_credentials = mock.MagicMock(google.auth.credentials.Credentials)
    mock_get_credentials = mock.Mock()
    mock_get_credentials.return_value = (mock_credentials, "my-project")

    monkeypatch.setattr(auth, "get_credentials", mock_get_credentials)
    return mock_get_credentials


def test_read_gbq_should_save_credentials(mock_get_credentials):
    assert pandas_gbq.context.credentials is None
    assert pandas_gbq.context.project is None

    pandas_gbq.read_gbq("SELECT 1", dialect="standard")

    assert mock_get_credentials.call_count == 1
    mock_get_credentials.reset_mock()
    assert pandas_gbq.context.credentials is not None
    assert pandas_gbq.context.project is not None

    pandas_gbq.read_gbq("SELECT 1", dialect="standard")
    mock_get_credentials.assert_not_called()


def test_warns_only_when_reusing_credentials_from_an_earlier_call(
    mock_bigquery_client, mock_get_credentials, mock_service_account_credentials
):
    credentials = mock_service_account_credentials
    pandas_gbq.read_gbq("SELECT 1", project_id="my-project", credentials=credentials)
    pandas_gbq.read_gbq("SELECT 1", project_id="other-project", credentials=credentials)
    pandas_gbq.read_gbq("SELECT 1", bigquery_client=mock_bigquery_client)

    with pytest.warns(FutureWarning, match="reuses credentials") as record:
        pandas_gbq.to_gbq(pandas.DataFrame(), "dataset.table")

    assert record[0].filename == __file__
    mock_get_credentials.assert_not_called()
    assert mock_bigquery_client.call_args.kwargs["credentials"] is credentials
    assert mock_bigquery_client.call_args.kwargs["project"] == "my-project"


def test_falsy_credentials_override_cached_credentials(
    mock_bigquery_client, mock_get_credentials
):
    class FalsyCredentials(google.auth.credentials.AnonymousCredentials):
        def __bool__(self):
            return False

    pandas_gbq.context.credentials = google.auth.credentials.AnonymousCredentials()
    credentials = FalsyCredentials()

    pandas_gbq.read_gbq("SELECT 1", project_id="my-project", credentials=credentials)

    mock_get_credentials.assert_not_called()
    assert mock_bigquery_client.call_args.kwargs["credentials"] is credentials


def test_setting_context_credentials_explicitly_stops_reuse_warning(
    mock_service_account_credentials,
):
    credentials = mock_service_account_credentials
    pandas_gbq.read_gbq("SELECT 1", project_id="my-project", credentials=credentials)

    pandas_gbq.context.credentials = credentials
    pandas_gbq.read_gbq("SELECT 1")


@pytest.mark.parametrize("pass_credentials", [False, True])
def test_reauth_replaces_explicit_credentials_without_warning(
    mock_service_account_credentials, pass_credentials
):
    credentials = mock_service_account_credentials
    pandas_gbq.read_gbq("SELECT 1", project_id="my-project", credentials=credentials)

    pandas_gbq.read_gbq(
        "SELECT 1", reauth=True, credentials=credentials if pass_credentials else None
    )
    pandas_gbq.read_gbq("SELECT 1")


def test_read_gbq_with_reauth_should_replace_saved_credentials(
    mock_get_credentials, mock_bigquery_client
):
    pandas_gbq.read_gbq("SELECT 1")
    new_credentials = mock.create_autospec(google.auth.credentials.Credentials)
    mock_get_credentials.return_value = (new_credentials, "new-project")

    pandas_gbq.read_gbq("SELECT 1", reauth=True)
    pandas_gbq.read_gbq("SELECT 1")

    assert mock_get_credentials.call_count == 2
    _, kwargs = mock_bigquery_client.call_args
    assert kwargs["credentials"] is new_credentials
    assert kwargs["project"] == "new-project"


def test_read_gbq_with_reauth_and_no_project_should_keep_saved_credentials(
    mock_get_credentials,
):
    pandas_gbq.read_gbq("SELECT 1")
    saved_credentials = pandas_gbq.context.credentials
    new_credentials = mock.create_autospec(google.auth.credentials.Credentials)
    mock_get_credentials.return_value = (new_credentials, None)

    with pytest.raises(ValueError, match="Could not determine project ID"):
        pandas_gbq.read_gbq("SELECT 1", reauth=True)

    assert pandas_gbq.context.credentials is saved_credentials
    assert pandas_gbq.context.project == "my-project"


def test_read_gbq_with_explicit_credentials_should_keep_saved_credentials():
    pandas_gbq.read_gbq("SELECT 1")
    saved_credentials = pandas_gbq.context.credentials
    other_credentials = mock.create_autospec(google.auth.credentials.Credentials)

    pandas_gbq.read_gbq(
        "SELECT 1", project_id="other-project", credentials=other_credentials
    )

    assert pandas_gbq.context.credentials is saved_credentials
    assert pandas_gbq.context.project == "my-project"


def test_read_gbq_should_use_dialect_with_query_and_wait(mock_bigquery_client):
    assert pandas_gbq.context.dialect is None
    pandas_gbq.context.dialect = "legacy"
    pandas_gbq.read_gbq("SELECT 1")

    _, kwargs = mock_bigquery_client.query_and_wait.call_args
    assert kwargs["job_config"].use_legacy_sql

    pandas_gbq.context.dialect = "standard"
    pandas_gbq.read_gbq("SELECT 1")

    _, kwargs = mock_bigquery_client.query_and_wait.call_args
    assert not kwargs["job_config"].use_legacy_sql
    pandas_gbq.context.dialect = None  # Reset the global state.
