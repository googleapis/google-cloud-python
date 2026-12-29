# Copyright 2016 Google LLC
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

from datetime import datetime

import os
import pytest

import google.auth
from google.auth import compute_engine
from google.auth import _helpers
from google.auth import exceptions
from google.auth import jwt
from google.auth.compute_engine import _metadata
import google.oauth2.id_token

AUDIENCE = "https://pubsub.googleapis.com"


@pytest.fixture(autouse=True)
def check_gce_environment(http_request):
    # 1. Verify we are actually on a GCE instance
    try:
        _metadata.get_service_account_info(http_request)
    except exceptions.TransportError:
        pytest.skip("Compute Engine metadata service is not available.")

    # 2. Prevent local Service Account key from overriding GCE credentials
    original_creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if "GOOGLE_APPLICATION_CREDENTIALS" in os.environ:
        del os.environ["GOOGLE_APPLICATION_CREDENTIALS"]

    yield

    # 3. Restore environment after the test
    if original_creds is not None:
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = original_creds


def _skip_if_metadata_identity_unsupported(exc):
    message = str(exc)
    if (
        "Status: 404" in message
        and "please provide a user-specified service account" in message
    ):
        pytest.skip(
            "Compute Engine metadata identity endpoint is not supported in this "
            "environment (e.g., Cloud Build)."
        )


def test_refresh(http_request, token_info):
    credentials = compute_engine.Credentials()

    credentials.refresh(http_request)

    assert credentials.token is not None
    assert credentials.service_account_email is not None

    info = token_info(credentials.token)
    info_scopes = _helpers.string_to_scopes(info["scope"])
    # Normalize 'https://www.googleapis.com/auth/userinfo.email' to 'email'
    # as tokeninfo may return either or both representations.
    normalized_creds_scopes = {
        "email" if s == "https://www.googleapis.com/auth/userinfo.email" else s
        for s in credentials.scopes
    }
    normalized_info_scopes = {
        "email" if s == "https://www.googleapis.com/auth/userinfo.email" else s
        for s in info_scopes
    }
    assert normalized_creds_scopes == normalized_info_scopes


def test_default(verify_refresh):
    credentials, project_id = google.auth.default()

    assert project_id is not None
    assert isinstance(credentials, compute_engine.Credentials)
    verify_refresh(credentials)


def test_id_token_from_metadata(http_request):
    credentials = compute_engine.IDTokenCredentials(
        http_request, AUDIENCE, use_metadata_identity_endpoint=True
    )
    try:
        credentials.refresh(http_request)
    except exceptions.RefreshError as exc:
        _skip_if_metadata_identity_unsupported(exc)
        raise

    _, payload, _, _ = jwt._unverified_decode(credentials.token)
    assert credentials.valid
    assert payload["aud"] == AUDIENCE
    assert datetime.fromtimestamp(payload["exp"]) == credentials.expiry


def test_fetch_id_token(http_request):
    try:
        token = google.oauth2.id_token.fetch_id_token(http_request, AUDIENCE)
    except exceptions.RefreshError as exc:
        _skip_if_metadata_identity_unsupported(exc)
        raise

    _, payload, _, _ = jwt._unverified_decode(token)
    assert payload["aud"] == AUDIENCE
