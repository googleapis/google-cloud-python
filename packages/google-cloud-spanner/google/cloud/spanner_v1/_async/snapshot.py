# Copyright 2016 Google LLC All rights reserved.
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

"""Model a set of read-only queries to a database as a snapshot."""

__CROSS_SYNC_OUTPUT__ = "google.cloud.spanner_v1.snapshot"
import functools
from typing import Any, List, Optional, Tuple, Union

from google.api_core import gapic_v1
from google.api_core.exceptions import (
    Aborted,
    InternalServerError,
    InvalidArgument,
)
from google.protobuf.struct_pb2 import Struct

from google.cloud.aio._cross_sync import CrossSync
from google.cloud.spanner_v1._async._helpers import _drain_stream, _retry
from google.cloud.spanner_v1._async._retry import (
    _UNSET,
    StreamingRetryController,
    resolve_streaming_retry_and_timeout,
)
from google.cloud.spanner_v1._async.streamed import StreamedResultSet
from google.cloud.spanner_v1._helpers import (
    _augment_error_with_request_id,
    _is_retryable_internal_error,
    _make_execute_sql_request,
    _make_value_pb,
    _merge_client_context,
    _merge_query_options,
    _merge_request_options,
    _metadata_with_leader_aware_routing,
    _metadata_with_prefix,
    _SessionWrapper,
    _validate_client_context,
)
from google.cloud.spanner_v1._opentelemetry_tracing import add_span_event, trace_call
from google.cloud.spanner_v1.metrics.metrics_capture import MetricsCapture
from google.cloud.spanner_v1.metrics.spanner_metrics_tracer_factory import (
    SpannerMetricsTracerFactory,
)
from google.cloud.spanner_v1.types import MultiplexedSessionPrecommitToken
from google.cloud.spanner_v1.types.mutation import Mutation
from google.cloud.spanner_v1.types.result_set import PartialResultSet, ResultSet
from google.cloud.spanner_v1.types.spanner import (
    BeginTransactionRequest,
    ExecuteSqlRequest,
    PartitionOptions,
    PartitionQueryRequest,
    PartitionReadRequest,
    ReadRequest,
    RequestOptions,
)
from google.cloud.spanner_v1.types.transaction import (
    Transaction,
    TransactionOptions,
    TransactionSelector,
)

# Maximum time that a request will wait for a concurrent request to begin the
# transaction before giving up.
_TRANSACTION_BEGIN_TIMEOUT_SECONDS = 30.0


# Maximum number of PartialResultSet chunks to buffer while waiting for a
# resume_token before flushing downstream and disabling retries until a newer
# resume_token arrives.
_MAX_BUFFERED_CHUNKS = 512


@CrossSync.convert
async def _close_stream_iterator(iterator: Any) -> None:
    """Best-effort cleanup for a gRPC or custom streaming response iterator.

    Invokes only the first matching close hook (preferring ``cancel`` on gRPC
    streams) rather than chaining ``close`` after a failed ``cancel``.
    """
    if iterator is None:
        return
    if CrossSync.is_async:
        close_methods = ("cancel", "aclose", "close")
    else:  # pragma: NO COVER
        close_methods = ("cancel", "close")
    try:
        for method_name in close_methods:
            close_method = getattr(iterator, method_name, None)
            if callable(close_method):
                await CrossSync.run_if_async(close_method)
                return
    except Exception:
        pass


@CrossSync.convert
async def _open_streaming_attempt(
    retry_controller: StreamingRetryController,
    request: Any,
    call_timeout: Optional[float],
    trace_name: Any,
    session: Any,
    attributes: Any,
    observability_options: Any,
    metadata: Any,
    request_id_manager: Any,
    nth_request: int,
    attempt: int,
    metrics_tracer: Any,
) -> Tuple[Any, Optional[str]]:
    """Open one streaming RPC attempt with tracing, request ID, and metrics."""
    current_request_id: Optional[str] = None
    # Copy per attempt because trace_call injects end-to-end tracing headers in
    # place when enable_end_to_end_tracing is enabled.
    attempt_metadata = list(metadata) if metadata is not None else None
    with trace_call(
        trace_name,
        session,
        attributes,
        observability_options=observability_options,
        metadata=attempt_metadata,
    ) as span:
        try:
            (
                call_metadata,
                current_request_id,
            ) = request_id_manager.metadata_and_request_id(
                nth_request,
                attempt,
                attempt_metadata,
                span,
            )
            token = None
            if metrics_tracer is not None:
                token = SpannerMetricsTracerFactory.set_current_tracer(metrics_tracer)
            try:
                iterator = await retry_controller.open_stream(
                    request=request,
                    metadata=call_metadata,
                    call_timeout=call_timeout,
                )
            finally:
                if token is not None:
                    try:
                        SpannerMetricsTracerFactory.reset_current_tracer(token)
                    except ValueError:
                        pass
            return iterator, current_request_id
        except Exception as exception:
            _augment_error_with_request_id(exception, current_request_id)
            raise


@CrossSync.convert
async def _restart_on_unavailable(
    method,
    request,
    metadata=None,
    trace_name=None,
    session=None,
    attributes=None,
    transaction=None,
    transaction_selector=None,
    observability_options=None,
    request_id_manager=None,
    resource_info=None,
    max_buffer_size: Optional[int] = None,
    retry: Any = gapic_v1.method.DEFAULT,
    timeout: Any = _UNSET,
):
    """Restart streaming iteration on retryable transient errors.

    :type method: callable
    :param method: function returning iterator

    :type request: proto
    :param request: request proto to call the method with

    :type transaction: :class:`google.cloud.spanner_v1.snapshot._SnapshotBase`
    :param transaction: Snapshot or Transaction class object based on the type of transaction

    :type transaction_selector: :class:`transaction_pb2.TransactionSelector`
    :param transaction_selector: Transaction selector object to be used in request if transaction is not passed,
    if both transaction_selector and transaction are passed, then transaction is given priority.

    :type max_buffer_size: int
    :param max_buffer_size:
        (Optional) Maximum number of ``PartialResultSet`` items to buffer
        while waiting for a ``resume_token``. Defaults to
        ``_MAX_BUFFERED_CHUNKS``.

    :type retry: :class:`~google.api_core.retry.Retry` or None or bool
    :param retry:
        (Optional) Retry policy controlling backoff, predicate, deadline, and
        error callback. Pass ``None`` or ``False`` to disable stream retries.

    :type timeout: float or object
    :param timeout:
        (Optional) Timeout policy (numeric seconds, timeout decorator, or
        ``None``/``False``) applied across attempts of the stream.
    """

    if max_buffer_size is None:
        max_buffer_size = _MAX_BUFFERED_CHUNKS
    elif max_buffer_size < 0:
        raise ValueError("max_buffer_size must be non-negative")

    resume_token: bytes = b""
    item_buffer: List[PartialResultSet] = []
    safe_to_retry: bool = True

    if transaction is not None:
        transaction_selector = transaction._build_transaction_selector_pb()
    elif transaction_selector is None:
        raise InvalidArgument(
            "Either transaction or transaction_selector should be set"
        )

    request.transaction = transaction_selector
    iterator = None
    attempt = 1
    nth_request = getattr(request_id_manager, "_next_nth_request", 0)
    current_request_id = None
    stream_finished = False
    retry_controller = StreamingRetryController(method, retry=retry, timeout=timeout)

    metrics_tracer = None
    factory = SpannerMetricsTracerFactory()
    if factory.enabled:
        metrics_tracer = factory.create_metrics_tracer(resource_info)
        if metrics_tracer:
            metrics_tracer.record_operation_start()

    try:
        while True:
            # Compute remaining timeout before the retry try-block so an
            # expired-deadline RetryError propagates directly to the caller.
            call_timeout = (
                retry_controller.next_attempt_timeout(attempt)
                if iterator is None
                else None
            )

            try:
                # Get results iterator.
                if iterator is None:
                    current_request_id = None
                    iterator, current_request_id = await _open_streaming_attempt(
                        retry_controller=retry_controller,
                        request=request,
                        call_timeout=call_timeout,
                        trace_name=trace_name,
                        session=session,
                        attributes=attributes,
                        observability_options=observability_options,
                        metadata=metadata,
                        request_id_manager=request_id_manager,
                        nth_request=nth_request,
                        attempt=attempt,
                        metrics_tracer=metrics_tracer,
                    )

                # Add items from iterator to buffer.
                item: PartialResultSet
                async for item in iterator:
                    item_buffer.append(item)

                    # Update the transaction from the response.
                    if transaction is not None:
                        transaction._update_for_result_set_pb(item)
                    if (
                        item._pb is not None
                        and item._pb.HasField("precommit_token")
                        and transaction is not None
                    ):
                        await transaction._update_for_precommit_token_pb(
                            item.precommit_token
                        )

                    try:
                        item_is_last = item.last
                    except AttributeError:
                        item_is_last = False

                    if item_is_last:
                        stream_finished = True
                        _drain_stream(iterator)
                        iterator = None
                        break

                    if item.resume_token and item.resume_token != resume_token:
                        resume_token = item.resume_token
                        safe_to_retry = True
                        retry_controller.record_progress()
                        break

                    if not safe_to_retry or len(item_buffer) > max_buffer_size:
                        # Flush without a resume_token; retries remain unsafe
                        # until a newer resume_token supersedes the flushed items.
                        safe_to_retry = False
                        break
                else:
                    stream_finished = True

            except Exception as exception:
                augmented_exception = _augment_error_with_request_id(
                    exception, current_request_id
                )
                next_sleep = retry_controller.next_retry_delay(
                    augmented_exception, safe_to_retry
                )
                del item_buffer[:]
                request.resume_token = resume_token
                if transaction is not None:
                    transaction_selector = transaction._build_transaction_selector_pb()
                request.transaction = transaction_selector
                attempt += 1
                await _close_stream_iterator(iterator)
                iterator = None
                await retry_controller.sleep(next_sleep)
                continue

            if len(item_buffer) == 0:
                iterator = None
                break

            if stream_finished and metrics_tracer is not None:
                try:
                    metrics_tracer.record_operation_completion()
                except Exception:
                    pass
                finally:
                    metrics_tracer = None

            for item in item_buffer:
                yield item

            del item_buffer[:]

            if stream_finished:
                iterator = None
                break
    finally:
        try:
            if metrics_tracer is not None:
                try:
                    metrics_tracer.record_operation_completion()
                except Exception:
                    pass
        finally:
            item_buffer.clear()
            await _close_stream_iterator(iterator)


class _SnapshotBase(_SessionWrapper):
    """Base class for Snapshot.

    Allows reuse of API request methods with different transaction selector.

    .. note::
        Single-use snapshots (``multi_use=False``) are designed for a single read
        or query operation and are thread-confined; they are not safe for concurrent
        invocation across multiple threads. Multi-use snapshots and transactions
        synchronize concurrent operations using internal locks.

    :type session: :class:`~google.cloud.spanner_v1.session.Session`
    :param session: the session used to perform transaction operations.
    """

    _read_only: bool = True
    _multi_use: bool = False

    def __init__(self, session, client_context=None, multi_use: Optional[bool] = None):
        super().__init__(session)
        self._client_context = _validate_client_context(client_context)
        self._execute_sql_request_count: int = 0
        self._read_request_count: int = 0
        self._begin_request_sent: bool = False

        if multi_use is not None:
            self._multi_use = multi_use

        # Identifier for the transaction.
        self._transaction_id: Optional[bytes] = None
        self._precommit_token: Optional[MultiplexedSessionPrecommitToken] = None

        # Operations within a transaction can be performed concurrently, so we
        # need to use a lock when updating the transaction.
        # Single-use snapshots never execute concurrently or begin transactions,
        # so we skip allocating Lock and Event for them.
        if self._multi_use:
            self._lock: Optional[CrossSync.Lock] = CrossSync.Lock()
            self._transaction_begin_event: Optional[CrossSync.Event] = CrossSync.Event()
        else:
            self._lock = None
            self._transaction_begin_event = None

    @CrossSync.convert
    async def _wait_for_transaction_begin(self) -> None:
        """Claims the inline-begin for this request, or waits for it to complete.

        The first request against the transaction is the one that begins it
        inline. Requests that are issued concurrently, before the transaction
        id is available, must wait for that first request to complete instead
        of assuming that the transaction has not begun.

        For single-use snapshots, this method checks and enforces sequential
        reuse prevention without synchronization, as single-use snapshots are
        thread-confined.

        :raises ValueError: if the transaction has already been used to execute
            a request, but is not a multi-use transaction, or if the concurrent
            request that began the transaction did not complete in time.
        """

        if not self._multi_use:
            if self._begin_request_sent or self._read_request_count > 0:
                raise ValueError("Cannot re-use single-use snapshot.")
            self._begin_request_sent = True
            return

        async with self._lock:
            if self._begin_request_sent or self._read_request_count > 0:
                wait_needed = self._transaction_id is None
            else:
                wait_needed = False
                self._begin_request_sent = True

        if not wait_needed:
            return

        await CrossSync.event_wait(
            self._transaction_begin_event,
            timeout=_TRANSACTION_BEGIN_TIMEOUT_SECONDS,
        )
        if not self._transaction_begin_event.is_set():
            raise ValueError("Timed out waiting for transaction to begin.")

    @CrossSync.convert
    async def begin(self) -> bytes:
        """Begins a transaction on the database.

        :rtype: bytes
        :returns: identifier for the transaction.

        :raises ValueError: if the transaction has already begun.
        """
        return await self._begin_transaction()

    @CrossSync.convert
    async def read(
        self,
        table,
        columns,
        keyset,
        index="",
        limit=0,
        partition=None,
        request_options=None,
        data_boost_enabled=False,
        directed_read_options=None,
        *,
        retry=gapic_v1.method.DEFAULT,
        timeout=gapic_v1.method.DEFAULT,
        column_info=None,
        lazy_decode=False,
    ):
        """Perform a ``StreamingRead`` API request for rows in a table.

        :type table: str
        :param table: name of the table from which to fetch data

        :type columns: list of str
        :param columns: names of columns to be retrieved

        :type keyset: :class:`~google.cloud.spanner_v1.keyset.KeySet`
        :param keyset: keys / ranges identifying rows to be retrieved

        :type index: str
        :param index: (Optional) name of index to use, rather than the
                      table's primary key

        :type limit: int
        :param limit: (Optional) maximum number of rows to return.
                      Incompatible with ``partition``.

        :type partition: bytes
        :param partition: (Optional) one of the partition tokens returned
                          from :meth:`partition_read`.  Incompatible with
                          ``limit``.

        :type request_options:
            :class:`google.cloud.spanner_v1.types.RequestOptions`
        :param request_options:
                (Optional) Common options for this request.
                If a dict is provided, it must be of the same form as the protobuf
                message :class:`~google.cloud.spanner_v1.types.RequestOptions`.
                Please note, the `transactionTag` setting will be ignored for
                snapshot as it's not supported for read-only transactions.

        :type retry: :class:`~google.api_core.retry.AsyncRetry` or None or bool
        :param retry:
            (Optional) Retry policy controlling backoff, predicate, deadline,
            and error callbacks across stream attempts. Pass ``None`` or
            ``False`` to disable stream retries. Raises ``TypeError`` or
            ``ValueError`` eagerly on invalid policies, and
            :exc:`~google.api_core.exceptions.RetryError` when retries exhaust
            the timeout budget.

        :type timeout: float or callable or None or bool
        :param timeout:
            (Optional) Overall timeout in seconds (or timeout decorator) applied
            across attempts of the stream. Pass ``None`` or ``False`` to disable
            the overall timeout. Raises ``TypeError`` or ``ValueError`` eagerly
            on invalid values.

        :type data_boost_enabled:
        :param data_boost_enabled:
                (Optional) If this is for a partitioned read and this field is
                set ``true``, the request will be executed via offline access.
                If the field is set to ``true`` but the request does not set
                ``partition_token``, the API will return an
                ``INVALID_ARGUMENT`` error.

        :type directed_read_options: :class:`~google.cloud.spanner_v1.DirectedReadOptions`
            or :class:`dict`
        :param directed_read_options: (Optional) Request level option used to set the directed_read_options
            for all ReadRequests and ExecuteSqlRequests that indicates which replicas
            or regions should be used for non-transactional reads or queries.

        :type column_info: dict
        :param column_info: (Optional) dict of mapping between column names and additional column information.
            An object where column names as keys and custom objects as corresponding
            values for deserialization. It's specifically useful for data types like
            protobuf where deserialization logic is on user-specific code. When provided,
            the custom object enables deserialization of backend-received column data.
            If not provided, data remains serialized as bytes for Proto Messages and
            integer for Proto Enums.

        :type lazy_decode: bool
        :param lazy_decode:
            (Optional) If this argument is set to ``true``, the iterator
            returns the underlying protobuf values instead of decoded Python
            objects. This reduces the time that is needed to iterate through
            large result sets. The application is responsible for decoding
            the data that is needed. The returned row iterator contains two
            functions that can be used for this. ``iterator.decode_row(row)``
            decodes all the columns in the given row to an array of Python
            objects. ``iterator.decode_column(row, column_index)`` decodes one
            specific column in the given row.

        :rtype: :class:`~google.cloud.spanner_v1.streamed.StreamedResultSet`
        :returns: a result set instance which can be used to consume rows.

        :raises ValueError: if the Transaction already used to execute a
            read request, but is not a multi-use transaction or has not begun.
        """

        session = self._session
        database = session._database
        api = database.spanner_api
        retry_config, timeout_policy = resolve_streaming_retry_and_timeout(
            api, "streaming_read", retry, timeout
        )

        await self._wait_for_transaction_begin()

        metadata = _metadata_with_prefix(database.name)
        if not self._read_only and database._route_to_leader_enabled:
            metadata.append(
                _metadata_with_leader_aware_routing(database._route_to_leader_enabled)
            )

        client_context = _merge_client_context(
            database._instance._client._client_context, self._client_context
        )
        request_options = _merge_request_options(request_options, client_context)

        if request_options is not None:
            if self._read_only:
                request_options.transaction_tag = None
            elif self.transaction_tag is not None:
                request_options.transaction_tag = self.transaction_tag
        elif not self._read_only and self.transaction_tag is not None:
            request_options = RequestOptions(transaction_tag=self.transaction_tag)

        if (
            self._read_only
            and directed_read_options is None
            and database._directed_read_options is not None
        ):
            directed_read_options = database._directed_read_options

        read_request = ReadRequest(
            session=session.name,
            table=table,
            columns=columns,
            key_set=keyset._to_pb(),
            index=index,
            limit=limit,
            partition_token=partition,
            request_options=request_options,
            data_boost_enabled=data_boost_enabled,
            directed_read_options=directed_read_options,
        )

        streaming_read_method = functools.partial(api.streaming_read, retry=None)

        return await self._get_streamed_result_set(
            method=streaming_read_method,
            request=read_request,
            metadata=metadata,
            trace_attributes={
                "table_id": table,
                "columns": columns,
                "request_options": request_options,
            },
            column_info=column_info,
            lazy_decode=lazy_decode,
            retry=retry_config,
            timeout=timeout_policy,
        )

    @CrossSync.convert
    async def execute_sql(
        self,
        sql,
        params=None,
        param_types=None,
        query_mode=None,
        query_options=None,
        request_options=None,
        last_statement=False,
        partition=None,
        retry=gapic_v1.method.DEFAULT,
        timeout=gapic_v1.method.DEFAULT,
        data_boost_enabled=False,
        directed_read_options=None,
        column_info=None,
        lazy_decode=False,
    ):
        """Perform an ``ExecuteStreamingSql`` API request.

        :type sql: str
        :param sql: SQL query statement

        :type params: dict, {str -> column value}
        :param params: values for parameter replacement.  Keys must match
                       the names used in ``sql``.

        :type param_types: dict[str -> Union[dict, .types.Type]]
        :param param_types:
            (Optional) maps explicit types for one or more param values;
            required if parameters are passed.

        :type query_mode:
            :class:`~google.cloud.spanner_v1.types.ExecuteSqlRequest.QueryMode`
        :param query_mode: Mode governing return of results / query plan.
            See:
            `QueryMode <https://cloud.google.com/spanner/reference/rpc/google.spanner.v1#google.spanner.v1.ExecuteSqlRequest.QueryMode>`_.

        :type query_options:
            :class:`~google.cloud.spanner_v1.types.ExecuteSqlRequest.QueryOptions`
                or :class:`dict`
        :param query_options:
                (Optional) Query optimizer configuration to use for the given query.
                If a dict is provided, it must be of the same form as the protobuf
                message :class:`~google.cloud.spanner_v1.types.QueryOptions`

        :type request_options:
            :class:`google.cloud.spanner_v1.types.RequestOptions`
        :param request_options:
                (Optional) Common options for this request.
                If a dict is provided, it must be of the same form as the protobuf
                message :class:`~google.cloud.spanner_v1.types.RequestOptions`.

        :type last_statement: bool
        :param last_statement:
                If set to true, this option marks the end of the transaction. The
                transaction should be committed or aborted after this statement
                executes, and attempts to execute any other requests against this
                transaction (including reads and queries) will be rejected. Mixing
                mutations with statements that are marked as the last statement is
                not allowed.
                For DML statements, setting this option may cause some error
                reporting to be deferred until commit time (e.g. validation of
                unique constraints). Given this, successful execution of a DML
                statement should not be assumed until the transaction commits.

        :type partition: bytes
        :param partition: (Optional) one of the partition tokens returned
                          from :meth:`partition_query`.

        :rtype: :class:`~google.cloud.spanner_v1.streamed.StreamedResultSet`
        :returns: a result set instance which can be used to consume rows.

        :type retry: :class:`~google.api_core.retry.AsyncRetry` or None or bool
        :param retry:
            (Optional) Retry policy controlling backoff, predicate, deadline,
            and error callbacks across stream attempts. Pass ``None`` or
            ``False`` to disable stream retries. Raises ``TypeError`` or
            ``ValueError`` eagerly on invalid policies, and
            :exc:`~google.api_core.exceptions.RetryError` when retries exhaust
            the timeout budget.

        :type timeout: float or callable or None or bool
        :param timeout:
            (Optional) Overall timeout in seconds (or timeout decorator) applied
            across attempts of the stream. Pass ``None`` or ``False`` to disable
            the overall timeout. Raises ``TypeError`` or ``ValueError`` eagerly
            on invalid values.

        :type data_boost_enabled:
        :param data_boost_enabled:
                (Optional) If this is for a partitioned query and this field is
                set ``true``, the request will be executed via offline access.
                If the field is set to ``true`` but the request does not set
                ``partition_token``, the API will return an
                ``INVALID_ARGUMENT`` error.

        :type directed_read_options: :class:`~google.cloud.spanner_v1.DirectedReadOptions`
            or :class:`dict`
        :param directed_read_options: (Optional) Request level option used to set the directed_read_options
            for all ReadRequests and ExecuteSqlRequests that indicates which replicas
            or regions should be used for non-transactional reads or queries.

        :type column_info: dict
        :param column_info: (Optional) dict of mapping between column names and additional column information.
            An object where column names as keys and custom objects as corresponding
            values for deserialization. It's specifically useful for data types like
            protobuf where deserialization logic is on user-specific code. When provided,
            the custom object enables deserialization of backend-received column data.
            If not provided, data remains serialized as bytes for Proto Messages and
            integer for Proto Enums.

        :type lazy_decode: bool
        :param lazy_decode:
            (Optional) If this argument is set to ``true``, the iterator
            returns the underlying protobuf values instead of decoded Python
            objects. This reduces the time that is needed to iterate through
            large result sets. The application is responsible for decoding
            the data that is needed. The returned row iterator contains two
            functions that can be used for this. ``iterator.decode_row(row)``
            decodes all the columns in the given row to an array of Python
            objects. ``iterator.decode_column(row, column_index)`` decodes one
            specific column in the given row.

        :raises ValueError: if the Transaction already used to execute a
            read request, but is not a multi-use transaction or has not begun.
        """

        session = self._session
        database = session._database
        api = database.spanner_api
        retry_config, timeout_policy = resolve_streaming_retry_and_timeout(
            api, "execute_streaming_sql", retry, timeout
        )

        await self._wait_for_transaction_begin()

        if params is not None:
            params_pb = Struct(
                fields={key: _make_value_pb(value) for key, value in params.items()}
            )
        else:
            params_pb = {}

        metadata = _metadata_with_prefix(database.name)
        if not self._read_only and database._route_to_leader_enabled:
            metadata.append(
                _metadata_with_leader_aware_routing(database._route_to_leader_enabled)
            )

        default_query_options = database._instance._client._query_options
        query_options = _merge_query_options(default_query_options, query_options)

        client_context = _merge_client_context(
            database._instance._client._client_context, self._client_context
        )
        request_options = _merge_request_options(request_options, client_context)

        if request_options is not None:
            if self._read_only:
                request_options.transaction_tag = None
            elif self.transaction_tag is not None:
                request_options.transaction_tag = self.transaction_tag
        elif not self._read_only and self.transaction_tag is not None:
            request_options = RequestOptions(transaction_tag=self.transaction_tag)

        if (
            self._read_only
            and directed_read_options is None
            and database._directed_read_options is not None
        ):
            directed_read_options = database._directed_read_options

        execute_sql_request = _make_execute_sql_request(
            session_name=session.name,
            sql=sql,
            params=params_pb,
            param_types=param_types,
            query_mode=query_mode,
            partition=partition,
            seqno=self._execute_sql_request_count,
            query_options=query_options,
            request_options=request_options,
            last_statement=last_statement,
            data_boost_enabled=data_boost_enabled,
            directed_read_options=directed_read_options,
        )

        execute_streaming_sql_method = functools.partial(
            api.execute_streaming_sql, retry=None
        )

        return await self._get_streamed_result_set(
            method=execute_streaming_sql_method,
            request=execute_sql_request,
            metadata=metadata,
            trace_attributes={"db.statement": sql, "request_options": request_options},
            column_info=column_info,
            lazy_decode=lazy_decode,
            retry=retry_config,
            timeout=timeout_policy,
        )

    @CrossSync.convert
    async def _get_streamed_result_set(
        self,
        method,
        request,
        metadata,
        trace_attributes,
        column_info,
        lazy_decode,
        retry: Any = gapic_v1.method.DEFAULT,
        timeout: Any = _UNSET,
    ):
        """Returns the streamed result set for a read or execute SQL request."""
        session = self._session
        database = session._database

        is_execute_sql_request = isinstance(request, ExecuteSqlRequest)
        trace_method_name = "execute_sql" if is_execute_sql_request else "read"
        trace_name = f"CloudSpanner.{type(self).__name__}.{trace_method_name}"

        is_inline_begin = False
        if self._multi_use and self._transaction_id is None:
            is_inline_begin = True
            await self._lock.acquire()

        try:
            iterator = _restart_on_unavailable(
                method=method,
                request=request,
                session=session,
                metadata=metadata,
                trace_name=trace_name,
                attributes=trace_attributes,
                transaction=self,
                observability_options=getattr(database, "observability_options", None),
                request_id_manager=database,
                resource_info=self._resource_info,
                retry=retry,
                timeout=timeout,
            )

            if is_execute_sql_request:
                self._execute_sql_request_count += 1

            self._read_request_count += 1

            streamed_result_set_args = {
                "response_iterator": iterator,
                "column_info": column_info,
                "lazy_decode": lazy_decode,
            }

            if self._multi_use:
                streamed_result_set_args["source"] = self

            return StreamedResultSet(**streamed_result_set_args)
        finally:
            if is_inline_begin:
                self._lock.release()

    @CrossSync.convert
    async def partition_read(
        self,
        table,
        columns,
        keyset,
        index="",
        partition_size_bytes=None,
        max_partitions=None,
        *,
        retry=gapic_v1.method.DEFAULT,
        timeout=gapic_v1.method.DEFAULT,
    ):
        """Perform a ``PartitionRead`` API request for rows in a table."""
        if self._transaction_id is None:
            raise ValueError("Transaction has not begun.")
        if not self._multi_use:
            raise ValueError("Cannot partition a single-use transaction.")

        session = self._session
        database = session._database
        api = database.spanner_api

        metadata = _metadata_with_prefix(database.name)
        if database._route_to_leader_enabled:
            metadata.append(
                _metadata_with_leader_aware_routing(database._route_to_leader_enabled)
            )

        transaction = self._build_transaction_selector_pb()
        partition_options = PartitionOptions(
            partition_size_bytes=partition_size_bytes, max_partitions=max_partitions
        )

        partition_read_request = PartitionReadRequest(
            session=session.name,
            table=table,
            columns=columns,
            key_set=keyset._to_pb(),
            transaction=transaction,
            index=index,
            partition_options=partition_options,
        )

        trace_attributes = {"table_id": table, "columns": columns}
        can_include_index = index != "" and index is not None
        if can_include_index:
            trace_attributes["index"] = index

        with (
            trace_call(
                f"CloudSpanner.{type(self).__name__}.partition_read",
                session,
                extra_attributes=trace_attributes,
                observability_options=getattr(database, "observability_options", None),
                metadata=metadata,
            ) as span,
            MetricsCapture(self._resource_info),
        ):
            nth_request = getattr(database, "_next_nth_request", 0)
            attempt = 0

            async def attempt_tracking_method():
                nonlocal attempt
                attempt += 1
                all_metadata = database.metadata_with_request_id(
                    nth_request, attempt, metadata, span
                )
                return await api.partition_read(
                    request=partition_read_request,
                    metadata=all_metadata,
                    retry=retry,
                    timeout=timeout,
                )

            response = await _retry(
                attempt_tracking_method,
                allowed_exceptions={InternalServerError: _is_retryable_internal_error},
            )

        return [partition.partition_token for partition in response.partitions]

    @CrossSync.convert
    async def partition_query(
        self,
        sql,
        params=None,
        param_types=None,
        partition_size_bytes=None,
        max_partitions=None,
        *,
        retry=gapic_v1.method.DEFAULT,
        timeout=gapic_v1.method.DEFAULT,
    ):
        """Perform a ``PartitionQuery`` API request."""
        if self._transaction_id is None:
            raise ValueError("Transaction has not begun.")
        if not self._multi_use:
            raise ValueError("Cannot partition a single-use transaction.")

        if params is not None:
            params_pb = Struct(
                fields={key: _make_value_pb(value) for key, value in params.items()}
            )
        else:
            params_pb = Struct()

        session = self._session
        database = session._database
        api = database.spanner_api

        metadata = _metadata_with_prefix(database.name)
        if database._route_to_leader_enabled:
            metadata.append(
                _metadata_with_leader_aware_routing(database._route_to_leader_enabled)
            )

        transaction = self._build_transaction_selector_pb()
        partition_options = PartitionOptions(
            partition_size_bytes=partition_size_bytes, max_partitions=max_partitions
        )

        partition_query_request = PartitionQueryRequest(
            session=session.name,
            sql=sql,
            transaction=transaction,
            params=params_pb,
            param_types=param_types,
            partition_options=partition_options,
        )

        trace_attributes = {"db.statement": sql}
        with (
            trace_call(
                f"CloudSpanner.{type(self).__name__}.partition_query",
                session,
                trace_attributes,
                observability_options=getattr(database, "observability_options", None),
                metadata=metadata,
            ) as span,
            MetricsCapture(self._resource_info),
        ):
            nth_request = getattr(database, "_next_nth_request", 0)
            attempt = 0

            async def attempt_tracking_method():
                nonlocal attempt
                attempt += 1
                all_metadata = database.metadata_with_request_id(
                    nth_request, attempt, metadata, span
                )
                return await api.partition_query(
                    request=partition_query_request,
                    metadata=all_metadata,
                    retry=retry,
                    timeout=timeout,
                )

            response = await _retry(
                attempt_tracking_method,
                allowed_exceptions={InternalServerError: _is_retryable_internal_error},
            )

        return [partition.partition_token for partition in response.partitions]

    @CrossSync.convert
    async def _begin_transaction(
        self, mutation: Mutation = None, transaction_tag: str = None
    ) -> bytes:
        """Begins a transaction on the database."""
        if self._transaction_id is not None:
            raise ValueError("Transaction has already begun.")
        if not self._multi_use:
            raise ValueError("Cannot begin a single-use transaction.")
        if self._read_request_count > 0:
            raise ValueError("Read-only transaction already pending")

        session = self._session
        database = session._database
        api = database.spanner_api

        metadata = _metadata_with_prefix(database.name)
        if not self._read_only and database._route_to_leader_enabled:
            metadata.append(
                _metadata_with_leader_aware_routing(database._route_to_leader_enabled)
            )

        begin_request_kwargs = {
            "session": session.name,
            "options": self._build_transaction_selector_pb().begin,
            "mutation_key": mutation,
        }

        request_options = begin_request_kwargs.get("request_options")
        client_context = _merge_client_context(
            database._instance._client._client_context, self._client_context
        )
        request_options = _merge_request_options(request_options, client_context)

        if transaction_tag:
            if request_options is None:
                request_options = RequestOptions()
            request_options.transaction_tag = transaction_tag

        if request_options:
            begin_request_kwargs["request_options"] = request_options

        with (
            trace_call(
                name=f"CloudSpanner.{type(self).__name__}.begin",
                session=session,
                observability_options=getattr(database, "observability_options", None),
                metadata=metadata,
            ) as span,
            MetricsCapture(self._resource_info),
        ):
            nth_request = getattr(database, "_next_nth_request", 0)
            attempt = 0

            async def wrapped_method():
                nonlocal attempt
                attempt += 1
                begin_transaction_request = BeginTransactionRequest(
                    **begin_request_kwargs
                )
                call_metadata, error_augmenter = database.with_error_augmentation(
                    nth_request, attempt, metadata, span
                )
                with error_augmenter:
                    return await api.begin_transaction(
                        request=begin_transaction_request,
                        metadata=call_metadata,
                    )

            async def before_next_retry(nth_retry, delay_in_seconds):
                add_span_event(
                    span=span,
                    event_name="Transaction Begin Attempt Failed. Retrying",
                    event_attributes={
                        "attempt": nth_retry,
                        "sleep_seconds": delay_in_seconds,
                    },
                )

            transaction_pb: Transaction = await _retry(
                wrapped_method,
                before_next_retry=before_next_retry,
                allowed_exceptions={
                    InternalServerError: _is_retryable_internal_error,
                    Aborted: None,
                },
            )

        self._update_for_transaction_pb(transaction_pb)
        return self._transaction_id

    def _build_transaction_options_pb(self) -> TransactionOptions:
        """Builds and returns the transaction options for this snapshot."""
        raise NotImplementedError

    def _build_transaction_selector_pb(self) -> TransactionSelector:
        """Builds and returns a transaction selector for this snapshot."""
        if self._transaction_id is not None:
            return TransactionSelector(id=self._transaction_id)

        options = self._build_transaction_options_pb()
        if not self._multi_use:
            return TransactionSelector(single_use=options)

        return TransactionSelector(begin=options)

    def _update_for_result_set_pb(
        self, result_set_pb: Union[ResultSet, PartialResultSet]
    ) -> None:
        """Updates the snapshot for the given result set."""
        if result_set_pb.metadata and result_set_pb.metadata.transaction:
            self._update_for_transaction_pb(result_set_pb.metadata.transaction)

    def _update_for_transaction_pb(self, transaction_pb: Transaction) -> None:
        """Updates the snapshot for the given transaction."""
        if self._transaction_id is None and transaction_pb.id:
            self._transaction_id = transaction_pb.id
            # Release any request waiting for this transaction to begin.
            if self._transaction_begin_event is not None:
                self._transaction_begin_event.set()

        if transaction_pb._pb.HasField("precommit_token"):
            self._update_for_precommit_token_pb_unsafe(transaction_pb.precommit_token)

    @CrossSync.convert
    async def _update_for_precommit_token_pb(
        self, precommit_token_pb: MultiplexedSessionPrecommitToken
    ) -> None:
        """Updates the snapshot for the given multiplexed session precommit token."""
        if self._lock is not None:
            async with self._lock:
                self._update_for_precommit_token_pb_unsafe(precommit_token_pb)
        else:
            self._update_for_precommit_token_pb_unsafe(precommit_token_pb)

    def _update_for_precommit_token_pb_unsafe(
        self, precommit_token_pb: MultiplexedSessionPrecommitToken
    ) -> None:
        """Updates the snapshot for the given multiplexed session precommit token."""
        if (
            self._precommit_token is None
            or precommit_token_pb.seq_num > self._precommit_token.seq_num
        ):
            self._precommit_token = precommit_token_pb


@CrossSync.convert_class(
    docstring_format_vars={
        "experimental_api": (
            "\n\n    .. warning::\n        The Spanner AsyncIO API is experimental and may be subject to breaking changes.\n",
            "",
        )
    }
)
class Snapshot(_SnapshotBase):
    """{experimental_api}Allow a set of reads / SQL statements with shared staleness."""

    def __init__(
        self,
        session,
        read_timestamp=None,
        min_read_timestamp=None,
        max_staleness=None,
        exact_staleness=None,
        multi_use=False,
        transaction_id=None,
        client_context=None,
    ):
        super(Snapshot, self).__init__(
            session, client_context=client_context, multi_use=multi_use
        )
        opts = [read_timestamp, min_read_timestamp, max_staleness, exact_staleness]
        flagged = [opt for opt in opts if opt is not None]
        if len(flagged) > 1:
            raise ValueError("Supply zero or one options.")

        if multi_use:
            if min_read_timestamp is not None or max_staleness is not None:
                raise ValueError(
                    "'multi_use' is incompatible with 'min_read_timestamp' / 'max_staleness'"
                )

        self._transaction_read_timestamp = None
        self._strong = len(flagged) == 0
        self._read_timestamp = read_timestamp
        self._min_read_timestamp = min_read_timestamp
        self._max_staleness = max_staleness
        self._exact_staleness = exact_staleness
        self._transaction_id = transaction_id

    def _build_transaction_options_pb(self) -> TransactionOptions:
        """Builds and returns transaction options for this snapshot."""
        read_only_pb_args = dict(return_read_timestamp=True)

        if self._read_timestamp:
            read_only_pb_args["read_timestamp"] = self._read_timestamp
        elif self._min_read_timestamp:
            read_only_pb_args["min_read_timestamp"] = self._min_read_timestamp
        elif self._max_staleness:
            read_only_pb_args["max_staleness"] = self._max_staleness
        elif self._exact_staleness:
            read_only_pb_args["exact_staleness"] = self._exact_staleness
        else:
            read_only_pb_args["strong"] = True

        read_only_pb = TransactionOptions.ReadOnly(**read_only_pb_args)
        return TransactionOptions(read_only=read_only_pb)

    def _update_for_transaction_pb(self, transaction_pb: Transaction) -> None:
        """Updates the snapshot for the given transaction."""
        super(Snapshot, self)._update_for_transaction_pb(transaction_pb)
        if transaction_pb.read_timestamp is not None:
            self._transaction_read_timestamp = transaction_pb.read_timestamp
