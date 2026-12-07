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
"""Unit tests for how the client decides whether to start the accelerator
daemon. The accelerator is on by default and must degrade gracefully: it
disables itself (with a warning) when the emulator is set or the daemon can't
start, unless the caller passed an explicit ``use_accelerator=True`` — then a
conflicting emulator or a daemon that fails to start is a hard error. These
exercise the pure enablement helpers on the async client without spinning up a
full client or event loop."""

import unittest.mock

import pytest

from google.cloud.bigtable.data._async.client import (
    BigtableDataClientAsync,
    _AcceleratorIdentityError,
)


def _bare_client(start, emulator=None, blocked_reason=None):
    """A client that skips __init__, wired with a fake ``_start_accelerator``
    so we can observe the enablement decision."""
    c = object.__new__(BigtableDataClientAsync)
    c._emulator_host = emulator
    c._accelerator_blocked_reason = blocked_reason
    c.project = "p"
    c._accelerator_daemon = "SENTINEL"
    c._accelerator_client = "SENTINEL"
    c._start_accelerator = start
    return c


def _ok_start(client):
    def _start():
        client._accelerator_client = "STARTED"
        client._accelerator_daemon = "STARTED"

    return _start


class TestMaybeStartAccelerator:
    def test_emulator_auto_disables_with_warning(self):
        """Default (non-explicit) + emulator: warn and use the native client."""
        called = []
        c = _bare_client(emulator="localhost:8086", start=lambda: called.append(1))
        with pytest.warns(RuntimeWarning, match="Accelerator disabled"):
            c._maybe_start_accelerator(explicit=False)
        assert called == []

    def test_emulator_explicit_raises(self):
        """Explicit use_accelerator=True + emulator is a hard misconfiguration."""
        c = _bare_client(emulator="localhost:8086", start=lambda: None)
        with pytest.raises(RuntimeError, match="use_accelerator=True is not supported"):
            c._maybe_start_accelerator(explicit=True)

    def test_blocked_reason_disables_with_warning(self):
        """A non-reproducible in-memory secret keeps us on the native client."""
        called = []
        c = _bare_client(
            start=lambda: called.append(1),
            blocked_reason="in-memory credentials cannot be forwarded",
        )
        with pytest.warns(RuntimeWarning, match="Accelerator disabled"):
            c._maybe_start_accelerator(explicit=False)
        assert called == []

    def test_blocked_reason_explicit_raises(self):
        """Explicit use_accelerator=True + blocked auth config raises RuntimeError."""
        called = []
        c = _bare_client(
            start=lambda: called.append(1),
            blocked_reason="in-memory credentials cannot be forwarded",
        )
        with pytest.raises(
            RuntimeError,
            match="use_accelerator=True is not supported: in-memory credentials cannot be forwarded",
        ):
            c._maybe_start_accelerator(explicit=True)
        assert called == []

    def test_start_failure_falls_back_to_native(self):
        """A default (non-explicit) daemon start failure (e.g. binary missing)
        never propagates; it warns and leaves the client on the native path."""

        def _boom():
            raise FileNotFoundError("no bundled binary")

        c = _bare_client(emulator=None, start=_boom)
        with pytest.warns(RuntimeWarning, match="Failed to start"):
            c._maybe_start_accelerator(explicit=False)
        assert c._accelerator_client is None
        assert c._accelerator_daemon is None

    def test_start_failure_explicit_raises(self):
        """An explicit use_accelerator=True must not silently fall back: a daemon
        start failure propagates to the caller."""

        def _boom():
            raise FileNotFoundError("no bundled binary")

        c = _bare_client(emulator=None, start=_boom)
        with pytest.raises(FileNotFoundError, match="no bundled binary"):
            c._maybe_start_accelerator(explicit=True)

    def test_successful_start(self):
        c = _bare_client(emulator=None, start=None)
        c._start_accelerator = _ok_start(c)
        c._maybe_start_accelerator(explicit=False)
        assert c._accelerator_client == "STARTED"
        assert c._accelerator_daemon == "STARTED"

    def test_keyboard_interrupt_propagates(self):
        """Only Exception is swallowed; BaseException (Ctrl-C) must propagate."""

        def _interrupt():
            raise KeyboardInterrupt()

        c = _bare_client(emulator=None, start=_interrupt)
        with pytest.raises(KeyboardInterrupt):
            c._maybe_start_accelerator(explicit=False)

    def test_identity_error_auto_warns_and_falls_back(self, monkeypatch):
        """Identity mismatch on auto path warns and falls back — no NameError."""

        def _start():
            raise _AcceleratorIdentityError("principal mismatch")

        c = _bare_client(emulator=None, start=_start)
        with pytest.warns(RuntimeWarning, match="Accelerator disabled"):
            c._maybe_start_accelerator(explicit=False)
        assert c._accelerator_client is None
        assert c._accelerator_daemon is None

    def test_identity_error_explicit_raises(self, monkeypatch):
        """Identity mismatch on explicit path re-raises _AcceleratorIdentityError, not NameError."""

        def _start():
            raise _AcceleratorIdentityError("principal mismatch")

        c = _bare_client(emulator=None, start=_start)
        with pytest.raises(_AcceleratorIdentityError, match="principal mismatch"):
            c._maybe_start_accelerator(explicit=True)

    def test_start_accelerator_propagates_identity_error(self, monkeypatch):
        """_start_accelerator must not catch _AcceleratorIdentityError internally.

        Previously, _start_accelerator absorbed the error and returned normally,
        making _maybe_start_accelerator's explicit=True re-raise unreachable.
        """
        import google.cloud.bigtable.data._async.client as _mod

        mock_server = unittest.mock.MagicMock()
        mock_server.start.return_value = None

        c = object.__new__(BigtableDataClientAsync)
        c.project = "p"
        c._accelerator_flags = []
        c._accelerator_env = {}
        c._cached_principal = "svc@p.iam.gserviceaccount.com"
        c._cached_cred_type = "service_account"
        c._accelerator_daemon = None
        c._accelerator_client = None
        c._verify_daemon_identity = unittest.mock.MagicMock(
            side_effect=_AcceleratorIdentityError("identity mismatch")
        )

        monkeypatch.setattr(_mod, "AcceleratorDaemon", lambda **_: mock_server)

        with pytest.raises(_AcceleratorIdentityError, match="identity mismatch"):
            c._start_accelerator()

        mock_server.close.assert_called_once()

    def test_malformed_startup_timeout_raises_in_default_mode(self, monkeypatch):
        """A malformed BIGTABLE_ACCELERATOR_STARTUP_TIMEOUT is a deployment
        misconfiguration and must raise ValueError even in default mode."""
        called = []
        c = _bare_client(emulator=None, start=lambda: called.append(1))
        monkeypatch.setenv("BIGTABLE_ACCELERATOR_STARTUP_TIMEOUT", "not-a-number")
        with pytest.raises(ValueError, match="BIGTABLE_ACCELERATOR_STARTUP_TIMEOUT"):
            c._maybe_start_accelerator(explicit=False)
        assert called == []

    @pytest.mark.asyncio
    async def test_async_close_does_not_block_event_loop(self):
        import asyncio
        import time

        from google.cloud.bigtable.data._accelerator._fallback import AcceleratorBreaker

        c = object.__new__(BigtableDataClientAsync)
        c._is_closed = asyncio.Event()
        c._accelerator_breaker = AcceleratorBreaker()
        c._accelerator_health = None
        c._accelerator_client = None
        c._channel_refresh_task = None
        c.transport = unittest.mock.MagicMock()
        c.transport.close = unittest.mock.AsyncMock()
        c._executor = None
        c._metrics = unittest.mock.MagicMock()

        closed = []

        class _SlowDaemon:
            def close(self):
                time.sleep(0.15)
                closed.append(True)

        c._accelerator_daemon = _SlowDaemon()

        ticks = 0

        async def _ticker():
            nonlocal ticks
            while not closed:
                ticks += 1
                await asyncio.sleep(0.01)

        ticker = asyncio.create_task(_ticker())
        try:
            await c.close()
        finally:
            ticker.cancel()
            await asyncio.gather(ticker, return_exceptions=True)

        assert closed == [True]
        assert ticks >= 3
        assert c._accelerator_daemon is None


class TestInitFailureRollback:
    """Verify native resources are torn down when __init__ fails on accelerator setup."""

    def test_sync_init_failure_cleans_up_native_resources(self, monkeypatch):
        from google.auth.credentials import AnonymousCredentials

        from google.cloud.bigtable.data._sync_autogen.client import BigtableDataClient

        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)
        captured = {}
        orig_close = BigtableDataClient.close

        def spy_close(self, *args, **kwargs):
            captured["client"] = self
            captured["transport_close"] = unittest.mock.MagicMock(
                wraps=self.transport.close
            )
            self.transport.close = captured["transport_close"]
            captured["metrics_close"] = unittest.mock.MagicMock(
                wraps=self._metrics.close
            )
            self._metrics.close = captured["metrics_close"]
            return orig_close(self, *args, **kwargs)

        monkeypatch.setattr(BigtableDataClient, "close", spy_close)

        with pytest.raises(RuntimeError, match="use_accelerator=True is not supported"):
            BigtableDataClient(
                project="p",
                credentials=AnonymousCredentials(),
                use_accelerator=True,
            )

        client = captured["client"]
        assert client._is_closed.is_set()
        assert client._channel_refresh_task is None
        captured["transport_close"].assert_called_once()
        assert client._executor._shutdown is True
        captured["metrics_close"].assert_called_once()

    @pytest.mark.asyncio
    async def test_async_init_failure_cleans_up_native_resources(self, monkeypatch):
        import asyncio

        from google.auth.credentials import AnonymousCredentials

        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)
        captured = {}
        close_done = asyncio.Event()
        orig_close = BigtableDataClientAsync.close

        async def spy_close(self, *args, **kwargs):
            captured["client"] = self
            captured["refresh_task"] = self._channel_refresh_task
            orig_transport_close = self.transport.close

            async def _spy_transport_close():
                captured["transport_closed"] = True
                await orig_transport_close()

            self.transport.close = _spy_transport_close
            captured["metrics_close"] = unittest.mock.MagicMock(
                wraps=self._metrics.close
            )
            self._metrics.close = captured["metrics_close"]
            try:
                return await orig_close(self, *args, **kwargs)
            finally:
                close_done.set()

        monkeypatch.setattr(BigtableDataClientAsync, "close", spy_close)

        from google.cloud.bigtable.data._async.client import (
            _BACKGROUND_CLEANUP_TASKS,
        )

        with pytest.raises(RuntimeError, match="use_accelerator=True is not supported"):
            BigtableDataClientAsync(
                project="p",
                credentials=AnonymousCredentials(),
                use_accelerator=True,
            )

        assert len(_BACKGROUND_CLEANUP_TASKS) == 1
        await asyncio.wait_for(close_done.wait(), timeout=5.0)
        # Allow done-callback to discard the finished task.
        await asyncio.sleep(0)
        assert len(_BACKGROUND_CLEANUP_TASKS) == 0

        client = captured["client"]
        assert client._is_closed.is_set()
        assert client._channel_refresh_task is None
        assert captured["refresh_task"].cancelled()
        assert captured.get("transport_closed") is True
        captured["metrics_close"].assert_called_once()

    def test_async_init_failure_no_event_loop_cleans_up_metrics(self, monkeypatch):
        import asyncio

        from google.auth.credentials import AnonymousCredentials
        from google.cloud.bigtable.data._metrics import (
            BigtableClientSideMetricsController,
        )

        monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)
        metrics_close = unittest.mock.MagicMock()
        orig_metrics_close = BigtableClientSideMetricsController.close

        def spy_metrics_close(self):
            metrics_close()
            return orig_metrics_close(self)

        monkeypatch.setattr(
            BigtableClientSideMetricsController, "close", spy_metrics_close
        )

        # Provide a non-running loop so grpc.aio channel creation succeeds while
        # verify_async_event_loop() still sees no running event loop.
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            with (
                pytest.warns(RuntimeWarning, match="asyncio event loop"),
                pytest.raises(
                    RuntimeError,
                    match="use_accelerator=True is not supported when there is no active asyncio event loop",
                ),
            ):
                BigtableDataClientAsync(
                    project="p",
                    credentials=AnonymousCredentials(),
                    use_accelerator=True,
                )
        finally:
            asyncio.set_event_loop(None)
            loop.close()

        metrics_close.assert_called_once()
