# -*- coding: utf-8 -*-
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

import pytest

from google.cloud.spanner_v1.metrics.spanner_metrics_tracer_factory import (
    SpannerMetricsTracerFactory,
)

pytest.importorskip("opentelemetry")


class TestSpannerMetricsTracerFactory:
    def test_new_instance_creation(self):
        factory1 = SpannerMetricsTracerFactory(enabled=True)
        factory2 = SpannerMetricsTracerFactory(enabled=True)
        assert factory1 is factory2  # Should return the same instance

    def test_generate_client_uid_format(self):
        client_uid = SpannerMetricsTracerFactory._generate_client_uid()
        assert isinstance(client_uid, str)
        assert len(client_uid.split("@")) == 3  # Should contain uuid, pid, and hostname

    def test_generate_client_hash(self):
        client_uid = "123e4567-e89b-12d3-a456-426614174000@1234@hostname"
        client_hash = SpannerMetricsTracerFactory._generate_client_hash(client_uid)
        assert isinstance(client_hash, str)
        assert len(client_hash) == 6  # Should be a 6-digit hex string

    def test_get_instance_config(self):
        instance_config = SpannerMetricsTracerFactory._get_instance_config()
        assert instance_config == "unknown"  # As per the current implementation

    def test_get_client_name(self):
        client_name = SpannerMetricsTracerFactory._get_client_name()
        assert isinstance(client_name, str)

    def test_singleton_enabled_toggle(self):
        factory = SpannerMetricsTracerFactory(enabled=True)
        assert factory.enabled is True
        factory_disabled = SpannerMetricsTracerFactory(enabled=False)
        assert factory_disabled is factory
        assert factory.enabled is False
        factory_re_enabled = SpannerMetricsTracerFactory(enabled=True)
        assert factory_re_enabled is factory
        assert factory.enabled is True

    def test_generate_client_hash_empty(self):
        assert SpannerMetricsTracerFactory._generate_client_hash("") == "000000"

    def test_generate_client_uid_exception(self, monkeypatch):
        import os

        monkeypatch.setattr(
            os, "uname", lambda: (_ for _ in ()).throw(RuntimeError("uname fail"))
        )
        assert SpannerMetricsTracerFactory._generate_client_uid() == ""

    def test_context_var_methods(self):
        mock_tracer = object()
        token = SpannerMetricsTracerFactory.set_current_tracer(mock_tracer)
        try:
            assert SpannerMetricsTracerFactory.get_current_tracer() is mock_tracer
        finally:
            SpannerMetricsTracerFactory.reset_current_tracer(token)
        assert SpannerMetricsTracerFactory.get_current_tracer() is None

    def test_without_opentelemetry(self, monkeypatch):
        import google.cloud.spanner_v1.metrics.spanner_metrics_tracer_factory as mod

        monkeypatch.setattr(mod, "HAS_OPENTELEMETRY_INSTALLED", False)
        SpannerMetricsTracerFactory._metrics_tracer_factory = None
        factory = SpannerMetricsTracerFactory(enabled=True)
        assert factory is not None

    def test_create_metrics_tracer_factory_disabled_skips_cloud_region(
        self, monkeypatch
    ):
        import google.cloud.spanner_v1.metrics.spanner_metrics_tracer_factory as mod

        region_calls = []
        monkeypatch.setattr(
            mod, "_get_cloud_region", lambda: region_calls.append(1) or "us-central1"
        )
        factory = SpannerMetricsTracerFactory.create_metrics_tracer_factory(
            enabled=False
        )
        assert factory.enabled is False
        assert region_calls == []
        assert factory.client_attributes == {}

    def test_create_metrics_tracer_factory_binds_instruments_to_given_provider(self):
        from opentelemetry.sdk.metrics import MeterProvider
        from opentelemetry.sdk.metrics.export import InMemoryMetricReader

        from google.cloud.spanner_v1.metrics.constants import (
            METRIC_NAME_OPERATION_COUNT,
        )

        def _metric_names(reader):
            names = set()
            data = reader.get_metrics_data()
            if not data:
                return names
            for resource_metric in data.resource_metrics:
                for scope_metric in resource_metric.scope_metrics:
                    for metric in scope_metric.metrics:
                        names.add(metric.name)
            return names

        reader_one = InMemoryMetricReader()
        reader_two = InMemoryMetricReader()
        provider_one = MeterProvider(metric_readers=[reader_one])
        provider_two = MeterProvider(metric_readers=[reader_two])
        try:
            factory_one = SpannerMetricsTracerFactory.create_metrics_tracer_factory(
                enabled=True, meter_provider=provider_one
            )
            factory_two = SpannerMetricsTracerFactory.create_metrics_tracer_factory(
                enabled=True, meter_provider=provider_two
            )
            assert factory_one is not factory_two
            factory_one.instrument_operation_counter.add(1, {"method": "m"})

            assert METRIC_NAME_OPERATION_COUNT in _metric_names(reader_one)
            assert METRIC_NAME_OPERATION_COUNT not in _metric_names(reader_two)
        finally:
            provider_one.shutdown()
            provider_two.shutdown()

    def test_create_metrics_tracer_factory_reuses_process_client_identity(self):
        SpannerMetricsTracerFactory._process_client_uid = None
        SpannerMetricsTracerFactory._process_client_hash = None
        factory_one = SpannerMetricsTracerFactory.create_metrics_tracer_factory(
            enabled=True
        )
        factory_two = SpannerMetricsTracerFactory.create_metrics_tracer_factory(
            enabled=True
        )
        singleton = SpannerMetricsTracerFactory(enabled=True)

        client_uid = factory_one.client_attributes["client_uid"]
        client_hash = factory_one.client_attributes["client_hash"]
        assert factory_two.client_attributes["client_uid"] == client_uid
        assert singleton.client_attributes["client_uid"] == client_uid
        assert factory_two.client_attributes["client_hash"] == client_hash
        assert singleton.client_attributes["client_hash"] == client_hash

    def test_singleton_disabled_then_enabled_has_instruments_and_identity(self):
        SpannerMetricsTracerFactory._metrics_tracer_factory = None
        SpannerMetricsTracerFactory(enabled=False)

        factory = SpannerMetricsTracerFactory(enabled=True)

        assert factory.enabled is True
        assert factory.instrument_operation_counter is not None
        assert factory.instrument_attempt_latency is not None
        assert "client_uid" in factory.client_attributes

    def test_get_process_client_identity_double_checked_lock(self, monkeypatch):
        SpannerMetricsTracerFactory._process_client_uid = None
        SpannerMetricsTracerFactory._process_client_hash = None
        original_lock = SpannerMetricsTracerFactory._process_identity_lock

        class _PopulatingLock:
            def __enter__(self):
                SpannerMetricsTracerFactory._process_client_uid = "pre-uid"
                SpannerMetricsTracerFactory._process_client_hash = "000001"
                return original_lock.__enter__()

            def __exit__(self, *args):
                return original_lock.__exit__(*args)

        monkeypatch.setattr(
            SpannerMetricsTracerFactory, "_process_identity_lock", _PopulatingLock()
        )
        try:
            uid, client_hash = (
                SpannerMetricsTracerFactory._get_process_client_identity()
            )
            assert uid == "pre-uid"
            assert client_hash == "000001"
        finally:
            SpannerMetricsTracerFactory._process_client_uid = None
            SpannerMetricsTracerFactory._process_client_hash = None
