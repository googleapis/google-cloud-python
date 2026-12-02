# Copyright 2026 Google LLC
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

"""Unit tests for client_options, universe_domain, and bigquery_client reuse."""

from types import MappingProxyType
from unittest import mock

import pandas as pd
import pytest
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as google_exceptions
from google.auth import credentials as auth_credentials
from google.cloud.bigquery import client as bigquery_client_lib

import pandas_gbq
from pandas_gbq import gbq, gbq_connector

CUSTOM_UNIVERSE = "apis-tpclp.goog"
TEST_PROJECT = "tpc-proj"


def test_gbq_connector_get_client_reuses_supplied_bigquery_client():
    supplied_client = mock.create_autospec(bigquery_client_lib.Client, instance=True)
    supplied_client.project = TEST_PROJECT
    supplied_client._credentials = auth_credentials.AnonymousCredentials()
    mock.seal(supplied_client)

    connector = gbq_connector.GbqConnector(
        project_id=None,
        bigquery_client=supplied_client,
        client_options={"universe_domain": CUSTOM_UNIVERSE},
    )

    assert connector.client is supplied_client
    assert connector.get_client() is supplied_client


@pytest.mark.parametrize(
    "opts",
    [
        pytest.param(
            client_options_lib.ClientOptions(universe_domain=CUSTOM_UNIVERSE),
            id="client_options_instance",
        ),
        pytest.param({"universe_domain": CUSTOM_UNIVERSE}, id="dict"),
        pytest.param(
            MappingProxyType({"universe_domain": CUSTOM_UNIVERSE}),
            id="mapping_proxy",
        ),
    ],
)
def test_gbq_connector_forwards_client_options(mock_bigquery_client, opts):
    fake_creds = auth_credentials.AnonymousCredentials()

    connector = gbq_connector.GbqConnector(
        project_id=TEST_PROJECT,
        credentials=fake_creds,
        client_options=opts,
    )
    resolved_client = connector.get_client()

    mock_bigquery_client.assert_called_once()
    forwarded = mock_bigquery_client.call_args.kwargs["client_options"]
    assert isinstance(forwarded, client_options_lib.ClientOptions)
    assert forwarded is not opts
    assert forwarded.universe_domain == CUSTOM_UNIVERSE
    assert resolved_client is mock_bigquery_client.return_value


def test_gbq_connector_omits_client_options_when_none(mock_bigquery_client):
    fake_creds = auth_credentials.AnonymousCredentials()

    gbq_connector.GbqConnector(
        project_id=TEST_PROJECT,
        credentials=fake_creds,
        client_options=None,
    )

    mock_bigquery_client.assert_called_once()
    assert "client_options" not in mock_bigquery_client.call_args.kwargs


def test_gbq_connector_empty_dict_client_options_normalized(mock_bigquery_client):
    fake_creds = auth_credentials.AnonymousCredentials()

    gbq_connector.GbqConnector(
        project_id=TEST_PROJECT,
        credentials=fake_creds,
        client_options={},
    )

    mock_bigquery_client.assert_called_once()
    forwarded = mock_bigquery_client.call_args.kwargs["client_options"]
    assert isinstance(forwarded, client_options_lib.ClientOptions)
    assert forwarded.universe_domain is None


def test_gbq_connector_invalid_client_options_raises():
    fake_creds = auth_credentials.AnonymousCredentials()

    with pytest.raises(
        TypeError,
        match="client_options must be a ClientOptions instance, Mapping, or None",
    ):
        gbq_connector.GbqConnector(
            project_id=TEST_PROJECT,
            credentials=fake_creds,
            client_options="invalid",  # type: ignore[arg-type]
        )


def test_gbq_connector_get_client_fallback_forwards_client_options(
    mock_bigquery_client,
):
    opts = client_options_lib.ClientOptions(universe_domain=CUSTOM_UNIVERSE)
    fake_creds = auth_credentials.AnonymousCredentials()
    connector = gbq_connector.GbqConnector(
        project_id=TEST_PROJECT,
        credentials=fake_creds,
        client_options=opts,
    )
    mock_bigquery_client.reset_mock()
    connector.client = None

    resolved_client = connector.get_client()

    mock_bigquery_client.assert_called_once()
    forwarded = mock_bigquery_client.call_args.kwargs["client_options"]
    assert isinstance(forwarded, client_options_lib.ClientOptions)
    assert forwarded is not opts
    assert forwarded.universe_domain == CUSTOM_UNIVERSE
    assert resolved_client is mock_bigquery_client.return_value


def test_read_gbq_forwards_client_options():
    opts = {"universe_domain": CUSTOM_UNIVERSE}

    with mock.patch.object(gbq, "GbqConnector", autospec=True) as mock_connector_cls:
        mock_connector_cls.return_value.run_query.return_value = pd.DataFrame()
        pandas_gbq.read_gbq(
            "SELECT 1",
            project_id=TEST_PROJECT,
            client_options=opts,
        )

    assert mock_connector_cls.call_args.kwargs["client_options"] is opts


def test_to_gbq_forwards_client_options(mock_bigquery_client):
    opts = client_options_lib.ClientOptions(universe_domain=CUSTOM_UNIVERSE)
    df = pd.DataFrame({"a": [1]})
    mock_bigquery_client.get_table.return_value.schema = []

    with mock.patch.object(gbq, "GbqConnector", autospec=True) as mock_connector_cls:
        mock_connector = mock_connector_cls.return_value
        mock_connector.project_id = TEST_PROJECT
        mock_connector.client = mock_bigquery_client
        pandas_gbq.to_gbq(
            df,
            "ds.tbl",
            project_id=TEST_PROJECT,
            if_exists="append",
            client_options=opts,
        )

    assert mock_connector_cls.call_args.kwargs["client_options"] is opts


def test_to_gbq_not_found_threads_client_options_to_table_and_dataset(
    mock_bigquery_client,
):
    opts = client_options_lib.ClientOptions(universe_domain=CUSTOM_UNIVERSE)
    df = pd.DataFrame({"a": [1]})
    mock_bigquery_client.get_table.side_effect = google_exceptions.NotFound("missing")
    mock_bigquery_client.get_dataset.side_effect = google_exceptions.NotFound("missing")

    pandas_gbq.to_gbq(
        df,
        "ds.tbl",
        project_id=TEST_PROJECT,
        credentials=auth_credentials.AnonymousCredentials(),
        client_options=opts,
    )

    assert mock_bigquery_client.call_count >= 3
    for call in mock_bigquery_client.call_args_list:
        forwarded = call.kwargs["client_options"]
        assert isinstance(forwarded, client_options_lib.ClientOptions)
        assert forwarded.universe_domain == CUSTOM_UNIVERSE
