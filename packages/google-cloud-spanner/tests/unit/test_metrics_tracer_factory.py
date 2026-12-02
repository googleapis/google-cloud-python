# Copyright 2025 Google LLC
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

from unittest import mock

import pytest

from google.cloud.spanner_v1.metrics.metrics_tracer import MetricsTracer
from google.cloud.spanner_v1.metrics.metrics_tracer_factory import MetricsTracerFactory

pytest.importorskip("opentelemetry")


@pytest.fixture
def metrics_tracer_factory():
    factory = MetricsTracerFactory(
        enabled=True,
        service_name="test_service",
    )
    factory.set_project("test_project").set_instance(
        "test_instance"
    ).set_instance_config("test_config").set_location("test_location").set_client_hash(
        "test_hash"
    ).set_client_uid("test_uid").set_client_name("test_name").set_database(
        "test_db"
    ).enable_direct_path(False)
    return factory


def test_initialization(metrics_tracer_factory):
    assert metrics_tracer_factory.enabled is True
    assert metrics_tracer_factory.client_attributes["project_id"] == "test_project"


def test_create_metrics_tracer(metrics_tracer_factory):
    tracer = metrics_tracer_factory.create_metrics_tracer()
    assert isinstance(tracer, MetricsTracer)


def test_client_attributes(metrics_tracer_factory):
    attributes = metrics_tracer_factory.client_attributes
    assert attributes["project_id"] == "test_project"
    assert attributes["instance_id"] == "test_instance"


def test_create_metrics_tracer_with_resource_info():
    factory = MetricsTracerFactory(
        enabled=True,
        service_name="test_service",
    )
    resource_info = {
        "project": "custom_project",
        "instance": "custom_instance",
        "database": "custom_database",
    }
    tracer = factory.create_metrics_tracer(resource_info)
    assert isinstance(tracer, MetricsTracer)
    assert tracer.client_attributes["project_id"] == "custom_project"
    assert tracer.client_attributes["instance_id"] == "custom_instance"
    assert tracer.client_attributes["database"] == "custom_database"


def test_create_resource_info_and_tracer():
    factory = MetricsTracerFactory(
        enabled=True,
        service_name="test_service",
    )
    resource_info = factory.create_resource_info(
        project="pre_proj",
        instance="pre_inst",
        database="pre_db",
    )
    assert resource_info["project"] == "pre_proj"
    assert resource_info["instance"] == "pre_inst"
    assert resource_info["database"] == "pre_db"
    assert getattr(resource_info, "_client_attributes") is not None
    assert resource_info._client_attributes["project_id"] == "pre_proj"
    assert resource_info._client_attributes["instance_id"] == "pre_inst"
    assert resource_info._client_attributes["database"] == "pre_db"

    tracer = factory.create_metrics_tracer(resource_info)
    assert isinstance(tracer, MetricsTracer)
    assert tracer.client_attributes["project_id"] == "pre_proj"
    assert tracer.client_attributes["instance_id"] == "pre_inst"
    assert tracer.client_attributes["database"] == "pre_db"


def test_create_resource_info_partial_arguments():
    factory = MetricsTracerFactory(
        enabled=True,
        service_name="test_service",
    )
    resource_info = factory.create_resource_info(
        project="pre_proj",
        instance=None,
        database=None,
    )
    assert resource_info["project"] == "pre_proj"
    assert resource_info["instance"] is None
    assert resource_info["database"] is None
    assert "project_id" in resource_info._client_attributes
    assert "instance_id" not in resource_info._client_attributes
    assert "database" not in resource_info._client_attributes


def test_create_metrics_tracer_with_mock_resource_info():
    factory = MetricsTracerFactory(
        enabled=True,
        service_name="test_service",
    )
    # MagicMock dynamically returns a child Mock for _client_attributes
    mock_info = mock.MagicMock()
    mock_info.get.side_effect = lambda k: {"project": "mock_p"}.get(k)
    tracer = factory.create_metrics_tracer(mock_info)
    assert isinstance(tracer, MetricsTracer)
    # client_attributes must be a dict, not a MagicMock
    assert isinstance(tracer.client_attributes, dict)
    assert tracer.client_attributes["project_id"] == "mock_p"


def test_create_metrics_tracer_without_opentelemetry():
    factory = MetricsTracerFactory(enabled=True, service_name="test_service")
    with mock.patch(
        "google.cloud.spanner_v1.metrics.metrics_tracer_factory.HAS_OPENTELEMETRY_INSTALLED",
        False,
    ):
        assert factory.create_metrics_tracer() is None
        res_info = factory.create_resource_info(project="p", instance="i", database="d")
        assert res_info["project"] == "p"
        assert getattr(res_info, "_client_attributes", None) is None


def test_create_resource_info_does_not_overwrite_existing_attributes():
    factory = MetricsTracerFactory(enabled=True, service_name="test_service")
    factory.set_project("factory_proj")
    factory.set_instance("factory_inst")
    factory.set_database("factory_db")
    resource_info = factory.create_resource_info(
        project="new_proj",
        instance="new_inst",
        database="new_db",
    )
    assert resource_info._client_attributes["project_id"] == "factory_proj"
    assert resource_info._client_attributes["instance_id"] == "factory_inst"
    assert resource_info._client_attributes["database"] == "factory_db"


def test_composite_instruments_fanout_and_warn_once_isolation(caplog):
    import logging

    from google.cloud.spanner_v1.metrics.metrics_tracer_factory import (
        _CompositeCounter,
        _CompositeHistogram,
    )

    bad_hist = mock.Mock()
    bad_hist.record.side_effect = RuntimeError("hist sink failed")
    good_hist = mock.Mock()
    comp_hist = _CompositeHistogram((bad_hist, good_hist))

    bad_cnt = mock.Mock()
    bad_cnt.add.side_effect = RuntimeError("counter sink failed")
    good_cnt = mock.Mock()
    comp_cnt = _CompositeCounter((bad_cnt, good_cnt))

    with caplog.at_level(logging.WARNING):
        comp_hist.record(1.5, attributes={"k": "v"})
        comp_hist.record(2.5, attributes={"k": "v"})
        comp_cnt.add(1, attributes={"k": "v"})
        comp_cnt.add(2, attributes={"k": "v"})

    assert good_hist.record.call_count == 2
    assert good_cnt.add.call_count == 2
    # Each composite wrapper logs at most once across repeated failures.
    hist_warnings = [r for r in caplog.records if "hist sink failed" in r.getMessage()]
    cnt_warnings = [
        r for r in caplog.records if "counter sink failed" in r.getMessage()
    ]
    assert len(hist_warnings) == 1
    assert len(cnt_warnings) == 1


def test_meter_providers_empty_single_multi_and_dedup():
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import InMemoryMetricReader

    from google.cloud.spanner_v1.metrics.metrics_tracer_factory import (
        _CompositeCounter,
        _CompositeHistogram,
    )

    empty_factory = MetricsTracerFactory(
        enabled=False, service_name="test_service", meter_providers=()
    )
    assert empty_factory._instrument_attempt_latency is None
    assert empty_factory._instrument_attempt_counter is None
    assert empty_factory._instrument_operation_latency is None
    assert empty_factory._instrument_operation_counter is None
    assert empty_factory._instrument_gfe_latency is None
    assert empty_factory._instrument_gfe_connectivity_error_count is None
    assert empty_factory._instrument_afe_latency is None
    assert empty_factory._instrument_afe_connectivity_error_count is None

    mp1 = MeterProvider(metric_readers=[InMemoryMetricReader()])
    mp2 = MeterProvider(metric_readers=[InMemoryMetricReader()])
    try:
        single_factory = MetricsTracerFactory(
            enabled=True, service_name="test_service", meter_providers=(mp1,)
        )
        assert not isinstance(
            single_factory._instrument_operation_latency, _CompositeHistogram
        )
        assert not isinstance(
            single_factory._instrument_operation_counter, _CompositeCounter
        )

        # Duplicate provider deduplicates by identity to a single direct instrument.
        dedup_factory = MetricsTracerFactory(
            enabled=True, service_name="test_service", meter_providers=(mp1, mp1)
        )
        assert not isinstance(
            dedup_factory._instrument_operation_latency, _CompositeHistogram
        )

        multi_factory = MetricsTracerFactory(
            enabled=True, service_name="test_service", meter_providers=(mp1, mp2)
        )
        assert isinstance(
            multi_factory._instrument_operation_latency, _CompositeHistogram
        )
        assert isinstance(
            multi_factory._instrument_operation_counter, _CompositeCounter
        )

        # create_resource_info binds _metrics_tracer_factory unconditionally.
        with mock.patch(
            "google.cloud.spanner_v1.metrics.metrics_tracer_factory.HAS_OPENTELEMETRY_INSTALLED",
            False,
        ):
            info = single_factory.create_resource_info(
                project="p", instance="i", database="d"
            )
            assert info._metrics_tracer_factory is single_factory
    finally:
        mp1.shutdown()
        mp2.shutdown()


def test_composite_instruments_forward_verbatim_to_strict_two_arg_sinks(caplog):
    import logging

    from google.cloud.spanner_v1.metrics.metrics_tracer_factory import (
        _CompositeCounter,
        _CompositeHistogram,
    )

    class _StrictHistogram:
        def __init__(self):
            self.calls = []

        def record(self, amount, attributes=None):
            self.calls.append((amount, attributes))

    class _StrictCounter:
        def __init__(self):
            self.calls = []

        def add(self, amount, attributes=None):
            self.calls.append((amount, attributes))

    h1, h2 = _StrictHistogram(), _StrictHistogram()
    c1, c2 = _StrictCounter(), _StrictCounter()
    hist = _CompositeHistogram((h1, h2))
    counter = _CompositeCounter((c1, c2))

    with caplog.at_level(
        logging.WARNING,
        logger="google.cloud.spanner_v1.metrics.metrics_tracer_factory",
    ):
        hist.record(amount=1.5, attributes={"k": "v"})
        counter.add(amount=1, attributes={"k": "v"})
        counter.add(2, attributes={"k": "v"})

    assert h1.calls == [(1.5, {"k": "v"})]
    assert h2.calls == [(1.5, {"k": "v"})]
    assert c1.calls == [(1, {"k": "v"}), (2, {"k": "v"})]
    assert c2.calls == [(1, {"k": "v"}), (2, {"k": "v"})]
    assert caplog.records == []
