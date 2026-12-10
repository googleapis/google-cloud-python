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
"""Unit tests for accelerator request routing/failover and _start_accelerator
lifecycle. Tests cover:
  - _use_accelerator() routing predicate
  - _read_row_via_accelerator() and _mutate_row_via_accelerator() call paths
  - read_row() / mutate_row() fallback to native when accelerator raises
  - _start_accelerator() success and failure with cleanup
"""

from __future__ import annotations

import asyncio
from unittest import mock

import grpc as _grpc
import pytest
from google.api_core import exceptions as core_exceptions
from grpc import StatusCode

from google.cloud.bigtable.data._accelerator._fallback import (
    AcceleratorBreaker,
    _AcceleratorFallback,
)
from google.cloud.bigtable.data._async.client import (
    BigtableDataClientAsync,
    _AcceleratorIdentityError,
    _DataApiTargetAsync,
)


class _FakeRpcError(_grpc.RpcError):
    """grpc.RpcError subclass that exposes code()/details()/trailing_metadata()."""

    def __init__(self, status_code, details=""):
        self._code = status_code
        self._details = details

    def code(self):
        return self._code

    def details(self):
        return self._details

    def trailing_metadata(self):
        return None


# ---------------------------------------------------------------------------
# Minimal concrete _DataApiTargetAsync that skips __init__
# ---------------------------------------------------------------------------


class _ConcreteTarget(_DataApiTargetAsync):
    """Minimal subclass to make the abstract class instantiable."""

    @property
    def _request_path(self):
        return {"table_name": "projects/p/instances/i/tables/t"}


def _bare_target(
    *,
    accel_client=None,
    accel_daemon=None,
    breaker=None,
):
    """Build a _DataApiTargetAsync that skips __init__.

    Wired with mock client, metrics, and configurable accelerator state.
    """
    from google.cloud.bigtable.data._metrics import BigtableClientSideMetricsController

    c = object.__new__(BigtableDataClientAsync)
    c.project = "p"
    c._emulator_host = None
    c._accelerator_blocked_reason = None
    c._accelerator_flags = []
    c._accelerator_env = {}
    c._cached_principal = "svc@p.iam.gserviceaccount.com"
    c._cached_cred_type = "service_account"
    c._use_accelerator = None
    c._metrics = BigtableClientSideMetricsController(handlers=[])
    c._gapic_client = mock.Mock()
    c._accelerator_client = accel_client
    c._accelerator_daemon = accel_daemon
    c._accelerator_health = None
    c._accelerator_breaker = breaker if breaker is not None else AcceleratorBreaker()
    c._is_closed = mock.Mock()
    c._is_closed.is_set.return_value = False
    c._channel_refresh_task = None
    c._executor = None
    c._active_instances = set()
    c._instance_owners = {}
    c._remove_instance_registration = mock.Mock()
    c.transport = mock.AsyncMock()
    c._metrics.close = mock.Mock()

    t = object.__new__(_ConcreteTarget)
    t.client = c
    t.instance_id = "i"
    t.app_profile_id = None
    t.default_operation_timeout = 60.0
    t.default_attempt_timeout = 20.0
    t.default_read_rows_operation_timeout = 600.0
    t.default_read_rows_attempt_timeout = 20.0
    t.default_mutate_rows_operation_timeout = 600.0
    t.default_mutate_rows_attempt_timeout = 60.0
    t.default_read_rows_retryable_errors = ()
    t.default_mutate_rows_retryable_errors = ()
    t.default_retryable_errors = ()
    return t


# ---------------------------------------------------------------------------
# _use_accelerator predicate
# ---------------------------------------------------------------------------


class TestUseAccelerator:
    def test_returns_true_when_all_conditions_met(self):
        t = _bare_target(accel_client=mock.Mock())
        assert t._use_accelerator("read_row") is True
        assert t._use_accelerator("mutate_row") is True

    def test_returns_false_when_client_is_none(self):
        t = _bare_target(accel_client=None)
        assert t._use_accelerator("read_row") is False

    def test_returns_false_for_unsupported_method(self):
        t = _bare_target(accel_client=mock.Mock())
        assert t._use_accelerator("read_rows") is False
        assert t._use_accelerator("mutate_rows") is False
        assert t._use_accelerator("sample_row_keys") is False

    def test_returns_false_when_breaker_tripped(self):
        breaker = AcceleratorBreaker()
        breaker.trip()
        t = _bare_target(accel_client=mock.Mock(), breaker=breaker)
        assert t._use_accelerator("read_row") is False

    def test_becomes_false_after_trip(self):
        t = _bare_target(accel_client=mock.Mock())
        assert t._use_accelerator("read_row") is True
        t._accelerator_breaker.trip()
        assert t._use_accelerator("read_row") is False

    def test_close_trips_breaker_before_teardown(self):
        t = _bare_target(accel_client=mock.AsyncMock(), accel_daemon=mock.Mock())
        assert t._accelerator_breaker.is_tripped is False
        asyncio.get_event_loop().run_until_complete(t.client.close())
        assert t._accelerator_breaker.is_tripped is True


# ---------------------------------------------------------------------------
# _mutate_row_via_accelerator
# ---------------------------------------------------------------------------


class TestMutateRowViaAccelerator:
    def _run(self, coro):
        return asyncio.get_event_loop().run_until_complete(coro)

    def test_raises_fallback_when_client_is_none(self):
        t = _bare_target()
        # accel_client is None by default

        from google.cloud.bigtable_v2.types.bigtable import MutateRowRequest

        req = MutateRowRequest()
        with pytest.raises(_AcceleratorFallback):
            self._run(t._mutate_row_via_accelerator(req, 30.0))

    def test_returns_response_on_success(self):
        from google.cloud.bigtable_v2.types.bigtable import (
            MutateRowRequest,
            MutateRowResponse,
        )

        resp = MutateRowResponse()
        client_mock = mock.AsyncMock()
        client_mock.mutate_row.return_value = resp
        t = _bare_target(
            accel_client=client_mock, accel_daemon=mock.Mock(is_running=True)
        )

        req = MutateRowRequest()
        result = self._run(t._mutate_row_via_accelerator(req, 30.0))
        assert result == resp
        client_mock.mutate_row.assert_awaited_once_with(req, timeout=30.0)

    def test_unimplemented_translates_and_raises(self):
        from google.cloud.bigtable_v2.types.bigtable import MutateRowRequest

        rpc_exc = _FakeRpcError(StatusCode.UNIMPLEMENTED, "no sessions")
        client_mock = mock.AsyncMock()
        client_mock.mutate_row.side_effect = rpc_exc
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        req = MutateRowRequest()
        with pytest.raises(core_exceptions.MethodNotImplemented):
            self._run(t._mutate_row_via_accelerator(req, 30.0))
        assert not t._accelerator_breaker.bypass()

    def test_dead_daemon_trips_breaker_and_raises_fallback(self):
        from google.cloud.bigtable_v2.types.bigtable import MutateRowRequest

        rpc_exc = _FakeRpcError(StatusCode.INTERNAL, "channel closed")
        client_mock = mock.AsyncMock()
        client_mock.mutate_row.side_effect = rpc_exc
        daemon = mock.Mock(is_running=False)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        req = MutateRowRequest()
        with pytest.raises(_AcceleratorFallback):
            self._run(t._mutate_row_via_accelerator(req, 30.0))
        assert t._accelerator_breaker.bypass()

    def test_not_found_translates_and_raises(self):
        from google.cloud.bigtable_v2.types.bigtable import MutateRowRequest

        rpc_exc = _FakeRpcError(StatusCode.NOT_FOUND, "row not found")
        client_mock = mock.AsyncMock()
        client_mock.mutate_row.side_effect = rpc_exc
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        req = MutateRowRequest()
        with pytest.raises(core_exceptions.GoogleAPICallError):
            self._run(t._mutate_row_via_accelerator(req, 30.0))
        # NOT_FOUND is a real server result, not a fallback — breaker stays clear.
        assert not t._accelerator_breaker.bypass()

    def test_non_grpc_exception_reraises(self):
        from google.cloud.bigtable_v2.types.bigtable import MutateRowRequest

        client_mock = mock.AsyncMock()
        client_mock.mutate_row.side_effect = RuntimeError("unexpected")
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        req = MutateRowRequest()
        with pytest.raises(RuntimeError, match="unexpected"):
            self._run(t._mutate_row_via_accelerator(req, 30.0))
        assert not t._accelerator_breaker.bypass()


# ---------------------------------------------------------------------------
# _read_row_via_accelerator
# ---------------------------------------------------------------------------


class TestReadRowViaAccelerator:
    def _run(self, coro):
        return asyncio.get_event_loop().run_until_complete(coro)

    def test_raises_fallback_when_client_is_none(self):
        from google.cloud.bigtable.data.read_rows_query import ReadRowsQuery

        t = _bare_target()
        query = ReadRowsQuery(row_keys=b"key1", limit=1)

        with pytest.raises(_AcceleratorFallback):
            self._run(t._read_row_via_accelerator(query, 30.0))

    def test_returns_row_on_success(self):
        from google.protobuf import wrappers_pb2

        from google.cloud.bigtable.data.read_rows_query import ReadRowsQuery
        from google.cloud.bigtable_v2.types.bigtable import ReadRowsResponse

        async def _stream():
            yield ReadRowsResponse(
                chunks=[
                    ReadRowsResponse.CellChunk(
                        row_key=b"key1",
                        family_name=wrappers_pb2.StringValue(value="cf1"),
                        qualifier=wrappers_pb2.BytesValue(value=b"q1"),
                        timestamp_micros=1000,
                        value=b"v1",
                        commit_row=True,
                    )
                ]
            )

        client_mock = mock.AsyncMock()
        client_mock.read_rows.return_value = _stream()
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        query = ReadRowsQuery(row_keys=b"key1", limit=1)
        row = self._run(t._read_row_via_accelerator(query, 30.0))
        assert row is not None
        assert row.row_key == b"key1"
        assert row.get_cells("cf1", b"q1")[0].value == b"v1"
        client_mock.read_rows.assert_awaited_once()

    def test_returns_none_when_stream_is_empty(self):
        from google.cloud.bigtable.data.read_rows_query import ReadRowsQuery

        async def _empty_stream():
            if False:
                yield

        client_mock = mock.AsyncMock()
        client_mock.read_rows.return_value = _empty_stream()
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        query = ReadRowsQuery(row_keys=b"key1", limit=1)
        row = self._run(t._read_row_via_accelerator(query, 30.0))
        assert row is None
        client_mock.read_rows.assert_awaited_once()

    def test_unimplemented_translates_and_raises(self):
        from google.cloud.bigtable.data.read_rows_query import ReadRowsQuery

        rpc_exc = _FakeRpcError(StatusCode.UNIMPLEMENTED, "no sessions")
        client_mock = mock.AsyncMock()
        client_mock.read_rows.side_effect = rpc_exc
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        query = ReadRowsQuery(row_keys=b"key1", limit=1)
        with pytest.raises(core_exceptions.MethodNotImplemented):
            self._run(t._read_row_via_accelerator(query, 30.0))
        assert not t._accelerator_breaker.bypass()

    def test_dead_daemon_trips_breaker_and_raises_fallback(self):
        from google.cloud.bigtable.data.read_rows_query import ReadRowsQuery

        rpc_exc = _FakeRpcError(StatusCode.UNAVAILABLE, "channel dead")
        client_mock = mock.AsyncMock()
        client_mock.read_rows.side_effect = rpc_exc
        daemon = mock.Mock(is_running=False)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        query = ReadRowsQuery(row_keys=b"key1", limit=1)
        with pytest.raises(_AcceleratorFallback):
            self._run(t._read_row_via_accelerator(query, 30.0))
        assert t._accelerator_breaker.bypass()

    def test_permission_denied_translates_and_raises(self):
        from google.cloud.bigtable.data.read_rows_query import ReadRowsQuery

        rpc_exc = _FakeRpcError(StatusCode.PERMISSION_DENIED, "caller lacks permission")
        client_mock = mock.AsyncMock()
        client_mock.read_rows.side_effect = rpc_exc
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        query = ReadRowsQuery(row_keys=b"key1", limit=1)
        with pytest.raises(core_exceptions.GoogleAPICallError):
            self._run(t._read_row_via_accelerator(query, 30.0))
        assert not t._accelerator_breaker.bypass()

    def test_non_grpc_exception_reraises(self):
        from google.cloud.bigtable.data.read_rows_query import ReadRowsQuery

        client_mock = mock.AsyncMock()
        client_mock.read_rows.side_effect = RuntimeError("unexpected")
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        query = ReadRowsQuery(row_keys=b"key1", limit=1)
        with pytest.raises(RuntimeError, match="unexpected"):
            self._run(t._read_row_via_accelerator(query, 30.0))
        assert not t._accelerator_breaker.bypass()

    def test_invalid_chunk_reraises_without_fallback(self):
        from google.protobuf import wrappers_pb2

        from google.cloud.bigtable.data.exceptions import InvalidChunk
        from google.cloud.bigtable.data.read_rows_query import ReadRowsQuery
        from google.cloud.bigtable_v2.types.bigtable import ReadRowsResponse

        async def _malformed_stream():
            yield ReadRowsResponse(
                chunks=[
                    ReadRowsResponse.CellChunk(
                        row_key=b"",
                        family_name=wrappers_pb2.StringValue(value="cf1"),
                        qualifier=wrappers_pb2.BytesValue(value=b"q1"),
                        timestamp_micros=1000,
                        value=b"v1",
                        commit_row=True,
                    )
                ]
            )

        client_mock = mock.AsyncMock()
        client_mock.read_rows.return_value = _malformed_stream()
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        query = ReadRowsQuery(row_keys=b"", limit=1)
        with pytest.raises(InvalidChunk):
            self._run(t._read_row_via_accelerator(query, 30.0))
        assert not t._accelerator_breaker.bypass()

    def test_does_not_leak_metric_into_contextvar_on_error_or_fallback(self):
        from google.cloud.bigtable.data._metrics import ActiveOperationMetric
        from google.cloud.bigtable.data.read_rows_query import ReadRowsQuery

        ActiveOperationMetric._active_operation_context.set(None)  # type: ignore[arg-type]
        assert ActiveOperationMetric.from_context() is None

        client_mock = mock.AsyncMock()
        client_mock.read_rows.side_effect = _FakeRpcError(
            StatusCode.DEADLINE_EXCEEDED, "timed out"
        )
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        query = ReadRowsQuery(row_keys=b"key1", limit=1)
        with pytest.raises(core_exceptions.DeadlineExceeded):
            self._run(t._read_row_via_accelerator(query, 30.0))
        assert ActiveOperationMetric.from_context() is None

        daemon.is_running = False
        client_mock.read_rows.side_effect = _FakeRpcError(
            StatusCode.UNAVAILABLE, "channel dead"
        )
        with pytest.raises(_AcceleratorFallback):
            self._run(t._read_row_via_accelerator(query, 30.0))
        assert ActiveOperationMetric.from_context() is None

    def test_preserves_outer_operation_metric_in_contextvar(self):
        from google.protobuf import wrappers_pb2

        from google.cloud.bigtable.data._metrics import (
            ActiveOperationMetric,
            OperationState,
            OperationType,
        )
        from google.cloud.bigtable.data.read_rows_query import ReadRowsQuery
        from google.cloud.bigtable_v2.types.bigtable import ReadRowsResponse

        outer_op = ActiveOperationMetric(OperationType.READ_ROWS, is_streaming=True)
        outer_op.start_attempt()
        assert ActiveOperationMetric.from_context() is outer_op

        async def _stream():
            yield ReadRowsResponse(
                chunks=[
                    ReadRowsResponse.CellChunk(
                        row_key=b"key1",
                        family_name=wrappers_pb2.StringValue(value="cf1"),
                        qualifier=wrappers_pb2.BytesValue(value=b"q1"),
                        timestamp_micros=1000,
                        value=b"v1",
                        commit_row=True,
                    )
                ]
            )

        client_mock = mock.AsyncMock()
        client_mock.read_rows.return_value = _stream()
        daemon = mock.Mock(is_running=True)
        t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

        query = ReadRowsQuery(row_keys=b"key1", limit=1)
        row = self._run(t._read_row_via_accelerator(query, 30.0))
        assert row is not None
        assert ActiveOperationMetric.from_context() is outer_op
        assert outer_op.state == OperationState.ACTIVE_ATTEMPT

        client_mock.read_rows.side_effect = _FakeRpcError(
            StatusCode.DEADLINE_EXCEEDED, "timed out"
        )
        with pytest.raises(core_exceptions.DeadlineExceeded):
            self._run(t._read_row_via_accelerator(query, 30.0))
        assert ActiveOperationMetric.from_context() is outer_op
        assert outer_op.state == OperationState.ACTIVE_ATTEMPT

        outer_op.end_with_success()


# ---------------------------------------------------------------------------
# read_row: accelerator dispatch and fallback to native
# ---------------------------------------------------------------------------


class TestReadRowAcceleratorDispatch:
    """Test read_row() routing without spinning up a real client.

    We patch _use_accelerator and _read_row_via_accelerator so these tests are
    decoupled from gRPC and the row-merging machinery.
    """

    def _run(self, coro):
        return asyncio.get_event_loop().run_until_complete(coro)

    def test_routes_to_accelerator_when_enabled(self):
        from google.cloud.bigtable.data.row import Row

        t = _bare_target()
        expected_row = Row(b"key1", cells={})

        async def fake_accel(query, op_timeout):
            return expected_row

        with (
            mock.patch.object(t, "_use_accelerator", return_value=True),
            mock.patch.object(
                t, "_read_row_via_accelerator", side_effect=fake_accel
            ) as accel_mock,
        ):
            result = self._run(t.read_row(b"key1"))

        assert result == expected_row
        accel_mock.assert_called_once()

    def test_falls_back_to_native_on_accelerator_fallback(self):
        from google.cloud.bigtable.data.row import Row

        t = _bare_target()
        expected_row = Row(b"key1", cells={})

        async def fake_accel_fallback(query, op_timeout):
            raise _AcceleratorFallback()

        async def _row_gen():
            yield expected_row

        # start_operation must return the async generator directly (not a coroutine).
        native_row_merger = mock.Mock()
        native_row_merger.start_operation.return_value = _row_gen()

        with (
            mock.patch.object(t, "_use_accelerator", return_value=True),
            mock.patch.object(
                t, "_read_row_via_accelerator", side_effect=fake_accel_fallback
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.CrossSync._ReadRowsOperation",
                return_value=native_row_merger,
            ),
        ):
            result = self._run(t.read_row(b"key1"))

        assert result == expected_row

    def test_fallback_subtracts_elapsed_time_and_clamps_attempt_timeout(self):
        from google.cloud.bigtable.data.row import Row

        t = _bare_target()
        expected_row = Row(b"key1", cells={})
        fake_clock = mock.Mock(monotonic=mock.Mock(return_value=100.0))

        async def fake_accel_fallback(query, op_timeout):
            fake_clock.monotonic.return_value = 107.0
            raise _AcceleratorFallback()

        async def _row_gen():
            yield expected_row

        native_row_merger = mock.Mock()
        native_row_merger.start_operation.return_value = _row_gen()

        with (
            mock.patch.object(t, "_use_accelerator", return_value=True),
            mock.patch.object(
                t, "_read_row_via_accelerator", side_effect=fake_accel_fallback
            ),
            mock.patch("google.cloud.bigtable.data._async.client.time", fake_clock),
            mock.patch(
                "google.cloud.bigtable.data._async.client.CrossSync._ReadRowsOperation",
                return_value=native_row_merger,
            ) as op_mock,
        ):
            result = self._run(
                t.read_row(b"key1", operation_timeout=10.0, attempt_timeout=5.0)
            )

        assert result == expected_row
        op_mock.assert_called_once()
        _, kwargs = op_mock.call_args
        assert kwargs["operation_timeout"] == pytest.approx(3.0)
        assert kwargs["attempt_timeout"] == pytest.approx(3.0)

    def test_fallback_raises_deadline_exceeded_when_budget_exhausted(self):
        t = _bare_target()
        fake_clock = mock.Mock(monotonic=mock.Mock(return_value=100.0))

        async def fake_accel_fallback(query, op_timeout):
            fake_clock.monotonic.return_value = 110.0
            raise _AcceleratorFallback()

        with (
            mock.patch.object(t, "_use_accelerator", return_value=True),
            mock.patch.object(
                t, "_read_row_via_accelerator", side_effect=fake_accel_fallback
            ),
            mock.patch("google.cloud.bigtable.data._async.client.time", fake_clock),
            mock.patch(
                "google.cloud.bigtable.data._async.client.CrossSync._ReadRowsOperation"
            ) as op_mock,
        ):
            with pytest.raises(core_exceptions.DeadlineExceeded) as exc_info:
                self._run(
                    t.read_row(b"key1", operation_timeout=10.0, attempt_timeout=5.0)
                )
            assert exc_info.value.__cause__ is None
            assert exc_info.value.__suppress_context__ is True
            op_mock.assert_not_called()

    def test_uses_native_directly_when_accelerator_disabled(self):
        from google.cloud.bigtable.data.row import Row

        t = (
            _bare_target()
        )  # _accelerator_client is None → _use_accelerator returns False
        expected_row = Row(b"key1", cells={})

        async def _row_gen():
            yield expected_row

        native_row_merger = mock.Mock()
        native_row_merger.start_operation.return_value = _row_gen()

        with (
            mock.patch.object(t, "_use_accelerator", return_value=False),
            mock.patch(
                "google.cloud.bigtable.data._async.client.CrossSync._ReadRowsOperation",
                return_value=native_row_merger,
            ),
        ):
            result = self._run(t.read_row(b"key1"))

        assert result == expected_row

    def test_raises_value_error_for_none_key(self):
        t = _bare_target()
        with pytest.raises(ValueError, match="row_key must be string or bytes"):
            self._run(t.read_row(None))

    def test_returns_none_for_missing_row(self):
        t = _bare_target()

        async def _empty_gen():
            return
            yield  # make it a proper async generator

        native_row_merger = mock.Mock()
        native_row_merger.start_operation.return_value = _empty_gen()

        with (
            mock.patch.object(t, "_use_accelerator", return_value=False),
            mock.patch(
                "google.cloud.bigtable.data._async.client.CrossSync._ReadRowsOperation",
                return_value=native_row_merger,
            ),
        ):
            result = self._run(t.read_row(b"missing"))

        assert result is None


# ---------------------------------------------------------------------------
# mutate_row: accelerator dispatch and fallback to native
# ---------------------------------------------------------------------------


class TestMutateRowAcceleratorDispatch:
    def _run(self, coro):
        return asyncio.get_event_loop().run_until_complete(coro)

    def test_routes_to_accelerator_when_enabled(self):
        from google.cloud.bigtable.data.mutations import SetCell
        from google.cloud.bigtable_v2.types.bigtable import MutateRowResponse

        t = _bare_target()
        resp = MutateRowResponse()

        async def fake_accel(request, op_timeout):
            return resp

        mutations = [SetCell("cf", "col", b"val", timestamp_micros=1000)]

        with (
            mock.patch.object(t, "_use_accelerator", return_value=True),
            mock.patch.object(
                t, "_mutate_row_via_accelerator", side_effect=fake_accel
            ) as accel_mock,
        ):
            result = self._run(t.mutate_row(b"key1", mutations))

        assert result == resp
        accel_mock.assert_called_once()

    def test_falls_back_to_native_on_accelerator_fallback(self):
        from google.cloud.bigtable.data.mutations import SetCell
        from google.cloud.bigtable_v2.types.bigtable import MutateRowResponse

        t = _bare_target()
        native_resp = MutateRowResponse()

        async def fake_accel_fallback(request, op_timeout):
            raise _AcceleratorFallback()

        async def fake_native_mutate(*args, **kwargs):
            return native_resp

        mutations = [SetCell("cf", "col", b"val", timestamp_micros=1000)]

        with (
            mock.patch.object(t, "_use_accelerator", return_value=True),
            mock.patch.object(
                t, "_mutate_row_via_accelerator", side_effect=fake_accel_fallback
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.tracked_retry",
                side_effect=fake_native_mutate,
            ),
        ):
            result = self._run(t.mutate_row(b"key1", mutations))

        assert result == native_resp

    def test_fallback_subtracts_elapsed_time_and_clamps_attempt_timeout(self):
        from google.cloud.bigtable.data.mutations import SetCell
        from google.cloud.bigtable_v2.types.bigtable import MutateRowResponse

        t = _bare_target()
        native_resp = MutateRowResponse()
        fake_clock = mock.Mock(monotonic=mock.Mock(return_value=100.0))

        async def fake_accel_fallback(request, op_timeout):
            fake_clock.monotonic.return_value = 107.0
            raise _AcceleratorFallback()

        async def fake_native_mutate(*args, **kwargs):
            return native_resp

        mutations = [SetCell("cf", "col", b"val", timestamp_micros=1000)]

        with (
            mock.patch.object(t, "_use_accelerator", return_value=True),
            mock.patch.object(
                t, "_mutate_row_via_accelerator", side_effect=fake_accel_fallback
            ),
            mock.patch("google.cloud.bigtable.data._async.client.time", fake_clock),
            mock.patch(
                "google.cloud.bigtable.data._async.client.tracked_retry",
                side_effect=fake_native_mutate,
            ) as retry_mock,
        ):
            result = self._run(
                t.mutate_row(
                    b"key1", mutations, operation_timeout=10.0, attempt_timeout=5.0
                )
            )

        assert result == native_resp
        retry_mock.assert_called_once()
        _, kwargs = retry_mock.call_args
        assert kwargs["timeout"] == pytest.approx(3.0)
        assert kwargs["target"].keywords["timeout"] == pytest.approx(3.0)

    def test_fallback_raises_deadline_exceeded_when_budget_exhausted(self):
        from google.cloud.bigtable.data.mutations import SetCell

        t = _bare_target()
        fake_clock = mock.Mock(monotonic=mock.Mock(return_value=100.0))

        async def fake_accel_fallback(request, op_timeout):
            fake_clock.monotonic.return_value = 110.0
            raise _AcceleratorFallback()

        mutations = [SetCell("cf", "col", b"val", timestamp_micros=1000)]

        with (
            mock.patch.object(t, "_use_accelerator", return_value=True),
            mock.patch.object(
                t, "_mutate_row_via_accelerator", side_effect=fake_accel_fallback
            ),
            mock.patch("google.cloud.bigtable.data._async.client.time", fake_clock),
            mock.patch(
                "google.cloud.bigtable.data._async.client.tracked_retry"
            ) as retry_mock,
        ):
            with pytest.raises(core_exceptions.DeadlineExceeded) as exc_info:
                self._run(
                    t.mutate_row(
                        b"key1", mutations, operation_timeout=10.0, attempt_timeout=5.0
                    )
                )
            assert exc_info.value.__cause__ is None
            assert exc_info.value.__suppress_context__ is True
            retry_mock.assert_not_called()

    def test_uses_native_directly_when_accelerator_disabled(self):
        from google.cloud.bigtable.data.mutations import SetCell
        from google.cloud.bigtable_v2.types.bigtable import MutateRowResponse

        t = _bare_target()
        native_resp = MutateRowResponse()
        mutations = [SetCell("cf", "col", b"val", timestamp_micros=1000)]

        async def fake_native_mutate(*args, **kwargs):
            return native_resp

        with (
            mock.patch.object(t, "_use_accelerator", return_value=False),
            mock.patch(
                "google.cloud.bigtable.data._async.client.tracked_retry",
                side_effect=fake_native_mutate,
            ),
        ):
            result = self._run(t.mutate_row(b"key1", mutations))

        assert result == native_resp

    def test_raises_value_error_for_empty_mutations(self):
        t = _bare_target()
        with pytest.raises(ValueError, match="No mutations provided"):
            self._run(t.mutate_row(b"key1", []))

    def test_non_idempotent_mutate_row_routes_to_accelerator(self):
        from google.cloud.bigtable.data.mutations import AddToCell, SetCell
        from google.cloud.bigtable_v2.types.bigtable import MutateRowResponse

        resp = MutateRowResponse()
        for mut in (
            SetCell("cf", "col", b"val", timestamp_micros=-1),
            AddToCell("cf", "col", 1, timestamp_micros=1000),
        ):
            client_mock = mock.AsyncMock()
            client_mock.mutate_row.return_value = resp
            daemon = mock.Mock(is_running=True)
            t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

            result = self._run(t.mutate_row(b"key1", [mut]))
            assert result == resp
            client_mock.mutate_row.assert_awaited_once()

    def test_non_idempotent_midflight_daemon_death_raises_without_fallback(self):
        from google.cloud.bigtable.data.mutations import AddToCell, SetCell

        for mut in (
            SetCell("cf", "col", b"val", timestamp_micros=-1),
            AddToCell("cf", "col", 1, timestamp_micros=1000),
        ):
            daemon = mock.NonCallableMock()
            is_running_prop = mock.PropertyMock(return_value=True)
            type(daemon).is_running = is_running_prop

            async def crash_midflight(*args, **kwargs):
                is_running_prop.return_value = False
                raise _FakeRpcError(StatusCode.UNAVAILABLE, "socket closed")

            client_mock = mock.AsyncMock()
            client_mock.mutate_row.side_effect = crash_midflight
            t = _bare_target(accel_client=client_mock, accel_daemon=daemon)

            with mock.patch(
                "google.cloud.bigtable.data._async.client.tracked_retry"
            ) as native_mock:
                with pytest.raises(core_exceptions.ServiceUnavailable):
                    self._run(t.mutate_row(b"key1", [mut]))
                native_mock.assert_not_called()

            assert t._accelerator_breaker.is_tripped
            assert is_running_prop.call_count == 1


# ---------------------------------------------------------------------------
# _start_accelerator: startup lifecycle
# ---------------------------------------------------------------------------


class TestStartAccelerator:
    """Tests for _start_accelerator() — the method on the client that spawns
    the daemon and wires up the AcceleratorClient. These use mocks to avoid
    real subprocesses."""

    def test_success_sets_daemon_and_client(self):
        from google.cloud.bigtable.data._accelerator._daemon import AcceleratorDaemon

        t = _bare_target()
        c = t.client
        c._accelerator_daemon = None
        c._accelerator_client = None

        fake_daemon = mock.Mock(spec=AcceleratorDaemon)
        fake_daemon.uds_path = "/tmp/fake-sock"
        fake_daemon.auth_secret = "secret-token"
        fake_client = mock.Mock()

        with (
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorDaemon",
                return_value=fake_daemon,
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorClientType",
                return_value=fake_client,
            ),
            mock.patch.object(c, "_verify_daemon_identity"),
        ):
            c._start_accelerator()

        fake_daemon.start.assert_called_once()
        assert c._accelerator_daemon is fake_daemon
        assert c._accelerator_client is fake_client
        assert t._accelerator_daemon is fake_daemon
        assert t._accelerator_client is fake_client

    def test_daemon_start_failure_calls_close_and_reraises(self):
        from google.cloud.bigtable.data._accelerator._daemon import AcceleratorDaemon

        t = _bare_target()
        c = t.client
        c._accelerator_daemon = None
        c._accelerator_client = None

        fake_daemon = mock.Mock(spec=AcceleratorDaemon)
        fake_daemon.start.side_effect = RuntimeError("binary missing")

        with (
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorDaemon",
                return_value=fake_daemon,
            ),
            pytest.raises(RuntimeError, match="binary missing"),
        ):
            c._start_accelerator()

        fake_daemon.close.assert_called_once()
        assert c._accelerator_daemon is None
        assert c._accelerator_client is None

    def test_identity_verify_failure_closes_daemon_and_propagates(self):
        """Identity mismatches propagate from _start_accelerator so
        _maybe_start_accelerator can decide whether to warn (auto) or raise
        (explicit). The daemon is closed before the error surfaces.
        """
        from google.cloud.bigtable.data._accelerator._daemon import AcceleratorDaemon

        t = _bare_target()
        c = t.client
        c._accelerator_daemon = None
        c._accelerator_client = None

        fake_daemon = mock.Mock(spec=AcceleratorDaemon)
        fake_daemon.uds_path = "/tmp/fake-sock"
        fake_daemon.auth_secret = "secret-token"

        with (
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorDaemon",
                return_value=fake_daemon,
            ),
            mock.patch.object(
                c,
                "_verify_daemon_identity",
                side_effect=_AcceleratorIdentityError("mismatch"),
            ),
            pytest.raises(_AcceleratorIdentityError, match="mismatch"),
        ):
            c._start_accelerator()

        fake_daemon.close.assert_called_once()

    @pytest.mark.parametrize(
        "principal,cred_type,expected_msg",
        [
            (None, "authorized_user", "principal is unknown on this client side"),
            (
                "svc@p.iam.gserviceaccount.com",
                None,
                "credential type is unknown on this client side",
            ),
        ],
    )
    def test_unknown_local_identity_skips_daemon_spawn(
        self, principal, cred_type, expected_msg
    ):
        from google.cloud.bigtable.data._accelerator._daemon import AcceleratorDaemon

        t = _bare_target()
        c = t.client
        c._cached_principal = principal
        c._cached_cred_type = cred_type
        c._accelerator_daemon = None
        c._accelerator_client = None

        fake_daemon = mock.Mock(spec=AcceleratorDaemon)

        with (
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorDaemon",
                return_value=fake_daemon,
            ),
            pytest.raises(_AcceleratorIdentityError, match=expected_msg),
        ):
            c._start_accelerator()

        fake_daemon.start.assert_not_called()
        fake_daemon.close.assert_not_called()
        assert c._accelerator_daemon is None
        assert c._accelerator_client is None

    def test_missing_binary_fails_before_resolving_principal(self):
        t = _bare_target()
        c = t.client
        resolve_spy = mock.Mock(return_value="svc@p.iam.gserviceaccount.com")
        c._resolve_principal = resolve_spy

        with (
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorDaemon",
                side_effect=FileNotFoundError("no bundled binary"),
            ),
            pytest.raises(FileNotFoundError, match="no bundled binary"),
        ):
            c._start_accelerator()

        resolve_spy.assert_not_called()

    def test_passes_project_flag(self):
        from google.cloud.bigtable.data._accelerator._daemon import AcceleratorDaemon

        t = _bare_target()
        c = t.client
        c.project = "my-project"
        c._accelerator_flags = ["--scopes", "scope-a"]
        c._accelerator_env = {"GOOGLE_APPLICATION_CREDENTIALS": "/path/to/creds.json"}
        c._accelerator_daemon = None
        c._accelerator_client = None

        fake_daemon = mock.Mock(spec=AcceleratorDaemon)
        fake_daemon.uds_path = "/tmp/fake-sock"
        captured = {}

        def capture_daemon(cli_flags=(), **kwargs):
            captured["cli_flags"] = list(cli_flags)
            captured["extra_env"] = kwargs.get("extra_env", {})
            return fake_daemon

        with (
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorDaemon",
                side_effect=capture_daemon,
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorClientType",
            ),
            mock.patch.object(c, "_verify_daemon_identity"),
        ):
            c._start_accelerator()

        flags = captured["cli_flags"]
        assert "--project" in flags
        assert flags[flags.index("--project") + 1] == "my-project"
        assert "--scopes" in flags
        assert "--instance" not in flags
        assert "--app-profile" not in flags
        assert captured["extra_env"] == {
            "GOOGLE_APPLICATION_CREDENTIALS": "/path/to/creds.json"
        }

    def test_health_monitor_base_exception_closes_daemon(self):
        from google.cloud.bigtable.data._accelerator._daemon import AcceleratorDaemon

        t = _bare_target()
        c = t.client
        c._accelerator_daemon = None
        c._accelerator_client = None
        c._accelerator_health = None

        fake_daemon = mock.Mock(spec=AcceleratorDaemon)
        fake_daemon.uds_path = "/tmp/fake-sock"
        fake_daemon.auth_secret = "secret-token"
        fake_client = mock.Mock()

        with (
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorDaemon",
                return_value=fake_daemon,
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorClientType",
                return_value=fake_client,
            ),
            mock.patch.object(c, "_verify_daemon_identity"),
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorHealthMonitorType",
                side_effect=KeyboardInterrupt,
            ),
            pytest.raises(KeyboardInterrupt),
        ):
            c._start_accelerator()

        fake_daemon.close.assert_called_once()
        assert c._accelerator_daemon is None
        assert c._accelerator_client is None
        assert c._accelerator_health is None


# ---------------------------------------------------------------------------
# Client-level daemon sharing across Table / AuthorizedView / MaterializedView
# ---------------------------------------------------------------------------


class TestSharedAcceleratorPerClient:
    """Verify that a client initializes at most one ``AcceleratorDaemon`` and
    that all ``Table`` / ``AuthorizedView`` / ``MaterializedView`` instances
    created from that client share its daemon, UDS client, health monitor, and
    ``AcceleratorBreaker`` until the client itself is closed.
    """

    def _run(self, coro):
        return asyncio.get_event_loop().run_until_complete(coro)

    @staticmethod
    def _make_shared_fake_client(is_async: bool):
        from google.cloud.bigtable.data._async import client as async_mod
        from google.cloud.bigtable.data._metrics import (
            BigtableClientSideMetricsController,
        )
        from google.cloud.bigtable.data._sync_autogen import client as sync_mod

        cls = (
            async_mod.BigtableDataClientAsync
            if is_async
            else sync_mod.BigtableDataClient
        )
        c = object.__new__(cls)
        gapic = mock.Mock()
        gapic.instance_path.side_effect = lambda p, i: f"projects/{p}/instances/{i}"
        gapic.table_path.side_effect = (
            lambda p, i, t: f"projects/{p}/instances/{i}/tables/{t}"
        )
        gapic.authorized_view_path.side_effect = (
            lambda p,
            i,
            t,
            v: f"projects/{p}/instances/{i}/tables/{t}/authorizedViews/{v}"
        )
        gapic.materialized_view_path.side_effect = (
            lambda p, i, mv: f"projects/{p}/instances/{i}/materializedViews/{mv}"
        )
        c.project = "test-project"
        c._emulator_host = None
        c._accelerator_blocked_reason = None
        c._accelerator_flags = []
        c._accelerator_env = {}
        c._accelerator_scopes = ["https://www.googleapis.com/auth/bigtable.data"]
        c._use_accelerator = True
        c._accelerator_daemon = None
        c._accelerator_client = None
        c._accelerator_health = None
        c._accelerator_breaker = AcceleratorBreaker()
        c._is_closed = mock.Mock()
        c._is_closed.is_set.return_value = False
        c._metrics = BigtableClientSideMetricsController(handlers=[])
        c._gapic_client = gapic
        c._executor = None if is_async else mock.Mock()
        c._channel_refresh_task = None
        c._active_instances = set()
        c._instance_owners = {}
        c._register_instance = mock.AsyncMock() if is_async else mock.Mock()
        c._remove_instance_registration = mock.Mock()
        c._resolve_principal = lambda: "svc@test-project.iam.gserviceaccount.com"
        c._resolve_credential_type = lambda: "service_account"
        c.transport = mock.AsyncMock() if is_async else mock.Mock()
        return c

    @staticmethod
    def _make_daemon_factory():
        from google.cloud.bigtable.data._accelerator._daemon import AcceleratorDaemon

        daemons = []

        def _factory(cli_flags=(), **kwargs):
            d = mock.Mock(spec=AcceleratorDaemon)
            idx = len(daemons) + 1
            d.pid = 1000 + idx
            d.uds_path = f"/tmp/fake-sock-{idx}"
            d.auth_secret = f"secret-{idx}"
            d.is_running = True
            d._cli_flags = list(cli_flags)
            d.read_identity.return_value = {
                "principal": "svc@test-project.iam.gserviceaccount.com",
                "type": "service_account",
                "scopes": ["https://www.googleapis.com/auth/bigtable.data"],
            }
            daemons.append(d)
            return d

        return daemons, _factory

    def test_sync_client_shares_single_daemon_across_all_targets(self):
        from google.cloud.bigtable.data._sync_autogen import client as sync_mod

        fake_client = self._make_shared_fake_client(is_async=False)
        daemons, daemon_factory = self._make_daemon_factory()
        clients = []
        monitors = []

        def client_factory(uds_path, secret):
            c = mock.Mock(uds_path=uds_path)
            clients.append(c)
            return c

        def monitor_factory(accel_client, breaker):
            m = mock.Mock()
            m._closed = mock.Mock()
            m._closed.is_set.return_value = False
            monitors.append(m)
            return m

        with (
            mock.patch.object(
                sync_mod, "AcceleratorDaemon", side_effect=daemon_factory
            ),
            mock.patch.object(
                sync_mod, "AcceleratorClientType", side_effect=client_factory
            ),
            mock.patch.object(
                sync_mod, "AcceleratorHealthMonitorType", side_effect=monitor_factory
            ),
        ):
            fake_client._maybe_start_accelerator(explicit=True)
            t1 = sync_mod.Table(
                fake_client, "instance-a", "table-1", app_profile_id="prof-1"
            )
            t2 = sync_mod.Table(
                fake_client, "instance-a", "table-2", app_profile_id="prof-2"
            )
            t3 = sync_mod.Table(fake_client, "instance-b", "table-1")
            v1 = sync_mod.AuthorizedView(
                fake_client,
                "instance-a",
                "table-1",
                "view-1",
                app_profile_id="prof-1",
            )
            mv1 = sync_mod.MaterializedView(
                fake_client, "instance-a", "mat-view-1", app_profile_id="prof-1"
            )

        assert len(daemons) == 1
        assert len(clients) == 1
        assert len(monitors) == 1
        shared_daemon = daemons[0]
        shared_client = clients[0]
        shared_monitor = monitors[0]
        shared_daemon.start.assert_called_once()
        shared_monitor.start.assert_called_once()

        for target in (t1, t2, t3, v1, mv1):
            assert target._accelerator_daemon is shared_daemon
            assert target._accelerator_client is shared_client
            assert target._accelerator_health is shared_monitor
            assert target._accelerator_breaker is fake_client._accelerator_breaker
            assert target._use_accelerator("read_row") is True

        # Closing individual targets does NOT tear down the client's daemon or
        # trip the client-level breaker.
        for target in (t1, t2, v1, mv1):
            target.close()

        assert t3._accelerator_breaker.is_tripped is False
        assert t3._use_accelerator("read_row") is True
        shared_daemon.close.assert_not_called()
        shared_client.close.assert_not_called()
        shared_monitor.close.assert_not_called()

        # Closing the client trips the breaker and tears down the daemon.
        fake_client.close()
        assert fake_client._accelerator_breaker.is_tripped is True
        assert t3._use_accelerator("read_row") is False
        shared_monitor.close.assert_called_once()
        shared_client.close.assert_called_once()
        shared_daemon.close.assert_called_once()

    def test_async_client_shares_single_daemon_across_all_targets(self):
        from google.cloud.bigtable.data._async import client as async_mod

        async def _coro():
            fake_client = self._make_shared_fake_client(is_async=True)
            daemons, daemon_factory = self._make_daemon_factory()

            def client_factory(uds_path, secret):
                c = mock.AsyncMock()
                c.uds_path = uds_path
                return c

            def monitor_factory(accel_client, breaker):
                m = mock.AsyncMock()
                m.start = mock.Mock()
                m.request_stop = mock.Mock()
                m._closed = mock.Mock()
                m._closed.is_set.return_value = False
                return m

            with (
                mock.patch.object(
                    async_mod, "AcceleratorDaemon", side_effect=daemon_factory
                ),
                mock.patch.object(
                    async_mod, "AcceleratorClientType", side_effect=client_factory
                ),
                mock.patch.object(
                    async_mod,
                    "AcceleratorHealthMonitorType",
                    side_effect=monitor_factory,
                ),
            ):
                fake_client._maybe_start_accelerator(explicit=True)
                t1 = async_mod.TableAsync(fake_client, "instance-a", "table-1")
                t2 = async_mod.TableAsync(
                    fake_client, "instance-a", "table-2", app_profile_id="prof-2"
                )
                v1 = async_mod.AuthorizedViewAsync(
                    fake_client, "instance-a", "table-1", "view-1"
                )
                mv1 = async_mod.MaterializedViewAsync(
                    fake_client, "instance-b", "mat-view-1"
                )

            assert len(daemons) == 1
            shared_daemon = daemons[0]
            for target in (t1, t2, v1, mv1):
                assert target._accelerator_daemon is shared_daemon
                assert target._accelerator_client is fake_client._accelerator_client
                assert target._accelerator_breaker is fake_client._accelerator_breaker

            # Closing targets leaves the client's daemon running.
            for target in (t1, t2, v1, mv1):
                await target.close()
            shared_daemon.close.assert_not_called()

            # Closing the client tears down the daemon once.
            await fake_client.close()
            shared_daemon.close.assert_called_once()

        self._run(_coro())

    def test_async_client_close_cancelled_at_health_monitor_still_closes_all_resources(
        self,
    ):
        """Regression test for b/578435865: asyncio.CancelledError during
        await _accelerator_health.close() must still close _accelerator_client,
        _accelerator_daemon, _channel_refresh_task, transport, and _metrics."""
        fake_client = self._make_shared_fake_client(is_async=True)
        daemon = mock.Mock()
        accel_client = mock.AsyncMock()
        health = mock.AsyncMock()
        health.close.side_effect = asyncio.CancelledError()
        refresh_task = mock.Mock()

        fake_client._accelerator_daemon = daemon
        fake_client._accelerator_client = accel_client
        fake_client._accelerator_health = health
        fake_client._channel_refresh_task = refresh_task

        with mock.patch(
            "google.cloud.bigtable.data._async.client.CrossSync.wait",
            new=mock.AsyncMock(),
        ):
            with pytest.raises(asyncio.CancelledError):
                self._run(fake_client.close())

        health.close.assert_awaited_once()
        accel_client.close.assert_awaited_once()
        daemon.close.assert_called_once()
        refresh_task.cancel.assert_called_once()
        fake_client.transport.close.assert_awaited_once()
        fake_client._metrics.close.assert_called_once()
        assert fake_client._accelerator_health is None
        assert fake_client._accelerator_client is None
        assert fake_client._accelerator_daemon is None
        assert fake_client._channel_refresh_task is None

    def test_async_client_close_cancelled_at_accel_client_still_closes_all_resources(
        self,
    ):
        """Regression test for b/578435865: asyncio.CancelledError during
        await _accelerator_client.close() must still close _accelerator_daemon,
        _channel_refresh_task, transport, and _metrics."""
        fake_client = self._make_shared_fake_client(is_async=True)
        daemon = mock.Mock()
        accel_client = mock.AsyncMock()
        accel_client.close.side_effect = asyncio.CancelledError()
        health = mock.AsyncMock()
        refresh_task = mock.Mock()

        fake_client._accelerator_daemon = daemon
        fake_client._accelerator_client = accel_client
        fake_client._accelerator_health = health
        fake_client._channel_refresh_task = refresh_task

        with mock.patch(
            "google.cloud.bigtable.data._async.client.CrossSync.wait",
            new=mock.AsyncMock(),
        ):
            with pytest.raises(asyncio.CancelledError):
                self._run(fake_client.close())

        health.close.assert_awaited_once()
        accel_client.close.assert_awaited_once()
        daemon.close.assert_called_once()
        refresh_task.cancel.assert_called_once()
        fake_client.transport.close.assert_awaited_once()
        fake_client._metrics.close.assert_called_once()
        assert fake_client._accelerator_health is None
        assert fake_client._accelerator_client is None
        assert fake_client._accelerator_daemon is None
        assert fake_client._channel_refresh_task is None

    def test_in_flight_read_row_does_not_fall_back_when_client_closing(self):
        """Regression test for b/578436292: an in-flight read_row interrupted by
        concurrent client.close() must not fall back to the native GAPIC client."""
        from google.api_core.exceptions import Cancelled

        dead_daemon = mock.Mock()
        dead_daemon.is_running = False
        accel_client = mock.Mock()
        t = _bare_target(accel_client=accel_client, accel_daemon=dead_daemon)

        def fail_and_close(*args, **kwargs):
            t.client._is_closed.is_set.return_value = True
            raise _FakeRpcError(grpc.StatusCode.CANCELLED, "channel closed")

        accel_client.read_rows.side_effect = fail_and_close

        with pytest.raises(Cancelled):
            self._run(t.read_row(b"row-1"))
        t.client._gapic_client.read_rows.assert_not_called()

    def test_in_flight_mutate_row_does_not_fall_back_when_client_closing(self):
        """Regression test for b/578436292: an in-flight idempotent mutate_row
        interrupted by concurrent client.close() must not fall back to native."""
        from google.api_core.exceptions import Cancelled
        from google.cloud.bigtable.data.mutations import SetCell

        dead_daemon = mock.Mock()
        dead_daemon.is_running = False
        accel_client = mock.Mock()
        t = _bare_target(accel_client=accel_client, accel_daemon=dead_daemon)

        async def fail_and_close(*args, **kwargs):
            t.client._is_closed.is_set.return_value = True
            raise _FakeRpcError(grpc.StatusCode.CANCELLED, "channel closed")

        accel_client.mutate_row = fail_and_close

        with pytest.raises(Cancelled):
            self._run(t.mutate_row(b"row-1", SetCell("cf", b"q", b"v", timestamp_micros=1000)))
        t.client._gapic_client.mutate_row.assert_not_called()

    def test_pre_rpc_client_none_does_not_fall_back_when_client_closed(self):
        """Regression test for b/578436292: if close() clears _accelerator_client
        between _use_accelerator() and _read_row_via_accelerator() /
        _mutate_row_via_accelerator(), raise Cancelled instead of falling back."""
        from google.api_core.exceptions import Cancelled
        from google.cloud.bigtable.data.mutations import SetCell

        t = _bare_target(accel_client=None)
        t.client._is_closed.is_set.return_value = True

        with mock.patch.object(t, "_use_accelerator", return_value=True):
            with pytest.raises(Cancelled, match="Client is closed"):
                self._run(t.read_row(b"k"))
            with pytest.raises(Cancelled, match="Client is closed"):
                self._run(t.mutate_row(b"k", SetCell("cf", b"q", b"v", timestamp_micros=1000)))
        t.client._gapic_client.read_rows.assert_not_called()
        t.client._gapic_client.mutate_row.assert_not_called()

    def test_gc_of_unclosed_client_stops_health_and_closes_daemon(self):
        """Regression test for b/578436338: garbage collecting an unclosed client
        must stop the health monitor and close the accelerator daemon via
        weakref.finalize in LIFO order."""
        import gc

        events = []
        fake_daemon = mock.Mock()
        fake_daemon.uds_path = "/tmp/fake.sock"
        fake_daemon.auth_secret = "secret"
        fake_daemon.close.side_effect = lambda: events.append("daemon.close")
        fake_health = mock.Mock()
        fake_health.request_stop.side_effect = lambda: events.append(
            "health.request_stop"
        )

        c = object.__new__(BigtableDataClientAsync)
        c.project = "p"
        c._accelerator_flags = []
        c._accelerator_env = {}
        c._cached_principal = "svc@p.iam.gserviceaccount.com"
        c._cached_cred_type = "service_account"
        c._accelerator_daemon = None
        c._accelerator_client = None
        c._accelerator_health = None
        c._accelerator_breaker = AcceleratorBreaker()

        with (
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorDaemon",
                return_value=fake_daemon,
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorClientType",
                return_value=mock.Mock(),
            ),
            mock.patch(
                "google.cloud.bigtable.data._async.client.AcceleratorHealthMonitorType",
                return_value=fake_health,
            ),
            mock.patch.object(c, "_verify_daemon_identity"),
        ):
            c._start_accelerator()

        del c
        gc.collect()
        assert events == ["health.request_stop", "daemon.close"]


# ---------------------------------------------------------------------------
# Event loop fixture so run_until_complete works
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _event_loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        yield loop
    finally:
        loop.close()
        asyncio.set_event_loop(None)
