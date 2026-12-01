# Copyright 2026 The sqlalchemy-bigquery Authors
#
# Use of this source code is governed by an MIT-style
# license that can be found in the LICENSE file or at
# https://opensource.org/licenses/MIT.

"""Unit tests for client_options and universe_domain forwarding."""

from types import MappingProxyType
from unittest import mock

import pytest
import sqlalchemy
from google.api_core import client_options as client_options_lib
from google.auth import credentials as auth_credentials

from sqlalchemy_bigquery import _helpers
from sqlalchemy_bigquery.base import BigQueryDialect

CUSTOM_UNIVERSE = "apis-tpclp.goog"


@pytest.mark.parametrize(
    "opts",
    [
        pytest.param(
            client_options_lib.ClientOptions(universe_domain=CUSTOM_UNIVERSE),
            id="client_options_instance",
        ),
        pytest.param(
            {"universe_domain": CUSTOM_UNIVERSE},
            id="dict",
        ),
        pytest.param(
            MappingProxyType({"universe_domain": CUSTOM_UNIVERSE}),
            id="mapping_proxy",
        ),
        pytest.param(None, id="none"),
    ],
)
def test_create_bigquery_client_forwards_client_options(opts):
    fake_creds = auth_credentials.AnonymousCredentials()
    with (
        mock.patch.object(
            _helpers.google.auth, "default", return_value=(fake_creds, "test-proj")
        ),
        mock.patch.object(_helpers.bigquery, "Client") as mock_client_cls,
    ):
        _helpers.create_bigquery_client(client_options=opts)

    mock_client_cls.assert_called_once()
    assert mock_client_cls.call_args.kwargs["client_options"] is opts


def test_dialect_forwards_client_options_to_create_bigquery_client():
    opts = client_options_lib.ClientOptions(
        universe_domain=CUSTOM_UNIVERSE,
        api_endpoint=f"https://bigquery.{CUSTOM_UNIVERSE}",
    )
    dialect = BigQueryDialect(client_options=opts)
    url = sqlalchemy.engine.url.make_url("bigquery://test-proj/test_ds")

    with mock.patch.object(_helpers, "create_bigquery_client") as mock_create:
        mock_create.return_value = mock.Mock(project="test-proj")
        dialect.create_connect_args(url)

    mock_create.assert_called_once()
    assert mock_create.call_args.kwargs["client_options"] is opts


def test_create_engine_accepts_client_options():
    opts = {"universe_domain": CUSTOM_UNIVERSE}
    engine = sqlalchemy.create_engine(
        "bigquery://test-proj",
        client_options=opts,
    )
    assert engine.dialect.client_options == opts
