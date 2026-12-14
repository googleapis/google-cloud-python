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

import os
import re
from unittest import mock

from google.api_core.client_options import ClientOptions
from google.api_core.exceptions import (
    AlreadyExists,
    DataLoss,
    FailedPrecondition,
    InvalidArgument,
    MethodNotImplemented,
    NotFound,
    OutOfRange,
    PermissionDenied,
    Unauthenticated,
)
from google.auth.credentials import AnonymousCredentials
from google.rpc import code_pb2, status_pb2
from grpc_status._common import code_to_grpc_status_code
from grpc_status.rpc_status import _Status

from google.cloud.spanner_v1 import (
    Client,
    FixedSizePool,
    KeySet,
)
from google.cloud.spanner_v1.request_id_header import (
    REQ_RAND_PROCESS_ID,
    _get_process_id,
)
from google.cloud.spanner_v1.types.result_set import (
    PartialResultSet,
    ResultSet,
    ResultSetStats,
)
from tests._interceptors import XGoogRequestIDHeaderInterceptor
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    aborted_status,
    add_error,
    add_select1_result,
    invalid_argument_status,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer


class TestRequestIDFormat(MockServerTestBase):
    def setUp(self):
        super().setUp()
        self._x_goog_request_id_interceptor = XGoogRequestIDHeaderInterceptor()

    @property
    def database(self):
        if self._database is None:
            self._database = self.create_database(
                interceptors=[self._x_goog_request_id_interceptor],
            )
        return self._database

    def _get_request_id_segments(self):
        interceptor = self._x_goog_request_id_interceptor
        return interceptor.stream_request_ids, interceptor.unary_request_ids

    def _new_client_database(self, database_id):
        """Creates a database on a brand new Client against the mock server."""
        interceptor = XGoogRequestIDHeaderInterceptor()
        client = Client(
            project="p",
            credentials=AnonymousCredentials(),
            client_options=ClientOptions(
                api_endpoint="localhost:" + str(MockServerTestBase.port),
            ),
        )
        database = self.create_database(
            database_id,
            client=client,
            pool=FixedSizePool(size=10),
            interceptors=[interceptor],
            logger=self.logger,
        )
        return database, interceptor

    def _run_select1(self, database, interceptor=None):
        if interceptor is None:
            interceptor = self._x_goog_request_id_interceptor
        add_select1_result()
        with database.snapshot() as snapshot:
            list(snapshot.execute_sql("select 1"))
        return [
            seg[1]
            for seg in interceptor.stream_request_ids + interceptor.unary_request_ids
        ]

    def test_batch_commit_aborted_retry_uses_new_request_id(self):
        add_error(SpannerServicer.Commit.__name__, aborted_status())

        with self.database.batch() as batch:
            batch.insert("my_table", ["col1"], [["value1"]])

        _, got_unary_segments = self._get_request_id_segments()
        commit_ids = [
            seg[1] for seg in got_unary_segments if seg[0].endswith("/Commit")
        ]
        # ABORTED retries the transaction, so each Commit is a new request
        # with attempt 1. Only transparent retries of one RPC bump <attempt>.
        self.assertEqual(len(commit_ids), 2)
        self.assertEqual([seg[5] for seg in commit_ids], [1, 1])
        self.assertLess(commit_ids[0][4], commit_ids[1][4])
        self.assertEqual(commit_ids[0][:4], commit_ids[1][:4])

    def test_trace_span_attribute_matching_request_id(self):
        add_select1_result()
        from tests._helpers import get_test_ot_exporter, use_test_ot_exporter

        use_test_ot_exporter()
        exporter = get_test_ot_exporter()
        exporter.clear()

        with self.database.snapshot() as snapshot:
            list(snapshot.execute_sql("select 1"))

        spans = exporter.get_finished_spans()
        execute_span = next(s for s in spans if s.name.endswith(".execute_sql"))
        self.assertIn("x_goog_spanner_request_id", execute_span.attributes)
        got_stream_segments, _ = self._get_request_id_segments()
        stream_sql_segments = [
            seg
            for seg in got_stream_segments
            if seg[0].endswith("/ExecuteStreamingSql")
        ]
        self.assertTrue(len(stream_sql_segments) > 0)
        wire_tuple = stream_sql_segments[0][1]
        wire_req_id = ".".join(str(x) for x in wire_tuple)
        self.assertEqual(
            execute_span.attributes["x_goog_spanner_request_id"], wire_req_id
        )

    def test_fatal_error_terminates_and_logs_request_id(self):
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )

        with self.assertRaises(InvalidArgument) as ctx:
            with self.database.snapshot() as snapshot:
                list(snapshot.execute_sql("select 1"))

        exc = ctx.exception
        self.assertTrue(hasattr(exc, "request_id"), "Exception missing .request_id")
        self.assertIn(
            "request_id =",
            str(exc),
            "Exception message does not contain 'request_id ='",
        )

        got_stream_segments, _ = self._get_request_id_segments()
        stream_sql_segments = [
            seg
            for seg in got_stream_segments
            if seg[0].endswith("/ExecuteStreamingSql")
        ]
        self.assertEqual(len(stream_sql_segments), 1)
        self.assertEqual(stream_sql_segments[0][1][5], 1)
        wire_req_id = ".".join(str(x) for x in stream_sql_segments[0][1])
        self.assertEqual(exc.request_id, wire_req_id)

    def test_exhaustive_fatal_error_matrix(self):
        fatal_codes = [
            (code_pb2.PERMISSION_DENIED, "Permission denied", PermissionDenied),
            (code_pb2.NOT_FOUND, "Resource not found", NotFound),
            (code_pb2.ALREADY_EXISTS, "Resource already exists", AlreadyExists),
            (code_pb2.FAILED_PRECONDITION, "Precondition failed", FailedPrecondition),
            (code_pb2.OUT_OF_RANGE, "Index out of range", OutOfRange),
            (code_pb2.UNIMPLEMENTED, "Method not implemented", MethodNotImplemented),
            (code_pb2.UNAUTHENTICATED, "Unauthenticated call", Unauthenticated),
            (code_pb2.DATA_LOSS, "Data corruption", DataLoss),
        ]

        for code_val, msg, exc_type in fatal_codes:
            self._x_goog_request_id_interceptor.reset()
            error = status_pb2.Status(code=code_val, message=msg)
            status = _Status(
                code=code_to_grpc_status_code(error.code),
                details=error.message,
                trailing_metadata=(
                    ("grpc-status-details-bin", error.SerializeToString()),
                ),
            )
            add_error(SpannerServicer.ExecuteStreamingSql.__name__, status)

            with self.assertRaises(exc_type) as ctx:
                with self.database.snapshot() as snapshot:
                    list(snapshot.execute_sql("select 1"))

            exc = ctx.exception
            self.assertTrue(
                hasattr(exc, "request_id"), f"Code {code_val}: missing request_id"
            )
            self.assertIn(
                "request_id =",
                str(exc),
                f"Code {code_val}: missing 'request_id =' in error string",
            )

            got_stream_segments, _ = self._get_request_id_segments()
            stream_sql_segments = [
                seg
                for seg in got_stream_segments
                if seg[0].endswith("/ExecuteStreamingSql")
            ]
            self.assertEqual(
                len(stream_sql_segments), 1, f"Code {code_val}: should not retry"
            )
            self.assertEqual(
                stream_sql_segments[0][1][5], 1, f"Code {code_val}: attempt should be 1"
            )

    def test_snapshot_streaming_read_request_id(self):
        add_select1_result()

        with self.database.snapshot() as snapshot:
            results = snapshot.read(
                table="test_table",
                columns=["col1"],
                keyset=KeySet(all_=True),
            )
            list(results)

        got_stream_segments, _ = self._get_request_id_segments()
        read_segments = [
            seg for seg in got_stream_segments if seg[0].endswith("/StreamingRead")
        ]
        self.assertTrue(len(read_segments) >= 1)
        self.assertEqual(read_segments[0][1][5], 1)

    def test_transaction_rollback_request_id(self):
        session = self.database.session()
        session.create()
        txn = session.transaction()
        txn.begin()
        txn.rollback()

        _, got_unary_segments = self._get_request_id_segments()
        rollback_segs = [
            seg for seg in got_unary_segments if seg[0].endswith("/Rollback")
        ]
        self.assertTrue(len(rollback_segs) >= 1)
        self.assertEqual(rollback_segs[0][1][5], 1)

    def test_batch_commit_mutations_request_id(self):
        with self.database.batch() as batch:
            batch.insert("test_table", ["col1"], [["val1"]])

        _, got_unary_segments = self._get_request_id_segments()
        commit_segs = [seg for seg in got_unary_segments if seg[0].endswith("/Commit")]
        self.assertTrue(len(commit_segs) >= 1)
        self.assertEqual(commit_segs[0][1][5], 1)

    def test_batch_and_partitioned_operations_request_id(self):
        sql = "UPDATE test_table SET col1 = 'val' WHERE true"
        prs = PartialResultSet(stats=ResultSetStats(row_count_lower_bound=5))
        self.spanner_service.mock_spanner.add_execute_streaming_sql_results(sql, [prs])
        self.spanner_service.mock_spanner.add_result(
            sql, ResultSet(stats=ResultSetStats(row_count_exact=1))
        )

        def txn_cb(txn):
            txn.batch_update([sql])

        self.database.run_in_transaction(txn_cb)

        with self.database.snapshot(multi_use=True) as snapshot:
            snapshot.begin()
            list(
                snapshot.partition_read(
                    table="test_table", columns=["col1"], keyset=KeySet(all_=True)
                )
            )
            list(snapshot.partition_query("select 1"))

        _, got_unary_segments = self._get_request_id_segments()
        batch_dml_segs = [
            seg for seg in got_unary_segments if seg[0].endswith("/ExecuteBatchDml")
        ]
        self.assertTrue(len(batch_dml_segs) >= 1)
        self.assertEqual(batch_dml_segs[0][1][5], 1)

        part_read_segs = [
            seg for seg in got_unary_segments if seg[0].endswith("/PartitionRead")
        ]
        self.assertTrue(len(part_read_segs) >= 1)
        self.assertEqual(part_read_segs[0][1][5], 1)

        part_query_segs = [
            seg for seg in got_unary_segments if seg[0].endswith("/PartitionQuery")
        ]
        self.assertTrue(len(part_query_segs) >= 1)
        self.assertEqual(part_query_segs[0][1][5], 1)

    def test_process_id_is_shared_across_clients(self):
        first = self._run_select1(self.database)
        other_db, other_interceptor = self._new_client_database("other-database")
        second = self._run_select1(other_db, other_interceptor)

        self.assertTrue(first and second)
        process_ids = {seg[1] for seg in first + second}
        self.assertEqual(process_ids, {REQ_RAND_PROCESS_ID})

    def test_process_id_is_16_lowercase_hex_chars(self):
        self.assertRegex(REQ_RAND_PROCESS_ID, r"^[0-9a-f]{16}$")
        for seg in self._run_select1(self.database):
            self.assertIsNotNone(re.fullmatch(r"[0-9a-f]{16}", seg[1]), seg)

    def test_process_id_env_var_override(self):
        env = {"SPANNER_PROCESS_ID": "", "GOOGLE_CLOUD_SPANNER_PROCESS_ID": ""}
        with mock.patch.dict(os.environ, env):
            self.assertRegex(_get_process_id(), r"^[0-9a-f]{16}$")
            os.environ["GOOGLE_CLOUD_SPANNER_PROCESS_ID"] = "google-cloud-id"
            self.assertEqual(_get_process_id(), "google-cloud-id")
            os.environ["SPANNER_PROCESS_ID"] = "spanner-id"
            self.assertEqual(_get_process_id(), "spanner-id")

    def test_client_id_differs_and_increments_per_client(self):
        first = self._run_select1(self.database)
        other_db, other_interceptor = self._new_client_database("other-database")
        second = self._run_select1(other_db, other_interceptor)

        first_client_ids = {seg[2] for seg in first}
        second_client_ids = {seg[2] for seg in second}
        self.assertEqual(len(first_client_ids), 1)
        self.assertEqual(len(second_client_ids), 1)
        (first_client_id,) = first_client_ids
        (second_client_id,) = second_client_ids
        self.assertGreaterEqual(first_client_id, 1)
        self.assertEqual(second_client_id, first_client_id + 1)

    def test_sync_and_async_clients_share_client_id_counter(self):
        from google.cloud.spanner_v1._async.client import Client as AsyncClient

        sync_client = Client(
            project="p",
            credentials=AnonymousCredentials(),
            client_options=ClientOptions(
                api_endpoint="localhost:" + str(MockServerTestBase.port),
            ),
        )
        async_client = AsyncClient(
            project="p",
            credentials=AnonymousCredentials(),
            client_options=ClientOptions(
                api_endpoint="localhost:" + str(MockServerTestBase.port),
            ),
        )
        try:
            self.assertIs(Client.NTH_CLIENT, AsyncClient.NTH_CLIENT)
            self.assertEqual(
                async_client._nth_client_id, sync_client._nth_client_id + 1
            )
        finally:
            sync_client.close()
            async_client.close()

    def test_channel_id_is_one(self):
        segments = self._run_select1(self.database)
        other_db, other_interceptor = self._new_client_database("other-database")
        segments += self._run_select1(other_db, other_interceptor)

        self.assertTrue(segments)
        self.assertEqual({seg[3] for seg in segments}, {1})
