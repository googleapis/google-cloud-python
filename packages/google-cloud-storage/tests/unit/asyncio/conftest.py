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

"""Shared fixtures for the asyncio unit tests."""

from unittest import mock

import pytest

from google.cloud.storage import _opentelemetry_metrics


@pytest.fixture
def grpc_metrics_recorder(monkeypatch):
    """Returns an enabled gRPC ``_MetricsRecorder`` whose instruments are mocks."""
    monkeypatch.setattr(_opentelemetry_metrics, "HAS_OPENTELEMETRY_METRICS", True)
    monkeypatch.setattr(_opentelemetry_metrics, "_ENABLE_METRICS_DEV_GATE", True)
    mock_metrics = mock.Mock()
    mock_meter = mock.Mock()
    mock_meter.create_histogram.side_effect = lambda *a, **kw: mock.Mock()
    mock_meter.create_counter.side_effect = lambda *a, **kw: mock.Mock()
    mock_metrics.get_meter.return_value = mock_meter
    monkeypatch.setattr(_opentelemetry_metrics, "metrics", mock_metrics, raising=False)
    return _opentelemetry_metrics._MetricsRecorder(
        enable_metrics=True, rpc_system="grpc"
    )
