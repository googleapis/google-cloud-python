# Copyright 2026 The sqlalchemy-bigquery Authors
#
# Use of this source code is governed by an MIT-style
# license that can be found in the LICENSE file or at
# https://opensource.org/licenses/MIT.

"""Unit tests for client_options and universe_domain forwarding."""

import types
from unittest import mock

import pytest
import sqlalchemy
from google.api_core import client_options as client_options_lib
from google.auth import credentials as auth_credentials
from google.cloud import bigquery

from sqlalchemy_bigquery import _helpers, base

CUSTOM_UNIVERSE = "apis-tpclp.goog"
DEFAULT_UNIVERSE = "googleapis.com"
DEFAULT_PROJECT_ID = "test-proj"
DEFAULT_DATASET_ID = "test_ds"


class _FakeCredentials(auth_credentials.Credentials):
    """Minimal Credentials double with configurable universe_domain."""

    def __init__(self, universe_domain: str = DEFAULT_UNIVERSE) -> None:
        super().__init__()
        self._universe_domain = universe_domain

    @property
    def universe_domain(self) -> str:
        return self._universe_domain

    def refresh(self, request) -> None:  # pragma: NO COVER
        del request


@pytest.fixture
def anonymous_creds():
    return auth_credentials.AnonymousCredentials()


@pytest.mark.parametrize(
    ("client_options", "expected_universe"),
    [
        pytest.param(
            client_options_lib.ClientOptions(universe_domain=CUSTOM_UNIVERSE),
            CUSTOM_UNIVERSE,
            id="client_options_instance",
        ),
        pytest.param(
            {"universe_domain": CUSTOM_UNIVERSE},
            CUSTOM_UNIVERSE,
            id="dict",
        ),
        pytest.param(
            types.MappingProxyType({"universe_domain": CUSTOM_UNIVERSE}),
            CUSTOM_UNIVERSE,
            id="mapping_proxy",
        ),
        pytest.param({}, DEFAULT_UNIVERSE, id="empty_dict"),
        pytest.param(None, DEFAULT_UNIVERSE, id="none"),
    ],
)
def test_create_bigquery_client_constructs_real_client(
    client_options, expected_universe
):
    creds = _FakeCredentials(expected_universe)
    with mock.patch.object(
        _helpers.google.auth,
        "default",
        autospec=True,
        return_value=(creds, DEFAULT_PROJECT_ID),
    ):
        client = _helpers.create_bigquery_client(client_options=client_options)

    assert isinstance(client, bigquery.Client)
    assert client.project == DEFAULT_PROJECT_ID
    if hasattr(client, "universe_domain"):
        assert client.universe_domain == expected_universe


def test_create_bigquery_client_default_omitted(anonymous_creds):
    with (
        mock.patch.object(
            _helpers.google.auth,
            "default",
            autospec=True,
            return_value=(anonymous_creds, DEFAULT_PROJECT_ID),
        ),
        mock.patch.object(_helpers.bigquery, "Client", autospec=True) as mock_client,
    ):
        _helpers.create_bigquery_client()

    mock_client.assert_called_once()
    assert mock_client.call_args.kwargs["client_options"] is None


def test_create_bigquery_client_invalid_client_options_raises(anonymous_creds):
    with mock.patch.object(
        _helpers.google.auth,
        "default",
        autospec=True,
        return_value=(anonymous_creds, DEFAULT_PROJECT_ID),
    ):
        with pytest.raises(
            TypeError,
            match="client_options must be a ClientOptions instance, Mapping, or None",
        ):
            _helpers.create_bigquery_client(
                client_options="invalid"  # type: ignore[arg-type]
            )


def test_create_bigquery_client_copies_client_options(anonymous_creds):
    caller_opts = client_options_lib.ClientOptions(quota_project_id="qp-1")
    with (
        mock.patch.object(
            _helpers.google.auth,
            "default",
            autospec=True,
            return_value=(anonymous_creds, DEFAULT_PROJECT_ID),
        ),
        mock.patch.object(_helpers.bigquery, "Client", autospec=True) as mock_client,
    ):
        _helpers.create_bigquery_client(client_options=caller_opts)

    forwarded = mock_client.call_args.kwargs["client_options"]
    assert forwarded is not caller_opts
    assert forwarded.quota_project_id == "qp-1"


def test_dialect_forwards_client_options_to_create_bigquery_client():
    client_options = client_options_lib.ClientOptions(
        universe_domain=CUSTOM_UNIVERSE,
        api_endpoint=f"https://bigquery.{CUSTOM_UNIVERSE}",
    )
    dialect = base.BigQueryDialect(client_options=client_options)
    url = sqlalchemy.engine.url.make_url(
        f"bigquery://{DEFAULT_PROJECT_ID}/{DEFAULT_DATASET_ID}"
    )
    fake_client = mock.create_autospec(bigquery.Client, instance=True)
    fake_client.project = DEFAULT_PROJECT_ID
    mock.seal(fake_client)

    with mock.patch.object(
        _helpers, "create_bigquery_client", autospec=True, return_value=fake_client
    ) as mock_create:
        dialect.create_connect_args(url)

    mock_create.assert_called_once()
    assert mock_create.call_args.kwargs["client_options"] is client_options


def test_dialect_default_client_options_none():
    dialect = base.BigQueryDialect()
    url = sqlalchemy.engine.url.make_url(
        f"bigquery://{DEFAULT_PROJECT_ID}/{DEFAULT_DATASET_ID}"
    )
    fake_client = mock.create_autospec(bigquery.Client, instance=True)
    fake_client.project = DEFAULT_PROJECT_ID
    mock.seal(fake_client)

    with mock.patch.object(
        _helpers, "create_bigquery_client", autospec=True, return_value=fake_client
    ) as mock_create:
        dialect.create_connect_args(url)

    mock_create.assert_called_once()
    assert mock_create.call_args.kwargs["client_options"] is None


@pytest.mark.parametrize(
    "client_options",
    [
        pytest.param(
            client_options_lib.ClientOptions(universe_domain=CUSTOM_UNIVERSE),
            id="client_options_instance",
        ),
        pytest.param({"universe_domain": CUSTOM_UNIVERSE}, id="dict"),
        pytest.param(None, id="none"),
    ],
)
def test_create_engine_accepts_and_forwards_client_options(client_options):
    fake_client = mock.create_autospec(bigquery.Client, instance=True)
    fake_client.project = DEFAULT_PROJECT_ID
    mock.seal(fake_client)

    with mock.patch.object(
        _helpers, "create_bigquery_client", autospec=True, return_value=fake_client
    ) as mock_create:
        engine = sqlalchemy.create_engine(
            f"bigquery://{DEFAULT_PROJECT_ID}/{DEFAULT_DATASET_ID}",
            client_options=client_options,
        )
        assert engine.dialect.client_options is client_options

        mock_create.reset_mock()
        engine.dialect.create_connect_args(engine.url)

    mock_create.assert_called_once()
    assert mock_create.call_args.kwargs["client_options"] is client_options


def test_create_engine_user_supplied_client_skips_create_bigquery_client():
    engine = sqlalchemy.create_engine(
        f"bigquery://{DEFAULT_PROJECT_ID}/{DEFAULT_DATASET_ID}?user_supplied_client=true",
        client_options={"universe_domain": CUSTOM_UNIVERSE},
    )

    with mock.patch.object(
        _helpers, "create_bigquery_client", autospec=True
    ) as mock_create:
        args, kwargs = engine.dialect.create_connect_args(engine.url)

    mock_create.assert_not_called()
    assert args == []
    assert kwargs == {}
