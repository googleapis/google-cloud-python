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
"""Unit tests for the accelerator credential-safety guardrail: which auth
configuration the client forwards to the daemon vs. falls back to native for.
These exercise pure helpers on the async client without spinning up a full
client or event loop."""

from types import SimpleNamespace
from unittest import mock

import google.auth
import google.auth.credentials
import pytest
from google.api_core.client_options import ClientOptions
from google.auth import (
    compute_engine,
    external_account_authorized_user,
    identity_pool,
    impersonated_credentials,
)
from google.auth import (
    exceptions as auth_exceptions,
)
from google.oauth2 import (
    credentials as oauth2_credentials,
)
from google.oauth2 import (
    gdch_credentials,
    service_account,
)

import google.cloud.bigtable
from google.cloud.bigtable.data._async import client as _async_client_mod
from google.cloud.bigtable.data._async.client import (
    _UNSET,
    BigtableDataClientAsync,
)
from google.cloud.bigtable.data._sync_autogen import client as _sync_client_mod
from google.cloud.bigtable.data._sync_autogen.client import BigtableDataClient


def _bare_client(cls=BigtableDataClientAsync, unset=_UNSET):
    """A client instance that skips __init__ (no network / event loop)."""
    c = object.__new__(cls)
    c._cached_principal = unset
    c._cached_cred_type = unset
    return c


class _FakeCreds:
    """Stand-in credential exposing (or not) a service_account_email."""

    def __init__(self, email=None):
        if email is not None:
            self.service_account_email = email


_CLIENT_MODS = [
    pytest.param(
        (
            _async_client_mod.BigtableDataClientAsync,
            _async_client_mod._DataApiTargetAsync,
            _async_client_mod._AcceleratorIdentityError,
            _async_client_mod._UNSET,
        ),
        id="async",
    ),
    pytest.param(
        (
            _sync_client_mod.BigtableDataClient,
            _sync_client_mod._DataApiTarget,
            _sync_client_mod._AcceleratorIdentityError,
            _sync_client_mod._UNSET,
        ),
        id="sync",
    ),
]


class TestInitAcceleratorConfig:
    def test_no_config_forwards_default_scopes(self):
        c = _bare_client()
        c._init_accelerator_config(explicit_credentials=False, client_options=None)
        assert c._accelerator_blocked_reason is None
        assert "--scopes" in c._accelerator_flags
        assert c._accelerator_env == {}

    def test_explicit_credentials_blocks(self):
        c = _bare_client()
        c._init_accelerator_config(explicit_credentials=True, client_options=None)
        assert c._accelerator_blocked_reason is not None
        assert "credentials" in c._accelerator_blocked_reason

    def test_api_key_blocks(self):
        c = _bare_client()
        c._init_accelerator_config(
            explicit_credentials=False, client_options=ClientOptions(api_key="AIzaKEY")
        )
        assert "api_key" in c._accelerator_blocked_reason

    def test_client_cert_source_blocks(self):
        c = _bare_client()
        c._init_accelerator_config(
            explicit_credentials=False,
            client_options=ClientOptions(client_cert_source=lambda: (b"", b"")),
        )
        assert "client_cert_source" in c._accelerator_blocked_reason

    def test_blocks_api_audience(self):
        c = _bare_client()
        c._init_accelerator_config(
            explicit_credentials=False,
            client_options=ClientOptions(
                api_audience="https://custom-audience.example.com"
            ),
        )
        assert "api_audience" in c._accelerator_blocked_reason
        assert c._accelerator_scopes == []

    @pytest.mark.parametrize(
        "raw_endpoint,expected",
        [
            ("custom.example.com", "custom.example.com:443"),
            ("https://custom.example.com", "custom.example.com:443"),
            ("https://custom.example.com/", "custom.example.com:443"),
            ("https://custom.example.com:443/", "custom.example.com:443"),
            ("custom.example.com:8443", "custom.example.com:8443"),
            ("[::1]", "[::1]:443"),
            ("[::1]:8443", "[::1]:8443"),
        ],
    )
    def test_normalizes_api_endpoint_default_port_and_trailing_slash(
        self, raw_endpoint, expected
    ):
        c = _bare_client()
        c._init_accelerator_config(
            explicit_credentials=False,
            client_options=ClientOptions(api_endpoint=raw_endpoint),
        )
        flags = c._accelerator_flags
        assert flags[flags.index("--data-endpoint") + 1] == expected

    def test_normalize_scopes_splits_whitespace_in_list(self):
        from google.cloud.bigtable.data._async.client import _normalize_scopes

        assert _normalize_scopes(["scope.a scope.b", "scope.c,scope.d"]) == frozenset(
            {"scope.a", "scope.b", "scope.c", "scope.d"}
        )

    def test_forwards_non_secret_knobs(self):
        c = _bare_client()
        opts = ClientOptions(
            scopes=["https://www.googleapis.com/auth/custom"],
            quota_project_id="quota-proj",
            api_endpoint="https://custom.example.com:443",
        )
        c._init_accelerator_config(explicit_credentials=False, client_options=opts)
        flags = c._accelerator_flags
        assert flags[flags.index("--scopes") + 1] == (
            "https://www.googleapis.com/auth/custom"
        )
        assert flags[flags.index("--quota-project") + 1] == "quota-proj"
        # api_endpoint is normalized to host:port (scheme stripped).
        assert flags[flags.index("--data-endpoint") + 1] == "custom.example.com:443"
        assert c._accelerator_blocked_reason is None

    def test_credentials_file_forwarded_as_env_path(self):
        c = _bare_client()
        c._init_accelerator_config(
            explicit_credentials=False,
            client_options=ClientOptions(credentials_file="/path/to/key.json"),
        )
        assert c._accelerator_env["GOOGLE_APPLICATION_CREDENTIALS"] == (
            "/path/to/key.json"
        )
        # The path is not a "secret" that blocks acceleration.
        assert c._accelerator_blocked_reason is None

    def test_caller_user_agent_forwarded(self):
        c = _bare_client()
        c._init_accelerator_config(explicit_credentials=False, client_options=None)
        flags = c._accelerator_flags
        expected = f"python-v{google.cloud.bigtable.__version__}"
        assert flags[flags.index("--user-agent") + 1] == expected

    def test_caller_user_agent_not_built_when_blocked(self):
        # Blocked means the daemon never starts, so no flag list is ever
        # consumed; building one would be dead work.
        c = _bare_client()
        c._init_accelerator_config(explicit_credentials=True, client_options=None)
        assert c._accelerator_blocked_reason is not None
        assert c._accelerator_flags == []

    @pytest.mark.parametrize("client_mod", _CLIENT_MODS)
    def test_scopes_list_whitespace_trimmed_and_blank_dropped(self, client_mod):
        client_cls, _, _, unset = client_mod
        c = _bare_client(client_cls, unset)
        c._init_accelerator_config(
            explicit_credentials=False,
            client_options=ClientOptions(
                scopes=[
                    " https://www.googleapis.com/auth/bigtable.data ",
                    " https://www.googleapis.com/auth/cloud-platform",
                    "   ",
                    "",
                ]
            ),
        )
        expected = [
            "https://www.googleapis.com/auth/bigtable.data",
            "https://www.googleapis.com/auth/cloud-platform",
        ]
        assert c._accelerator_scopes == expected
        flags = c._accelerator_flags
        assert flags[flags.index("--scopes") + 1] == ",".join(expected)

    @pytest.mark.parametrize("client_mod", _CLIENT_MODS)
    def test_scopes_string_not_exploded_into_characters(self, client_mod):
        client_cls, _, _, unset = client_mod
        single = "https://www.googleapis.com/auth/bigtable.data"
        c1 = _bare_client(client_cls, unset)
        c1._init_accelerator_config(
            explicit_credentials=False,
            client_options=ClientOptions(scopes=single),
        )
        assert c1._accelerator_scopes == [single]
        flags1 = c1._accelerator_flags
        assert flags1[flags1.index("--scopes") + 1] == single

        multi = (
            "https://www.googleapis.com/auth/bigtable.data, "
            "https://www.googleapis.com/auth/cloud-platform"
        )
        c2 = _bare_client(client_cls, unset)
        c2._init_accelerator_config(
            explicit_credentials=False,
            client_options=ClientOptions(scopes=multi),
        )
        expected = [
            "https://www.googleapis.com/auth/bigtable.data",
            "https://www.googleapis.com/auth/cloud-platform",
        ]
        assert c2._accelerator_scopes == expected
        flags2 = c2._accelerator_flags
        assert flags2[flags2.index("--scopes") + 1] == ",".join(expected)

    @pytest.mark.parametrize("client_mod", _CLIENT_MODS)
    def test_scopes_blank_falls_back_to_default_auth_scopes(self, client_mod):
        client_cls, _, _, unset = client_mod
        default_scopes = list(_async_client_mod.TransportType.AUTH_SCOPES)
        for blank in (["   ", ""], "   ,  "):
            c = _bare_client(client_cls, unset)
            c._init_accelerator_config(
                explicit_credentials=False,
                client_options=ClientOptions(scopes=blank),
            )
            assert c._accelerator_scopes == default_scopes
            flags = c._accelerator_flags
            assert flags[flags.index("--scopes") + 1] == ",".join(default_scopes)


class TestResolvePrincipal:
    def test_service_account_email(self):
        c = _bare_client()
        c._credentials = _FakeCreds(email="svc@proj.iam.gserviceaccount.com")
        assert c._resolve_principal() == "svc@proj.iam.gserviceaccount.com"

    def test_no_email_returns_none(self):
        c = _bare_client()
        c._credentials = _FakeCreds()  # e.g. plain gcloud user ADC
        assert c._resolve_principal() is None

    def test_default_email_returns_none(self):
        c = _bare_client()
        c._credentials = _FakeCreds(email="default")
        assert c._resolve_principal() is None

    def test_cached_across_calls(self):
        c = _bare_client()
        c._credentials = _FakeCreds(email="svc@proj.iam.gserviceaccount.com")
        assert c._resolve_principal() == "svc@proj.iam.gserviceaccount.com"
        # A later credential swap does not change the memoized principal.
        c._credentials = _FakeCreds(email="other@proj.iam.gserviceaccount.com")
        assert c._resolve_principal() == "svc@proj.iam.gserviceaccount.com"

    def test_compute_engine_refresh(self):
        # Compute Engine credentials only expose the email after a refresh
        # against the metadata server (email defaults to "default" until then).
        creds = compute_engine.Credentials()
        assert creds.service_account_email == "default"

        def fake_refresh(request):
            creds._service_account_email = "compute-sa@proj.iam.gserviceaccount.com"

        creds.refresh = fake_refresh
        c = _bare_client()
        c._credentials = creds
        assert c._resolve_principal() == "compute-sa@proj.iam.gserviceaccount.com"


# Matching scopes and credential type on both sides by default, so
# principal-focused tests exercise only the principal branch.
_SCOPES = ["https://www.googleapis.com/auth/bigtable.data"]
_CRED_TYPE = "service_account"


@pytest.mark.parametrize("client_mod", _CLIENT_MODS)
class TestResolveCredentialType:
    @pytest.mark.parametrize(
        ("cred_cls", "expected_type"),
        [
            (service_account.Credentials, "service_account"),
            (impersonated_credentials.Credentials, "impersonated_service_account"),
            (identity_pool.Credentials, "external_account"),
            (oauth2_credentials.Credentials, "authorized_user"),
            (
                external_account_authorized_user.Credentials,
                "external_account_authorized_user",
            ),
            (gdch_credentials.ServiceAccountCredentials, "gdch_service_account"),
            (compute_engine.Credentials, "gce_metadata"),
        ],
    )
    def test_known_credential_types(self, client_mod, cred_cls, expected_type):
        client_cls, _, _, unset = client_mod
        c = _bare_client(client_cls, unset)
        c._credentials = object.__new__(cred_cls)
        assert c._resolve_credential_type() == expected_type

    def test_none_and_unknown_credentials_return_none(self, client_mod):
        client_cls, _, _, unset = client_mod
        c = _bare_client(client_cls, unset)
        c._credentials = None
        assert c._resolve_credential_type() is None

        c2 = _bare_client(client_cls, unset)
        c2._credentials = _FakeCreds(email="svc@proj.iam.gserviceaccount.com")
        assert c2._resolve_credential_type() is None

    def test_cached_across_calls(self, client_mod):
        client_cls, _, _, unset = client_mod
        c = _bare_client(client_cls, unset)
        c._credentials = object.__new__(service_account.Credentials)
        assert c._resolve_credential_type() == "service_account"
        c._credentials = object.__new__(compute_engine.Credentials)
        assert c._resolve_credential_type() == "service_account"


class _FakeServer:
    _OMIT = object()

    def __init__(
        self,
        principal,
        cred_type=_CRED_TYPE,
        scopes=_SCOPES,
        missing=False,
        read_raises=None,
        raw_identity=_OMIT,
    ):
        self._principal = principal
        self._cred_type = cred_type
        self._scopes = scopes
        self._missing = missing
        self._read_raises = read_raises
        self._raw_identity = raw_identity

    def read_identity(self):
        if self._read_raises is not None:
            raise self._read_raises
        if self._raw_identity is not self._OMIT:
            return self._raw_identity
        if self._missing:
            return {}
        doc = {"principal": self._principal, "scopes": self._scopes}
        if self._cred_type is not self._OMIT:
            doc["type"] = self._cred_type
        return doc


def _verify(
    client_principal,
    daemon_principal,
    missing=False,
    client_type=_CRED_TYPE,
    daemon_type=_CRED_TYPE,
    client_scopes=_SCOPES,
    daemon_scopes=_SCOPES,
    raw_identity=_FakeServer._OMIT,
    client_cls=BigtableDataClientAsync,
):
    """Invoke the client's verify helper against fake client/server doubles."""
    client = SimpleNamespace(
        _resolve_principal=lambda: client_principal,
        _resolve_credential_type=lambda: client_type,
        _accelerator_scopes=client_scopes,
    )
    server = _FakeServer(
        daemon_principal,
        cred_type=daemon_type,
        scopes=daemon_scopes,
        missing=missing,
        raw_identity=raw_identity,
    )
    client_cls._verify_daemon_identity(client, server)


@pytest.mark.parametrize("client_mod", _CLIENT_MODS)
class TestVerifyDaemonIdentity:
    def test_match_proceeds(self, client_mod):
        client_cls, _, _, _ = client_mod
        _verify(
            "svc@proj.iam.gserviceaccount.com",
            "svc@proj.iam.gserviceaccount.com",
            client_cls=client_cls,
        )

    def test_read_identity_error_falls_back(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        client = SimpleNamespace(
            _resolve_principal=lambda: "svc@proj.iam.gserviceaccount.com",
            _resolve_credential_type=lambda: _CRED_TYPE,
            _accelerator_scopes=_SCOPES,
        )
        for exc in (RuntimeError("no identity.json"), ValueError("bad json")):
            server = _FakeServer(None, read_raises=exc)
            with pytest.raises(err_cls):
                client_cls._verify_daemon_identity(client, server)

    def test_non_dict_identity_falls_back(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        for bad in (None, ["not", "a", "dict"], "string", 123):
            with pytest.raises(err_cls, match="expected a JSON object"):
                _verify(
                    "svc@proj.iam.gserviceaccount.com",
                    "svc@proj.iam.gserviceaccount.com",
                    raw_identity=bad,
                    client_cls=client_cls,
                )

    def test_mismatch_raises(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        with pytest.raises(err_cls, match="identity mismatch"):
            _verify(
                "svc-a@proj.iam.gserviceaccount.com",
                "svc-b@proj.iam.gserviceaccount.com",
                client_cls=client_cls,
            )

    def test_credential_type_mismatch_same_principal_raises(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        with pytest.raises(err_cls, match="credential type"):
            _verify(
                "svc@proj.iam.gserviceaccount.com",
                "svc@proj.iam.gserviceaccount.com",
                client_type="gce_metadata",
                daemon_type="service_account",
                client_cls=client_cls,
            )

    def test_daemon_missing_credential_type_falls_back(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        with pytest.raises(err_cls, match="credential type is unknown on the daemon"):
            _verify(
                "svc@proj.iam.gserviceaccount.com",
                "svc@proj.iam.gserviceaccount.com",
                daemon_type=_FakeServer._OMIT,
                client_cls=client_cls,
            )

    def test_client_unknown_credential_type_falls_back(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        with pytest.raises(err_cls, match="credential type is unknown on this client"):
            _verify(
                "svc@proj.iam.gserviceaccount.com",
                "svc@proj.iam.gserviceaccount.com",
                client_type=None,
                client_cls=client_cls,
            )

    def test_client_unknown_falls_back(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        with pytest.raises(err_cls):
            _verify(None, "svc@proj.iam.gserviceaccount.com", client_cls=client_cls)

    def test_daemon_unknown_falls_back(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        with pytest.raises(err_cls):
            _verify("svc@proj.iam.gserviceaccount.com", None, client_cls=client_cls)

    def test_daemon_missing_principal_falls_back(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        with pytest.raises(err_cls):
            _verify(
                "svc@proj.iam.gserviceaccount.com",
                None,
                missing=True,
                client_cls=client_cls,
            )

    def test_scope_match_ignores_order_and_dupes(self, client_mod):
        client_cls, _, _, _ = client_mod
        _verify(
            "svc@proj.iam.gserviceaccount.com",
            "svc@proj.iam.gserviceaccount.com",
            client_scopes=["scope-a", "scope-b"],
            daemon_scopes=["scope-b", "scope-a", "scope-a"],
            client_cls=client_cls,
        )

    def test_scope_list_whitespace_and_comma_elements_match(self, client_mod):
        client_cls, _, _, _ = client_mod
        _verify(
            "svc@proj.iam.gserviceaccount.com",
            "svc@proj.iam.gserviceaccount.com",
            client_scopes=[" scope-a ", "scope-b, scope-c "],
            daemon_scopes=["scope-a", "scope-b", "scope-c"],
            client_cls=client_cls,
        )

    def test_scope_string_and_non_iterable_handled(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        _verify(
            "svc@proj.iam.gserviceaccount.com",
            "svc@proj.iam.gserviceaccount.com",
            client_scopes="scope-a, scope-b",
            daemon_scopes="scope-b scope-a",
            client_cls=client_cls,
        )
        with pytest.raises(err_cls, match="effective scopes are unknown"):
            _verify(
                "svc@proj.iam.gserviceaccount.com",
                "svc@proj.iam.gserviceaccount.com",
                daemon_scopes=123,
                client_cls=client_cls,
            )

    def test_scope_mismatch_raises(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        with pytest.raises(err_cls, match="scope mismatch"):
            _verify(
                "svc@proj.iam.gserviceaccount.com",
                "svc@proj.iam.gserviceaccount.com",
                client_scopes=["https://www.googleapis.com/auth/bigtable.data"],
                daemon_scopes=["https://www.googleapis.com/auth/cloud-platform"],
                client_cls=client_cls,
            )

    def test_daemon_missing_scopes_falls_back(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        with pytest.raises(err_cls):
            _verify(
                "svc@proj.iam.gserviceaccount.com",
                "svc@proj.iam.gserviceaccount.com",
                daemon_scopes=[],
                client_cls=client_cls,
            )

    def test_client_missing_scopes_falls_back(self, client_mod):
        client_cls, _, err_cls, _ = client_mod
        with pytest.raises(err_cls):
            _verify(
                "svc@proj.iam.gserviceaccount.com",
                "svc@proj.iam.gserviceaccount.com",
                client_scopes=[],
                client_cls=client_cls,
            )


class _ScopedFakeCredentials(
    google.auth.credentials.Scoped, google.auth.credentials.Credentials
):
    def __init__(self, email="sa@file-project.iam.gserviceaccount.com"):
        super().__init__()
        self.service_account_email = email
        self._universe_domain = "googleapis.com"

    @property
    def universe_domain(self):
        return self._universe_domain

    @property
    def requires_scopes(self):
        return False

    def with_scopes(self, scopes, default_scopes=None):
        return self

    def with_quota_project(self, quota_project_id):
        return self

    def refresh(self, request):
        self.token = "fake-token"


class TestCredentialsFileProjectResolution:
    """Verify that ClientOptions(credentials_file=...) resolves client.project
    from the credentials file rather than ambient ADC."""

    def test_sync_resolves_project_from_credentials_file_instead_of_adc(
        self, monkeypatch
    ):
        monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
        monkeypatch.delenv("GCLOUD_PROJECT", raising=False)
        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)

        file_creds = _ScopedFakeCredentials()
        adc_creds = _ScopedFakeCredentials(
            "adc@ambient-project.iam.gserviceaccount.com"
        )

        with (
            mock.patch.object(
                google.auth,
                "load_credentials_from_file",
                return_value=(file_creds, "project-from-credentials-file"),
            ) as mock_load_file,
            mock.patch.object(
                google.auth,
                "default",
                return_value=(adc_creds, "ambient-adc-project"),
            ) as mock_adc,
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.BigtableMetricsExporter"
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.GoogleCloudMetricsHandler"
            ),
            mock.patch.object(BigtableDataClient, "_start_background_channel_refresh"),
        ):
            client = BigtableDataClient(
                client_options=ClientOptions(credentials_file="/fake/sa_key.json"),
                use_accelerator=False,
            )
            try:
                assert client.project == "project-from-credentials-file"
                assert client._accelerator_blocked_reason is None
                assert (
                    client._accelerator_env.get("GOOGLE_APPLICATION_CREDENTIALS")
                    == "/fake/sa_key.json"
                )
                mock_adc.assert_not_called()
                assert mock_load_file.call_args_list[0] == mock.call(
                    "/fake/sa_key.json",
                    scopes=None,
                    default_scopes=_sync_client_mod.TransportType.AUTH_SCOPES,
                )
            finally:
                client.close()

    def test_sync_credentials_file_succeeds_without_ambient_adc(self, monkeypatch):
        monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
        monkeypatch.delenv("GCLOUD_PROJECT", raising=False)
        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)

        file_creds = _ScopedFakeCredentials()

        with (
            mock.patch.object(
                google.auth,
                "load_credentials_from_file",
                return_value=(file_creds, "project-from-credentials-file"),
            ),
            mock.patch.object(
                google.auth,
                "default",
                side_effect=auth_exceptions.DefaultCredentialsError("No ADC"),
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.BigtableMetricsExporter"
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.GoogleCloudMetricsHandler"
            ),
            mock.patch.object(BigtableDataClient, "_start_background_channel_refresh"),
        ):
            client = BigtableDataClient(
                client_options=ClientOptions(credentials_file="/fake/sa_key.json"),
                use_accelerator=False,
            )
            try:
                assert client.project == "project-from-credentials-file"
            finally:
                client.close()

    def test_sync_credentials_file_respects_env_project_override(self, monkeypatch):
        monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "env-override-project")
        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)

        file_creds = _ScopedFakeCredentials()

        with (
            mock.patch.object(
                google.auth,
                "load_credentials_from_file",
                return_value=(file_creds, "project-from-credentials-file"),
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.BigtableMetricsExporter"
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.GoogleCloudMetricsHandler"
            ),
            mock.patch.object(BigtableDataClient, "_start_background_channel_refresh"),
        ):
            client = BigtableDataClient(
                client_options=ClientOptions(credentials_file="/fake/sa_key.json"),
                use_accelerator=False,
            )
            try:
                assert client.project == "env-override-project"
            finally:
                client.close()

    @pytest.mark.asyncio
    async def test_async_resolves_project_from_credentials_file_without_adc(
        self, monkeypatch
    ):
        monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
        monkeypatch.delenv("GCLOUD_PROJECT", raising=False)
        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)

        file_creds = _ScopedFakeCredentials()

        with (
            mock.patch.object(
                google.auth,
                "load_credentials_from_file",
                return_value=(file_creds, "project-from-credentials-file"),
            ),
            mock.patch.object(
                google.auth,
                "default",
                side_effect=auth_exceptions.DefaultCredentialsError("No ADC"),
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.BigtableMetricsExporter"
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.GoogleCloudMetricsHandler"
            ),
            mock.patch.object(
                BigtableDataClientAsync, "_start_background_channel_refresh"
            ),
        ):
            client = BigtableDataClientAsync(
                client_options=ClientOptions(credentials_file="/fake/sa_key.json"),
                use_accelerator=False,
            )
            try:
                assert client.project == "project-from-credentials-file"
            finally:
                await client.close()

    def test_sync_credentials_file_without_project_id_does_not_fall_back_to_adc(
        self, monkeypatch
    ):
        monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
        monkeypatch.delenv("GCLOUD_PROJECT", raising=False)
        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)

        file_creds = _ScopedFakeCredentials()
        adc_creds = _ScopedFakeCredentials(
            "adc@ambient-project.iam.gserviceaccount.com"
        )

        with (
            mock.patch.object(
                google.auth,
                "load_credentials_from_file",
                return_value=(file_creds, None),
            ),
            mock.patch.object(
                google.auth,
                "default",
                return_value=(adc_creds, "ambient-adc-project"),
            ) as mock_adc,
        ):
            with pytest.raises(EnvironmentError, match="credentials_file"):
                BigtableDataClient(
                    client_options=ClientOptions(
                        credentials_file="/fake/no_project_key.json"
                    ),
                    use_accelerator=False,
                )
            mock_adc.assert_not_called()

    @pytest.mark.asyncio
    async def test_async_credentials_file_without_project_id_does_not_fall_back_to_adc(
        self, monkeypatch
    ):
        monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
        monkeypatch.delenv("GCLOUD_PROJECT", raising=False)
        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)

        file_creds = _ScopedFakeCredentials()
        adc_creds = _ScopedFakeCredentials(
            "adc@ambient-project.iam.gserviceaccount.com"
        )

        with (
            mock.patch.object(
                google.auth,
                "load_credentials_from_file",
                return_value=(file_creds, None),
            ),
            mock.patch.object(
                google.auth,
                "default",
                return_value=(adc_creds, "ambient-adc-project"),
            ) as mock_adc,
        ):
            with pytest.raises(EnvironmentError, match="credentials_file"):
                BigtableDataClientAsync(
                    client_options=ClientOptions(
                        credentials_file="/fake/no_project_key.json"
                    ),
                    use_accelerator=False,
                )
            mock_adc.assert_not_called()

    def test_sync_dict_subclass_client_options_honored(self, monkeypatch):
        from collections import OrderedDict

        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)
        file_creds = _ScopedFakeCredentials()

        with (
            mock.patch.object(
                google.auth,
                "load_credentials_from_file",
                return_value=(file_creds, "project-from-file"),
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.BigtableMetricsExporter"
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.GoogleCloudMetricsHandler"
            ),
            mock.patch.object(BigtableDataClient, "_start_background_channel_refresh"),
        ):
            opts = OrderedDict(
                [
                    ("credentials_file", "/fake/sa_key.json"),
                    ("universe_domain", "googleapis.com"),
                    ("quota_project_id", "quota-proj"),
                    ("api_endpoint", "https://custom.example.com:443"),
                ]
            )
            client = BigtableDataClient(
                client_options=opts,
                use_accelerator=False,
            )
            try:
                assert client.project == "project-from-file"
                assert client.universe_domain == "googleapis.com"
                flags = client._accelerator_flags
                assert flags[flags.index("--quota-project") + 1] == "quota-proj"
                assert (
                    flags[flags.index("--data-endpoint") + 1]
                    == "custom.example.com:443"
                )
                assert (
                    client._accelerator_env.get("GOOGLE_APPLICATION_CREDENTIALS")
                    == "/fake/sa_key.json"
                )
            finally:
                client.close()

    @pytest.mark.asyncio
    async def test_async_dict_subclass_mtls_blocks_accelerator(self, monkeypatch):
        from collections import OrderedDict

        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)
        adc_creds = _ScopedFakeCredentials()

        with (
            mock.patch.object(
                google.auth,
                "default",
                return_value=(adc_creds, "my-project"),
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.BigtableMetricsExporter"
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.GoogleCloudMetricsHandler"
            ),
            mock.patch.object(
                BigtableDataClientAsync, "_start_background_channel_refresh"
            ),
        ):
            opts = OrderedDict([("client_cert_source", lambda: (b"cert", b"key"))])
            client = BigtableDataClientAsync(
                project="my-project",
                client_options=opts,
                use_accelerator=False,
            )
            try:
                assert client._accelerator_blocked_reason is not None
                assert "client_cert_source" in client._accelerator_blocked_reason
            finally:
                await client.close()

    @pytest.mark.parametrize(
        "env_universe,opt_universe,expected_universe",
        [
            (None, None, "googleapis.com"),
            ("custom.universe", None, "custom.universe"),
            ("custom.universe", "googleapis.com", "googleapis.com"),
            ("custom.universe", "other.universe", "other.universe"),
        ],
    )
    def test_start_accelerator_forwards_resolved_universe_domain(
        self, monkeypatch, env_universe, opt_universe, expected_universe
    ):
        if env_universe is None:
            monkeypatch.delenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", raising=False)
        else:
            monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", env_universe)
        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)
        adc_creds = _ScopedFakeCredentials()
        adc_creds._universe_domain = expected_universe
        captured_flags = []

        def fake_daemon(*, cli_flags, extra_env):
            captured_flags.extend(cli_flags)
            daemon = mock.MagicMock()
            daemon.uds_path = "/tmp/fake.sock"
            daemon.auth_secret = "secret"
            return daemon

        client_options = (
            ClientOptions(universe_domain=opt_universe)
            if opt_universe is not None
            else None
        )
        with (
            mock.patch.object(
                google.auth,
                "default",
                return_value=(adc_creds, "my-project"),
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.BigtableMetricsExporter"
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.GoogleCloudMetricsHandler"
            ),
            mock.patch.object(BigtableDataClient, "_start_background_channel_refresh"),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.AcceleratorDaemon",
                side_effect=fake_daemon,
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.AcceleratorClientType"
            ),
            mock.patch(
                "google.cloud.bigtable.data._sync_autogen.client.AcceleratorHealthMonitorType"
            ),
            mock.patch.object(
                BigtableDataClient,
                "_resolve_principal",
                return_value="svc@my-project.iam.gserviceaccount.com",
            ),
            mock.patch.object(
                BigtableDataClient,
                "_resolve_credential_type",
                return_value="service_account",
            ),
            mock.patch.object(BigtableDataClient, "_verify_daemon_identity"),
        ):
            client = BigtableDataClient(
                project="my-project",
                client_options=client_options,
                use_accelerator=True,
            )
            try:
                assert captured_flags.count("--universe-domain") == 1
                assert (
                    captured_flags[captured_flags.index("--universe-domain") + 1]
                    == expected_universe
                )
            finally:
                client.close()
