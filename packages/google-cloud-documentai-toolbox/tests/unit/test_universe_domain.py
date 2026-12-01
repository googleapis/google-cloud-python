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

"""Unit tests for universe_domain endpoint resolution in documentai-toolbox."""

from types import MappingProxyType
from unittest import mock

import pytest
from google.api_core import client_options as client_options_lib
from google.api_core.universe import EmptyUniverseError

from google.cloud import documentai
from google.cloud.documentai_toolbox.converters import converter
from google.cloud.documentai_toolbox.utilities import gcs_utilities
from google.cloud.documentai_toolbox.wrappers import document

DEFAULT_UNIVERSE = "googleapis.com"
CUSTOM_UNIVERSE = "apis-tpclp.goog"


@pytest.fixture(autouse=True)
def clean_universe_env(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", raising=False)


def test_resolve_client_universe_precedence_and_errors(monkeypatch):
    assert gcs_utilities._resolve_client_universe(None) == DEFAULT_UNIVERSE

    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", f" {CUSTOM_UNIVERSE} ")
    assert gcs_utilities._resolve_client_universe(None) == CUSTOM_UNIVERSE

    opts = client_options_lib.ClientOptions(universe_domain="explicit.goog")
    assert gcs_utilities._resolve_client_universe(opts) == "explicit.goog"

    mapping = MappingProxyType({"universe_domain": "mapping.goog"})
    assert gcs_utilities._resolve_client_universe(mapping) == "mapping.goog"

    with pytest.raises(EmptyUniverseError):
        gcs_utilities._resolve_client_universe({"universe_domain": "   "})

    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", "  ")
    with pytest.raises(EmptyUniverseError):
        gcs_utilities._resolve_client_universe(None)

    with pytest.raises(TypeError, match="ClientOptions instance, Mapping, or None"):
        gcs_utilities._resolve_client_universe("invalid")  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="universe_domain must be a string"):
        gcs_utilities._resolve_client_universe(
            client_options_lib.ClientOptions(universe_domain=123)  # type: ignore[arg-type]
        )


def test_get_documentai_client_options_respects_env_and_does_not_mutate(monkeypatch):
    default_opts = gcs_utilities._get_documentai_client_options("us")
    assert default_opts.api_endpoint == "us-documentai.googleapis.com"
    assert default_opts.universe_domain == DEFAULT_UNIVERSE

    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", CUSTOM_UNIVERSE)
    env_opts = gcs_utilities._get_documentai_client_options("eu")
    assert env_opts.api_endpoint == f"eu-documentai.{CUSTOM_UNIVERSE}"
    assert env_opts.universe_domain == CUSTOM_UNIVERSE

    caller_opts = client_options_lib.ClientOptions(quota_project_id="qp-1")
    derived = gcs_utilities._get_documentai_client_options("us", caller_opts)
    assert derived is not caller_opts
    assert derived.api_endpoint == f"us-documentai.{CUSTOM_UNIVERSE}"
    assert derived.universe_domain == CUSTOM_UNIVERSE
    assert derived.quota_project_id == "qp-1"
    assert caller_opts.api_endpoint is None
    assert caller_opts.universe_domain is None

    explicit_endpoint = MappingProxyType({"api_endpoint": "custom.endpoint:443"})
    derived_ep = gcs_utilities._get_documentai_client_options("us", explicit_endpoint)
    assert derived_ep.api_endpoint == "custom.endpoint:443"
    assert derived_ep.universe_domain == CUSTOM_UNIVERSE


@mock.patch("google.cloud.documentai_toolbox.converters.converter.documentai")
def test_get_base_ocr_honors_universe_domain(mock_docai, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", CUSTOM_UNIVERSE)
    mock_client = mock_docai.DocumentProcessorServiceClient.return_value
    mock_client.process_document.return_value.document = "Done"

    actual = converter._get_base_ocr(
        project_id="proj",
        location="us",
        processor_id="proc",
        file_bytes=b"pdf",
        mime_type="application/pdf",
    )

    assert actual == "Done"
    passed_opts = mock_docai.DocumentProcessorServiceClient.call_args.kwargs[
        "client_options"
    ]
    assert passed_opts.api_endpoint == f"us-documentai.{CUSTOM_UNIVERSE}"
    assert passed_opts.universe_domain == CUSTOM_UNIVERSE


@mock.patch("google.cloud.documentai_toolbox.wrappers.document.documentai")
def test_get_batch_process_metadata_honors_universe_domain(mock_docai, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", CUSTOM_UNIVERSE)
    mock_client = mock_docai.DocumentProcessorServiceClient.return_value
    metadata = documentai.BatchProcessMetadata(
        state=documentai.BatchProcessMetadata.State.SUCCEEDED,
    )
    mock_client.get_operation.return_value = mock.Mock(
        done=True,
        metadata=mock.Mock(
            type_url="type.googleapis.com/google.cloud.documentai.v1.BatchProcessMetadata",
            value=documentai.BatchProcessMetadata.serialize(metadata),
        ),
    )

    document._get_batch_process_metadata("projects/123/locations/eu/operations/456")

    passed_opts = mock_docai.DocumentProcessorServiceClient.call_args.kwargs[
        "client_options"
    ]
    assert passed_opts.api_endpoint == f"eu-documentai.{CUSTOM_UNIVERSE}"
    assert passed_opts.universe_domain == CUSTOM_UNIVERSE


@mock.patch(
    "google.cloud.documentai_toolbox.wrappers.document._get_batch_process_metadata"
)
@mock.patch.object(document.Document, "from_batch_process_metadata", return_value=[])
def test_from_batch_process_operation_forwards_client_options(
    mock_from_meta, mock_get_meta
):
    opts = client_options_lib.ClientOptions(universe_domain=CUSTOM_UNIVERSE)
    document.Document.from_batch_process_operation(
        location="us",
        operation_name="projects/123/locations/us/operations/456",
        client_options=opts,
    )
    mock_get_meta.assert_called_once_with(
        operation_name="projects/123/locations/us/operations/456",
        location="us",
        timeout=None,
        client_options=opts,
    )
    mock_from_meta.assert_called_once()
