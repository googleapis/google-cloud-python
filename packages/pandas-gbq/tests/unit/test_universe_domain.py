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
from google.auth import credentials as auth_credentials

import pandas_gbq
from pandas_gbq import gbq_connector

CUSTOM_UNIVERSE = "apis-tpclp.goog"


def test_gbq_connector_get_client_reuses_supplied_bigquery_client():
    supplied_client = mock.Mock(
        project="tpc-proj",
        _credentials=auth_credentials.AnonymousCredentials(),
    )

    connector = gbq_connector.GbqConnector(
        project_id=None,
        bigquery_client=supplied_client,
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
def test_gbq_connector_forwards_client_options(opts):
    fake_creds = auth_credentials.AnonymousCredentials()
    with mock.patch.object(
        gbq_connector.FEATURES, "bigquery_try_import"
    ) as mock_bq_import:
        mock_bq = mock_bq_import.return_value
        connector = gbq_connector.GbqConnector(
            project_id="tpc-proj",
            credentials=fake_creds,
            client_options=opts,
        )

    mock_bq.Client.assert_called_once()
    assert mock_bq.Client.call_args.kwargs["client_options"] is opts
    assert connector.get_client() is mock_bq.Client.return_value


def test_gbq_connector_get_client_fallback_forwards_client_options():
    opts = client_options_lib.ClientOptions(universe_domain=CUSTOM_UNIVERSE)
    fake_creds = auth_credentials.AnonymousCredentials()
    with mock.patch.object(
        gbq_connector.FEATURES, "bigquery_try_import"
    ) as mock_bq_import:
        mock_bq = mock_bq_import.return_value
        connector = gbq_connector.GbqConnector(
            project_id="tpc-proj",
            credentials=fake_creds,
            client_options=opts,
        )
        connector.client = None
        connector.get_client()

    assert mock_bq.Client.call_count == 2
    assert mock_bq.Client.call_args.kwargs["client_options"] is opts


def test_read_gbq_forwards_client_options():
    opts = {"universe_domain": CUSTOM_UNIVERSE}
    with mock.patch("pandas_gbq.gbq.GbqConnector") as mock_connector_cls:
        mock_connector_cls.return_value.run_query.return_value = pd.DataFrame()
        pandas_gbq.read_gbq(
            "SELECT 1",
            project_id="tpc-proj",
            client_options=opts,
        )

    assert mock_connector_cls.call_args.kwargs["client_options"] is opts


def test_to_gbq_forwards_client_options():
    opts = client_options_lib.ClientOptions(universe_domain=CUSTOM_UNIVERSE)
    df = pd.DataFrame({"a": [1]})
    with mock.patch("pandas_gbq.gbq.GbqConnector") as mock_connector_cls:
        mock_connector = mock_connector_cls.return_value
        mock_connector.project_id = "tpc-proj"
        mock_connector.client.get_table.side_effect = Exception("stop")
        with pytest.raises(Exception, match="stop"):
            pandas_gbq.to_gbq(
                df,
                "ds.tbl",
                project_id="tpc-proj",
                client_options=opts,
            )

    assert mock_connector_cls.call_args.kwargs["client_options"] is opts
