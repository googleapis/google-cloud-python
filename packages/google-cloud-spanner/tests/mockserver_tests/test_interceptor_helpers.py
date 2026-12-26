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

"""End-to-end mock server tests for the test-only helpers in tests._interceptors."""

import grpc
from google.api_core.client_options import ClientOptions
from google.api_core.exceptions import Aborted, InvalidArgument
from google.api_core.gapic_v1.client_info import ClientInfo
from google.auth.credentials import AnonymousCredentials

from google.cloud.spanner_dbapi import Connection
from google.cloud.spanner_v1 import Client
from google.cloud.spanner_v1._async.database import Database as AsyncDatabase
from google.cloud.spanner_v1.database import Database
from tests._interceptors import (
    MethodAbortInterceptor,
    MethodCountInterceptor,
    XGoogRequestIDHeaderAsyncInterceptor,
    XGoogRequestIDHeaderInterceptor,
    attach_async_interceptors,
    attach_sync_interceptors,
)
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    add_select1_result,
    add_update_count,
)


class TestSyncInterceptorsMockServer(MockServerTestBase):
    def test_method_count_and_abort_interceptors_with_dbapi_retry(self):
        add_select1_result()
        add_update_count("insert into singers (id, name) values (1, 'Alice')", 1)
        method_count = MethodCountInterceptor()
        method_abort = MethodAbortInterceptor()
        database = self.create_database(interceptors=[method_count, method_abort])

        connection = Connection(self.instance, database)
        try:
            with connection.cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
                cursor.execute("insert into singers (id, name) values (1, 'Alice')")

            method_count.reset()
            self.assertEqual(method_count.counts, {})

            method_abort.set_method_to_abort(
                "/google.spanner.v1.Spanner/Commit",
                connection=connection,
                max_raise_count=1,
            )
            connection.commit()

            counts = method_count.counts
            self.assertGreaterEqual(
                counts.get("/google.spanner.v1.Spanner/Commit", 0),
                2,
            )
            self.assertGreaterEqual(
                counts.get("/google.spanner.v1.Spanner/ExecuteStreamingSql", 0),
                1,
            )
        finally:
            method_abort.reset()
            connection.close()

    def test_method_abort_interceptor_streaming_rpc_multiple_aborts(self):
        add_select1_result()
        method_count = MethodCountInterceptor()
        method_abort = MethodAbortInterceptor()
        database = self.create_database(interceptors=[method_count, method_abort])

        method_abort.set_method_to_abort(
            "/google.spanner.v1.Spanner/ExecuteStreamingSql",
            max_raise_count=2,
        )
        for _ in range(2):
            with self.assertRaisesRegex(
                Aborted, "Thrown from ClientInterceptor for testing"
            ):
                with database.snapshot() as snapshot:
                    list(snapshot.execute_sql("select 1"))

        with database.snapshot() as snapshot:
            self.assertEqual(list(snapshot.execute_sql("select 1")), [[1]])
        self.assertEqual(
            method_count.counts["/google.spanner.v1.Spanner/ExecuteStreamingSql"],
            3,
        )

    def test_x_goog_request_id_interceptor_records_aborted_attempts(self):
        add_update_count("insert into singers (id, name) values (1, 'Alice')", 1)
        request_id_interceptor = XGoogRequestIDHeaderInterceptor()
        method_abort = MethodAbortInterceptor()
        database = self.create_database(
            interceptors=[request_id_interceptor, method_abort]
        )

        connection = Connection(self.instance, database)
        try:
            with connection.cursor() as cursor:
                cursor.execute("insert into singers (id, name) values (1, 'Alice')")

            request_id_interceptor.reset()
            method_abort.set_method_to_abort(
                "/google.spanner.v1.Spanner/Commit",
                connection=connection,
                max_raise_count=1,
            )
            connection.commit()

            commit_segments = [
                segments
                for method, segments in request_id_interceptor.unary_request_ids
                if method == "/google.spanner.v1.Spanner/Commit"
            ]
            self.assertEqual(len(commit_segments), 2)
            # DB-API retries the full transaction as a new Commit request sequence.
            self.assertGreater(commit_segments[1][4], commit_segments[0][4])
            self.assertEqual(commit_segments[0][5], 1)
            self.assertEqual(commit_segments[1][5], 1)
        finally:
            method_abort.reset()
            connection.close()

    def test_attach_sync_interceptors_preserves_scopes_and_client_info_on_wire(self):
        add_select1_result()
        observed_api_clients = []

        class _ClientInfoCaptureInterceptor(grpc.UnaryStreamClientInterceptor):
            def intercept_unary_stream(
                self, continuation, client_call_details, request
            ):
                for key, value in client_call_details.metadata or ():
                    if key == "x-goog-api-client":
                        observed_api_clients.append(value)
                return continuation(client_call_details, request)

        client = Client(
            project="p",
            credentials=AnonymousCredentials(),
            client_info=ClientInfo(client_library_version="9.8.7"),
            client_options=ClientOptions(
                api_endpoint=f"localhost:{MockServerTestBase.port}",
                scopes=["https://www.googleapis.com/auth/spanner.data"],
            ),
        )
        method_count = MethodCountInterceptor()
        database = self.create_database(
            client=client,
            interceptors=[_ClientInfoCaptureInterceptor(), method_count],
        )

        with database.snapshot() as snapshot:
            self.assertEqual(list(snapshot.execute_sql("select 1")), [[1]])

        self.assertEqual(
            method_count.counts["/google.spanner.v1.Spanner/ExecuteStreamingSql"],
            1,
        )
        self.assertTrue(
            any("9.8.7" in header for header in observed_api_clients),
            f"Expected custom client_info version in {observed_api_clients!r}",
        )

    def test_attach_sync_interceptors_invalid_type_preserves_spanner_api(self):
        add_select1_result()
        uninitialized_database = Database("uninitialized-db", self.instance)
        self.assertIsNone(uninitialized_database._spanner_api)
        with self.assertRaisesRegex(TypeError, "Unsupported sync interceptor: object"):
            attach_sync_interceptors(
                uninitialized_database, [MethodCountInterceptor(), object()]
            )
        self.assertIsNone(uninitialized_database._spanner_api)

        database = self.create_database()
        original_api = database.spanner_api

        for invalid_interceptors, expected_name in (
            ([MethodCountInterceptor(), object()], "object"),
            (
                [XGoogRequestIDHeaderAsyncInterceptor()],
                "XGoogRequestIDHeaderAsyncInterceptor",
            ),
        ):
            with self.assertRaisesRegex(
                TypeError, f"Unsupported sync interceptor: {expected_name}"
            ):
                attach_sync_interceptors(database, invalid_interceptors)
            self.assertIs(database.spanner_api, original_api)

        with database.snapshot() as snapshot:
            self.assertEqual(list(snapshot.execute_sql("select 1")), [[1]])

    def test_mock_server_rejects_missing_and_invalid_request_id_header(self):
        database = self.database
        with self.assertRaisesRegex(
            InvalidArgument, "Missing x-goog-spanner-request-id header"
        ):
            database.spanner_api.batch_create_sessions(
                database=database.name, session_count=1
            )

        for metadata, expected_regex in (
            (
                [("x-goog-spanner-request-id", "not-a-request-id")],
                "Invalid request ID format",
            ),
            (
                [("x-goog-spanner-request-id", "1.2.3")],
                "Invalid request ID format",
            ),
            (
                [("x-goog-spanner-request-id", "1.2.3.4.5.6.7")],
                "Invalid request ID format",
            ),
            (
                [("x-goog-spanner-request-id", "1.12345.1.1.1.1")],
                "Invalid request ID format",
            ),
            (
                [("x-goog-spanner-request-id", "1.0123456789abcdef.bad.1.1.1")],
                "Invalid request ID format",
            ),
            (
                [
                    ("x-goog-spanner-request-id", "1.0123456789abcdef.1.1.1.1"),
                    ("x-goog-spanner-request-id", "1.0123456789abcdef.1.1.1.2"),
                ],
                "Duplicate x-goog-spanner-request-id header",
            ),
        ):
            with self.assertRaisesRegex(InvalidArgument, expected_regex):
                database.spanner_api.batch_create_sessions(
                    database=database.name,
                    session_count=1,
                    metadata=metadata,
                )

        # Unimplemented Spanner RPCs still return UNIMPLEMENTED rather than INVALID_ARGUMENT.
        unknown_rpc = database.spanner_api.transport.grpc_channel.unary_unary(
            "/google.spanner.v1.Spanner/NonExistentMethod"
        )
        with self.assertRaises(grpc.RpcError) as rpc_error_context:
            unknown_rpc(b"")
        self.assertEqual(
            rpc_error_context.exception.code(), grpc.StatusCode.UNIMPLEMENTED
        )

        # Non-Spanner services (e.g. DatabaseAdmin) pass through without Spanner request-ID check.
        admin_rpc = database.spanner_api.transport.grpc_channel.unary_unary(
            "/google.spanner.admin.database.v1.DatabaseAdmin/UpdateDatabaseDdl"
        )
        admin_response = admin_rpc(b"")
        self.assertIsInstance(admin_response, bytes)
        self.assertEqual(len(self.database_admin_service.requests), 1)

        session = database._pool.get()
        try:
            with self.assertRaisesRegex(
                InvalidArgument, "Missing x-goog-spanner-request-id header"
            ):
                list(
                    database.spanner_api.execute_streaming_sql(
                        request={"session": session.name, "sql": "select 1"}
                    )
                )
            with self.assertRaisesRegex(InvalidArgument, "Invalid request ID format"):
                list(
                    database.spanner_api.execute_streaming_sql(
                        request={"session": session.name, "sql": "select 1"},
                        metadata=[("x-goog-spanner-request-id", "not-a-request-id")],
                    )
                )
        finally:
            database._pool.put(session)

    def test_x_goog_request_id_header_interceptor_reset(self):
        add_select1_result()
        interceptor = XGoogRequestIDHeaderInterceptor()
        database = self.create_database(interceptors=[interceptor])

        with database.snapshot() as snapshot:
            self.assertEqual(list(snapshot.execute_sql("select 1")), [[1]])

        self.assertGreaterEqual(len(interceptor.unary_request_ids), 1)
        self.assertEqual(
            [method for method, _ in interceptor.stream_request_ids],
            ["/google.spanner.v1.Spanner/ExecuteStreamingSql"],
        )

        interceptor.reset()
        self.assertEqual(interceptor.unary_request_ids, [])
        self.assertEqual(interceptor.stream_request_ids, [])

        with database.snapshot() as snapshot:
            self.assertEqual(list(snapshot.execute_sql("select 1")), [[1]])

        self.assertEqual(interceptor.unary_request_ids, [])
        self.assertEqual(
            [method for method, _ in interceptor.stream_request_ids],
            ["/google.spanner.v1.Spanner/ExecuteStreamingSql"],
        )


class TestAsyncInterceptorsMockServer(AsyncMockServerTestBase):
    async def test_x_goog_request_id_header_async_interceptor_reset(self):
        add_select1_result()
        interceptor = XGoogRequestIDHeaderAsyncInterceptor()
        database = await self.create_database(interceptors=[interceptor])

        async with database.snapshot() as snapshot:
            results = await snapshot.execute_sql("select 1")
            rows = [row async for row in results]
            self.assertEqual(rows, [[1]])

        self.assertGreaterEqual(len(interceptor.unary_request_ids), 1)
        self.assertEqual(
            [method for method, _ in interceptor.stream_request_ids],
            ["/google.spanner.v1.Spanner/ExecuteStreamingSql"],
        )

        interceptor.reset()
        self.assertEqual(interceptor.unary_request_ids, [])
        self.assertEqual(interceptor.stream_request_ids, [])

        async with database.snapshot() as snapshot:
            results = await snapshot.execute_sql("select 1")
            rows = [row async for row in results]
            self.assertEqual(rows, [[1]])

        self.assertEqual(interceptor.unary_request_ids, [])
        self.assertEqual(
            [method for method, _ in interceptor.stream_request_ids],
            ["/google.spanner.v1.Spanner/ExecuteStreamingSql"],
        )

    async def test_attach_async_interceptors_real_channel_invalid_type_atomicity(self):
        add_select1_result()
        uninitialized_database = AsyncDatabase("uninitialized-db", self.instance)
        self.assertIsNone(uninitialized_database._spanner_api)
        with self.assertRaisesRegex(
            TypeError, "Unsupported async interceptor: XGoogRequestIDHeaderInterceptor"
        ):
            attach_async_interceptors(
                uninitialized_database,
                [
                    XGoogRequestIDHeaderAsyncInterceptor(),
                    XGoogRequestIDHeaderInterceptor(),
                ],
            )
        self.assertIsNone(uninitialized_database._spanner_api)

        database = await self.create_database()
        channel = database.spanner_api.transport.grpc_channel
        before_unary_unary = list(channel._unary_unary_interceptors)
        before_unary_stream = list(channel._unary_stream_interceptors)
        before_stream_unary = list(channel._stream_unary_interceptors)
        before_stream_stream = list(channel._stream_stream_interceptors)

        with self.assertRaisesRegex(
            TypeError, "Unsupported async interceptor: XGoogRequestIDHeaderInterceptor"
        ):
            attach_async_interceptors(
                database,
                [
                    XGoogRequestIDHeaderAsyncInterceptor(),
                    XGoogRequestIDHeaderInterceptor(),
                ],
            )

        self.assertEqual(channel._unary_unary_interceptors, before_unary_unary)
        self.assertEqual(channel._unary_stream_interceptors, before_unary_stream)
        self.assertEqual(channel._stream_unary_interceptors, before_stream_unary)
        self.assertEqual(channel._stream_stream_interceptors, before_stream_stream)

        async with database.snapshot() as snapshot:
            results = await snapshot.execute_sql("select 1")
            rows = [row async for row in results]
            self.assertEqual(rows, [[1]])

    async def test_mock_server_rejects_missing_and_invalid_request_id_header_async(
        self,
    ):
        database = await self.get_database()
        with self.assertRaisesRegex(
            InvalidArgument, "Missing x-goog-spanner-request-id header"
        ):
            await database.spanner_api.batch_create_sessions(
                database=database.name, session_count=1
            )

        for metadata, expected_regex in (
            (
                [("x-goog-spanner-request-id", "not-a-request-id")],
                "Invalid request ID format",
            ),
            (
                [("x-goog-spanner-request-id", "1.2.3")],
                "Invalid request ID format",
            ),
            (
                [("x-goog-spanner-request-id", "1.2.3.4.5.6.7")],
                "Invalid request ID format",
            ),
            (
                [("x-goog-spanner-request-id", "1.12345.1.1.1.1")],
                "Invalid request ID format",
            ),
            (
                [("x-goog-spanner-request-id", "1.0123456789abcdef.bad.1.1.1")],
                "Invalid request ID format",
            ),
            (
                [
                    ("x-goog-spanner-request-id", "1.0123456789abcdef.1.1.1.1"),
                    ("x-goog-spanner-request-id", "1.0123456789abcdef.1.1.1.2"),
                ],
                "Duplicate x-goog-spanner-request-id header",
            ),
        ):
            with self.assertRaisesRegex(InvalidArgument, expected_regex):
                await database.spanner_api.batch_create_sessions(
                    database=database.name,
                    session_count=1,
                    metadata=metadata,
                )

        unknown_rpc = database.spanner_api.transport.grpc_channel.unary_unary(
            "/google.spanner.v1.Spanner/NonExistentMethod"
        )
        with self.assertRaises(grpc.aio.AioRpcError) as rpc_error_context:
            await unknown_rpc(b"")
        self.assertEqual(
            rpc_error_context.exception.code(), grpc.StatusCode.UNIMPLEMENTED
        )

        session = await database._pool.get()
        try:
            with self.assertRaisesRegex(
                InvalidArgument, "Missing x-goog-spanner-request-id header"
            ):
                stream = await database.spanner_api.execute_streaming_sql(
                    request={"session": session.name, "sql": "select 1"}
                )
                async for _ in stream:
                    pass
            with self.assertRaisesRegex(InvalidArgument, "Invalid request ID format"):
                stream = await database.spanner_api.execute_streaming_sql(
                    request={"session": session.name, "sql": "select 1"},
                    metadata=[("x-goog-spanner-request-id", "not-a-request-id")],
                )
                async for _ in stream:
                    pass
        finally:
            await database._pool.put(session)
