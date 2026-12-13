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

"""Spanner-owned built-in Cloud Monitoring MeterProvider management.

This non-generated module is shared by both the sync and async Spanner clients
so built-in metrics initialization uses a single destination-keyed cache and
lock without mutating OpenTelemetry's process-global MeterProvider.
"""

import logging
import os
import threading
from typing import Any, Dict, Optional, Tuple

import google.api_core.client_options
import google.api_core.universe
from google.auth.credentials import AnonymousCredentials

from google.cloud.spanner_v1.metrics.constants import METRIC_EXPORT_INTERVAL_MS
from google.cloud.spanner_v1.metrics.metrics_exporter import (
    CloudMonitoringMetricsExporter,
)

try:
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

    HAS_GOOGLE_CLOUD_MONITORING_INSTALLED = True
except ImportError:  # pragma: NO COVER
    HAS_GOOGLE_CLOUD_MONITORING_INSTALLED = False


EMULATOR_ENV_VAR = "SPANNER_EMULATOR_HOST"
SPANNER_DISABLE_BUILTIN_METRICS_ENV_VAR = "SPANNER_DISABLE_BUILTIN_METRICS"
SPANNER_MONITORING_HOST_ENV_VAR = "SPANNER_MONITORING_HOST"

_LOGGER = logging.getLogger(__name__)

_builtin_meter_providers: Dict[Tuple[Optional[str], str, Optional[str]], Any] = {}
_builtin_metrics_lock = threading.Lock()


def _normalize_client_options(client_options: Any) -> Any:
    """Convert dict client options to a ClientOptions instance if needed."""
    if isinstance(client_options, dict):
        return google.api_core.client_options.from_dict(client_options)
    return client_options


def is_builtin_metrics_eligible(
    *,
    credentials: Any,
    emulator_host: Optional[str] = None,
    client_options: Any = None,
    instance_type: Optional[str] = None,
    disable_builtin_metrics: bool = False,
) -> bool:
    """Determine whether a Spanner client should emit built-in Cloud Monitoring metrics.

    Eligibility is evaluated strictly from the individual client's configuration
    and environment variables so ineligible clients never inherit or block
    built-in metrics for eligible Cloud Spanner clients.

    Args:
        credentials: Credentials configured on the Spanner client.
        emulator_host: Explicit emulator host configured on the client, if any.
        client_options: Client options (dict or ClientOptions) configured on the client.
        instance_type: Spanner instance type (e.g. ``"cloud"``, ``"omni"``, ``"emulator"``).
        disable_builtin_metrics: Whether built-in metrics were explicitly disabled.

    Returns:
        bool: ``True`` if the client is eligible for built-in Cloud Monitoring metrics.
    """
    if (
        not HAS_GOOGLE_CLOUD_MONITORING_INSTALLED
        or disable_builtin_metrics
        or os.getenv(SPANNER_DISABLE_BUILTIN_METRICS_ENV_VAR) == "true"
        or os.getenv(EMULATOR_ENV_VAR)
        or emulator_host
        # Defense-in-depth for direct callers even though Client also forces
        # disable_builtin_metrics=True for Omni instances.
        or instance_type == "omni"
        or isinstance(credentials, AnonymousCredentials)
    ):
        return False

    normalized_options = _normalize_client_options(client_options)
    monitoring_host = os.getenv(SPANNER_MONITORING_HOST_ENV_VAR)
    # Skip Cloud Monitoring export for custom Spanner endpoints unless
    # SPANNER_MONITORING_HOST is explicitly provided.
    has_custom_endpoint = bool(getattr(normalized_options, "api_endpoint", None))
    if has_custom_endpoint and not monitoring_host:
        return False

    return True


def get_or_create_builtin_meter_provider(
    *,
    project: Optional[str],
    credentials: Any,
    client_options: Any = None,
) -> Optional[Any]:
    """Return the Spanner-owned built-in MeterProvider for a destination.

    Providers are cached by normalized destination ``(project, universe,
    monitoring_host)`` under ``_builtin_metrics_lock`` so clients targeting the
    same Cloud Monitoring destination share one exporter and periodic reader
    thread across sync and async clients without calling OpenTelemetry's global
    ``set_meter_provider()``, while clients targeting distinct projects,
    universes, or monitoring hosts remain isolated.

    Args:
        project: GCP project ID for Cloud Monitoring export.
        credentials: Credentials used to authenticate Cloud Monitoring requests
            for the first eligible client targeting this destination.
        client_options: Client options (dict or ClientOptions) for universe domain
            propagation.

    Returns:
        Optional[MeterProvider]: The Spanner-owned ``MeterProvider``, or ``None``
            if initialization fails.
    """
    with _builtin_metrics_lock:
        try:
            normalized_options = _normalize_client_options(client_options)
            universe = google.api_core.universe.determine_domain(
                getattr(normalized_options, "universe_domain", None),
                os.getenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN"),
            )
            monitoring_host = os.getenv(SPANNER_MONITORING_HOST_ENV_VAR) or None
            key = (project, universe, monitoring_host)
            if key in _builtin_meter_providers:
                return _builtin_meter_providers[key]

            monitoring_options = (
                google.api_core.client_options.ClientOptions(
                    api_endpoint=monitoring_host,
                    universe_domain=universe,
                )
                if monitoring_host
                or universe != google.api_core.universe.DEFAULT_UNIVERSE
                else None
            )
            provider = MeterProvider(
                metric_readers=[
                    PeriodicExportingMetricReader(
                        CloudMonitoringMetricsExporter(
                            project_id=project,
                            credentials=credentials,
                            client_options=monitoring_options,
                        ),
                        export_interval_millis=METRIC_EXPORT_INTERVAL_MS,
                    ),
                ]
            )
            _builtin_meter_providers[key] = provider
            return provider
        except Exception as exc:
            _LOGGER.warning(
                "Failed to initialize Spanner built-in metrics. Error: %s",
                exc,
            )
            return None


def _reset_builtin_metrics() -> None:
    """Reset the Spanner-owned built-in MeterProvider cache and shut down providers (for tests)."""
    with _builtin_metrics_lock:
        providers = list(_builtin_meter_providers.values())
        _builtin_meter_providers.clear()

    for provider in providers:
        try:
            provider.shutdown()
        except Exception as exc:  # Keep shutting down the remaining providers.
            _LOGGER.warning(
                "Failed to shut down Spanner built-in MeterProvider: %s",
                exc,
            )
