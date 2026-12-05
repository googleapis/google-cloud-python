# Copyright 2014 Google Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import base64
import datetime
import http.client as http_client
import json
import os
import urllib.parse
from unittest import mock

import pytest  # type: ignore

from google.auth import (
    _helpers,
    crypt,
    environment_vars,
    exceptions,
    iam,
    impersonated_credentials,
    jwt,
    transport,
)
from google.auth import (
    credentials as auth_credentials,
)
from google.auth.transport import _mtls_helper
from google.oauth2 import service_account

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
FAKE_UNIVERSE_DOMAIN = "fake_universe_domain"

with open(os.path.join(DATA_DIR, "privatekey.pem"), "rb") as fh:
    PRIVATE_KEY_BYTES = fh.read()

with open(os.path.join(DATA_DIR, "public_cert.pem"), "rb") as fh:
    PUBLIC_CERT_BYTES = fh.read()

with open(os.path.join(DATA_DIR, "other_cert.pem"), "rb") as fh:
    OTHER_CERT_BYTES = fh.read()

with open(os.path.join(DATA_DIR, "es256_privatekey.pem"), "rb") as fh:
    EC_PRIVATE_KEY_BYTES = fh.read()

with open(os.path.join(DATA_DIR, "es256_public_cert.pem"), "rb") as fh:
    EC_PUBLIC_CERT_BYTES = fh.read()

with open(os.path.join(DATA_DIR, "es384_privatekey.pem"), "rb") as fh:
    EC384_PRIVATE_KEY_BYTES = fh.read()

with open(os.path.join(DATA_DIR, "es384_public_cert.pem"), "rb") as fh:
    EC384_PUBLIC_CERT_BYTES = fh.read()

SERVICE_ACCOUNT_JSON_FILE = os.path.join(DATA_DIR, "service_account.json")

with open(SERVICE_ACCOUNT_JSON_FILE, "rb") as fh:
    SERVICE_ACCOUNT_INFO = json.load(fh)


@pytest.fixture
def signer():
    return crypt.RSASigner.from_string(PRIVATE_KEY_BYTES, "1")


def test_encode_basic(signer):
    test_payload = {"test": "value"}
    encoded = jwt.encode(signer, test_payload)
    header, payload, _, _ = jwt._unverified_decode(encoded)
    assert payload == test_payload
    assert header == {"typ": "JWT", "alg": "RS256", "kid": signer.key_id}


def test_encode_extra_headers(signer):
    encoded = jwt.encode(signer, {}, header={"extra": "value"})
    header = jwt.decode_header(encoded)
    assert header == {
        "typ": "JWT",
        "alg": "RS256",
        "kid": signer.key_id,
        "extra": "value",
    }


def test_encode_custom_alg_in_headers(signer):
    encoded = jwt.encode(signer, {}, header={"alg": "foo"})
    header = jwt.decode_header(encoded)
    assert header == {"typ": "JWT", "alg": "foo", "kid": signer.key_id}


@pytest.fixture
def es256_signer():
    return crypt.ES256Signer.from_string(EC_PRIVATE_KEY_BYTES, "1")


@pytest.fixture
def es384_signer():
    return crypt.EsSigner.from_string(EC384_PRIVATE_KEY_BYTES, "1")


def test_encode_basic_es256(es256_signer):
    test_payload = {"test": "value"}
    encoded = jwt.encode(es256_signer, test_payload)
    header, payload, _, _ = jwt._unverified_decode(encoded)
    assert payload == test_payload
    assert header == {"typ": "JWT", "alg": "ES256", "kid": es256_signer.key_id}


def test_encode_basic_es384(es384_signer):
    test_payload = {"test": "value"}
    encoded = jwt.encode(es384_signer, test_payload)
    header, payload, _, _ = jwt._unverified_decode(encoded)
    assert payload == test_payload
    assert header == {"typ": "JWT", "alg": "ES384", "kid": es384_signer.key_id}


@pytest.fixture
def token_factory(signer, es256_signer, es384_signer):
    def factory(
        claims=None, key_id=None, use_es256_signer=False, use_es384_signer=False
    ):
        now = _helpers.datetime_to_secs(_helpers.utcnow())
        payload = {
            "aud": "audience@example.com",
            "iat": now,
            "exp": now + 300,
            "user": "billy bob",
            "metadata": {"meta": "data"},
        }
        payload.update(claims or {})

        # False is specified to remove the signer's key id for testing
        # headers without key ids.
        if key_id is False:
            signer._impl._key_id = None
            key_id = None

        if use_es256_signer:
            return jwt.encode(es256_signer, payload, key_id=key_id)
        elif use_es384_signer:
            return jwt.encode(es384_signer, payload, key_id=key_id)
        else:
            return jwt.encode(signer, payload, key_id=key_id)

    return factory


def test_decode_valid(token_factory):
    payload = jwt.decode(token_factory(), certs=PUBLIC_CERT_BYTES)
    assert payload["aud"] == "audience@example.com"
    assert payload["user"] == "billy bob"
    assert payload["metadata"]["meta"] == "data"


def test_decode_header_object(token_factory):
    payload = token_factory()
    # Create a malformed JWT token with a number as a header instead of a
    # dictionary (3 == base64d(M7==))
    payload = b"M7." + b".".join(payload.split(b".")[1:])

    with pytest.raises(ValueError) as excinfo:
        jwt.decode(payload, certs=PUBLIC_CERT_BYTES)
    assert excinfo.match(r"Header segment should be a JSON object: " + str(b"M7"))


def test_decode_payload_object(signer):
    # Create a malformed JWT token with a payload containing both "iat" and
    # "exp" strings, although not as fields of a dictionary
    payload = jwt.encode(signer, "iatexp")

    with pytest.raises(ValueError) as excinfo:
        jwt.decode(payload, certs=PUBLIC_CERT_BYTES)
    assert excinfo.match(
        r"Payload segment should be a JSON object: " + str(b"ImlhdGV4cCI")
    )


def test_decode_valid_es256(token_factory):
    payload = jwt.decode(
        token_factory(use_es256_signer=True), certs=EC_PUBLIC_CERT_BYTES
    )
    assert payload["aud"] == "audience@example.com"
    assert payload["user"] == "billy bob"
    assert payload["metadata"]["meta"] == "data"


def test_decode_valid_es384(token_factory):
    payload = jwt.decode(
        token_factory(use_es384_signer=True), certs=EC384_PUBLIC_CERT_BYTES
    )
    assert payload["aud"] == "audience@example.com"
    assert payload["user"] == "billy bob"
    assert payload["metadata"]["meta"] == "data"


def test_decode_valid_with_audience(token_factory):
    payload = jwt.decode(
        token_factory(), certs=PUBLIC_CERT_BYTES, audience="audience@example.com"
    )
    assert payload["aud"] == "audience@example.com"
    assert payload["user"] == "billy bob"
    assert payload["metadata"]["meta"] == "data"


def test_decode_valid_with_audience_list(token_factory):
    payload = jwt.decode(
        token_factory(),
        certs=PUBLIC_CERT_BYTES,
        audience=["audience@example.com", "another_audience@example.com"],
    )
    assert payload["aud"] == "audience@example.com"
    assert payload["user"] == "billy bob"
    assert payload["metadata"]["meta"] == "data"


def test_decode_valid_with_audience_claim_list(token_factory):
    token = token_factory(
        claims={"aud": ["audience@example.com", "another_audience@example.com"]}
    )
    payload = jwt.decode(
        token, certs=PUBLIC_CERT_BYTES, audience="audience@example.com"
    )
    assert payload["aud"] == ["audience@example.com", "another_audience@example.com"]


def test_decode_valid_unverified(token_factory):
    payload = jwt.decode(token_factory(), certs=OTHER_CERT_BYTES, verify=False)
    assert payload["aud"] == "audience@example.com"
    assert payload["user"] == "billy bob"
    assert payload["metadata"]["meta"] == "data"


def test_decode_bad_token_wrong_number_of_segments():
    with pytest.raises(ValueError) as excinfo:
        jwt.decode("1.2", PUBLIC_CERT_BYTES)
    assert excinfo.match(r"Wrong number of segments")


def test_decode_bad_token_not_base64():
    with pytest.raises((ValueError, TypeError)) as excinfo:
        jwt.decode("1.2.3", PUBLIC_CERT_BYTES)
    assert excinfo.match(r"Incorrect padding|more than a multiple of 4")


def test_decode_bad_token_not_json():
    token = b".".join([base64.urlsafe_b64encode(b"123!")] * 3)
    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token, PUBLIC_CERT_BYTES)
    assert excinfo.match(r"Can\'t parse segment")


def test_decode_bad_token_no_iat_or_exp(signer):
    token = jwt.encode(signer, {"test": "value"})
    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token, PUBLIC_CERT_BYTES)
    assert excinfo.match(r"Token does not contain required claim")


def test_decode_bad_token_too_early(token_factory):
    token = token_factory(
        claims={
            "iat": _helpers.datetime_to_secs(
                _helpers.utcnow() + datetime.timedelta(hours=1)
            )
        }
    )
    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token, PUBLIC_CERT_BYTES, clock_skew_in_seconds=59)
    assert excinfo.match(r"Token used too early")


def test_decode_bad_token_expired(token_factory):
    token = token_factory(
        claims={
            "exp": _helpers.datetime_to_secs(
                _helpers.utcnow() - datetime.timedelta(hours=1)
            )
        }
    )
    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token, PUBLIC_CERT_BYTES, clock_skew_in_seconds=59)
    assert excinfo.match(r"Token expired")


def test_decode_success_with_no_clock_skew(token_factory):
    token = token_factory(
        claims={
            "exp": _helpers.datetime_to_secs(
                _helpers.utcnow() + datetime.timedelta(seconds=1)
            ),
            "iat": _helpers.datetime_to_secs(
                _helpers.utcnow() - datetime.timedelta(seconds=1)
            ),
        }
    )

    jwt.decode(token, PUBLIC_CERT_BYTES)


def test_decode_success_with_custom_clock_skew(token_factory):
    token = token_factory(
        claims={
            "exp": _helpers.datetime_to_secs(
                _helpers.utcnow() + datetime.timedelta(seconds=2)
            ),
            "iat": _helpers.datetime_to_secs(
                _helpers.utcnow() - datetime.timedelta(seconds=2)
            ),
        }
    )

    jwt.decode(token, PUBLIC_CERT_BYTES, clock_skew_in_seconds=1)


def test_decode_bad_token_wrong_audience(token_factory):
    token = token_factory()
    audience = "audience2@example.com"
    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token, PUBLIC_CERT_BYTES, audience=audience)
    assert excinfo.match(r"Token has wrong audience")


def test_decode_bad_token_wrong_audience_list(token_factory):
    token = token_factory()
    audience = ["audience2@example.com", "audience3@example.com"]
    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token, PUBLIC_CERT_BYTES, audience=audience)
    assert excinfo.match(r"Token has wrong audience")


def test_decode_bad_token_wrong_audience_claim_list(token_factory):
    token = token_factory(
        claims={"aud": ["audience2@example.com", "audience3@example.com"]}
    )
    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token, PUBLIC_CERT_BYTES, audience="audience@example.com")
    assert excinfo.match(r"Token has wrong audience")


def test_decode_wrong_cert(token_factory):
    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token_factory(), OTHER_CERT_BYTES)
    assert excinfo.match(r"Could not verify token signature")


def test_decode_multicert_bad_cert(token_factory):
    certs = {"1": OTHER_CERT_BYTES, "2": PUBLIC_CERT_BYTES}
    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token_factory(), certs)
    assert excinfo.match(r"Could not verify token signature")


def test_decode_no_cert(token_factory):
    certs = {"2": PUBLIC_CERT_BYTES}
    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token_factory(), certs)
    assert excinfo.match(r"Certificate for key id 1 not found")


def test_decode_no_key_id(token_factory):
    token = token_factory(key_id=False)
    certs = {"2": PUBLIC_CERT_BYTES}
    payload = jwt.decode(token, certs)
    assert payload["user"] == "billy bob"


def test_decode_unknown_alg():
    headers = json.dumps({"kid": "1", "alg": "fakealg"})
    token = b".".join(
        map(lambda seg: base64.b64encode(seg.encode("utf-8")), [headers, "{}", "sig"])
    )

    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token)
    assert excinfo.match(r"fakealg")


def test_decode_missing_crytography_alg(monkeypatch):
    monkeypatch.delitem(jwt._ALGORITHM_TO_VERIFIER_CLASS, "ES256")
    headers = json.dumps({"kid": "1", "alg": "ES256"})
    token = b".".join(
        map(lambda seg: base64.b64encode(seg.encode("utf-8")), [headers, "{}", "sig"])
    )

    with pytest.raises(ValueError) as excinfo:
        jwt.decode(token)
    assert excinfo.match(r"cryptography")


@pytest.mark.parametrize(
    "token_kwargs,certs,expected_alg",
    [
        ({"use_es256_signer": True}, PUBLIC_CERT_BYTES, "ES256"),
        ({"use_es256_signer": True}, {"1": PUBLIC_CERT_BYTES}, "ES256"),
        ({"use_es384_signer": True}, PUBLIC_CERT_BYTES, "ES384"),
        ({"use_es384_signer": True}, {"1": PUBLIC_CERT_BYTES}, "ES384"),
        ({}, EC_PUBLIC_CERT_BYTES, "RS256"),
        ({}, {"1": EC_PUBLIC_CERT_BYTES}, "RS256"),
    ],
)
def test_decode_mismatched_cert_key_type(
    token_factory, token_kwargs, certs, expected_alg
):
    token = token_factory(**token_kwargs)

    with pytest.raises(exceptions.InvalidValue) as excinfo:
        jwt.decode(token, certs=certs)
    assert excinfo.match(
        r"Certificate key type does not match signature algorithm {}".format(
            expected_alg
        )
    )


def test_decode_missing_certs(token_factory):
    with pytest.raises(TypeError):
        jwt.decode(token_factory())


@pytest.mark.parametrize("certs", [None, object()])
def test_decode_non_iterable_certs(token_factory, certs):
    with pytest.raises(TypeError):
        jwt.decode(token_factory(), certs=certs)


def test_decode_unhashable_alg():
    headers = json.dumps({"kid": "1", "alg": ["RS256"]})
    token = b".".join(
        map(lambda seg: base64.b64encode(seg.encode("utf-8")), [headers, "{}", "sig"])
    )

    with pytest.raises(exceptions.InvalidValue) as excinfo:
        jwt.decode(token, PUBLIC_CERT_BYTES)
    assert excinfo.match(r"Unsupported signature algorithm")


def test_decode_unhashable_kid():
    headers = json.dumps({"kid": ["1"], "alg": "RS256"})
    token = b".".join(
        map(lambda seg: base64.b64encode(seg.encode("utf-8")), [headers, "{}", "sig"])
    )

    with pytest.raises(exceptions.MalformedError) as excinfo:
        jwt.decode(token, {"1": PUBLIC_CERT_BYTES})
    assert excinfo.match(r"Certificate for key id .* not found")


def test_roundtrip_explicit_key_id(token_factory):
    token = token_factory(key_id="3")
    certs = {"2": OTHER_CERT_BYTES, "3": PUBLIC_CERT_BYTES}
    payload = jwt.decode(token, certs)
    assert payload["user"] == "billy bob"


class TestCredentials(object):
    SERVICE_ACCOUNT_EMAIL = "service-account@example.com"
    SUBJECT = "subject"
    AUDIENCE = "audience"
    ADDITIONAL_CLAIMS = {"meta": "data"}
    credentials = None

    @pytest.fixture(autouse=True)
    def credentials_fixture(self, signer):
        self.credentials = jwt.Credentials(
            signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SERVICE_ACCOUNT_EMAIL,
            self.AUDIENCE,
        )

    def test_from_service_account_info(self):
        with open(SERVICE_ACCOUNT_JSON_FILE, "r") as fh:
            info = json.load(fh)

        credentials = jwt.Credentials.from_service_account_info(
            info, audience=self.AUDIENCE
        )

        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._issuer == info["client_email"]
        assert credentials._subject == info["client_email"]
        assert credentials._audience == self.AUDIENCE
        assert credentials.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN

    def test_from_service_account_info_universe_domain(self):
        info = {**SERVICE_ACCOUNT_INFO, "universe_domain": FAKE_UNIVERSE_DOMAIN}

        credentials = jwt.Credentials.from_service_account_info(
            info, audience=self.AUDIENCE
        )
        assert credentials.universe_domain == FAKE_UNIVERSE_DOMAIN

        override_credentials = jwt.Credentials.from_service_account_info(
            info, audience=self.AUDIENCE, universe_domain="override.domain"
        )
        assert override_credentials.universe_domain == "override.domain"

    @pytest.mark.parametrize("empty_universe", [None, ""])
    def test_from_service_account_info_empty_universe_kwarg(self, empty_universe):
        info = {**SERVICE_ACCOUNT_INFO, "universe_domain": FAKE_UNIVERSE_DOMAIN}

        credentials = jwt.Credentials.from_service_account_info(
            info, audience=self.AUDIENCE, universe_domain=empty_universe
        )
        assert credentials.universe_domain == FAKE_UNIVERSE_DOMAIN

    def test_from_service_account_info_args(self):
        info = SERVICE_ACCOUNT_INFO.copy()

        credentials = jwt.Credentials.from_service_account_info(
            info,
            subject=self.SUBJECT,
            audience=self.AUDIENCE,
            additional_claims=self.ADDITIONAL_CLAIMS,
        )

        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._issuer == info["client_email"]
        assert credentials._subject == self.SUBJECT
        assert credentials._audience == self.AUDIENCE
        assert credentials._additional_claims == self.ADDITIONAL_CLAIMS

    def test_from_service_account_file(self):
        info = SERVICE_ACCOUNT_INFO.copy()

        credentials = jwt.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_JSON_FILE, audience=self.AUDIENCE
        )

        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._issuer == info["client_email"]
        assert credentials._subject == info["client_email"]
        assert credentials._audience == self.AUDIENCE
        assert credentials.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN

    def test_from_service_account_file_universe_domain(self, tmp_path):
        info = {**SERVICE_ACCOUNT_INFO, "universe_domain": FAKE_UNIVERSE_DOMAIN}
        key_file = tmp_path / "service_account_non_default.json"
        key_file.write_text(json.dumps(info), encoding="utf-8")

        credentials = jwt.Credentials.from_service_account_file(
            str(key_file), audience=self.AUDIENCE
        )
        assert credentials.universe_domain == FAKE_UNIVERSE_DOMAIN

    def test_from_service_account_file_args(self):
        info = SERVICE_ACCOUNT_INFO.copy()

        credentials = jwt.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_JSON_FILE,
            subject=self.SUBJECT,
            audience=self.AUDIENCE,
            additional_claims=self.ADDITIONAL_CLAIMS,
        )

        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._issuer == info["client_email"]
        assert credentials._subject == self.SUBJECT
        assert credentials._audience == self.AUDIENCE
        assert credentials._additional_claims == self.ADDITIONAL_CLAIMS

    def test_from_signing_credentials(self):
        jwt_from_signing = self.credentials.from_signing_credentials(
            self.credentials, audience=mock.sentinel.new_audience
        )
        jwt_from_info = jwt.Credentials.from_service_account_info(
            SERVICE_ACCOUNT_INFO, audience=mock.sentinel.new_audience
        )

        assert isinstance(jwt_from_signing, jwt.Credentials)
        assert jwt_from_signing._signer.key_id == jwt_from_info._signer.key_id
        assert jwt_from_signing._issuer == jwt_from_info._issuer
        assert jwt_from_signing._subject == jwt_from_info._subject
        assert jwt_from_signing._audience == jwt_from_info._audience

    def test_default_state(self):
        assert not self.credentials.valid
        # Expiration hasn't been set yet
        assert not self.credentials.expired
        assert (
            self.credentials.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        )
        assert isinstance(
            self.credentials, auth_credentials.CredentialsWithUniverseDomain
        )

    @pytest.mark.parametrize("empty_universe", [None, ""])
    def test_constructor_empty_universe_domain(self, signer, empty_universe):
        credentials = jwt.Credentials(
            signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SERVICE_ACCOUNT_EMAIL,
            self.AUDIENCE,
            universe_domain=empty_universe,
        )
        assert credentials.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN

    def test_with_claims(self):
        new_audience = "new_audience"
        new_credentials = self.credentials.with_claims(audience=new_audience)

        assert new_credentials._signer == self.credentials._signer
        assert new_credentials._issuer == self.credentials._issuer
        assert new_credentials._subject == self.credentials._subject
        assert new_credentials._audience == new_audience
        assert new_credentials._additional_claims == self.credentials._additional_claims
        assert new_credentials._quota_project_id == self.credentials._quota_project_id
        assert (
            self.credentials.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
            .with_claims(audience=new_audience)
            .universe_domain
            == FAKE_UNIVERSE_DOMAIN
        )
        custom_lifetime_creds = jwt.Credentials(
            self.credentials.signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SERVICE_ACCOUNT_EMAIL,
            self.AUDIENCE,
            token_lifetime=600,
        )
        assert (
            custom_lifetime_creds.with_claims(audience=new_audience)._token_lifetime
            == 600
        )

    def test__make_jwt_without_audience(self):
        cred = jwt.Credentials.from_service_account_info(
            SERVICE_ACCOUNT_INFO.copy(),
            subject=self.SUBJECT,
            audience=None,
            additional_claims={"scope": "foo bar"},
        )
        token, _ = cred._make_jwt()
        payload = jwt.decode(token, PUBLIC_CERT_BYTES)
        assert payload["scope"] == "foo bar"
        assert "aud" not in payload

    def test_with_quota_project(self):
        quota_project_id = "project-foo"

        new_credentials = self.credentials.with_quota_project(quota_project_id)
        assert new_credentials._signer == self.credentials._signer
        assert new_credentials._issuer == self.credentials._issuer
        assert new_credentials._subject == self.credentials._subject
        assert new_credentials._audience == self.credentials._audience
        assert new_credentials._additional_claims == self.credentials._additional_claims
        assert new_credentials.additional_claims == self.credentials._additional_claims
        assert new_credentials._quota_project_id == quota_project_id
        assert (
            self.credentials.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
            .with_quota_project(quota_project_id)
            .universe_domain
            == FAKE_UNIVERSE_DOMAIN
        )
        custom_lifetime_creds = jwt.Credentials(
            self.credentials.signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SERVICE_ACCOUNT_EMAIL,
            self.AUDIENCE,
            token_lifetime=600,
        )
        assert (
            custom_lifetime_creds.with_quota_project(quota_project_id)._token_lifetime
            == 600
        )

    def test_sign_bytes(self):
        to_sign = b"123"
        signature = self.credentials.sign_bytes(to_sign)
        assert crypt.verify_signature(to_sign, signature, PUBLIC_CERT_BYTES)

    def test_signer(self):
        assert isinstance(self.credentials.signer, crypt.RSASigner)

    def test_signer_email(self):
        assert self.credentials.signer_email == SERVICE_ACCOUNT_INFO["client_email"]

    def _verify_token(self, token):
        payload = jwt.decode(token, PUBLIC_CERT_BYTES)
        assert payload["iss"] == self.SERVICE_ACCOUNT_EMAIL
        return payload

    def test_refresh(self):
        self.credentials.refresh(None)
        assert self.credentials.valid
        assert not self.credentials.expired

    def test_expired(self):
        assert not self.credentials.expired

        self.credentials.refresh(None)
        assert not self.credentials.expired

        with mock.patch("google.auth._helpers.utcnow") as now:
            one_day = datetime.timedelta(days=1)
            now.return_value = self.credentials.expiry + one_day
            assert self.credentials.expired

    def test_before_request(self):
        headers = {}

        self.credentials.refresh(None)
        self.credentials.before_request(
            None, "GET", "http://example.com?a=1#3", headers
        )

        header_value = headers["authorization"]
        _, token = header_value.split(" ")

        # Since the audience is set, it should use the existing token.
        assert token.encode("utf-8") == self.credentials.token

        payload = self._verify_token(token)
        assert payload["aud"] == self.AUDIENCE

    def test_before_request_refreshes(self):
        assert not self.credentials.valid
        self.credentials.before_request(None, "GET", "http://example.com?a=1#3", {})
        assert self.credentials.valid

    def test_build_regional_access_boundary_lookup_url_standard(self, monkeypatch):
        from google.auth.transport import _mtls_helper

        # Mock check_use_client_cert to return False to simulate standard TLS
        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: False)

        credentials = jwt.Credentials(
            self.credentials._signer,
            self.credentials.signer_email,
            self.credentials.signer_email,
            self.credentials._audience,
        )

        url = credentials._build_regional_access_boundary_lookup_url()
        expected_url = "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/{}/allowedLocations".format(
            self.SERVICE_ACCOUNT_EMAIL
        )
        assert url == expected_url

    def test_build_regional_access_boundary_lookup_url_mtls(self, monkeypatch):
        from google.auth.transport import _mtls_helper

        # Mock check_use_client_cert to return True to simulate mTLS
        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: True)

        credentials = jwt.Credentials(
            self.credentials._signer,
            self.credentials.signer_email,
            self.credentials.signer_email,
            self.credentials._audience,
        )

        url = credentials._build_regional_access_boundary_lookup_url()
        expected_url = "https://iamcredentials.mtls.googleapis.com/v1/projects/-/serviceAccounts/{}/allowedLocations".format(
            self.SERVICE_ACCOUNT_EMAIL
        )
        assert url == expected_url

    def test_build_regional_access_boundary_lookup_url_with_subject(self):
        credentials = jwt.Credentials(
            self.credentials._signer,
            self.credentials._issuer,
            "user@example.com",
            self.credentials._audience,
        )
        assert credentials._build_regional_access_boundary_lookup_url() is None

    def test_cloning_retains_rab_manager_data(self):
        self.credentials._rab_manager._data = mock.sentinel.rab_data

        cloned_claims = self.credentials.with_claims(audience="new-audience")
        cloned_quota = self.credentials.with_quota_project("new-quota")

        # Verify references to immutable boundary data are shared
        assert cloned_claims._rab_manager._data == mock.sentinel.rab_data
        assert cloned_quota._rab_manager._data == mock.sentinel.rab_data

        # Verify manager objects and lock properties are isolated to prevent race conditions
        assert cloned_claims._rab_manager is not self.credentials._rab_manager
        assert cloned_quota._rab_manager is not self.credentials._rab_manager

    def test_from_signing_credentials_copies_rab_state(self):
        sa_creds = service_account.Credentials.from_service_account_info(
            SERVICE_ACCOUNT_INFO
        )
        sa_creds._rab_manager._data = mock.sentinel.rab_data

        jwt_creds = jwt.Credentials.from_signing_credentials(sa_creds, audience="aud")

        assert jwt_creds._rab_manager._data == mock.sentinel.rab_data
        assert jwt_creds._rab_manager is not sa_creds._rab_manager

    def test_from_signing_credentials_universe_domain(self):
        sa_creds = service_account.Credentials.from_service_account_info(
            {**SERVICE_ACCOUNT_INFO, "universe_domain": FAKE_UNIVERSE_DOMAIN}
        )
        jwt_creds = jwt.Credentials.from_signing_credentials(
            sa_creds, audience=self.AUDIENCE
        )
        assert jwt_creds.universe_domain == FAKE_UNIVERSE_DOMAIN

        override_creds = jwt.Credentials.from_signing_credentials(
            sa_creds, audience=self.AUDIENCE, universe_domain="override.domain"
        )
        assert override_creds.universe_domain == "override.domain"

        bare_signing = mock.create_autospec(auth_credentials.Signing, instance=True)
        bare_signing.signer = self.credentials.signer
        bare_signing.signer_email = self.SERVICE_ACCOUNT_EMAIL
        fallback_creds = jwt.Credentials.from_signing_credentials(
            bare_signing, audience=self.AUDIENCE
        )
        assert (
            fallback_creds.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        )

    @pytest.mark.parametrize("empty_universe", [None, ""])
    def test_from_signing_credentials_empty_universe_kwarg(self, empty_universe):
        sa_creds = service_account.Credentials.from_service_account_info(
            {**SERVICE_ACCOUNT_INFO, "universe_domain": FAKE_UNIVERSE_DOMAIN}
        )
        jwt_creds = jwt.Credentials.from_signing_credentials(
            sa_creds, audience=self.AUDIENCE, universe_domain=empty_universe
        )
        assert jwt_creds.universe_domain == FAKE_UNIVERSE_DOMAIN

    def test_with_universe_domain(self, signer):
        self.credentials._rab_manager._data = mock.sentinel.rab_data

        gdu_copy = self.credentials.with_universe_domain(
            auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        )
        assert gdu_copy.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        assert gdu_copy._rab_manager._data == mock.sentinel.rab_data
        assert gdu_copy._rab_manager is not self.credentials._rab_manager

        non_default = self.credentials.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
        assert isinstance(non_default, jwt.Credentials)
        assert non_default.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert non_default._rab_manager._data.encoded_locations is None
        assert non_default._rab_manager._data.expiry is None
        assert non_default._rab_manager is not self.credentials._rab_manager

        reset_default = non_default.with_universe_domain(
            auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        )
        assert reset_default.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN

        custom_creds = jwt.Credentials(
            signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SUBJECT,
            self.AUDIENCE,
            additional_claims=self.ADDITIONAL_CLAIMS,
            token_lifetime=600,
            quota_project_id="project-foo",
        )
        cloned = custom_creds.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
        assert cloned._signer == custom_creds._signer
        assert cloned._issuer == custom_creds._issuer
        assert cloned._subject == self.SUBJECT
        assert cloned._audience == self.AUDIENCE
        assert cloned._additional_claims == self.ADDITIONAL_CLAIMS
        assert cloned._token_lifetime == 600
        assert cloned._quota_project_id == "project-foo"
        assert cloned.universe_domain == FAKE_UNIVERSE_DOMAIN

    @pytest.mark.parametrize(
        "invalid_universe",
        [None, "", "   ", " example.com", "https://example.com", 123],
    )
    def test_with_universe_domain_invalid_raises(self, invalid_universe):
        with pytest.raises(exceptions.InvalidValue):
            self.credentials.with_universe_domain(invalid_universe)

    def test_before_request_with_universe_domain_clears_cached_rab(self, monkeypatch):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        self.credentials._set_regional_access_boundary(
            {
                "encodedLocations": "0xA30",
                "expiry": _helpers.utcnow() + datetime.timedelta(hours=1),
            }
        )
        non_default = self.credentials.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
        non_default._set_blocking_regional_access_boundary_lookup()

        request = mock.create_autospec(transport.Request, instance=True)
        headers = {}
        non_default.before_request(
            request,
            "GET",
            f"https://pubsub.{FAKE_UNIVERSE_DOMAIN}/v1/projects/p/topics",
            headers,
        )

        assert "authorization" in headers
        assert "x-allowed-locations" not in headers
        request.assert_not_called()

    def test_before_request_from_signing_credentials_override_clears_cached_rab(
        self, monkeypatch
    ):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        gdu_sa_creds = service_account.Credentials.from_service_account_info(
            SERVICE_ACCOUNT_INFO
        )
        gdu_sa_creds._set_regional_access_boundary(
            {
                "encodedLocations": "0xA30",
                "expiry": _helpers.utcnow() + datetime.timedelta(hours=1),
            }
        )
        jwt_creds = jwt.Credentials.from_signing_credentials(
            gdu_sa_creds, audience=self.AUDIENCE, universe_domain=FAKE_UNIVERSE_DOMAIN
        )
        assert jwt_creds._rab_manager._data.encoded_locations is None
        assert jwt_creds._rab_manager._data.expiry is None

        jwt_creds._set_blocking_regional_access_boundary_lookup()
        request = mock.create_autospec(transport.Request, instance=True)
        headers = {}
        jwt_creds.before_request(
            request,
            "GET",
            f"https://pubsub.{FAKE_UNIVERSE_DOMAIN}/v1/projects/p/topics",
            headers,
        )

        assert "authorization" in headers
        assert "x-allowed-locations" not in headers
        request.assert_not_called()

    def test_before_request_non_default_universe_skips_rab_lookup(
        self, signer, monkeypatch
    ):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        credentials = jwt.Credentials(
            signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SERVICE_ACCOUNT_EMAIL,
            self.AUDIENCE,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        credentials._set_blocking_regional_access_boundary_lookup()
        assert credentials._is_regional_access_boundary_lookup_required() is False

        request = mock.create_autospec(transport.Request, instance=True)
        headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://pubsub.{FAKE_UNIVERSE_DOMAIN}/v1/projects/p/topics",
            headers,
        )

        assert "authorization" in headers
        assert "x-allowed-locations" not in headers
        request.assert_not_called()

    def test_before_request_default_universe_performs_rab_lookup(self, monkeypatch):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: False)
        creds = self.credentials.with_universe_domain(
            auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        )
        creds._set_blocking_regional_access_boundary_lookup()

        response = mock.create_autospec(transport.Response, instance=True)
        response.status = http_client.OK
        response.data = json.dumps(
            {"locations": ["us-central1"], "encodedLocations": "0xA30"}
        ).encode("utf-8")
        request = mock.create_autospec(
            transport.Request, instance=True, return_value=response
        )

        headers = {}
        creds.before_request(
            request,
            "GET",
            "https://pubsub.googleapis.com/v1/projects/p/topics",
            headers,
        )

        assert "authorization" in headers
        assert headers["x-allowed-locations"] == "0xA30"
        request.assert_called_once()

    def test_before_request_omitted_universe_skips_rab_lookup(self, monkeypatch):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        self.credentials._set_blocking_regional_access_boundary_lookup()
        request = mock.create_autospec(transport.Request, instance=True)

        headers = {}
        self.credentials.before_request(
            request,
            "GET",
            "https://pubsub.googleapis.com/v1/projects/p/topics",
            headers,
        )

        assert "authorization" in headers
        assert "x-allowed-locations" not in headers
        request.assert_not_called()
        assert (
            self.credentials.with_claims(
                audience="https://other.googleapis.com/"
            )._is_regional_access_boundary_lookup_required()
            is False
        )
        assert (
            self.credentials.with_quota_project(
                "project-id"
            )._is_regional_access_boundary_lookup_required()
            is False
        )

    def test_from_signing_credentials_preserves_explicit_universe_for_rab(
        self, monkeypatch
    ):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        info = SERVICE_ACCOUNT_INFO.copy()
        info.pop("universe_domain", None)
        omitted_sa = service_account.Credentials.from_service_account_info(info)
        omitted_jwt = jwt.Credentials.from_signing_credentials(
            omitted_sa, "https://pubsub.googleapis.com/"
        )
        assert omitted_jwt.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        assert omitted_jwt._is_regional_access_boundary_lookup_required() is False

        explicit_sa = omitted_sa.with_universe_domain(
            auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        )
        explicit_jwt = jwt.Credentials.from_signing_credentials(
            explicit_sa, "https://pubsub.googleapis.com/"
        )
        assert explicit_jwt._is_regional_access_boundary_lookup_required() is True

    def test_impersonated_credentials_with_non_default_jwt_source(
        self, signer, monkeypatch
    ):
        monkeypatch.setattr(
            iam,
            "_IAM_ENDPOINT",
            "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/{}:generateAccessToken",
        )
        source_credentials = jwt.Credentials(
            signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SERVICE_ACCOUNT_EMAIL,
            audience=f"https://iamcredentials.{FAKE_UNIVERSE_DOMAIN}/",
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )

        impersonated = impersonated_credentials.Credentials(
            source_credentials=source_credentials,
            target_principal="target@project.iam.gserviceaccount.com",
            target_scopes=["https://www.googleapis.com/auth/cloud-platform"],
        )
        assert impersonated.universe_domain == FAKE_UNIVERSE_DOMAIN

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        response = mock.create_autospec(transport.Response, instance=True)
        response.status = http_client.OK
        response.data = json.dumps(
            {"accessToken": "imp-token", "expireTime": expire_time}
        ).encode("utf-8")
        request = mock.create_autospec(
            transport.Request, instance=True, return_value=response
        )

        impersonated.refresh(request)

        assert impersonated.token == "imp-token"
        request.assert_called_once()
        called_url = request.call_args.kwargs["url"]
        assert (
            urllib.parse.urlsplit(called_url).hostname
            == f"iamcredentials.{FAKE_UNIVERSE_DOMAIN}"
        )


class TestOnDemandCredentials(object):
    SERVICE_ACCOUNT_EMAIL = "service-account@example.com"
    SUBJECT = "subject"
    ADDITIONAL_CLAIMS = {"meta": "data"}
    credentials = None

    @pytest.fixture(autouse=True)
    def credentials_fixture(self, signer):
        self.credentials = jwt.OnDemandCredentials(
            signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SERVICE_ACCOUNT_EMAIL,
            max_cache_size=2,
        )

    def test_from_service_account_info(self):
        with open(SERVICE_ACCOUNT_JSON_FILE, "r") as fh:
            info = json.load(fh)

        credentials = jwt.OnDemandCredentials.from_service_account_info(info)

        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._issuer == info["client_email"]
        assert credentials._subject == info["client_email"]
        assert credentials.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN

    def test_from_service_account_info_universe_domain(self):
        info = {**SERVICE_ACCOUNT_INFO, "universe_domain": FAKE_UNIVERSE_DOMAIN}

        credentials = jwt.OnDemandCredentials.from_service_account_info(info)
        assert credentials.universe_domain == FAKE_UNIVERSE_DOMAIN

        override_credentials = jwt.OnDemandCredentials.from_service_account_info(
            info, universe_domain="override.domain"
        )
        assert override_credentials.universe_domain == "override.domain"

    @pytest.mark.parametrize("empty_universe", [None, ""])
    def test_from_service_account_info_empty_universe_kwarg(self, empty_universe):
        info = {**SERVICE_ACCOUNT_INFO, "universe_domain": FAKE_UNIVERSE_DOMAIN}

        credentials = jwt.OnDemandCredentials.from_service_account_info(
            info, universe_domain=empty_universe
        )
        assert credentials.universe_domain == FAKE_UNIVERSE_DOMAIN

    def test_from_service_account_info_args(self):
        info = SERVICE_ACCOUNT_INFO.copy()

        credentials = jwt.OnDemandCredentials.from_service_account_info(
            info, subject=self.SUBJECT, additional_claims=self.ADDITIONAL_CLAIMS
        )

        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._issuer == info["client_email"]
        assert credentials._subject == self.SUBJECT
        assert credentials._additional_claims == self.ADDITIONAL_CLAIMS

    def test_from_service_account_file(self):
        info = SERVICE_ACCOUNT_INFO.copy()

        credentials = jwt.OnDemandCredentials.from_service_account_file(
            SERVICE_ACCOUNT_JSON_FILE
        )

        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._issuer == info["client_email"]
        assert credentials._subject == info["client_email"]
        assert credentials.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN

    def test_from_service_account_file_universe_domain(self, tmp_path):
        info = {**SERVICE_ACCOUNT_INFO, "universe_domain": FAKE_UNIVERSE_DOMAIN}
        key_file = tmp_path / "service_account_non_default.json"
        key_file.write_text(json.dumps(info), encoding="utf-8")

        credentials = jwt.OnDemandCredentials.from_service_account_file(str(key_file))
        assert credentials.universe_domain == FAKE_UNIVERSE_DOMAIN

    def test_from_service_account_file_args(self):
        info = SERVICE_ACCOUNT_INFO.copy()

        credentials = jwt.OnDemandCredentials.from_service_account_file(
            SERVICE_ACCOUNT_JSON_FILE,
            subject=self.SUBJECT,
            additional_claims=self.ADDITIONAL_CLAIMS,
        )

        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._issuer == info["client_email"]
        assert credentials._subject == self.SUBJECT
        assert credentials._additional_claims == self.ADDITIONAL_CLAIMS

    def test_from_signing_credentials(self):
        jwt_from_signing = self.credentials.from_signing_credentials(self.credentials)
        jwt_from_info = jwt.OnDemandCredentials.from_service_account_info(
            SERVICE_ACCOUNT_INFO
        )

        assert isinstance(jwt_from_signing, jwt.OnDemandCredentials)
        assert jwt_from_signing._signer.key_id == jwt_from_info._signer.key_id
        assert jwt_from_signing._issuer == jwt_from_info._issuer
        assert jwt_from_signing._subject == jwt_from_info._subject

    def test_from_signing_credentials_universe_domain(self):
        sa_creds = service_account.Credentials.from_service_account_info(
            {**SERVICE_ACCOUNT_INFO, "universe_domain": FAKE_UNIVERSE_DOMAIN}
        )
        jwt_creds = jwt.OnDemandCredentials.from_signing_credentials(sa_creds)
        assert isinstance(jwt_creds, jwt.OnDemandCredentials)
        assert jwt_creds.universe_domain == FAKE_UNIVERSE_DOMAIN

        override_creds = jwt.OnDemandCredentials.from_signing_credentials(
            sa_creds, universe_domain="override.domain"
        )
        assert override_creds.universe_domain == "override.domain"

        bare_signing = mock.create_autospec(auth_credentials.Signing, instance=True)
        bare_signing.signer = self.credentials.signer
        bare_signing.signer_email = self.SERVICE_ACCOUNT_EMAIL
        fallback_creds = jwt.OnDemandCredentials.from_signing_credentials(bare_signing)
        assert (
            fallback_creds.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        )

    @pytest.mark.parametrize("empty_universe", [None, ""])
    def test_from_signing_credentials_empty_universe_kwarg(self, empty_universe):
        sa_creds = service_account.Credentials.from_service_account_info(
            {**SERVICE_ACCOUNT_INFO, "universe_domain": FAKE_UNIVERSE_DOMAIN}
        )
        jwt_creds = jwt.OnDemandCredentials.from_signing_credentials(
            sa_creds, universe_domain=empty_universe
        )
        assert jwt_creds.universe_domain == FAKE_UNIVERSE_DOMAIN

    def test_default_state(self):
        # Credentials are *always* valid.
        assert self.credentials.valid
        # Credentials *never* expire.
        assert not self.credentials.expired
        assert (
            self.credentials.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        )
        assert isinstance(
            self.credentials, auth_credentials.CredentialsWithUniverseDomain
        )

    @pytest.mark.parametrize("empty_universe", [None, ""])
    def test_constructor_empty_universe_domain(self, signer, empty_universe):
        credentials = jwt.OnDemandCredentials(
            signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SERVICE_ACCOUNT_EMAIL,
            universe_domain=empty_universe,
        )
        assert credentials.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN

    def test_with_universe_domain(self, signer):
        non_default = self.credentials.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
        assert isinstance(non_default, jwt.OnDemandCredentials)
        assert non_default.universe_domain == FAKE_UNIVERSE_DOMAIN

        reset_default = non_default.with_universe_domain(
            auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        )
        assert reset_default.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN

        custom_creds = jwt.OnDemandCredentials(
            signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SUBJECT,
            additional_claims=self.ADDITIONAL_CLAIMS,
            token_lifetime=600,
            max_cache_size=2,
            quota_project_id="project-foo",
        )
        cloned = custom_creds.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
        assert cloned._signer == custom_creds._signer
        assert cloned._issuer == custom_creds._issuer
        assert cloned._subject == self.SUBJECT
        assert cloned._additional_claims == self.ADDITIONAL_CLAIMS
        assert cloned._token_lifetime == 600
        assert cloned._cache.maxsize == 2
        assert cloned._cache is not custom_creds._cache
        assert cloned._quota_project_id == "project-foo"
        assert cloned.universe_domain == FAKE_UNIVERSE_DOMAIN

    @pytest.mark.parametrize(
        "invalid_universe",
        [None, "", "   ", " example.com", "https://example.com", 123],
    )
    def test_with_universe_domain_invalid_raises(self, invalid_universe):
        with pytest.raises(exceptions.InvalidValue):
            self.credentials.with_universe_domain(invalid_universe)

    def test_with_claims(self):
        new_claims = {"meep": "moop"}
        new_credentials = self.credentials.with_claims(additional_claims=new_claims)

        assert new_credentials._signer == self.credentials._signer
        assert new_credentials._issuer == self.credentials._issuer
        assert new_credentials._subject == self.credentials._subject
        assert new_credentials._additional_claims == new_claims
        assert (
            self.credentials.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
            .with_claims(additional_claims=new_claims)
            .universe_domain
            == FAKE_UNIVERSE_DOMAIN
        )
        custom_lifetime_creds = jwt.OnDemandCredentials(
            self.credentials.signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SERVICE_ACCOUNT_EMAIL,
            token_lifetime=600,
        )
        assert (
            custom_lifetime_creds.with_claims(
                additional_claims=new_claims
            )._token_lifetime
            == 600
        )

    def test_with_quota_project(self):
        quota_project_id = "project-foo"
        new_credentials = self.credentials.with_quota_project(quota_project_id)

        assert new_credentials._signer == self.credentials._signer
        assert new_credentials._issuer == self.credentials._issuer
        assert new_credentials._subject == self.credentials._subject
        assert new_credentials._additional_claims == self.credentials._additional_claims
        assert new_credentials._quota_project_id == quota_project_id
        assert (
            self.credentials.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
            .with_quota_project(quota_project_id)
            .universe_domain
            == FAKE_UNIVERSE_DOMAIN
        )
        custom_lifetime_creds = jwt.OnDemandCredentials(
            self.credentials.signer,
            self.SERVICE_ACCOUNT_EMAIL,
            self.SERVICE_ACCOUNT_EMAIL,
            token_lifetime=600,
        )
        assert (
            custom_lifetime_creds.with_quota_project(quota_project_id)._token_lifetime
            == 600
        )

    def test_sign_bytes(self):
        to_sign = b"123"
        signature = self.credentials.sign_bytes(to_sign)
        assert crypt.verify_signature(to_sign, signature, PUBLIC_CERT_BYTES)

    def test_signer(self):
        assert isinstance(self.credentials.signer, crypt.RSASigner)

    def test_signer_email(self):
        assert self.credentials.signer_email == SERVICE_ACCOUNT_INFO["client_email"]

    def _verify_token(self, token):
        payload = jwt.decode(token, PUBLIC_CERT_BYTES)
        assert payload["iss"] == self.SERVICE_ACCOUNT_EMAIL
        return payload

    def test_refresh(self):
        with pytest.raises(exceptions.RefreshError):
            self.credentials.refresh(None)

    def test_before_request(self):
        headers = {}

        self.credentials.before_request(
            None, "GET", "http://example.com?a=1#3", headers
        )

        _, token = headers["authorization"].split(" ")
        payload = self._verify_token(token)

        assert payload["aud"] == "http://example.com"

        # Making another request should re-use the same token.
        self.credentials.before_request(None, "GET", "http://example.com?b=2", headers)

        _, new_token = headers["authorization"].split(" ")

        assert new_token == token

    def test_expired_token(self):
        self.credentials._cache["audience"] = (
            mock.sentinel.token,
            datetime.datetime.min,
        )

        token = self.credentials._get_jwt_for_audience("audience")

        assert token != mock.sentinel.token
