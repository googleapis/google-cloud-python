# Copyright 2021 The sqlalchemy-bigquery Authors
#
# Use of this source code is governed by an MIT-style
# license that can be found in the LICENSE file or at
# https://opensource.org/licenses/MIT.

import base64
import copy
import functools
import json
import re
import warnings
from collections.abc import Iterable, Mapping
from typing import Any, Optional

import google.auth
import sqlalchemy
from google.api_core import client_info
from google.api_core import client_options as client_options_lib
from google.cloud import bigquery
from google.oauth2 import service_account

USER_AGENT_TEMPLATE = "sqlalchemy/{}"
SCOPES = (
    "https://www.googleapis.com/auth/bigquery",
    "https://www.googleapis.com/auth/cloud-platform",
    "https://www.googleapis.com/auth/drive",
)


def google_client_info(
    user_agent: Optional[str] = None,
) -> google.api_core.client_info.ClientInfo:
    """
    Return a client_info object, with an optional user agent
    string.  If user_agent is None, use a default value.
    """

    if user_agent is None:
        user_agent = USER_AGENT_TEMPLATE.format(sqlalchemy.__version__)
    return client_info.ClientInfo(user_agent=user_agent)


# TODO(https://github.com/googleapis/google-cloud-python/issues/19297): Replace with
# google.api_core.client_options.normalize_client_options once available and
# minimum allowed google-api-core version exceeds that release.
def _normalize_client_options(
    client_options: client_options_lib.ClientOptions | Mapping[str, Any] | None,
) -> client_options_lib.ClientOptions | None:
    """Normalize ``client_options`` to a fresh ``ClientOptions`` copy or ``None``.

    Args:
        client_options: Optional ``ClientOptions`` instance, ``Mapping``, or
            ``None``.

    Returns:
        A fresh ``ClientOptions`` copy, or ``None`` if ``client_options`` is
        ``None``.

    Raises:
        TypeError: If ``client_options`` is not a ``ClientOptions`` instance,
            ``Mapping``, or ``None``.
        ValueError: If ``client_options`` is a ``Mapping`` containing an
            unrecognized option name.
    """
    if client_options is None:
        return None
    if isinstance(client_options, Mapping):
        return client_options_lib.from_dict(client_options)
    if isinstance(client_options, client_options_lib.ClientOptions):
        return copy.copy(client_options)
    raise TypeError(
        "client_options must be a ClientOptions instance, Mapping, or None; "
        f"got {type(client_options).__name__}"
    )


def _normalize_scopes(scopes: Iterable[str] | None) -> tuple[str, ...]:
    """Normalize ``scopes`` to a tuple of OAuth scope strings.

    Args:
        scopes: Optional iterable of OAuth scope strings. If ``None``,
            defaults to :data:`SCOPES`.

    Returns:
        A tuple of OAuth scope strings to attach to credentials.

    Raises:
        TypeError: If ``scopes`` is a ``str``, ``bytes``, or not iterable.
    """
    if scopes is None:
        warnings.warn(
            "Pass scopes explicitly to restrict permissions; the default scopes "
            "will be narrowed in a future major release.",
            FutureWarning,
            stacklevel=3,
        )
        return SCOPES
    if isinstance(scopes, (str, bytes)) or not isinstance(scopes, Iterable):
        raise TypeError(
            "scopes must be an iterable of strings or None; "
            f"got {type(scopes).__name__}"
        )
    return tuple(scopes)


def create_bigquery_client(
    credentials_info: Optional[dict] = None,
    credentials_path: Optional[str] = None,
    credentials_base64: Optional[str] = None,
    default_query_job_config: Optional[google.cloud.bigquery.job.QueryJobConfig] = None,
    location: Optional[str] = None,
    project_id: Optional[str] = None,
    user_agent: Optional[google.api_core.client_info.ClientInfo] = None,
    client_options: client_options_lib.ClientOptions | Mapping[str, Any] | None = None,
    scopes: Iterable[str] | None = None,
) -> google.cloud.bigquery.Client:
    """Construct a BigQuery client object.

    Args:
        credentials_info Optional[dict]:
        credentials_path Optional[str]:
        credentials_base64 Optional[str]:
        default_query_job_config (Optional[google.cloud.bigquery.job.QueryJobConfig]):
            Default ``QueryJobConfig``.
            Will be merged into job configs passed into the ``query`` method.
        location (Optional[str]):
            Default location for jobs / datasets / tables.
        project_id (Optional[str]):
            Project ID for the project which the client acts on behalf of.
        user_agent (Optional[google.api_core.client_info.ClientInfo]):
            The client info used to send a user-agent string along with API
            requests. If ``None``, then default info will be used. Generally,
            you only need to set this if you're developing your own library
            or partner tool.
        client_options (client_options_lib.ClientOptions | Mapping[str, Any] | None):
            Client options (such as ``universe_domain`` or ``api_endpoint``)
            forwarded to ``google.cloud.bigquery.Client``. If ``None``, default
            client options are used.
        scopes (Iterable[str] | None):
            Optional OAuth scopes to attach to credentials. If ``None``,
            defaults to :data:`SCOPES` (which includes BigQuery, cloud-platform,
            and Drive scopes for external tables).
    """

    effective_scopes = _normalize_scopes(scopes)
    default_project = None

    if credentials_base64:
        credentials_info = json.loads(base64.b64decode(credentials_base64))

    if credentials_path:
        credentials = service_account.Credentials.from_service_account_file(
            credentials_path
        )
        credentials = credentials.with_scopes(effective_scopes)
        default_project = credentials.project_id
    elif credentials_info:
        credentials = service_account.Credentials.from_service_account_info(
            credentials_info
        )
        credentials = credentials.with_scopes(effective_scopes)
        default_project = credentials.project_id
    else:
        credentials, default_project = google.auth.default(scopes=effective_scopes)

    if project_id is None:
        project_id = default_project

    client_info = google_client_info(user_agent=user_agent)
    client_options = _normalize_client_options(client_options)

    return bigquery.Client(
        client_info=client_info,
        project=project_id,
        credentials=credentials,
        location=location,
        default_query_job_config=default_query_job_config,
        client_options=client_options,
    )


def substitute_re_method(r, flags=0, repl=None):
    if repl is None:
        return lambda f: substitute_re_method(r, flags, f)

    r = re.compile(r, flags)

    @functools.wraps(repl)
    def sub(self, s, *args, **kw):
        def repl_(m):
            return repl(self, m, *args, **kw)

        return r.sub(repl_, s)

    return sub


def substitute_string_re_method(r, *, repl, flags=0):
    r = re.compile(r, flags)
    return lambda self, s: r.sub(repl, s)
