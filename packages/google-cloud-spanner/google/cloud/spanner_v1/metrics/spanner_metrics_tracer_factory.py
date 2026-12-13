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


"""This module provides a singleton factory for creating SpannerMetricsTracer instances."""

import contextlib
import contextvars
import logging
import os
import threading
from typing import TYPE_CHECKING, Any, Optional, Tuple

if TYPE_CHECKING:  # pragma: NO COVER
    from opentelemetry.metrics import MeterProvider

from .constants import SPANNER_SERVICE_NAME
from .metrics_tracer_factory import MetricsTracerFactory

try:
    import mmh3

    logging.getLogger("opentelemetry.resourcedetector.gcp_resource_detector").setLevel(
        logging.ERROR
    )

    HAS_OPENTELEMETRY_INSTALLED = True
except ImportError:  # pragma: NO COVER
    HAS_OPENTELEMETRY_INSTALLED = False

from uuid import uuid4

from google.cloud.spanner_v1._helpers import _get_cloud_region
from google.cloud.spanner_v1.gapic_version import __version__

from .metrics_tracer import MetricsTracer

log = logging.getLogger(__name__)


class SpannerMetricsTracerFactory(MetricsTracerFactory):
    """A factory for creating SpannerMetricsTracer instances."""

    _metrics_tracer_factory: "SpannerMetricsTracerFactory" = None
    _current_metrics_tracer_ctx = contextvars.ContextVar(
        "current_metrics_tracer", default=None
    )
    _process_client_uid: Optional[str] = None
    _process_client_hash: Optional[str] = None
    _process_identity_lock = threading.Lock()

    def __new__(cls, enabled: Optional[bool] = None) -> "SpannerMetricsTracerFactory":
        """
        Create a new instance of SpannerMetricsTracerFactory if it doesn't already exist.

        This method implements the singleton pattern for the SpannerMetricsTracerFactory class.
        It initializes the factory with the necessary client attributes and configuration settings
        if it hasn't been created yet.

        Args:
            enabled (bool, optional): A flag indicating whether metrics tracing is enabled.
                Defaults to None (which defaults to True upon initial creation, and preserves
                existing state on subsequent calls).

        Returns:
            SpannerMetricsTracerFactory: The singleton instance of SpannerMetricsTracerFactory.
        """
        if cls._metrics_tracer_factory is None:
            init_enabled = True if enabled is None else enabled
            # Always initialize singleton instruments and client identity so a
            # later enabled=False -> enabled=True toggle remains functional.
            factory = cls.create_metrics_tracer_factory(enabled=True)
            factory.enabled = init_enabled
            cls._metrics_tracer_factory = factory
        elif enabled is not None and cls._metrics_tracer_factory.enabled != enabled:
            cls._metrics_tracer_factory.enabled = enabled

        return cls._metrics_tracer_factory

    @classmethod
    def _get_process_client_identity(cls) -> Tuple[str, str]:
        """Return the cached process-wide (client_uid, client_hash) pair."""
        if cls._process_client_uid is None or cls._process_client_hash is None:
            with cls._process_identity_lock:
                if cls._process_client_uid is None or cls._process_client_hash is None:
                    client_uid = cls._generate_client_uid()
                    cls._process_client_uid = client_uid
                    cls._process_client_hash = cls._generate_client_hash(client_uid)
        return cls._process_client_uid, cls._process_client_hash

    @classmethod
    def create_metrics_tracer_factory(
        cls,
        *,
        enabled: bool,
        meter_provider: Optional["MeterProvider"] = None,
    ) -> MetricsTracerFactory:
        """Create an isolated per-client MetricsTracerFactory instance.

        Args:
            enabled (bool): Whether metrics tracing is enabled for this client.
            meter_provider (Optional[MeterProvider]): OpenTelemetry MeterProvider
                to bind metric instruments to.

        Returns:
            MetricsTracerFactory: A newly created factory instance for the client.
        """
        factory = MetricsTracerFactory(
            enabled,
            SPANNER_SERVICE_NAME,
            meter_provider=meter_provider,
        )
        if not enabled or not HAS_OPENTELEMETRY_INSTALLED:
            return factory

        client_uid, client_hash = cls._get_process_client_identity()
        factory.set_client_uid(client_uid)
        factory.set_instance_config(cls._get_instance_config())
        factory.set_client_name(cls._get_client_name())
        factory.set_client_hash(client_hash)
        factory.set_location(_get_cloud_region())
        return factory

    @classmethod
    def resolve_factory(cls, owner: Any) -> MetricsTracerFactory:
        """Resolve the MetricsTracerFactory attached to a client or resource_info.

        Falls back to the legacy singleton factory when ``owner`` does not carry
        a ``MetricsTracerFactory`` instance.

        Args:
            owner: A Spanner ``Client``, ``_ResourceInfo``, or ``None``.

        Returns:
            MetricsTracerFactory: The resolved metrics tracer factory.
        """
        factory = getattr(owner, "_metrics_tracer_factory", None)
        if isinstance(factory, MetricsTracerFactory):
            return factory
        return cls()

    @staticmethod
    def get_current_tracer() -> MetricsTracer:
        return SpannerMetricsTracerFactory._current_metrics_tracer_ctx.get()

    @staticmethod
    def set_current_tracer(tracer: MetricsTracer) -> contextvars.Token:
        return SpannerMetricsTracerFactory._current_metrics_tracer_ctx.set(tracer)

    @staticmethod
    def reset_current_tracer(token: contextvars.Token):
        SpannerMetricsTracerFactory._current_metrics_tracer_ctx.reset(token)

    @staticmethod
    def bind_tracer(
        tracer: Optional[MetricsTracer], factory_enabled: bool
    ) -> Optional[contextvars.Token]:
        """Bind ``tracer`` to the current context, or clear an outer tracer when disabled.

        Args:
            tracer: The active ``MetricsTracer`` to bind, or ``None`` when no tracer
                was created.
            factory_enabled: Whether the owning ``MetricsTracerFactory`` is enabled.

        Returns:
            Optional[contextvars.Token]: Reset token if the context variable was
                modified, or ``None`` when no change was made (callers must skip
                ``reset_current_tracer`` when ``None`` is returned).
        """
        if tracer is not None:
            return SpannerMetricsTracerFactory.set_current_tracer(tracer)
        if (
            not factory_enabled
            and SpannerMetricsTracerFactory.get_current_tracer() is not None
        ):
            return SpannerMetricsTracerFactory.set_current_tracer(None)
        return None

    @staticmethod
    @contextlib.contextmanager
    def scoped_tracer(tracer: Optional[MetricsTracer], factory_enabled: bool):
        """Bind tracer for one RPC, or clear an outer tracer for a disabled client."""
        token = SpannerMetricsTracerFactory.bind_tracer(tracer, factory_enabled)
        try:
            yield
        finally:
            if token is not None:
                SpannerMetricsTracerFactory.reset_current_tracer(token)

    @staticmethod
    def _generate_client_uid() -> str:
        """Generate a client UID in the form of uuidv4@pid@hostname.

        This method generates a unique client identifier (UID) by combining a UUID version 4,
        the process ID (PID), and the hostname. The PID is limited to the first 10 characters.

        Returns:
            str: A string representing the client UID in the format uuidv4@pid@hostname.
        """
        try:
            hostname = os.uname()[1]
            pid = str(os.getpid())[0:10]  # Limit PID to 10 characters
            uuid = uuid4()
            return f"{uuid}@{pid}@{hostname}"
        except Exception:
            return ""

    @staticmethod
    def _get_instance_config() -> str:
        """Get the instance configuration."""
        # TODO: unknown until there's a good way to get it.
        return "unknown"

    @staticmethod
    def _get_client_name() -> str:
        """Get the client name."""
        return f"{SPANNER_SERVICE_NAME}/{__version__}"

    @staticmethod
    def _generate_client_hash(client_uid: str) -> str:
        """
        Generate a 6-digit zero-padded lowercase hexadecimal hash using the 10 most significant bits of a 64-bit hash value.

        The primary purpose of this function is to generate a hash value for the `client_hash`
        resource label using `client_uid` metric field. The range of values is chosen to be small
        enough to keep the cardinality of the Resource targets under control. Note: If at later time
        the range needs to be increased, it can be done by increasing the value of `kPrefixLength` to
        up to 24 bits without changing the format of the returned value.

        Args:
            client_uid (str): The client UID used to generate the hash.

        Returns:
            str: A 6-digit zero-padded lowercase hexadecimal hash.
        """
        if not client_uid:
            return "000000"
        hashed_client = mmh3.hash64(client_uid)

        # Join the hashes back together since mmh3 splits into high and low 32bits
        full_hash = (hashed_client[0] << 32) | (hashed_client[1] & 0xFFFFFFFF)
        unsigned_hash = full_hash & 0xFFFFFFFFFFFFFFFF

        k_prefix_length = 10
        sig_figs = unsigned_hash >> (64 - k_prefix_length)

        # Return as 6 digit zero padded hex string
        return f"{sig_figs:06x}"
