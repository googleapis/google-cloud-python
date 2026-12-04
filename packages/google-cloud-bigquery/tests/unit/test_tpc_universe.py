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

"""Universe-domain conformance and BigQuery Storage sub-client routing tests."""

from types import MappingProxyType
from typing import Any
from unittest import mock

import google.auth
import pytest
import requests
from google.api_core import client_options as client_options_lib
from google.api_core.universe import UniverseMismatchError
from google.auth import compute_engine
from google.auth import credentials as auth_credentials

from google.cloud import bigquery
from google.cloud.bigquery import _helpers, dbapi, schema
from google.cloud.bigquery import table as bq_table

DEFAULT_PROJECT_ID = "test-proj"
DEFAULT_DATASET_ID = "ds"
DEFAULT_TABLE_ID = "tbl"
DEFAULT_UNIVERSE = "googleapis.com"
TPC_UNIVERSE = "apis-tpclp.goog"
OTHER_TPC_UNIVERSE = "other-tpc.goog"
TPC_BQ_API_ENDPOINT = f"https://bigquery.{TPC_UNIVERSE}"
TPC_BQSTORAGE_API_ENDPOINT = f"bigquerystorage.{TPC_UNIVERSE}:443"
EMULATOR_HOST = "http://localhost:9050"


class FakeScopedQuotaCredentials(
    auth_credentials.Scoped, auth_credentials.CredentialsWithQuotaProject
):
    """In-memory fake Credentials supporting scopes, quota project, and universe_domain."""

    def __init__(
        self,
        universe_domain: str = DEFAULT_UNIVERSE,
        quota_project_id: str | None = None,
        scopes: tuple[str, ...] | None = None,
    ) -> None:
        super().__init__()
        self._universe_domain = universe_domain
        self._quota_project_id = quota_project_id
        self._scopes = scopes
        self.token = "fake-token"

    @property
    def universe_domain(self) -> str:
        return self._universe_domain

    @property
    def requires_scopes(self) -> bool:
        return False

    def refresh(self, request) -> None:  # pragma: NO COVER
        self.token = "fake-token"

    def with_scopes(self, scopes, default_scopes=None):  # pragma: NO COVER
        return FakeScopedQuotaCredentials(
            universe_domain=self._universe_domain,
            quota_project_id=self._quota_project_id,
            scopes=tuple(scopes or default_scopes or ()),
        )

    def with_quota_project(self, quota_project_id: str | None):  # pragma: NO COVER
        return FakeScopedQuotaCredentials(
            universe_domain=self._universe_domain,
            quota_project_id=quota_project_id,
            scopes=self._scopes,
        )


def make_fake_credentials(
    universe_domain: str = DEFAULT_UNIVERSE,
) -> FakeScopedQuotaCredentials:
    """Create fake Credentials configured for the given universe_domain."""
    return FakeScopedQuotaCredentials(universe_domain=universe_domain)


@pytest.fixture(autouse=True)
def clean_tpc_env(monkeypatch):
    """Clear ambient universe and endpoint environment variables for each test."""
    monkeypatch.delenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", raising=False)
    monkeypatch.delenv("GOOGLE_API_USE_MTLS_ENDPOINT", raising=False)
    monkeypatch.delenv("BIGQUERY_EMULATOR_HOST", raising=False)
    monkeypatch.delenv(
        "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT", raising=False
    )


@pytest.fixture
def assert_no_googleapis_calls(monkeypatch):
    """Fail if requests or gRPC channels dial *.googleapis.com during a test."""
    unexpected_calls: list[str] = []

    def _guard_host(target_or_url: str) -> None:
        if "googleapis.com" in target_or_url.lower():  # pragma: NO COVER
            unexpected_calls.append(target_or_url)
            raise ConnectionRefusedError(
                f"Unexpected googleapis.com call toward: {target_or_url}"
            )

    def _guarded_send(self, request, *args, **kwargs):  # pragma: NO COVER
        _guard_host(request.url)
        resp = requests.Response()
        resp.status_code = 200
        resp._content = b"{}"
        return resp

    monkeypatch.setattr(requests.Session, "send", _guarded_send)

    try:
        import grpc

        def _guarded_channel(target, *args, **kwargs):
            _guard_host(target)
            return mock.create_autospec(grpc.Channel, instance=True, spec_set=True)

        monkeypatch.setattr(grpc, "secure_channel", _guarded_channel)
        monkeypatch.setattr(grpc, "insecure_channel", _guarded_channel)
        if hasattr(grpc, "aio"):  # pragma: NO COVER

            def _guarded_aio_channel(target, *args, **kwargs):
                _guard_host(target)
                return mock.create_autospec(
                    grpc.aio.Channel, instance=True, spec_set=True
                )

            monkeypatch.setattr(grpc.aio, "secure_channel", _guarded_aio_channel)
            monkeypatch.setattr(grpc.aio, "insecure_channel", _guarded_aio_channel)
    except ImportError:  # pragma: NO COVER
        pass

    yield
    assert unexpected_calls == []


class TPCClientConformanceMixin:
    """Reusable baseline conformance suite for client and veneer classes."""

    def _make_client(self, **kwargs):  # pragma: NO COVER
        raise NotImplementedError

    def _get_effective_endpoint(self, client) -> str:  # pragma: NO COVER
        raise NotImplementedError

    @pytest.mark.parametrize(
        "client_options",
        [
            pytest.param(
                {"universe_domain": TPC_UNIVERSE},
                id="dict_options",
            ),
            pytest.param(
                MappingProxyType({"universe_domain": TPC_UNIVERSE}),
                id="mapping_proxy_options",
            ),
            pytest.param(
                client_options_lib.ClientOptions(universe_domain=TPC_UNIVERSE),
                id="client_options_object",
            ),
        ],
    )
    def test_explicit_tpc_client_options_routes_to_tpc(
        self, assert_no_googleapis_calls, client_options
    ):
        creds = make_fake_credentials(TPC_UNIVERSE)

        client = self._make_client(
            credentials=creds,
            client_options=client_options,
        )

        endpoint = self._get_effective_endpoint(client)
        assert client.universe_domain == TPC_UNIVERSE
        assert TPC_UNIVERSE in endpoint
        assert "googleapis.com" not in endpoint

    def test_universe_domain_is_read_only(self, assert_no_googleapis_calls):
        creds = make_fake_credentials(TPC_UNIVERSE)
        client = self._make_client(
            credentials=creds,
            client_options={"universe_domain": TPC_UNIVERSE},
        )

        with pytest.raises(AttributeError):
            setattr(client, "universe_domain", DEFAULT_UNIVERSE)

    def test_env_var_universe_with_adc_routes_to_tpc(
        self, monkeypatch, assert_no_googleapis_calls
    ):
        monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", TPC_UNIVERSE)
        tpc_adc = make_fake_credentials(TPC_UNIVERSE)

        with mock.patch.object(
            google.auth,
            "default",
            autospec=True,
            spec_set=True,
            return_value=(tpc_adc, DEFAULT_PROJECT_ID),
        ):
            client = self._make_client()

        endpoint = self._get_effective_endpoint(client)
        assert client.universe_domain == TPC_UNIVERSE
        assert TPC_UNIVERSE in endpoint
        assert "googleapis.com" not in endpoint

    @pytest.mark.parametrize(
        ("creds_universe", "client_options", "expected_pattern"),
        [
            pytest.param(
                TPC_UNIVERSE,
                None,
                rf"\(googleapis\.com\).*\({TPC_UNIVERSE}\)",
                id="tpc_creds_on_default_gdu_client",
            ),
            pytest.param(
                DEFAULT_UNIVERSE,
                client_options_lib.ClientOptions(universe_domain=TPC_UNIVERSE),
                rf"\({TPC_UNIVERSE}\).*\(googleapis\.com\)",
                id="gdu_creds_on_tpc_client_options",
            ),
            pytest.param(
                TPC_UNIVERSE,
                {"api_endpoint": TPC_BQ_API_ENDPOINT},
                rf"\(googleapis\.com\).*\({TPC_UNIVERSE}\)",
                id="tpc_creds_with_custom_api_endpoint_only",
            ),
        ],
    )
    def test_mismatched_credentials_and_client_universe_fails_closed(
        self,
        assert_no_googleapis_calls,
        creds_universe,
        client_options,
        expected_pattern,
    ):
        creds = make_fake_credentials(creds_universe)

        with pytest.raises(UniverseMismatchError, match=expected_pattern):
            self._make_client(credentials=creds, client_options=client_options)

    def test_empty_client_options_and_default_creds_route_to_gdu(self):
        creds = make_fake_credentials(DEFAULT_UNIVERSE)

        client = self._make_client(
            credentials=creds,
            client_options=client_options_lib.ClientOptions(),
        )

        assert client.universe_domain == DEFAULT_UNIVERSE
        assert DEFAULT_UNIVERSE in self._get_effective_endpoint(client)

    def test_anonymous_credentials_exempt_in_tpc(self, assert_no_googleapis_calls):
        anon = auth_credentials.AnonymousCredentials()

        client = self._make_client(
            credentials=anon,
            client_options={"universe_domain": TPC_UNIVERSE},
        )

        assert client.universe_domain == TPC_UNIVERSE
        assert TPC_UNIVERSE in self._get_effective_endpoint(client)


class TestBigQueryClientTPCConformance(TPCClientConformanceMixin):
    def _make_client(self, **kwargs):
        return bigquery.Client(project=DEFAULT_PROJECT_ID, **kwargs)

    def _get_effective_endpoint(self, client) -> str:
        return client._connection.API_BASE_URL


class TestEnsureBqStorageClientTPC:
    """Tests for _ensure_bqstorage_client universe propagation and endpoint routing."""

    @pytest.fixture
    def bigquery_storage(self):
        return pytest.importorskip("google.cloud.bigquery_storage")

    @pytest.fixture
    def tpc_client(self, bigquery_storage):
        return bigquery.Client(
            project=DEFAULT_PROJECT_ID,
            credentials=make_fake_credentials(TPC_UNIVERSE),
            client_options={"universe_domain": TPC_UNIVERSE},
        )

    @pytest.fixture
    def custom_endpoint_client(self, bigquery_storage):
        return bigquery.Client(
            project=DEFAULT_PROJECT_ID,
            credentials=make_fake_credentials(DEFAULT_UNIVERSE),
            client_options={"api_endpoint": TPC_BQ_API_ENDPOINT},
        )

    @pytest.mark.parametrize(
        "make_options",
        [
            pytest.param(lambda: None, id="none_options"),
            pytest.param(dict, id="empty_dict_options"),
            pytest.param(
                client_options_lib.ClientOptions,
                id="empty_client_options_obj",
            ),
        ],
    )
    def test_inherits_parent_tpc_universe_when_child_universe_unset(
        self, assert_no_googleapis_calls, tpc_client, make_options
    ):
        bqstorage_client = tpc_client._ensure_bqstorage_client(
            client_options=make_options()
        )

        assert bqstorage_client is not None
        assert bqstorage_client.universe_domain == TPC_UNIVERSE
        assert TPC_UNIVERSE in bqstorage_client.api_endpoint
        assert "googleapis.com" not in bqstorage_client.api_endpoint

    @pytest.mark.parametrize(
        ("make_caller_options", "expected_quota_project"),
        [
            pytest.param(
                lambda: client_options_lib.ClientOptions(quota_project_id="qp-1"),
                "qp-1",
                id="client_options_obj",
            ),
            pytest.param(
                lambda: {"quota_project_id": "qp-2"},
                "qp-2",
                id="client_options_dict",
            ),
            pytest.param(
                lambda: MappingProxyType({"quota_project_id": "qp-3"}),
                "qp-3",
                id="client_options_mapping_proxy",
            ),
        ],
    )
    def test_inherit_universe_preserves_sibling_options_without_mutation(
        self, make_caller_options, expected_quota_project
    ):
        caller_options = make_caller_options()

        propagated = _helpers._inherit_universe_in_client_options(
            TPC_UNIVERSE, caller_options
        )

        assert propagated is not None
        assert propagated.universe_domain == TPC_UNIVERSE
        assert propagated.quota_project_id == expected_quota_project
        if isinstance(caller_options, MappingProxyType):
            assert dict(caller_options) == {"quota_project_id": expected_quota_project}
        elif isinstance(caller_options, dict):
            assert caller_options == {"quota_project_id": expected_quota_project}
        else:
            assert caller_options.universe_domain is None
            assert caller_options.quota_project_id == expected_quota_project

    @pytest.mark.parametrize(
        "make_caller_options",
        [
            pytest.param(
                lambda: client_options_lib.ClientOptions(quota_project_id="qp-1"),
                id="client_options_obj",
            ),
            pytest.param(
                lambda: {"quota_project_id": "qp-2"},
                id="client_options_dict",
            ),
            pytest.param(
                lambda: MappingProxyType({"quota_project_id": "qp-3"}),
                id="client_options_mapping_proxy",
            ),
        ],
    )
    def test_ensure_bqstorage_client_inherits_universe_without_mutating_caller_options(
        self, assert_no_googleapis_calls, tpc_client, make_caller_options
    ):
        caller_options = make_caller_options()

        bqs_client = tpc_client._ensure_bqstorage_client(client_options=caller_options)

        assert bqs_client is not None
        assert bqs_client.universe_domain == TPC_UNIVERSE
        assert getattr(caller_options, "universe_domain", None) is None
        if isinstance(caller_options, (dict, MappingProxyType)):
            assert "universe_domain" not in caller_options

    def test_get_client_universe_accepts_non_dict_mapping(self):
        assert (
            _helpers._get_client_universe(
                MappingProxyType({"universe_domain": TPC_UNIVERSE})
            )
            == TPC_UNIVERSE
        )

    @pytest.mark.parametrize(
        "make_options",
        [
            pytest.param(lambda: None, id="none_options"),
            pytest.param(dict, id="empty_dict_options"),
            pytest.param(
                client_options_lib.ClientOptions,
                id="empty_client_options_obj",
            ),
        ],
    )
    def test_explicit_gdu_parent_overrides_tpc_env_var_in_bqstorage_client(
        self, bigquery_storage, monkeypatch, make_options
    ):
        monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", TPC_UNIVERSE)
        gdu_creds = make_fake_credentials(DEFAULT_UNIVERSE)
        client = bigquery.Client(
            project=DEFAULT_PROJECT_ID,
            credentials=gdu_creds,
            client_options={"universe_domain": DEFAULT_UNIVERSE},
        )

        bqstorage_client = client._ensure_bqstorage_client(
            client_options=make_options()
        )
        try:
            assert bqstorage_client is not None
            assert bqstorage_client.universe_domain == DEFAULT_UNIVERSE
            assert "googleapis.com" in bqstorage_client.api_endpoint
        finally:
            if bqstorage_client is not None:
                bqstorage_client.transport.close()

    def test_default_gdu_parent_without_env_var_leaves_child_universe_unset(self):
        empty_obj = client_options_lib.ClientOptions()
        from_none = _helpers._inherit_universe_in_client_options(DEFAULT_UNIVERSE, None)
        from_dict = _helpers._inherit_universe_in_client_options(DEFAULT_UNIVERSE, {})
        from_obj = _helpers._inherit_universe_in_client_options(
            DEFAULT_UNIVERSE, empty_obj
        )

        assert from_none is None
        assert from_dict is not None
        assert from_dict.universe_domain is None
        assert from_obj is empty_obj
        assert from_obj.universe_domain is None

    def test_default_gdu_parent_preserves_explicit_empty_string_child_universe(
        self,
    ):
        caller_dict: dict[str, Any] = {"universe_domain": ""}
        caller_obj = client_options_lib.ClientOptions(universe_domain="")

        from_dict = _helpers._inherit_universe_in_client_options(
            DEFAULT_UNIVERSE, caller_dict
        )
        from_obj = _helpers._inherit_universe_in_client_options(
            DEFAULT_UNIVERSE, caller_obj
        )

        assert from_dict is not None
        assert from_dict.universe_domain == ""
        assert from_obj is caller_obj
        assert from_obj.universe_domain == ""
        assert caller_dict == {"universe_domain": ""}

    @pytest.mark.parametrize(
        ("field", "value"),
        [
            pytest.param(
                "credentials_file", "/tmp/fake-creds.json", id="credentials_file"
            ),
            pytest.param("api_key", "fake-api-key", id="api_key"),
        ],
    )
    def test_ensure_bqstorage_client_clears_credentials_file_and_api_key(
        self, bigquery_storage, assert_no_googleapis_calls, field, value
    ):
        tpc_creds = make_fake_credentials(TPC_UNIVERSE)
        client = bigquery.Client(
            project=DEFAULT_PROJECT_ID,
            credentials=tpc_creds,
            client_options={"universe_domain": TPC_UNIVERSE},
        )
        if field == "credentials_file":
            with pytest.warns(DeprecationWarning, match="credentials_file"):
                caller_opts = client_options_lib.ClientOptions(**{field: value})
        else:
            caller_opts = client_options_lib.ClientOptions(**{field: value})

        bqstorage_client = client._ensure_bqstorage_client(client_options=caller_opts)

        assert bqstorage_client is not None
        assert bqstorage_client.universe_domain == TPC_UNIVERSE
        assert getattr(caller_opts, field) == value

    @pytest.mark.parametrize("later_env_value", [None, ""])
    def test_ensure_bqstorage_client_preserves_universe_after_env_change(
        self, bigquery_storage, monkeypatch, assert_no_googleapis_calls, later_env_value
    ):
        monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", TPC_UNIVERSE)
        tpc_creds = make_fake_credentials(TPC_UNIVERSE)
        with mock.patch.object(
            google.auth,
            "default",
            autospec=True,
            spec_set=True,
            return_value=(tpc_creds, DEFAULT_PROJECT_ID),
        ):
            client = bigquery.Client(project=DEFAULT_PROJECT_ID)

        if later_env_value is None:
            monkeypatch.delenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", raising=False)
        else:
            monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", later_env_value)

        bqstorage_client = client._ensure_bqstorage_client()

        assert bqstorage_client is not None
        assert bqstorage_client.universe_domain == TPC_UNIVERSE
        assert TPC_UNIVERSE in bqstorage_client.api_endpoint

    @pytest.mark.parametrize(
        "child_options",
        [
            pytest.param(
                client_options_lib.ClientOptions(universe_domain=OTHER_TPC_UNIVERSE),
                id="client_options_obj",
            ),
            pytest.param(
                {"universe_domain": OTHER_TPC_UNIVERSE},
                id="client_options_dict",
            ),
        ],
    )
    def test_explicit_child_universe_domain_is_preserved_with_anon_creds(
        self, bigquery_storage, assert_no_googleapis_calls, child_options
    ):
        anon = auth_credentials.AnonymousCredentials()
        client = bigquery.Client(
            project=DEFAULT_PROJECT_ID,
            credentials=anon,
            client_options={"universe_domain": TPC_UNIVERSE},
        )

        bqstorage_client = client._ensure_bqstorage_client(client_options=child_options)

        assert bqstorage_client is not None
        assert bqstorage_client.universe_domain == OTHER_TPC_UNIVERSE
        assert OTHER_TPC_UNIVERSE in bqstorage_client.api_endpoint

    def test_conflicting_child_universe_domain_fails_closed(
        self, assert_no_googleapis_calls, tpc_client
    ):
        with pytest.raises(
            UniverseMismatchError,
            match=rf"\({OTHER_TPC_UNIVERSE}\).*\({TPC_UNIVERSE}\)",
        ):
            tpc_client._ensure_bqstorage_client(
                client_options={"universe_domain": OTHER_TPC_UNIVERSE}
            )

    @pytest.mark.parametrize(
        "api_endpoint",
        [
            pytest.param(TPC_BQ_API_ENDPOINT, id="exact_default_tpc_endpoint"),
            pytest.param(
                f"{TPC_BQ_API_ENDPOINT}/",
                id="trailing_slash_default_tpc_endpoint",
            ),
        ],
    )
    def test_default_universe_api_endpoint_is_not_treated_as_custom(
        self,
        bigquery_storage,
        monkeypatch,
        assert_no_googleapis_calls,
        recwarn,
        api_endpoint,
    ):
        monkeypatch.setenv("BIGQUERY_EMULATOR_HOST", EMULATOR_HOST)
        creds = make_fake_credentials(TPC_UNIVERSE)
        client = bigquery.Client(
            project=DEFAULT_PROJECT_ID,
            credentials=creds,
            client_options={
                "universe_domain": TPC_UNIVERSE,
                "api_endpoint": api_endpoint,
            },
        )

        bqstorage_client = client._ensure_bqstorage_client()

        assert not recwarn
        assert bqstorage_client is not None
        assert bqstorage_client.universe_domain == TPC_UNIVERSE
        assert TPC_UNIVERSE in bqstorage_client.api_endpoint

    @pytest.mark.parametrize(
        "emulator_host",
        [
            pytest.param("", id="empty_string"),
            pytest.param(
                "https://bigquery.googleapis.com/",
                id="default_host_with_trailing_slash",
            ),
        ],
    )
    def test_non_custom_emulator_host_env_var_is_not_treated_as_custom(
        self,
        bigquery_storage,
        monkeypatch,
        assert_no_googleapis_calls,
        recwarn,
        emulator_host,
    ):
        monkeypatch.setenv("BIGQUERY_EMULATOR_HOST", emulator_host)
        client = bigquery.Client(
            project=DEFAULT_PROJECT_ID,
            credentials=make_fake_credentials(TPC_UNIVERSE),
            client_options={"universe_domain": TPC_UNIVERSE},
        )

        bqstorage_client = client._ensure_bqstorage_client()

        assert not recwarn
        assert bqstorage_client is not None
        assert bqstorage_client.universe_domain == TPC_UNIVERSE

    def test_custom_api_endpoint_without_bqstorage_endpoint_warns_via_dbapi(
        self, assert_no_googleapis_calls, custom_endpoint_client
    ):
        with pytest.warns(UserWarning, match=r"custom BigQuery api_endpoint.*REST"):
            conn = dbapi.connect(client=custom_endpoint_client)

        assert conn._bqstorage_client is None

    def test_emulator_host_in_tpc_universe_warns_and_falls_back_to_rest(
        self, bigquery_storage, monkeypatch, assert_no_googleapis_calls
    ):
        monkeypatch.setenv("BIGQUERY_EMULATOR_HOST", EMULATOR_HOST)
        anon = auth_credentials.AnonymousCredentials()
        client = bigquery.Client(
            project=DEFAULT_PROJECT_ID,
            credentials=anon,
            client_options={"universe_domain": TPC_UNIVERSE},
        )

        assert client._connection.API_BASE_URL == EMULATOR_HOST
        with pytest.warns(UserWarning, match=r"BIGQUERY_EMULATOR_HOST.*REST"):
            bqstorage_client = client._ensure_bqstorage_client()

        assert bqstorage_client is None

    @pytest.mark.parametrize(
        "bqs_options",
        [
            pytest.param(
                client_options_lib.ClientOptions(
                    api_endpoint=TPC_BQSTORAGE_API_ENDPOINT
                ),
                id="client_options_obj",
            ),
            pytest.param(
                {"api_endpoint": TPC_BQSTORAGE_API_ENDPOINT},
                id="client_options_dict",
            ),
        ],
    )
    def test_custom_api_endpoint_allows_explicit_bqstorage_api_endpoint(
        self, assert_no_googleapis_calls, custom_endpoint_client, bqs_options
    ):
        bqstorage_client = custom_endpoint_client._ensure_bqstorage_client(
            client_options=bqs_options
        )

        assert bqstorage_client is not None
        assert TPC_UNIVERSE in bqstorage_client.api_endpoint
        assert "googleapis.com" not in bqstorage_client.api_endpoint

    def test_custom_api_endpoint_preserves_explicit_bqstorage_client_without_warning(
        self,
        bigquery_storage,
        assert_no_googleapis_calls,
        recwarn,
        custom_endpoint_client,
    ):
        existing_bqs = mock.create_autospec(
            bigquery_storage.BigQueryReadClient, instance=True, spec_set=True
        )

        result = custom_endpoint_client._ensure_bqstorage_client(
            bqstorage_client=existing_bqs
        )

        assert not recwarn
        assert result is existing_bqs

    def test_to_arrow_falls_back_cleanly_to_rest_on_custom_api_endpoint(
        self, assert_no_googleapis_calls, custom_endpoint_client
    ):
        pytest.importorskip("numpy")
        pyarrow = pytest.importorskip("pyarrow")

        fields = [schema.SchemaField("name", "STRING", mode="REQUIRED")]
        rows = [{"f": [{"v": "Alice"}]}]
        api_request = mock.create_autospec(
            custom_endpoint_client._connection.api_request,
            spec_set=True,
            return_value={"rows": rows},
        )

        row_iter = bq_table.RowIterator(
            custom_endpoint_client,
            api_request,
            (
                f"/projects/{DEFAULT_PROJECT_ID}"
                f"/datasets/{DEFAULT_DATASET_ID}"
                f"/tables/{DEFAULT_TABLE_ID}/data"
            ),
            fields,
            table=bq_table.TableReference.from_string(
                f"{DEFAULT_PROJECT_ID}.{DEFAULT_DATASET_ID}.{DEFAULT_TABLE_ID}"
            ),
            total_rows=1,
        )

        with pytest.warns(UserWarning, match=r"custom BigQuery api_endpoint.*REST"):
            arrow_tbl = row_iter.to_arrow(create_bqstorage_client=True)

        assert isinstance(arrow_tbl, pyarrow.Table)
        assert arrow_tbl.to_pydict() == {"name": ["Alice"]}

    def test_to_arrow_raises_clear_error_on_multi_page_custom_api_endpoint(
        self, assert_no_googleapis_calls, custom_endpoint_client
    ):
        pytest.importorskip("numpy")
        pytest.importorskip("pyarrow")
        from google.cloud.bigquery import _arrow_query

        fields = [schema.SchemaField("name", "STRING", mode="REQUIRED")]
        api_request = mock.create_autospec(
            custom_endpoint_client._connection.api_request,
            spec_set=True,
        )

        row_iter = bq_table.RowIterator(
            custom_endpoint_client,
            api_request,
            (
                f"/projects/{DEFAULT_PROJECT_ID}"
                f"/datasets/{DEFAULT_DATASET_ID}"
                f"/tables/{DEFAULT_TABLE_ID}/data"
            ),
            fields,
            table=bq_table.TableReference.from_string(
                f"{DEFAULT_PROJECT_ID}.{DEFAULT_DATASET_ID}.{DEFAULT_TABLE_ID}"
            ),
            first_page_response={"jobComplete": True, "pageToken": "next-page"},
        )

        with (
            pytest.warns(UserWarning, match=r"custom BigQuery api_endpoint.*REST"),
            pytest.raises(
                ValueError,
                match=r"custom BigQuery api_endpoint or BIGQUERY_EMULATOR_HOST",
            ),
        ):
            list(_arrow_query.download_arrow_from_job(row_iter))


def _make_test_compute_credentials():
    class _TestComputeCredentials(compute_engine.Credentials):
        @property
        def universe_domain(self) -> str:
            if not self._universe_domain_cached:  # pragma: NO COVER
                raise AssertionError("MDS should not be queried during init")
            return self._universe_domain

    return _TestComputeCredentials()


def test_validate_universe_skips_uncached_compute_engine_credentials():
    gce_creds = _make_test_compute_credentials()
    gce_creds._universe_domain_cached = False

    _helpers._validate_universe(TPC_UNIVERSE, gce_creds)


def test_validate_universe_raises_for_cached_mismatched_compute_engine_credentials():
    gce_creds = _make_test_compute_credentials()
    gce_creds._universe_domain_cached = True
    gce_creds._universe_domain = DEFAULT_UNIVERSE

    with pytest.raises(
        UniverseMismatchError,
        match=rf"\({TPC_UNIVERSE}\).*\({DEFAULT_UNIVERSE}\)",
    ):
        _helpers._validate_universe(TPC_UNIVERSE, gce_creds)


class _LegacyCredsWithoutUniverse:
    pass


class _NonStrUniverseCreds:
    universe_domain = 123


def test_validate_universe_skips_none_credentials():
    _helpers._validate_universe(TPC_UNIVERSE, None)


@pytest.mark.parametrize(
    "credentials",
    [
        pytest.param(_LegacyCredsWithoutUniverse(), id="missing_universe_domain_attr"),
        pytest.param(_NonStrUniverseCreds(), id="non_str_universe_domain_attr"),
    ],
)
def test_validate_universe_fails_closed_for_missing_or_non_str_universe(credentials):
    with pytest.raises(UniverseMismatchError):
        _helpers._validate_universe(TPC_UNIVERSE, credentials)


def test_validate_universe_skips_async_anonymous_credentials():
    aio_creds = pytest.importorskip("google.auth.aio.credentials")
    _helpers._validate_universe(TPC_UNIVERSE, aio_creds.AnonymousCredentials())


def test_validate_universe_fails_closed_for_non_str_universe_on_gdu():
    with pytest.raises(UniverseMismatchError):
        _helpers._validate_universe(DEFAULT_UNIVERSE, _NonStrUniverseCreds())
