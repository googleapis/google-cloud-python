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

"""Factory for creating MetricTracer instances, facilitating metrics collection and tracing."""

import logging
from typing import Any, Dict, Optional, Sequence

from google.cloud.spanner_v1.metrics.constants import (
    BUILT_IN_METRICS_METER_NAME,
    METRIC_LABEL_KEY_CLIENT_NAME,
    METRIC_LABEL_KEY_CLIENT_UID,
    METRIC_LABEL_KEY_DATABASE,
    METRIC_LABEL_KEY_DIRECT_PATH_ENABLED,
    METRIC_NAME_AFE_CONNECTIVITY_ERROR_COUNT,
    METRIC_NAME_AFE_LATENCY,
    METRIC_NAME_ATTEMPT_COUNT,
    METRIC_NAME_ATTEMPT_LATENCIES,
    METRIC_NAME_GFE_CONNECTIVITY_ERROR_COUNT,
    METRIC_NAME_GFE_LATENCY,
    METRIC_NAME_OPERATION_COUNT,
    METRIC_NAME_OPERATION_LATENCIES,
    MONITORED_RES_LABEL_KEY_CLIENT_HASH,
    MONITORED_RES_LABEL_KEY_INSTANCE,
    MONITORED_RES_LABEL_KEY_INSTANCE_CONFIG,
    MONITORED_RES_LABEL_KEY_LOCATION,
    MONITORED_RES_LABEL_KEY_PROJECT,
)
from google.cloud.spanner_v1.metrics.metrics_tracer import MetricsTracer

try:
    from opentelemetry.metrics import Counter, Histogram, get_meter_provider

    HAS_OPENTELEMETRY_INSTALLED = True
except ImportError:  # pragma: NO COVER
    HAS_OPENTELEMETRY_INSTALLED = False

from google.cloud.spanner_v1.gapic_version import __version__

log = logging.getLogger(__name__)


class _CompositeHistogram:
    """Fan-out Histogram wrapper that isolates per-sink recording errors.

    Forwards caller arguments verbatim so the wrapper matches the wrapped
    OpenTelemetry instrument's signature across every supported
    ``opentelemetry-api`` version (including older versions such as the 1.22.0
    floor that do not accept a ``context`` keyword argument).
    """

    __slots__ = ("_instruments", "_warned")

    def __init__(self, instruments: Sequence[Any]):
        self._instruments = tuple(instruments)
        self._warned = False

    def record(self, *args, **kwargs):
        for instrument in self._instruments:
            try:
                instrument.record(*args, **kwargs)
            except Exception as exc:
                if not self._warned:
                    self._warned = True
                    log.warning("Failed to record histogram metric to sink: %s", exc)


class _CompositeCounter:
    """Fan-out Counter wrapper that isolates per-sink recording errors.

    Forwards caller arguments verbatim so the wrapper matches the wrapped
    OpenTelemetry instrument's signature across every supported
    ``opentelemetry-api`` version (including older versions such as the 1.22.0
    floor that do not accept a ``context`` keyword argument).
    """

    __slots__ = ("_instruments", "_warned")

    def __init__(self, instruments: Sequence[Any]):
        self._instruments = tuple(instruments)
        self._warned = False

    def add(self, *args, **kwargs):
        for instrument in self._instruments:
            try:
                instrument.add(*args, **kwargs)
            except Exception as exc:
                if not self._warned:
                    self._warned = True
                    log.warning("Failed to record counter metric to sink: %s", exc)


class _ResourceInfo(dict):
    """Resource info dictionary containing pre-merged client attributes for metrics."""

    _client_attributes: Optional[Dict[str, str]] = None
    _metrics_tracer_factory: Optional["MetricsTracerFactory"] = None


class MetricsTracerFactory:
    """Factory class for creating MetricTracer instances. This class facilitates the creation of MetricTracer objects, which are responsible for collecting and tracing metrics."""

    enabled: bool
    _instrument_attempt_latency: "Histogram"
    _instrument_attempt_counter: "Counter"
    _instrument_operation_latency: "Histogram"
    _instrument_operation_counter: "Counter"
    _instrument_gfe_latency: "Histogram"
    _instrument_gfe_connectivity_error_count: "Counter"
    _instrument_afe_latency: "Histogram"
    _instrument_afe_connectivity_error_count: "Counter"
    _client_attributes: Dict[str, str]

    @property
    def instrument_attempt_latency(self) -> "Histogram":
        return self._instrument_attempt_latency

    @property
    def instrument_attempt_counter(self) -> "Counter":
        return self._instrument_attempt_counter

    @property
    def instrument_operation_latency(self) -> "Histogram":
        return self._instrument_operation_latency

    @property
    def instrument_operation_counter(self) -> "Counter":
        return self._instrument_operation_counter

    def __init__(
        self,
        enabled: bool,
        service_name: str,
        meter_providers: Optional[Sequence[Any]] = None,
    ):
        """Initialize a MetricsTracerFactory instance with the given parameters.

        This constructor initializes a MetricsTracerFactory instance with the provided service name
        and optional OpenTelemetry MeterProviders. It sets up the necessary metric instruments and
        client attributes for metrics tracing.

        Args:
            enabled (bool): Whether metrics recording is enabled for this factory.
            service_name (str): The name of the service for which metrics are being traced.
            meter_providers (Sequence, optional): Explicit MeterProviders to bind instruments to.
                Defaults to None, which binds to the global OpenTelemetry MeterProvider.
                Pass an empty sequence ``()`` to disable instrument creation.
        """
        self.enabled = enabled
        self._create_metric_instruments(service_name, meter_providers=meter_providers)
        self._client_attributes = {}

    @property
    def client_attributes(self) -> Dict[str, str]:
        """Return a dictionary of client attributes used for metrics tracing.

        This property returns a dictionary containing client attributes such as project, instance,
        instance configuration, location, client hash, client UID, client name, and database.
        These attributes are used to provide context to the metrics being traced.

        Returns:
            dict[str, str]: A dictionary of client attributes.
        """
        return self._client_attributes

    def set_project(self, project: str) -> "MetricsTracerFactory":
        """Set the project attribute for metrics tracing.

        This method updates the client attributes dictionary with the provided project name.
        The project name is used to identify the project for which metrics are being traced
        and is passed to the created MetricsTracer.

        Args:
            project (str): The name of the project for metrics tracing.

        Returns:
            MetricsTracerFactory: The current instance of MetricsTracerFactory to enable method chaining.
        """
        self._client_attributes[MONITORED_RES_LABEL_KEY_PROJECT] = project
        return self

    def set_instance(self, instance: str) -> "MetricsTracerFactory":
        """Set the instance attribute for metrics tracing.

        This method updates the client attributes dictionary with the provided instance name.
        The instance name is used to identify the instance for which metrics are being traced
        and is passed to the created MetricsTracer.

        Args:
            instance (str): The name of the instance for metrics tracing.

        Returns:
            MetricsTracerFactory: The current instance of MetricsTracerFactory to enable method chaining.
        """
        self._client_attributes[MONITORED_RES_LABEL_KEY_INSTANCE] = instance
        return self

    def set_instance_config(self, instance_config: str) -> "MetricsTracerFactory":
        """Sets the instance configuration attribute for metrics tracing.

        This method updates the client attributes dictionary with the provided instance configuration.
        The instance configuration is used to identify the configuration of the instance for which
        metrics are being traced and is passed to the created MetricsTracer.

        Args:
            instance_config (str): The configuration of the instance for metrics tracing.

        Returns:
            MetricsTracerFactory: The current instance of MetricsTracerFactory to enable method chaining.
        """
        self._client_attributes[MONITORED_RES_LABEL_KEY_INSTANCE_CONFIG] = (
            instance_config
        )
        return self

    def set_location(self, location: str) -> "MetricsTracerFactory":
        """Set the location attribute for metrics tracing.

        This method updates the client attributes dictionary with the provided location.
        The location is used to identify the location for which metrics are being traced
        and is passed to the created MetricsTracer.

        Args:
            location (str): The location for metrics tracing.

        Returns:
            MetricsTracerFactory: The current instance of MetricsTracerFactory to enable method chaining.
        """
        self._client_attributes[MONITORED_RES_LABEL_KEY_LOCATION] = location
        return self

    def set_client_hash(self, hash: str) -> "MetricsTracerFactory":
        """Set the client hash attribute for metrics tracing.

        This method updates the client attributes dictionary with the provided client hash.
        The client hash is used to identify the client for which metrics are being traced
        and is passed to the created MetricsTracer.

        Args:
            hash (str): The hash of the client for metrics tracing.

        Returns:
            MetricsTracerFactory: The current instance of MetricsTracerFactory to enable method chaining.
        """
        self._client_attributes[MONITORED_RES_LABEL_KEY_CLIENT_HASH] = hash
        return self

    def set_client_uid(self, client_uid: str) -> "MetricsTracerFactory":
        """Set the client UID attribute for metrics tracing.

        This method updates the client attributes dictionary with the provided client UID.
        The client UID is used to identify the client for which metrics are being traced
        and is passed to the created MetricsTracer.

        Args:
            client_uid (str): The UID of the client for metrics tracing.

        Returns:
            MetricsTracerFactory: The current instance of MetricsTracerFactory to enable method chaining.
        """
        self._client_attributes[METRIC_LABEL_KEY_CLIENT_UID] = client_uid
        return self

    def set_client_name(self, client_name: str) -> "MetricsTracerFactory":
        """Set the client name attribute for metrics tracing.

        This method updates the client attributes dictionary with the provided client name.
        The client name is used to identify the client for which metrics are being traced
        and is passed to the created MetricsTracer.

        Args:
            client_name (str): The name of the client for metrics tracing.

        Returns:
            MetricsTracerFactory: The current instance of MetricsTracerFactory to enable method chaining.
        """
        self._client_attributes[METRIC_LABEL_KEY_CLIENT_NAME] = client_name
        return self

    def set_database(self, database: str) -> "MetricsTracerFactory":
        """Set the database attribute for metrics tracing.

        This method updates the client attributes dictionary with the provided database name.
        The database name is used to identify the database for which metrics are being traced
        and is passed to the created MetricsTracer.

        Args:
            database (str): The name of the database for metrics tracing.

        Returns:
            MetricsTracerFactory: The current instance of MetricsTracerFactory to enable method chaining.
        """
        self._client_attributes[METRIC_LABEL_KEY_DATABASE] = database
        return self

    def enable_direct_path(self, enable: bool = False) -> "MetricsTracerFactory":
        """Enable or disable the direct path for metrics tracing.

        This method updates the client attributes dictionary with the provided enable status.
        The direct path enabled status is used to determine whether to use the direct path for metrics tracing
        and is passed to the created MetricsTracer.

        Args:
            enable (bool, optional): Whether to enable the direct path for metrics tracing. Defaults to False.

        Returns:
            MetricsTracerFactory: The current instance of MetricsTracerFactory to enable method chaining.
        """
        self._client_attributes[METRIC_LABEL_KEY_DIRECT_PATH_ENABLED] = enable
        return self

    def create_metrics_tracer(
        self, resource_info: Optional[Dict[str, str]] = None
    ) -> Optional[MetricsTracer]:
        """Create and return a MetricsTracer instance with default settings and client attributes.

        This method initializes a MetricsTracer instance with default settings for metrics tracing,
        including metrics tracing enabled if OpenTelemetry is installed and the direct path disabled by default.
        It also sets the client attributes based on the factory's configuration and optional resource info.

        Args:
            resource_info (dict, optional): A dictionary of resource information (project, instance, database).

        Returns:
            MetricsTracer: A MetricsTracer instance with default settings and client attributes, or None if OpenTelemetry is not installed.
        """
        if not HAS_OPENTELEMETRY_INSTALLED:
            return None

        pre_merged = getattr(resource_info, "_client_attributes", None)
        if isinstance(pre_merged, dict):
            client_attributes = pre_merged.copy()
        else:
            client_attributes = self._client_attributes.copy()

        metrics_tracer = MetricsTracer(
            enabled=self.enabled and HAS_OPENTELEMETRY_INSTALLED,
            instrument_attempt_latency=self._instrument_attempt_latency,
            instrument_attempt_counter=self._instrument_attempt_counter,
            instrument_operation_latency=self._instrument_operation_latency,
            instrument_operation_counter=self._instrument_operation_counter,
            client_attributes=client_attributes,
            instrument_gfe_latency=self._instrument_gfe_latency,
            instrument_gfe_connectivity_error_count=self._instrument_gfe_connectivity_error_count,
            instrument_afe_latency=self._instrument_afe_latency,
            instrument_afe_connectivity_error_count=self._instrument_afe_connectivity_error_count,
        )
        if resource_info and not isinstance(pre_merged, dict):
            metrics_tracer.set_resource_info(resource_info)
        return metrics_tracer

    def create_resource_info(
        self,
        project: Optional[str] = None,
        instance: Optional[str] = None,
        database: Optional[str] = None,
    ) -> _ResourceInfo:
        """Create a resource info dictionary with pre-merged client attributes.

        Args:
            project (str, optional): The project ID.
            instance (str, optional): The instance ID.
            database (str, optional): The database ID.

        Returns:
            _ResourceInfo: A dictionary with project, instance, and database keys,
                carrying pre-merged client attributes for metrics tracing.
        """
        info = _ResourceInfo(
            project=project,
            instance=instance,
            database=database,
        )
        info._metrics_tracer_factory = self
        if HAS_OPENTELEMETRY_INSTALLED:
            client_attributes = self._client_attributes.copy()
            if project and MONITORED_RES_LABEL_KEY_PROJECT not in client_attributes:
                client_attributes[MONITORED_RES_LABEL_KEY_PROJECT] = project
            if instance and MONITORED_RES_LABEL_KEY_INSTANCE not in client_attributes:
                client_attributes[MONITORED_RES_LABEL_KEY_INSTANCE] = instance
            if database and METRIC_LABEL_KEY_DATABASE not in client_attributes:
                client_attributes[METRIC_LABEL_KEY_DATABASE] = database
            info._client_attributes = client_attributes
        return info

    def _create_metric_instruments(
        self,
        service_name: str,
        meter_providers: Optional[Sequence[Any]] = None,
    ) -> None:
        """Creates and sets up metric instruments for the given service name.

        Args:
            service_name (str): The name of the service for which metric instruments are being created.
            meter_providers (Sequence, optional): Explicit MeterProviders to bind instruments to.
                Defaults to None (global MeterProvider). An empty sequence leaves instruments as None.
        """
        if not HAS_OPENTELEMETRY_INSTALLED:  # pragma: NO COVER
            return

        if meter_providers is None:
            unique_providers = [get_meter_provider()]
        else:
            # Deduplicate by object identity while preserving caller order so passing
            # the same MeterProvider twice does not double-record every metric.
            unique_providers = []
            for provider in meter_providers:
                if not any(provider is existing for existing in unique_providers):
                    unique_providers.append(provider)

        if not unique_providers:
            self._instrument_attempt_latency = None
            self._instrument_attempt_counter = None
            self._instrument_operation_latency = None
            self._instrument_operation_counter = None
            self._instrument_gfe_latency = None
            self._instrument_gfe_connectivity_error_count = None
            self._instrument_afe_latency = None
            self._instrument_afe_connectivity_error_count = None
            return

        meters = [
            provider.get_meter(name=BUILT_IN_METRICS_METER_NAME, version=__version__)
            for provider in unique_providers
        ]

        def _make_histogram(name: str, unit: str, description: str):
            if len(meters) == 1:
                return meters[0].create_histogram(
                    name=name, unit=unit, description=description
                )
            return _CompositeHistogram(
                [
                    meter.create_histogram(
                        name=name, unit=unit, description=description
                    )
                    for meter in meters
                ]
            )

        def _make_counter(name: str, unit: str, description: str):
            if len(meters) == 1:
                return meters[0].create_counter(
                    name=name, unit=unit, description=description
                )
            return _CompositeCounter(
                [
                    meter.create_counter(name=name, unit=unit, description=description)
                    for meter in meters
                ]
            )

        self._instrument_attempt_latency = _make_histogram(
            name=METRIC_NAME_ATTEMPT_LATENCIES,
            unit="ms",
            description="Time an individual attempt took.",
        )

        self._instrument_attempt_counter = _make_counter(
            name=METRIC_NAME_ATTEMPT_COUNT,
            unit="1",
            description="Number of attempts.",
        )

        self._instrument_operation_latency = _make_histogram(
            name=METRIC_NAME_OPERATION_LATENCIES,
            unit="ms",
            description="Total time until final operation success or failure, including retries and backoff.",
        )

        self._instrument_operation_counter = _make_counter(
            name=METRIC_NAME_OPERATION_COUNT,
            unit="1",
            description="Number of operations.",
        )

        self._instrument_gfe_latency = _make_histogram(
            name=METRIC_NAME_GFE_LATENCY,
            unit="ms",
            description="GFE Latency.",
        )

        self._instrument_gfe_connectivity_error_count = _make_counter(
            name=METRIC_NAME_GFE_CONNECTIVITY_ERROR_COUNT,
            unit="1",
            description="GFE connectivity error count.",
        )

        self._instrument_afe_latency = _make_histogram(
            name=METRIC_NAME_AFE_LATENCY,
            unit="ms",
            description="AFE Latency.",
        )

        self._instrument_afe_connectivity_error_count = _make_counter(
            name=METRIC_NAME_AFE_CONNECTIVITY_ERROR_COUNT,
            unit="1",
            description="AFE connectivity error count.",
        )
