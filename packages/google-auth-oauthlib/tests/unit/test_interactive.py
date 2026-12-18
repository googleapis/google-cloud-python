# Copyright 2019 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import socket
from unittest import mock

import pytest

_UNIVERSE_DOMAIN_ENV = "GOOGLE_CLOUD_UNIVERSE_DOMAIN"
_TEST_SCOPES = ["scopes"]
_TEST_CLIENT_ID = "some-client-id"
_TEST_CLIENT_SECRET = "shh-secret"
_DEFAULT_AUTH_URI = "https://accounts.google.com/o/oauth2/auth"
_DEFAULT_TOKEN_URI = "https://oauth2.googleapis.com/token"
_CUSTOM_AUTH_URI = "https://auth.example.com/o/oauth2/auth"
_CUSTOM_TOKEN_URI = "https://oauth2.example.com/token"
_ALT_CUSTOM_AUTH_URI = "https://custom.example.com/auth"
_ALT_CUSTOM_TOKEN_URI = "https://custom.example.com/token"


@pytest.fixture(autouse=True)
def clear_universe_env(monkeypatch):
    monkeypatch.delenv(_UNIVERSE_DOMAIN_ENV, raising=False)


@pytest.fixture
def mock_installed_app_flow():
    from google_auth_oauthlib import flow

    mock_flow_instance = mock.create_autospec(flow.InstalledAppFlow, instance=True)
    with mock.patch.object(flow, "InstalledAppFlow", autospec=True) as mock_flow_cls:
        mock_flow_cls.from_client_config.return_value = mock_flow_instance
        yield mock_flow_cls, mock_flow_instance


def test_find_open_port_finds_start_port(monkeypatch):
    from google_auth_oauthlib import interactive as module_under_test

    monkeypatch.setattr(socket, "socket", mock.create_autospec(socket.socket))
    port = module_under_test.find_open_port(9999)
    assert port == 9999


def test_find_open_port_finds_stop_port(monkeypatch):
    from google_auth_oauthlib import interactive as module_under_test

    socket_instance = mock.create_autospec(socket.socket, instance=True)

    def mock_socket(family, type_):
        return socket_instance

    monkeypatch.setattr(socket, "socket", mock_socket)
    socket_instance.listen.side_effect = [socket.error] * 99 + [None]
    port = module_under_test.find_open_port(9000, stop=9100)
    assert port == 9099


def test_find_open_port_returns_none(monkeypatch):
    from google_auth_oauthlib import interactive as module_under_test

    socket_instance = mock.create_autospec(socket.socket, instance=True)

    def mock_socket(family, type_):
        return socket_instance

    monkeypatch.setattr(socket, "socket", mock_socket)
    socket_instance.listen.side_effect = socket.error
    port = module_under_test.find_open_port(9000)
    assert port is None
    socket_instance.listen.assert_has_calls(mock.call(1) for _ in range(100))


def test_is_port_open_ipv6_checks(monkeypatch):
    import errno

    from google_auth_oauthlib import interactive as module_under_test

    sock4 = mock.create_autospec(socket.socket, instance=True)
    sock6 = mock.MagicMock()

    def make_sock(family, type_):
        if family == socket.AF_INET6:
            return sock6
        return sock4

    monkeypatch.setattr(socket, "socket", make_sock)

    sock6.__enter__.return_value.connect_ex.return_value = 0
    assert not module_under_test.is_port_open(8085)

    def mock_socket_fn(family, type_):
        if family == socket.AF_INET6:
            raise OSError(errno.EAFNOSUPPORT, "IPv6 disabled")
        return sock4

    monkeypatch.setattr(socket, "socket", mock_socket_fn)
    assert module_under_test.is_port_open(8085)


def test_get_user_credentials():
    from google_auth_oauthlib import flow
    from google_auth_oauthlib import interactive as module_under_test

    mock_flow_instance = mock.create_autospec(flow.InstalledAppFlow, instance=True)

    with mock.patch(
        "google_auth_oauthlib.flow.InstalledAppFlow", autospec=True
    ) as mock_flow:
        mock_flow.from_client_config.return_value = mock_flow_instance
        module_under_test.get_user_credentials(
            ["scopes"], "some-client-id", "shh-secret"
        )

    mock_flow.from_client_config.assert_called_once_with(mock.ANY, scopes=["scopes"])
    actual_client_config = mock_flow.from_client_config.call_args[0][0]
    assert actual_client_config["installed"]["client_id"] == "some-client-id"
    assert actual_client_config["installed"]["client_secret"] == "shh-secret"
    mock_flow_instance.run_local_server.assert_called_once()


def test_get_user_credentials_raises_connectionerror(monkeypatch):
    from google_auth_oauthlib import flow
    from google_auth_oauthlib import interactive as module_under_test

    def mock_find_open_port(start=8080, stop=None):
        return None

    monkeypatch.setattr(module_under_test, "find_open_port", mock_find_open_port)
    mock_flow = mock.create_autospec(flow.InstalledAppFlow, instance=True)

    with (
        mock.patch(
            "google_auth_oauthlib.flow.InstalledAppFlow", autospec=True
        ) as mock_flow,
        pytest.raises(ConnectionError),
    ):
        mock_flow.from_client_config.return_value = mock_flow
        module_under_test.get_user_credentials(
            ["scopes"], "some-client-id", "shh-secret"
        )

    mock_flow.run_local_server.assert_not_called()


@pytest.mark.parametrize(
    "env_universe,universe_arg,auth_uri,token_uri,"
    "expected_auth_uri,expected_token_uri,expected_universe",
    [
        pytest.param(
            None,
            " example.com ",
            f" {_CUSTOM_AUTH_URI} ",
            f" {_CUSTOM_TOKEN_URI} ",
            _CUSTOM_AUTH_URI,
            _CUSTOM_TOKEN_URI,
            "example.com",
            id="custom_universe_arg_strips_values",
        ),
        pytest.param(
            "example.com",
            None,
            _CUSTOM_AUTH_URI,
            _CUSTOM_TOKEN_URI,
            _CUSTOM_AUTH_URI,
            _CUSTOM_TOKEN_URI,
            "example.com",
            id="custom_universe_from_env",
        ),
        pytest.param(
            "example.com",
            "googleapis.com",
            None,
            None,
            _DEFAULT_AUTH_URI,
            _DEFAULT_TOKEN_URI,
            "googleapis.com",
            id="explicit_default_universe_overrides_env",
        ),
        pytest.param(
            " googleapis.com ",
            None,
            None,
            None,
            _DEFAULT_AUTH_URI,
            _DEFAULT_TOKEN_URI,
            None,
            id="env_default_universe_omits_universe_domain",
        ),
        pytest.param(
            None,
            None,
            f" {_ALT_CUSTOM_AUTH_URI} ",
            None,
            _ALT_CUSTOM_AUTH_URI,
            _DEFAULT_TOKEN_URI,
            None,
            id="default_universe_custom_auth_uri_only",
        ),
        pytest.param(
            None,
            None,
            None,
            f" {_ALT_CUSTOM_TOKEN_URI} ",
            _DEFAULT_AUTH_URI,
            _ALT_CUSTOM_TOKEN_URI,
            None,
            id="default_universe_custom_token_uri_only",
        ),
        pytest.param(
            None,
            None,
            f" {_ALT_CUSTOM_AUTH_URI} ",
            f" {_ALT_CUSTOM_TOKEN_URI} ",
            _ALT_CUSTOM_AUTH_URI,
            _ALT_CUSTOM_TOKEN_URI,
            None,
            id="default_universe_custom_both_endpoints",
        ),
    ],
)
def test_get_user_credentials_universe_and_endpoints(
    monkeypatch,
    mock_installed_app_flow,
    env_universe,
    universe_arg,
    auth_uri,
    token_uri,
    expected_auth_uri,
    expected_token_uri,
    expected_universe,
):
    from google_auth_oauthlib import interactive as module_under_test

    if env_universe is not None:
        monkeypatch.setenv(_UNIVERSE_DOMAIN_ENV, env_universe)
    mock_flow, mock_flow_instance = mock_installed_app_flow

    module_under_test.get_user_credentials(
        _TEST_SCOPES,
        _TEST_CLIENT_ID,
        _TEST_CLIENT_SECRET,
        universe_domain=universe_arg,
        auth_uri=auth_uri,
        token_uri=token_uri,
    )

    actual = mock_flow.from_client_config.call_args[0][0]["installed"]
    assert actual["auth_uri"] == expected_auth_uri
    assert actual["token_uri"] == expected_token_uri
    if expected_universe is None:
        assert "universe_domain" not in actual
    else:
        assert actual["universe_domain"] == expected_universe
    mock_flow_instance.run_local_server.assert_called_once()


@pytest.mark.parametrize(
    "auth_uri,token_uri,match",
    [
        pytest.param(
            "", None, "auth_uri must be a non-empty string", id="empty_auth_uri"
        ),
        pytest.param(
            "   ",
            None,
            "auth_uri must be a non-empty string",
            id="whitespace_auth_uri",
        ),
        pytest.param(
            123, None, "auth_uri must be a non-empty string", id="non_str_auth_uri"
        ),
        pytest.param(
            None, "", "token_uri must be a non-empty string", id="empty_token_uri"
        ),
        pytest.param(
            None,
            "   ",
            "token_uri must be a non-empty string",
            id="whitespace_token_uri",
        ),
        pytest.param(
            None, 123, "token_uri must be a non-empty string", id="non_str_token_uri"
        ),
    ],
)
def test_get_user_credentials_default_universe_invalid_endpoints_raises(
    mock_installed_app_flow, auth_uri, token_uri, match
):
    from google_auth_oauthlib import interactive as module_under_test

    mock_flow, _ = mock_installed_app_flow

    with pytest.raises(ValueError, match=match):
        module_under_test.get_user_credentials(
            _TEST_SCOPES,
            _TEST_CLIENT_ID,
            _TEST_CLIENT_SECRET,
            auth_uri=auth_uri,
            token_uri=token_uri,
        )

    mock_flow.from_client_config.assert_not_called()


@pytest.mark.parametrize(
    "universe_arg,env_universe,auth_uri,token_uri",
    [
        pytest.param("example.com", None, None, None, id="arg_missing_both"),
        pytest.param(
            "example.com",
            None,
            _CUSTOM_AUTH_URI,
            None,
            id="arg_missing_token_uri",
        ),
        pytest.param(
            "example.com",
            None,
            None,
            _CUSTOM_TOKEN_URI,
            id="arg_missing_auth_uri",
        ),
        pytest.param(
            "example.com",
            None,
            "",
            _CUSTOM_TOKEN_URI,
            id="arg_empty_auth_uri",
        ),
        pytest.param(
            "example.com",
            None,
            "   ",
            _CUSTOM_TOKEN_URI,
            id="arg_whitespace_auth_uri",
        ),
        pytest.param(
            "example.com",
            None,
            123,
            _CUSTOM_TOKEN_URI,
            id="arg_non_str_auth_uri",
        ),
        pytest.param(
            "example.com",
            None,
            _CUSTOM_AUTH_URI,
            "",
            id="arg_empty_token_uri",
        ),
        pytest.param(
            "example.com",
            None,
            _CUSTOM_AUTH_URI,
            "   ",
            id="arg_whitespace_token_uri",
        ),
        pytest.param(
            "example.com",
            None,
            _CUSTOM_AUTH_URI,
            123,
            id="arg_non_str_token_uri",
        ),
        pytest.param(None, "example.com", None, None, id="env_missing_both"),
    ],
)
def test_get_user_credentials_non_default_universe_requires_endpoints(
    monkeypatch,
    mock_installed_app_flow,
    universe_arg,
    env_universe,
    auth_uri,
    token_uri,
):
    from google_auth_oauthlib import interactive as module_under_test

    if env_universe is not None:
        monkeypatch.setenv(_UNIVERSE_DOMAIN_ENV, env_universe)
    mock_flow, _ = mock_installed_app_flow

    with pytest.raises(ValueError, match="auth_uri and token_uri must be provided"):
        module_under_test.get_user_credentials(
            _TEST_SCOPES,
            _TEST_CLIENT_ID,
            _TEST_CLIENT_SECRET,
            universe_domain=universe_arg,
            auth_uri=auth_uri,
            token_uri=token_uri,
        )

    mock_flow.from_client_config.assert_not_called()


@pytest.mark.parametrize(
    "universe_arg,env_universe",
    [
        pytest.param("", None, id="arg_empty"),
        pytest.param("   ", None, id="arg_whitespace"),
        pytest.param("bad domain", None, id="arg_contains_space"),
        pytest.param("example.com/path", None, id="arg_contains_path"),
        pytest.param("example..com", None, id="arg_consecutive_dots"),
        pytest.param(".example.com", None, id="arg_leading_dot"),
        pytest.param("example.com.", None, id="arg_trailing_dot"),
        pytest.param("exämple.com", None, id="arg_non_ascii"),
        pytest.param(123, None, id="arg_non_str"),
        pytest.param(None, "", id="env_empty"),
        pytest.param(None, "   ", id="env_whitespace"),
        pytest.param(None, "bad domain", id="env_contains_space"),
    ],
)
def test_get_user_credentials_invalid_universe_domain_raises(
    monkeypatch, mock_installed_app_flow, universe_arg, env_universe
):
    from google_auth_oauthlib import interactive as module_under_test

    if env_universe is not None:
        monkeypatch.setenv(_UNIVERSE_DOMAIN_ENV, env_universe)
    mock_flow, _ = mock_installed_app_flow

    with pytest.raises(
        ValueError, match="Universe domain must be a valid non-empty domain string."
    ):
        module_under_test.get_user_credentials(
            _TEST_SCOPES,
            _TEST_CLIENT_ID,
            _TEST_CLIENT_SECRET,
            universe_domain=universe_arg,
        )

    mock_flow.from_client_config.assert_not_called()
