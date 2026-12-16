# Copyright 2021 The sqlalchemy-bigquery Authors
#
# Use of this source code is governed by an MIT-style
# license that can be found in the LICENSE file or at
# https://opensource.org/licenses/MIT.

import base64
import json
from unittest import mock

import google.auth
import google.auth.credentials
import pytest
import sqlalchemy
from google.cloud import bigquery
from google.oauth2 import service_account

from sqlalchemy_bigquery import _helpers, base


class AnonymousCredentialsWithProject(google.auth.credentials.AnonymousCredentials):
    """Fake credentials to trick isinstance"""

    def __init__(self, project):
        super().__init__()
        self.project_id = project

    def with_scopes(self, scopes):
        return self


@pytest.fixture(scope="session")
def module_under_test():
    from sqlalchemy_bigquery import _helpers

    return _helpers


def test_create_bigquery_client_with_credentials_path(monkeypatch, module_under_test):
    mock_service_account = mock.create_autospec(service_account.Credentials)
    mock_service_account.from_service_account_file.return_value = (
        AnonymousCredentialsWithProject("service-account-project")
    )
    monkeypatch.setattr(service_account, "Credentials", mock_service_account)

    bqclient = module_under_test.create_bigquery_client(
        credentials_path="path/to/key.json",
    )

    assert bqclient.project == "service-account-project"


def test_create_bigquery_client_with_credentials_path_respects_project(
    monkeypatch, module_under_test
):
    """Test that project_id is used, even when there is a default project.

    https://github.com/googleapis/python-bigquery-sqlalchemy/issues/48
    """
    mock_service_account = mock.create_autospec(service_account.Credentials)
    mock_service_account.from_service_account_file.return_value = (
        AnonymousCredentialsWithProject("service-account-project")
    )
    monkeypatch.setattr(service_account, "Credentials", mock_service_account)

    bqclient = module_under_test.create_bigquery_client(
        credentials_path="path/to/key.json",
        project_id="connection-url-project",
    )

    assert bqclient.project == "connection-url-project"


def test_create_bigquery_client_with_credentials_info(monkeypatch, module_under_test):
    mock_service_account = mock.create_autospec(service_account.Credentials)
    mock_service_account.from_service_account_info.return_value = (
        AnonymousCredentialsWithProject("service-account-project")
    )
    monkeypatch.setattr(service_account, "Credentials", mock_service_account)

    bqclient = module_under_test.create_bigquery_client(
        credentials_info={
            "type": "service_account",
            "project_id": "service-account-project",
        },
    )

    assert bqclient.project == "service-account-project"


def test_create_bigquery_client_with_credentials_info_respects_project(
    monkeypatch, module_under_test
):
    """Test that project_id is used, even when there is a default project.

    https://github.com/googleapis/python-bigquery-sqlalchemy/issues/48
    """
    mock_service_account = mock.create_autospec(service_account.Credentials)
    mock_service_account.from_service_account_info.return_value = (
        AnonymousCredentialsWithProject("service-account-project")
    )
    monkeypatch.setattr(service_account, "Credentials", mock_service_account)

    bqclient = module_under_test.create_bigquery_client(
        credentials_info={
            "type": "service_account",
            "project_id": "service-account-project",
        },
        project_id="connection-url-project",
    )

    assert bqclient.project == "connection-url-project"


def test_create_bigquery_client_with_credentials_base64(monkeypatch, module_under_test):
    mock_service_account = mock.create_autospec(service_account.Credentials)
    mock_service_account.from_service_account_info.return_value = (
        AnonymousCredentialsWithProject("service-account-project")
    )
    monkeypatch.setattr(service_account, "Credentials", mock_service_account)

    credentials_info = (
        {"type": "service_account", "project_id": "service-account-project"},
    )

    credentials_base64 = base64.b64encode(json.dumps(credentials_info).encode())

    bqclient = module_under_test.create_bigquery_client(
        credentials_base64=credentials_base64
    )

    assert bqclient.project == "service-account-project"


def test_create_bigquery_client_with_credentials_base64_respects_project(
    monkeypatch, module_under_test
):
    """Test that project_id is used, even when there is a default project.

    https://github.com/googleapis/python-bigquery-sqlalchemy/issues/48
    """
    mock_service_account = mock.create_autospec(service_account.Credentials)
    mock_service_account.from_service_account_info.return_value = (
        AnonymousCredentialsWithProject("service-account-project")
    )
    monkeypatch.setattr(service_account, "Credentials", mock_service_account)

    credentials_info = (
        {"type": "service_account", "project_id": "service-account-project"},
    )

    credentials_base64 = base64.b64encode(json.dumps(credentials_info).encode())

    bqclient = module_under_test.create_bigquery_client(
        credentials_base64=credentials_base64,
        project_id="connection-url-project",
    )

    assert bqclient.project == "connection-url-project"


def test_create_bigquery_client_with_default_credentials(
    monkeypatch, module_under_test
):
    def mock_default_credentials(*args, **kwargs):
        return (google.auth.credentials.AnonymousCredentials(), "default-project")

    monkeypatch.setattr(google.auth, "default", mock_default_credentials)

    bqclient = module_under_test.create_bigquery_client()

    assert bqclient.project == "default-project"


def test_create_bigquery_client_with_default_credentials_respects_project(
    monkeypatch, module_under_test
):
    """Test that project_id is used, even when there is a default project.

    https://github.com/googleapis/python-bigquery-sqlalchemy/issues/48
    """

    def mock_default_credentials(*args, **kwargs):
        return (google.auth.credentials.AnonymousCredentials(), "default-project")

    monkeypatch.setattr(google.auth, "default", mock_default_credentials)

    bqclient = module_under_test.create_bigquery_client(
        project_id="connection-url-project",
    )

    assert bqclient.project == "connection-url-project"


def test_substitute_string_re(module_under_test):
    import re

    foo_to_baz = module_under_test.substitute_string_re_method(
        "foo", flags=re.IGNORECASE, repl="baz"
    )
    assert (
        foo_to_baz(object(), "some foo and FOO is good") == "some baz and baz is good"
    )


def test_substitute_re_func(module_under_test):
    import re

    @module_under_test.substitute_re_method("foo", re.IGNORECASE)
    def Foo_to_bar(self, m):
        return "bar"

    assert (
        Foo_to_bar(object(), "some foo and FOO is good") == "some bar and bar is good"
    )

    @module_under_test.substitute_re_method("foo")
    def foo_to_bar(self, m, x="bar"):
        return x

    assert (
        foo_to_bar(object(), "some foo and FOO is good") == "some bar and FOO is good"
    )

    assert (
        foo_to_bar(object(), "some foo and FOO is good", "hah")
        == "some hah and FOO is good"
    )

    assert (
        foo_to_bar(object(), "some foo and FOO is good", x="hah")
        == "some hah and FOO is good"
    )

    assert foo_to_bar.__name__ == "foo_to_bar"


def test_substitute_re_func_self(module_under_test):
    class Replacer:
        def __init__(self, x):
            self.x = x

        @module_under_test.substitute_re_method("foo")
        def foo_to_bar(self, m):
            return self.x

    assert (
        Replacer("hah").foo_to_bar("some foo and FOO is good")
        == "some hah and FOO is good"
    )


@pytest.mark.parametrize(
    "user_agent, expected_user_agent",
    [
        (None, f"sqlalchemy/{_helpers.sqlalchemy.__version__}"),
        ("my-user-agent", "my-user-agent"),
    ],
)
def test_google_client_info(user_agent, expected_user_agent):
    client_info = _helpers.google_client_info(user_agent=user_agent)
    assert client_info.to_user_agent().startswith(expected_user_agent)


def test_create_bigquery_client_default_scopes_warns(monkeypatch, module_under_test):
    mock_default = mock.Mock(
        return_value=(google.auth.credentials.AnonymousCredentials(), "default-project")
    )
    monkeypatch.setattr(google.auth, "default", mock_default)

    with pytest.warns(FutureWarning, match="default scopes will be narrowed"):
        module_under_test.create_bigquery_client()

    mock_default.assert_called_once_with(scopes=_helpers.SCOPES)


@pytest.mark.parametrize(
    ("scopes", "expected_scopes"),
    [
        pytest.param(
            ("https://www.googleapis.com/auth/bigquery.readonly",),
            ("https://www.googleapis.com/auth/bigquery.readonly",),
            id="custom_tuple",
        ),
        pytest.param(
            ["https://www.googleapis.com/auth/bigquery"],
            ("https://www.googleapis.com/auth/bigquery",),
            id="custom_list_normalized_to_tuple",
        ),
    ],
)
def test_create_bigquery_client_default_credentials_with_scopes(
    monkeypatch, module_under_test, scopes, expected_scopes
):
    mock_default = mock.Mock(
        return_value=(google.auth.credentials.AnonymousCredentials(), "default-project")
    )
    monkeypatch.setattr(google.auth, "default", mock_default)

    module_under_test.create_bigquery_client(scopes=scopes)

    mock_default.assert_called_once_with(scopes=expected_scopes)


def test_create_bigquery_client_credentials_path_with_custom_scopes(
    monkeypatch, module_under_test
):
    custom_scopes = ("https://www.googleapis.com/auth/bigquery",)
    creds = mock.Mock(spec=service_account.Credentials, project_id="sa-project")
    creds.with_scopes.return_value = AnonymousCredentialsWithProject("sa-project")
    mock_service_account = mock.create_autospec(service_account.Credentials)
    mock_service_account.from_service_account_file.return_value = creds
    monkeypatch.setattr(service_account, "Credentials", mock_service_account)

    module_under_test.create_bigquery_client(
        credentials_path="path/to/key.json",
        scopes=custom_scopes,
    )

    creds.with_scopes.assert_called_once_with(custom_scopes)


def test_create_bigquery_client_credentials_info_with_custom_scopes(
    monkeypatch, module_under_test
):
    custom_scopes = ("https://www.googleapis.com/auth/bigquery.readonly",)
    creds = mock.Mock(spec=service_account.Credentials, project_id="sa-project")
    creds.with_scopes.return_value = AnonymousCredentialsWithProject("sa-project")
    mock_service_account = mock.create_autospec(service_account.Credentials)
    mock_service_account.from_service_account_info.return_value = creds
    monkeypatch.setattr(service_account, "Credentials", mock_service_account)

    module_under_test.create_bigquery_client(
        credentials_info={"type": "service_account", "project_id": "sa-project"},
        scopes=custom_scopes,
    )

    creds.with_scopes.assert_called_once_with(custom_scopes)


@pytest.mark.parametrize(
    "invalid_scopes",
    [
        pytest.param("https://www.googleapis.com/auth/bigquery", id="str"),
        pytest.param(b"https://www.googleapis.com/auth/bigquery", id="bytes"),
        pytest.param(123, id="int"),
    ],
)
def test_create_bigquery_client_invalid_scopes_raises(
    monkeypatch, module_under_test, invalid_scopes
):
    mock_default = mock.Mock()
    monkeypatch.setattr(google.auth, "default", mock_default)

    with pytest.raises(
        TypeError, match="scopes must be an iterable of strings or None"
    ):
        module_under_test.create_bigquery_client(scopes=invalid_scopes)

    mock_default.assert_not_called()


@pytest.mark.parametrize(
    "scopes",
    [
        pytest.param(None, id="default_none"),
        pytest.param(
            ("https://www.googleapis.com/auth/bigquery.readonly",),
            id="custom_readonly",
        ),
    ],
)
def test_dialect_forwards_scopes_to_create_bigquery_client(scopes):
    dialect = base.BigQueryDialect(scopes=scopes)
    url = sqlalchemy.engine.url.make_url("bigquery://test-proj/test_ds")
    fake_client = mock.create_autospec(bigquery.Client, instance=True)
    fake_client.project = "test-proj"
    mock.seal(fake_client)

    with mock.patch.object(
        _helpers, "create_bigquery_client", autospec=True, return_value=fake_client
    ) as mock_create:
        dialect.create_connect_args(url)

    mock_create.assert_called_once()
    assert mock_create.call_args.kwargs["scopes"] is scopes
