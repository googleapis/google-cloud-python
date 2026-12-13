# Copyright 2026 Google LLC All rights reserved.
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

"""Unit tests for the Spanner-owned built-in MeterProvider holder."""

import os
import threading
from unittest import mock

import pytest
from google.api_core.client_options import ClientOptions
from google.auth.credentials import AnonymousCredentials
from opentelemetry import metrics

from google.cloud.spanner_v1.metrics import builtin_metrics


@pytest.fixture(autouse=True)
def reset_builtin_metrics_state():
    builtin_metrics._reset_builtin_metrics()
    yield
    builtin_metrics._reset_builtin_metrics()


def test_builtin_meter_provider_does_not_call_global_set_meter_provider():
    """Initializing Spanner built-in metrics stores the provider internally without touching OTel global state."""
    builtin_mp = mock.Mock(name="builtin_mp")
    with (
        mock.patch.dict(os.environ, {}, clear=True),
        mock.patch.object(
            metrics, "set_meter_provider", wraps=metrics.set_meter_provider
        ) as mock_set_global,
        mock.patch.object(
            builtin_metrics, "CloudMonitoringMetricsExporter"
        ) as mock_exporter,
        mock.patch.object(
            builtin_metrics, "PeriodicExportingMetricReader"
        ) as mock_reader,
        mock.patch.object(builtin_metrics, "MeterProvider", return_value=builtin_mp),
    ):
        provider = builtin_metrics.get_or_create_builtin_meter_provider(
            project="test-project",
            credentials=mock.Mock(),
        )

    assert provider is builtin_mp
    assert builtin_metrics._builtin_meter_providers == {
        ("test-project", "googleapis.com", None): builtin_mp
    }
    mock_set_global.assert_not_called()
    mock_exporter.assert_called_once()
    assert mock_exporter.call_args.kwargs["client_options"] is None
    mock_reader.assert_called_once()


def test_builtin_meter_provider_singleton_thread_safe():
    """Concurrent calls create exactly one provider per destination under the lock."""
    start = threading.Barrier(4)
    in_factory = threading.Barrier(2, timeout=0.5)

    def _blocking_provider(**_):
        try:
            # Without the lock a second thread joins here and both create providers.
            in_factory.wait()
        except threading.BrokenBarrierError:
            pass  # Lock held: no second creator can enter.
        return mock.Mock(name="shared_mp")

    created_providers = []

    def _call_get_or_create():
        start.wait()
        created_providers.append(
            builtin_metrics.get_or_create_builtin_meter_provider(
                project="test-project",
                credentials=mock.Mock(),
            )
        )

    with (
        mock.patch.dict(os.environ, {}, clear=True),
        mock.patch.object(
            builtin_metrics, "CloudMonitoringMetricsExporter"
        ) as mock_exporter,
        mock.patch.object(builtin_metrics, "PeriodicExportingMetricReader"),
        mock.patch.object(
            builtin_metrics, "MeterProvider", side_effect=_blocking_provider
        ) as mock_mp,
    ):
        threads = [threading.Thread(target=_call_get_or_create) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

    assert len(created_providers) == 4
    assert len({id(p) for p in created_providers}) == 1
    assert len(builtin_metrics._builtin_meter_providers) == 1
    mock_exporter.assert_called_once()
    mock_mp.assert_called_once()


@pytest.mark.parametrize(
    "call1_options,env1,call2_options,env2",
    [
        # Unset option + unset env == explicit default universe
        (None, {}, ClientOptions(universe_domain="googleapis.com"), {}),
        # Explicit client option wins over GOOGLE_CLOUD_UNIVERSE_DOMAIN
        (
            None,
            {},
            ClientOptions(universe_domain="googleapis.com"),
            {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "custom.universe"},
        ),
        # Env universe + unset option == explicit matching universe
        (
            None,
            {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "custom.universe"},
            ClientOptions(universe_domain="custom.universe"),
            {},
        ),
        # Dict options == ClientOptions for the same universe
        (
            {"universe_domain": "custom.universe"},
            {},
            ClientOptions(universe_domain="custom.universe"),
            {},
        ),
        # Same monitoring host and universe share one provider
        (
            None,
            {"SPANNER_MONITORING_HOST": "monitoring.custom:443"},
            ClientOptions(universe_domain="googleapis.com"),
            {"SPANNER_MONITORING_HOST": "monitoring.custom:443"},
        ),
    ],
)
def test_builtin_meter_provider_same_destination_shares_provider(
    call1_options, env1, call2_options, env2
):
    """Equivalent (project, resolved_universe, monitoring_host) destinations share one provider."""
    creds1 = mock.Mock(name="creds1")
    creds2 = mock.Mock(name="creds2")
    mp1 = mock.Mock(name="mp1")
    mp2 = mock.Mock(name="mp2")
    with (
        mock.patch.object(
            builtin_metrics, "CloudMonitoringMetricsExporter"
        ) as mock_exporter,
        mock.patch.object(builtin_metrics, "PeriodicExportingMetricReader"),
        mock.patch.object(
            builtin_metrics,
            "MeterProvider",
            side_effect=[mp1, mp2],
        ) as mock_mp,
    ):
        with mock.patch.dict(os.environ, env1, clear=True):
            provider1 = builtin_metrics.get_or_create_builtin_meter_provider(
                project="shared-project",
                credentials=creds1,
                client_options=call1_options,
            )
        with mock.patch.dict(os.environ, env2, clear=True):
            provider2 = builtin_metrics.get_or_create_builtin_meter_provider(
                project="shared-project",
                credentials=creds2,
                client_options=call2_options,
            )

    assert provider1 is mp1
    assert provider2 is provider1
    assert len(builtin_metrics._builtin_meter_providers) == 1
    mock_exporter.assert_called_once()
    assert mock_exporter.call_args.kwargs["credentials"] is creds1
    mock_mp.assert_called_once()


def test_builtin_meter_provider_multiple_distinct_credentials_share_one_provider():
    """Repeated clients with distinct credential instances for the same destination share 1 provider."""
    with (
        mock.patch.dict(os.environ, {}, clear=True),
        mock.patch.object(
            builtin_metrics, "CloudMonitoringMetricsExporter"
        ) as mock_exporter,
        mock.patch.object(builtin_metrics, "PeriodicExportingMetricReader"),
        mock.patch.object(
            builtin_metrics, "MeterProvider", side_effect=lambda **_: mock.Mock()
        ) as mock_mp,
    ):
        providers = [
            builtin_metrics.get_or_create_builtin_meter_provider(
                project="shared-project",
                credentials=mock.Mock(name=f"creds-{i}"),
            )
            for i in range(5)
        ]

    assert len({id(p) for p in providers}) == 1
    assert len(builtin_metrics._builtin_meter_providers) == 1
    mock_exporter.assert_called_once()
    mock_mp.assert_called_once()


@pytest.mark.parametrize(
    "proj1,opt1,env1,proj2,opt2,env2",
    [
        # Distinct projects
        ("project-a", None, {}, "project-b", None, {}),
        # Default universe vs env universe
        (
            "shared-project",
            None,
            {},
            "shared-project",
            None,
            {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "custom.universe"},
        ),
        # Explicit option overrides env universe -> distinct from env-only client
        (
            "shared-project",
            None,
            {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "custom.universe"},
            "shared-project",
            ClientOptions(universe_domain="googleapis.com"),
            {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": "custom.universe"},
        ),
        # Distinct explicit universes
        (
            "shared-project",
            ClientOptions(universe_domain="a.example"),
            {},
            "shared-project",
            ClientOptions(universe_domain="b.example"),
            {},
        ),
        # Unset monitoring host vs custom monitoring host
        (
            "shared-project",
            None,
            {},
            "shared-project",
            None,
            {"SPANNER_MONITORING_HOST": "monitoring.custom:443"},
        ),
        # Distinct monitoring hosts
        (
            "shared-project",
            None,
            {"SPANNER_MONITORING_HOST": "mon-a:443"},
            "shared-project",
            None,
            {"SPANNER_MONITORING_HOST": "mon-b:443"},
        ),
    ],
)
def test_builtin_meter_provider_distinct_destinations_isolate(
    proj1, opt1, env1, proj2, opt2, env2
):
    """Distinct (project, resolved_universe, monitoring_host) destinations get isolated providers."""
    mp1 = mock.Mock(name="mp1")
    mp2 = mock.Mock(name="mp2")
    with (
        mock.patch.object(
            builtin_metrics, "CloudMonitoringMetricsExporter"
        ) as mock_exporter,
        mock.patch.object(builtin_metrics, "PeriodicExportingMetricReader"),
        mock.patch.object(
            builtin_metrics,
            "MeterProvider",
            side_effect=[mp1, mp2],
        ) as mock_mp,
    ):
        with mock.patch.dict(os.environ, env1, clear=True):
            provider1 = builtin_metrics.get_or_create_builtin_meter_provider(
                project=proj1,
                credentials=mock.Mock(),
                client_options=opt1,
            )
        with mock.patch.dict(os.environ, env2, clear=True):
            provider2 = builtin_metrics.get_or_create_builtin_meter_provider(
                project=proj2,
                credentials=mock.Mock(),
                client_options=opt2,
            )

    assert provider1 is mp1
    assert provider2 is mp2
    assert provider1 is not provider2
    assert len(builtin_metrics._builtin_meter_providers) == 2
    assert mock_exporter.call_count == 2
    assert mock_mp.call_count == 2


def test_builtin_meter_provider_empty_universe_domain_warns_and_returns_none(caplog):
    """Empty universe_domain is caught, logged as a warning, and returns None without caching."""
    with (
        mock.patch.dict(os.environ, {}, clear=True),
        mock.patch.object(
            builtin_metrics, "CloudMonitoringMetricsExporter"
        ) as mock_exporter,
        caplog.at_level("WARNING"),
    ):
        provider = builtin_metrics.get_or_create_builtin_meter_provider(
            project="my-project",
            credentials=mock.Mock(),
            client_options=ClientOptions(universe_domain=""),
        )

    assert provider is None
    assert builtin_metrics._builtin_meter_providers == {}
    mock_exporter.assert_not_called()
    assert "Failed to initialize Spanner built-in metrics" in caplog.text


def test_reset_builtin_metrics_shuts_down_cached_providers_outside_lock():
    """_reset_builtin_metrics clears the cache and shuts down providers after releasing the lock."""
    shutdown_events = []

    class _FakeProvider:
        def shutdown(self):
            acquired = builtin_metrics._builtin_metrics_lock.acquire(blocking=False)
            if acquired:
                builtin_metrics._builtin_metrics_lock.release()
            shutdown_events.append(acquired)

    fake_provider = _FakeProvider()
    builtin_metrics._builtin_meter_providers[("p1", "googleapis.com", None)] = (
        fake_provider
    )

    builtin_metrics._reset_builtin_metrics()

    assert builtin_metrics._builtin_meter_providers == {}
    assert shutdown_events == [True]


def test_reset_builtin_metrics_shuts_down_all_providers_when_one_fails(caplog):
    """A failing provider shutdown is logged and does not skip remaining providers."""
    failing = mock.Mock(spec=["shutdown"])
    failing.shutdown.side_effect = RuntimeError("reader boom")
    healthy = mock.Mock(spec=["shutdown"])
    builtin_metrics._builtin_meter_providers[("p1", "googleapis.com", None)] = failing
    builtin_metrics._builtin_meter_providers[("p2", "googleapis.com", None)] = healthy

    with caplog.at_level("WARNING"):
        builtin_metrics._reset_builtin_metrics()

    assert builtin_metrics._builtin_meter_providers == {}
    failing.shutdown.assert_called_once_with()
    healthy.shutdown.assert_called_once_with()
    assert "Failed to shut down Spanner built-in MeterProvider" in caplog.text


@pytest.mark.parametrize(
    "kwargs,env,expected",
    [
        ({"disable_builtin_metrics": False}, {}, True),
        ({"disable_builtin_metrics": True}, {}, False),
        ({"credentials": AnonymousCredentials()}, {}, False),
        ({"emulator_host": "localhost:9010"}, {}, False),
        ({"instance_type": "omni"}, {}, False),
        (
            {"client_options": ClientOptions(api_endpoint="custom.endpoint:443")},
            {},
            False,
        ),
        (
            {"client_options": {"api_endpoint": "custom.endpoint:443"}},
            {},
            False,
        ),
        (
            {
                "client_options": ClientOptions(
                    api_endpoint="spanner.googleapis.com",
                    universe_domain="my-universe.com",
                )
            },
            {},
            False,
        ),
        ({}, {"SPANNER_DISABLE_BUILTIN_METRICS": "true"}, False),
        ({}, {"SPANNER_EMULATOR_HOST": "localhost:9010"}, False),
        (
            {"client_options": ClientOptions(api_endpoint="custom.endpoint:443")},
            {"SPANNER_MONITORING_HOST": "monitoring.custom:443"},
            True,
        ),
    ],
)
def test_is_builtin_metrics_eligible_matrix(kwargs, env, expected):
    """Eligibility is evaluated strictly from per-client config and env vars."""
    call_kwargs = {"credentials": mock.Mock(), "disable_builtin_metrics": False}
    call_kwargs.update(kwargs)
    with mock.patch.dict(os.environ, env, clear=True):
        assert builtin_metrics.is_builtin_metrics_eligible(**call_kwargs) is expected


def test_builtin_meter_provider_forwards_monitoring_host_and_universe_domain():
    """Monitoring host and universe_domain are forwarded to CloudMonitoringMetricsExporter."""
    credentials = mock.Mock()
    client_options = ClientOptions(
        universe_domain="custom.universe",
        quota_project_id="quota-proj",
        scopes=["https://www.googleapis.com/auth/spanner.admin"],
        api_audience="https://spanner.custom.universe",
        api_key="fake-api-key",
    )
    expected_mp = mock.Mock(name="mp")
    with (
        mock.patch.dict(
            os.environ, {"SPANNER_MONITORING_HOST": "monitoring.custom:443"}, clear=True
        ),
        mock.patch.object(
            builtin_metrics, "CloudMonitoringMetricsExporter"
        ) as mock_exporter,
        mock.patch.object(builtin_metrics, "PeriodicExportingMetricReader"),
        mock.patch.object(builtin_metrics, "MeterProvider", return_value=expected_mp),
    ):
        provider = builtin_metrics.get_or_create_builtin_meter_provider(
            project="my-project",
            credentials=credentials,
            client_options=client_options,
        )

    assert provider is expected_mp
    _, kwargs = mock_exporter.call_args
    assert kwargs["project_id"] == "my-project"
    assert kwargs["credentials"] is credentials
    monitoring_options = kwargs["client_options"]
    assert monitoring_options.api_endpoint == "monitoring.custom:443"
    assert monitoring_options.universe_domain == "custom.universe"
    assert monitoring_options.scopes is None
    assert monitoring_options.api_audience is None
    assert monitoring_options.api_key is None


def test_builtin_meter_provider_exporter_failure_logs_warning_and_returns_none(caplog):
    """If CloudMonitoringMetricsExporter raises, log a warning and return None."""
    with (
        mock.patch.dict(os.environ, {}, clear=True),
        mock.patch.object(
            builtin_metrics,
            "CloudMonitoringMetricsExporter",
            side_effect=RuntimeError("exporter boom"),
        ),
        caplog.at_level("WARNING"),
    ):
        provider = builtin_metrics.get_or_create_builtin_meter_provider(
            project="my-project",
            credentials=mock.Mock(),
        )

    assert provider is None
    assert builtin_metrics._builtin_meter_providers == {}
    assert "Failed to initialize Spanner built-in metrics" in caplog.text


def test_is_builtin_metrics_eligible_false_when_monitoring_not_installed():
    """Returns False when google-cloud-monitoring / OTel SDK is not installed."""
    with (
        mock.patch.dict(os.environ, {}, clear=True),
        mock.patch.object(
            builtin_metrics, "HAS_GOOGLE_CLOUD_MONITORING_INSTALLED", False
        ),
    ):
        assert not builtin_metrics.is_builtin_metrics_eligible(
            credentials=mock.Mock(),
            disable_builtin_metrics=False,
        )
