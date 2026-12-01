# Copyright (c) 2017 pandas-gbq Authors All rights reserved.
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file.

# -*- coding: utf-8 -*-

import json
import warnings
from unittest import mock

import pytest

from pandas_gbq import auth


def test_get_credentials_private_key_raises_notimplementederror(monkeypatch):
    private_key = json.dumps(
        {
            "private_key": "some_key",
            "client_email": "service-account@example.com",
            "project_id": "private-key-project",
        }
    )
    with pytest.raises(NotImplementedError, match="private_key"):
        auth.get_credentials(private_key=private_key)


def test_get_credentials_default_credentials(monkeypatch):
    import google.auth
    import google.auth.credentials
    import google.cloud.bigquery
    import pydata_google_auth

    mock_user_credentials = mock.create_autospec(google.auth.credentials.Credentials)

    def mock_default_credentials(scopes, **kwargs):
        return (mock_user_credentials, "test-project")

    monkeypatch.setattr(pydata_google_auth, "default", mock_default_credentials)

    credentials, project = auth.get_credentials()
    assert project == "test-project"
    assert credentials is not None


def test_get_credentials_load_user_no_default(monkeypatch):
    import google.auth
    import google.auth.credentials
    import pydata_google_auth
    import pydata_google_auth.cache

    mock_user_credentials = mock.create_autospec(google.auth.credentials.Credentials)

    def mock_default_credentials(scopes, **kwargs):
        return (mock_user_credentials, None)

    monkeypatch.setattr(pydata_google_auth, "default", mock_default_credentials)

    credentials, project = auth.get_credentials()
    assert project is None
    assert credentials is mock_user_credentials


def test_get_credentials_cache_w_reauth():
    import pydata_google_auth.cache

    cache = auth.get_credentials_cache(True)
    assert isinstance(cache, pydata_google_auth.cache.WriteOnlyCredentialsCache)


def test_get_credentials_uses_local_webserver_kwarg(monkeypatch):
    import google.auth.credentials
    import pydata_google_auth

    mock_user_credentials = mock.create_autospec(google.auth.credentials.Credentials)
    captured_kwargs = {}

    def mock_default_credentials(scopes, **kwargs):
        captured_kwargs.update(kwargs)
        return (mock_user_credentials, "test-project")

    monkeypatch.setattr(pydata_google_auth, "default", mock_default_credentials)

    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always", FutureWarning)
        credentials, project = auth.get_credentials()

    assert credentials is mock_user_credentials
    assert project == "test-project"
    assert captured_kwargs["use_local_webserver"] is True
    assert "auth_local_webserver" not in captured_kwargs
    assert captured_kwargs["redirect_uri"] is None
    assert recorded == []


def test_get_credentials_auth_local_webserver_false_warns_deprecated(monkeypatch):
    import google.auth.credentials
    import pydata_google_auth

    mock_user_credentials = mock.create_autospec(google.auth.credentials.Credentials)
    captured_kwargs = {}

    def mock_default_credentials(scopes, **kwargs):
        captured_kwargs.update(kwargs)
        return (mock_user_credentials, "test-project")

    monkeypatch.setattr(pydata_google_auth, "default", mock_default_credentials)

    with pytest.warns(FutureWarning, match="auth_local_webserver=False is deprecated"):
        credentials, project = auth.get_credentials(auth_local_webserver=False)

    assert credentials is mock_user_credentials
    assert project == "test-project"
    assert captured_kwargs["use_local_webserver"] is False


def test_get_credentials_auth_redirect_uri_warns_deprecated(monkeypatch):
    import google.auth.credentials
    import pydata_google_auth

    mock_user_credentials = mock.create_autospec(google.auth.credentials.Credentials)
    captured_kwargs = {}

    def mock_default_credentials(scopes, **kwargs):
        captured_kwargs.update(kwargs)
        return (mock_user_credentials, "test-project")

    monkeypatch.setattr(pydata_google_auth, "default", mock_default_credentials)

    redirect_uri = "https://example.com/oauth.html"
    with pytest.warns(FutureWarning, match="auth_redirect_uri is deprecated"):
        credentials, project = auth.get_credentials(auth_redirect_uri=redirect_uri)

    assert credentials is mock_user_credentials
    assert project == "test-project"
    assert captured_kwargs["redirect_uri"] == redirect_uri
