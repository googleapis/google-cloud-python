# Copyright 2019 Google Inc.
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
"""py.test fixtures to be shared across multiple system test modules."""

import os

import google.auth.transport._aiohttp_requests as tr_requests  # type: ignore
import google.auth.transport.requests as google_auth_requests  # type: ignore
import pytest  # type: ignore
from google.auth import compute_engine  # type: ignore
from google.auth._default_async import default_async  # type: ignore
from google.oauth2 import _credentials_async  # type: ignore

from tests.system import utils


async def ensure_bucket(transport, project_id=None):
    get_response = await transport.request("GET", utils.BUCKET_URL)
    if get_response.status == 404:
        project_id = (
            project_id
            or os.environ.get("GOOGLE_CLOUD_PROJECT")
            or os.environ.get("PROJECT_ID")
        )
        query_params = {"project": project_id}
        payload = {"name": utils.BUCKET_NAME}
        post_response = await transport.request(
            "POST", utils.BUCKET_POST_URL, params=query_params, json=payload
        )
        if not (post_response.status == 200):
            raise ValueError(
                "{}: {}".format(post_response.status, post_response.reason)
            )


async def cleanup_bucket(transport):
    del_response = await transport.request("DELETE", utils.BUCKET_URL)

    if not (del_response.status == 204):
        raise ValueError("{}: {}".format(del_response.status, del_response.reason))


def _get_async_credentials():
    credentials, project_id = default_async(scopes=(utils.GCS_RW_SCOPE,))
    # TODO(https://github.com/googleapis/google-cloud-python/issues/19428):
    # Remove this conversion once google.auth._default_async.default_async()
    # returns async Compute Engine credentials instead of synchronous ones.
    if isinstance(credentials, compute_engine.Credentials):
        credentials = credentials.with_scopes((utils.GCS_RW_SCOPE,))
        credentials.refresh(google_auth_requests.Request())
        credentials = _credentials_async.Credentials(token=credentials.token)
    return credentials, project_id


@pytest.fixture(scope="module")
async def authorized_transport():
    credentials, _ = _get_async_credentials()
    yield tr_requests.AuthorizedSession(credentials)


@pytest.fixture(scope="session")
async def bucket():
    credentials, project_id = _get_async_credentials()
    authorized_transport = tr_requests.AuthorizedSession(credentials)
    await ensure_bucket(authorized_transport, project_id=project_id)
    yield utils.BUCKET_URL
    await cleanup_bucket(authorized_transport)
