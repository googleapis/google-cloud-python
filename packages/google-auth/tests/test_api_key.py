# Copyright 2022 Google LLC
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

import pytest  # type: ignore

from google.auth import api_key, credentials, exceptions


def test_credentials_constructor():
    with pytest.raises(ValueError) as excinfo:
        api_key.Credentials("")

    assert excinfo.match(r"Token must be a non-empty API key string")


def test_expired_and_valid():
    creds = api_key.Credentials("api-key")

    assert isinstance(creds, credentials.CredentialsWithUniverseDomain)
    assert creds.valid
    assert creds.token == "api-key"
    assert not creds.expired
    assert creds.universe_domain == credentials.DEFAULT_UNIVERSE_DOMAIN
    assert creds._universe_domain is None
    assert credentials._get_explicit_universe_domain(creds) is None

    creds.refresh(None)
    assert creds.valid
    assert creds.token == "api-key"
    assert not creds.expired


def test_universe_domain():
    creds = api_key.Credentials("api-key", universe_domain="custom.example")
    assert creds.universe_domain == "custom.example"
    assert creds._universe_domain == "custom.example"
    assert credentials._get_explicit_universe_domain(creds) == "custom.example"

    explicit_default = api_key.Credentials(
        "api-key", universe_domain=credentials.DEFAULT_UNIVERSE_DOMAIN
    )
    assert explicit_default.universe_domain == credentials.DEFAULT_UNIVERSE_DOMAIN
    assert (
        credentials._get_explicit_universe_domain(explicit_default)
        == credentials.DEFAULT_UNIVERSE_DOMAIN
    )

    updated = creds.with_universe_domain("other.example")
    assert updated is not creds
    assert updated.token == "api-key"
    assert updated.universe_domain == "other.example"
    assert updated._universe_domain == "other.example"
    assert creds.universe_domain == "custom.example"


@pytest.mark.parametrize("invalid_universe", ["", "bad domain", 123])
def test_invalid_universe_domain(invalid_universe):
    with pytest.raises(exceptions.InvalidValue):
        api_key.Credentials("api-key", universe_domain=invalid_universe)

    creds = api_key.Credentials("api-key")
    with pytest.raises(exceptions.InvalidValue):
        creds.with_universe_domain(invalid_universe)


def test_with_universe_domain_rejects_none():
    creds = api_key.Credentials("api-key")
    with pytest.raises(exceptions.InvalidValue):
        creds.with_universe_domain(None)


def test_before_request():
    creds = api_key.Credentials("api-key")
    headers = {}

    creds.before_request(None, "http://example.com", "GET", headers)
    assert headers["x-goog-api-key"] == "api-key"
