# Copyright (c) 2017 pandas-gbq Authors All rights reserved.
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file.

"""Private module for fetching Google BigQuery credentials."""

import logging
import warnings

logger = logging.getLogger(__name__)


CREDENTIALS_CACHE_DIRNAME = "pandas_gbq"
CREDENTIALS_CACHE_FILENAME = "bigquery_credentials.dat"
SCOPES = ["https://www.googleapis.com/auth/bigquery"]


def get_credentials(
    private_key=None,
    project_id=None,
    reauth=False,
    auth_local_webserver=True,
    auth_redirect_uri=None,
    client_id=None,
    client_secret=None,
):
    # pydata-google-auth does not have type hints nor stubs that mypy uses for type checking.
    # Remove this comment and the ignore pragma upon completing:
    # https://github.com/googleapis/google-cloud-python/issues/17045
    import pydata_google_auth  # type: ignore[import-untyped]

    if private_key:
        raise NotImplementedError(
            """The private_key argument is deprecated. Construct a credentials
object, instead, by using the
google.oauth2.service_account.Credentials.from_service_account_file or
google.oauth2.service_account.Credentials.from_service_account_info class
method from the google-auth package."""
        )

    # TODO(security): Raise NotImplementedError when
    # auth_local_webserver=False or auth_redirect_uri is provided, and force
    # use_local_webserver=True to avoid pydata-google-auth's _run_webapp() flow.
    if not auth_local_webserver:
        warnings.warn(
            "auth_local_webserver=False is deprecated and will be removed in "
            "a future version due to security risks in the console/webapp "
            "OAuth redirect flow. Use auth_local_webserver=True (the default) "
            "for local development, or authenticate headless environments "
            "using Application Default Credentials "
            "(`gcloud auth application-default login --no-browser`) or "
            "explicit `credentials`.",
            FutureWarning,
            stacklevel=2,
        )

    if auth_redirect_uri is not None:
        warnings.warn(
            "auth_redirect_uri is deprecated and will be removed in a future "
            "version along with auth_local_webserver=False. Use Application "
            "Default Credentials "
            "(`gcloud auth application-default login --no-browser`) or pass "
            "explicit `credentials` instead.",
            FutureWarning,
            stacklevel=2,
        )

    credentials, default_project_id = pydata_google_auth.default(
        SCOPES,
        client_id=client_id,
        client_secret=client_secret,
        credentials_cache=get_credentials_cache(reauth),
        use_local_webserver=auth_local_webserver,
        redirect_uri=auth_redirect_uri,
    )

    project_id = project_id or default_project_id
    return credentials, project_id


def get_credentials_cache(reauth):
    # pydata-google-auth does not have type hints nor stubs that mypy uses for type checking.
    # Remove this comment and the ignore pragma upon completing:
    # https://github.com/googleapis/google-cloud-python/issues/17045
    import pydata_google_auth.cache  # type: ignore[import-untyped]

    if reauth:
        return pydata_google_auth.cache.WriteOnlyCredentialsCache(
            dirname=CREDENTIALS_CACHE_DIRNAME,
            filename=CREDENTIALS_CACHE_FILENAME,
        )
    return pydata_google_auth.cache.ReadWriteCredentialsCache(
        dirname=CREDENTIALS_CACHE_DIRNAME, filename=CREDENTIALS_CACHE_FILENAME
    )
