import asyncio
import contextlib
import datetime
import threading
from datetime import timezone
from types import SimpleNamespace

import google.api_core.gapic_v1.method
import grpc
import mock
import pytest
from google.api_core.exceptions import (
    Aborted,
    Cancelled,
    NotFound,
    RetryError,
    ServiceUnavailable,
    Unknown,
)
from google.cloud._helpers import UTC, _datetime_to_pb_timestamp
from google.protobuf.duration_pb2 import Duration
from google.protobuf.struct_pb2 import Struct, Value
from google.rpc.error_details_pb2 import RetryInfo

from google.cloud.aio._cross_sync import CrossSync
from google.cloud.spanner_v1 import (
    BeginTransactionRequest,
    CommitRequest,
    CommitResponse,
    CreateSessionRequest,
    DefaultTransactionOptions,
    DeleteSessionRequest,
    ExecuteSqlRequest,
    GetSessionRequest,
    RequestOptions,
    RollbackRequest,
    SpannerClient,
    TransactionOptions,
    TypeCode,
)
from google.cloud.spanner_v1 import Session as SessionRequestProto
from google.cloud.spanner_v1 import Transaction as TransactionPB
from google.cloud.spanner_v1._async import _helpers as async_helpers
from google.cloud.spanner_v1._async.batch import Batch
from google.cloud.spanner_v1._async.database import Database
from google.cloud.spanner_v1._async.snapshot import Snapshot
from google.cloud.spanner_v1._async.transaction import Transaction
from google.cloud.spanner_v1._helpers import (
    _MAX_RETRY_DELAY_SECS,
    AtomicCounter,
    _delay_until_retry,
    _metadata_with_request_id,
)
from google.cloud.spanner_v1._opentelemetry_tracing import (
    GCP_RESOURCE_NAME_PREFIX,
    trace_call,
)
from google.cloud.spanner_v1.keyset import KeySet
from google.cloud.spanner_v1.request_id_header import REQ_RAND_PROCESS_ID
from tests._builders import (
    build_commit_response_pb,
    build_session,
    build_spanner_api,
    build_transaction_pb,
)
from tests._helpers import (
    LIB_VERSION,
    OpenTelemetryBase,
    StatusCode,
    enrich_with_otel_scope,
)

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


TABLE_NAME = "citizens"
COLUMNS = ["email", "first_name", "last_name", "age"]
VALUES = [
    ["phred@exammple.com", "Phred", "Phlyntstone", 32],
    ["bharney@example.com", "Bharney", "Rhubble", 31],
]
KEYS = ["bharney@example.com", "phred@example.com"]
KEYSET = KeySet(keys=KEYS)
TRANSACTION_ID = b"FACEDACE"


def _make_rpc_error(error_cls, trailing_metadata=[]):
    grpc_error = mock.create_autospec(grpc.Call, instance=True)
    grpc_error.trailing_metadata.return_value = trailing_metadata
    return error_cls("error", errors=(grpc_error,))


NTH_CLIENT_ID = AtomicCounter()


def inject_into_mock_database(mockdb):
    setattr(mockdb, "_nth_request", AtomicCounter())
    nth_client_id = NTH_CLIENT_ID.increment()
    setattr(mockdb, "_nth_client_id", nth_client_id)
    channel_id = 1
    setattr(mockdb, "_channel_id", channel_id)

    def metadata_with_request_id(
        nth_request, nth_attempt, prior_metadata=[], span=None
    ):
        # Handle both cases: nth_request as an integer or as a property descriptor
        if isinstance(nth_request, int):
            nth_req = nth_request
        else:
            nth_req = nth_request.fget(mockdb)
        return _metadata_with_request_id(
            nth_client_id,
            channel_id,
            nth_req,
            nth_attempt,
            prior_metadata,
            span,
        )

    setattr(mockdb, "metadata_with_request_id", metadata_with_request_id)

    # Create a property-like object using type() to make it work with mock
    type(mockdb)._next_nth_request = property(
        lambda self: self._nth_request.increment()
    )

    # Use a closure to capture nth_client_id and channel_id
    def make_with_error_augmentation(db_nth_client_id, db_channel_id):
        def with_error_augmentation(
            nth_request, nth_attempt, prior_metadata=[], span=None
        ):
            """Context manager for gRPC calls with error augmentation."""
            from google.cloud.spanner_v1._helpers import (
                _augment_errors_with_request_id,
                _metadata_with_request_id_and_req_id,
            )

            if span is None:
                from google.cloud.spanner_v1._opentelemetry_tracing import (
                    get_current_span,
                )

                span = get_current_span()

            metadata, request_id = _metadata_with_request_id_and_req_id(
                db_nth_client_id,
                db_channel_id,
                nth_request,
                nth_attempt,
                prior_metadata,
                span,
            )

            return metadata, _augment_errors_with_request_id(request_id)

        return with_error_augmentation

    mockdb.with_error_augmentation = make_with_error_augmentation(
        nth_client_id, channel_id
    )

    return mockdb


class AsyncIter:
    def __init__(self, items):
        self.items = items

    async def __aiter__(self):
        for item in self.items:
            yield item


class TestSession(OpenTelemetryBase):
    PROJECT_ID = "project-id"
    INSTANCE_ID = "instance-id"
    INSTANCE_NAME = "projects/" + PROJECT_ID + "/instances/" + INSTANCE_ID
    DATABASE_ID = "database-id"
    DATABASE_NAME = INSTANCE_NAME + "/databases/" + DATABASE_ID
    SESSION_ID = "session-id"
    SESSION_NAME = DATABASE_NAME + "/sessions/" + SESSION_ID
    DATABASE_ROLE = "dummy-role"
    BASE_ATTRIBUTES = {
        "db.type": "spanner",
        "db.url": "spanner.googleapis.com",
        "db.instance": DATABASE_NAME,
        "net.host.name": "spanner.googleapis.com",
        "gcp.client.service": "spanner",
        "gcp.client.version": LIB_VERSION,
        "gcp.client.repo": "googleapis/python-spanner",
        "gcp.resource.name": GCP_RESOURCE_NAME_PREFIX + DATABASE_NAME,
        "cloud.region": "global",
    }
    enrich_with_otel_scope(BASE_ATTRIBUTES)

    def _getTargetClass(self):
        from google.cloud.spanner_v1._async.session import Session

        return Session

    def _make_one(self, *args, **kwargs):
        return self._getTargetClass()(*args, **kwargs)

    @staticmethod
    def _make_database(
        name=DATABASE_NAME,
        database_role=None,
        default_transaction_options=DefaultTransactionOptions(),
    ):
        database = mock.create_autospec(Database, instance=True)
        database.name = name
        database.database_id = name.split("/")[-1]
        database.log_commit_stats = False
        database.database_role = database_role
        database._route_to_leader_enabled = True
        database.default_transaction_options = default_transaction_options
        database._instance = mock.Mock()
        database._instance.instance_id = name.split("/")[3]
        database._instance._client = mock.Mock()
        database._instance._client.project = name.split("/")[1]
        database._instance._client._query_options = ExecuteSqlRequest.QueryOptions(
            optimizer_version="1"
        )
        database._instance._client._client_context = None
        inject_into_mock_database(database)

        return database

    @staticmethod
    def _make_session_pb(name, labels=None, database_role=None):
        return SessionRequestProto(name=name, labels=labels, creator_role=database_role)

    def _make_spanner_api(self):
        return CrossSync.Mock(autospec=SpannerClient, instance=True)

    @CrossSync.pytest
    async def test_constructor_wo_labels(self):
        database = self._make_database()
        session = self._make_one(database)
        self.assertIs(session.session_id, None)
        self.assertIs(session._database, database)
        self.assertEqual(session.labels, {})

    @CrossSync.pytest
    async def test_constructor_w_database_role(self):
        database = self._make_database(database_role=self.DATABASE_ROLE)
        session = self._make_one(database, database_role=self.DATABASE_ROLE)
        self.assertIs(session.session_id, None)
        self.assertIs(session._database, database)
        self.assertEqual(session.database_role, self.DATABASE_ROLE)

    @CrossSync.pytest
    async def test_constructor_wo_database_role(self):
        database = self._make_database()
        session = self._make_one(database)
        self.assertIs(session.session_id, None)
        self.assertIs(session._database, database)
        self.assertIs(session.database_role, None)

    @CrossSync.pytest
    async def test_constructor_w_labels(self):
        database = self._make_database()
        labels = {"foo": "bar"}
        session = self._make_one(database, labels=labels)
        self.assertIs(session.session_id, None)
        self.assertIs(session._database, database)
        self.assertEqual(session.labels, labels)

    @CrossSync.pytest
    async def test___lt___(self):
        database = self._make_database()
        lhs = self._make_one(database)
        lhs._session_id = b"123"
        rhs = self._make_one(database)
        rhs._session_id = b"234"
        self.assertTrue(lhs < rhs)

    @CrossSync.pytest
    async def test_name_property_wo_session_id(self):
        database = self._make_database()
        session = self._make_one(database)

        with pytest.raises(ValueError):
            (session.name)

    @CrossSync.pytest
    async def test_name_property_w_session_id(self):
        database = self._make_database()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID
        self.assertEqual(session.name, self.SESSION_NAME)

    @CrossSync.pytest
    async def test_create_w_session_id(self):
        database = self._make_database()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        with pytest.raises(ValueError):
            await session.create()

        self.assertNoSpans()

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_create_w_database_role(self, mock_region):
        session_pb = self._make_session_pb(
            self.SESSION_NAME, database_role=self.DATABASE_ROLE
        )
        gax_api = self._make_spanner_api()
        gax_api.create_session.return_value = session_pb
        database = self._make_database(database_role=self.DATABASE_ROLE)
        database.spanner_api = gax_api
        session = self._make_one(database, database_role=self.DATABASE_ROLE)

        await session.create()

        self.assertEqual(session.session_id, self.SESSION_ID)
        self.assertEqual(session.database_role, self.DATABASE_ROLE)
        session_template = SessionRequestProto(creator_role=self.DATABASE_ROLE)

        request = CreateSessionRequest(
            database=database.name,
            session=session_template,
        )

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.create_session.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        self.assertSpanAttributes(
            "CloudSpanner.CreateSession",
            attributes=dict(
                TestSession.BASE_ATTRIBUTES, x_goog_spanner_request_id=req_id
            ),
        )

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_create_session_span_annotations(self, mock_region):
        session_pb = self._make_session_pb(
            self.SESSION_NAME, database_role=self.DATABASE_ROLE
        )

        gax_api = self._make_spanner_api()
        gax_api.create_session.return_value = session_pb
        database = self._make_database(database_role=self.DATABASE_ROLE)
        database.spanner_api = gax_api
        session = self._make_one(database, database_role=self.DATABASE_ROLE)

        with trace_call("TestSessionSpan", session) as span:
            await session.create()

            self.assertEqual(session.session_id, self.SESSION_ID)
            self.assertEqual(session.database_role, self.DATABASE_ROLE)
            session_template = SessionRequestProto(creator_role=self.DATABASE_ROLE)

            request = CreateSessionRequest(
                database=database.name,
                session=session_template,
            )

            gax_api.create_session.assert_called_once_with(
                request=request,
                metadata=[
                    ("google-cloud-resource-prefix", database.name),
                    ("x-goog-spanner-route-to-leader", "true"),
                    (
                        "x-goog-spanner-request-id",
                        f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                    ),
                ],
                retry=None,
                timeout=None,
            )

            wantEventNames = ["Creating Session"]
            self.assertSpanEvents("TestSessionSpan", wantEventNames, span)

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_create_wo_database_role(self, mock_region):
        session_pb = self._make_session_pb(self.SESSION_NAME)
        gax_api = self._make_spanner_api()
        gax_api.create_session.return_value = session_pb
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        await session.create()

        self.assertEqual(session.session_id, self.SESSION_ID)
        self.assertIsNone(session.database_role)

        request = CreateSessionRequest(
            database=database.name,
        )

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.create_session.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

        self.assertSpanAttributes(
            "CloudSpanner.CreateSession",
            attributes=dict(
                TestSession.BASE_ATTRIBUTES, x_goog_spanner_request_id=req_id
            ),
        )

    async def _assert_create_with_database_role(
        self,
        *,
        db_role,
        session_role,
        expected_creator_role,
    ):
        with mock.patch(
            "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
            return_value="global",
        ):
            session_pb = self._make_session_pb(
                self.SESSION_NAME, database_role=expected_creator_role
            )
            gax_api = self._make_spanner_api()
            gax_api.create_session.return_value = session_pb
            database = self._make_database(database_role=db_role)
            database.spanner_api = gax_api
            session = self._make_one(database, database_role=session_role)

            await session.create()

            self.assertEqual(session.session_id, self.SESSION_ID)
            self.assertEqual(session.database_role, session_role)
            if expected_creator_role is not None:
                request = CreateSessionRequest(
                    database=database.name,
                    session=SessionRequestProto(creator_role=expected_creator_role),
                )
            else:
                request = CreateSessionRequest(database=database.name)
            req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
            gax_api.create_session.assert_called_once_with(
                request=request,
                metadata=[
                    ("google-cloud-resource-prefix", database.name),
                    ("x-goog-spanner-route-to-leader", "true"),
                    ("x-goog-spanner-request-id", req_id),
                ],
                retry=None,
                timeout=None,
            )

    @CrossSync.pytest
    async def test_create_w_session_database_role_only(self):
        await self._assert_create_with_database_role(
            db_role=None,
            session_role="session-role",
            expected_creator_role="session-role",
        )

    @CrossSync.pytest
    async def test_create_w_session_database_role_overrides_database_role(self):
        await self._assert_create_with_database_role(
            db_role="database-role",
            session_role="session-role",
            expected_creator_role="session-role",
        )

    @CrossSync.pytest
    async def test_create_w_database_role_fallback_when_session_role_none(self):
        await self._assert_create_with_database_role(
            db_role=self.DATABASE_ROLE,
            session_role=None,
            expected_creator_role=self.DATABASE_ROLE,
        )

    @CrossSync.pytest
    async def test_create_w_empty_session_role_falls_back_to_database_role(self):
        await self._assert_create_with_database_role(
            db_role=self.DATABASE_ROLE,
            session_role="",
            expected_creator_role=self.DATABASE_ROLE,
        )

    @CrossSync.pytest
    async def test_create_w_empty_database_role_omits_session(self):
        await self._assert_create_with_database_role(
            db_role="",
            session_role="",
            expected_creator_role=None,
        )

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_create_ok(self, mock_region):
        session_pb = self._make_session_pb(self.SESSION_NAME)
        gax_api = self._make_spanner_api()
        gax_api.create_session.return_value = session_pb
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)

        await session.create()

        self.assertEqual(session.session_id, self.SESSION_ID)

        request = CreateSessionRequest(
            database=database.name,
        )

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.create_session.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        self.assertSpanAttributes(
            "CloudSpanner.CreateSession",
            attributes=dict(
                TestSession.BASE_ATTRIBUTES, x_goog_spanner_request_id=req_id
            ),
        )

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_create_w_labels(self, mock_region):
        labels = {"foo": "bar"}
        session_pb = self._make_session_pb(self.SESSION_NAME, labels=labels)
        gax_api = self._make_spanner_api()
        gax_api.create_session.return_value = session_pb
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database, labels=labels)

        await session.create()

        self.assertEqual(session.session_id, self.SESSION_ID)

        request = CreateSessionRequest(
            database=database.name,
            session=SessionRequestProto(labels=labels),
        )

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.create_session.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        self.assertSpanAttributes(
            "CloudSpanner.CreateSession",
            attributes=dict(
                TestSession.BASE_ATTRIBUTES, foo="bar", x_goog_spanner_request_id=req_id
            ),
        )

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_create_error(self, mock_region):
        gax_api = self._make_spanner_api()
        gax_api.create_session.side_effect = Unknown("error")
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)

        # Exception has request_id attribute added
        with pytest.raises(Unknown) as cm:
            await session.create()
        # Verify the exception has request_id attribute
        self.assertTrue(hasattr(cm.value, "request_id"))

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        self.assertSpanAttributes(
            "CloudSpanner.CreateSession",
            status=StatusCode.ERROR,
            attributes=dict(
                TestSession.BASE_ATTRIBUTES, x_goog_spanner_request_id=req_id
            ),
        )

    @CrossSync.pytest
    async def test_exists_wo_session_id(self):
        database = self._make_database()
        session = self._make_one(database)
        self.assertFalse(await session.exists())

        self.assertNoSpans()

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_exists_hit(self, mock_region):
        session_pb = self._make_session_pb(self.SESSION_NAME)
        gax_api = self._make_spanner_api()
        gax_api.get_session.return_value = session_pb
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        self.assertTrue(await session.exists())

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.get_session.assert_called_once_with(
            request=GetSessionRequest(name=self.SESSION_NAME),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        self.assertSpanAttributes(
            "CloudSpanner.GetSession",
            attributes=dict(
                TestSession.BASE_ATTRIBUTES,
                session_found=True,
                x_goog_spanner_request_id=req_id,
            ),
        )

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_exists_miss(self, mock_region):
        gax_api = self._make_spanner_api()
        gax_api.get_session.side_effect = NotFound("testing")
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        self.assertFalse(await session.exists())

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.get_session.assert_called_once_with(
            request=GetSessionRequest(name=self.SESSION_NAME),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        self.assertSpanAttributes(
            "CloudSpanner.GetSession",
            attributes=dict(
                TestSession.BASE_ATTRIBUTES,
                session_found=False,
                x_goog_spanner_request_id=req_id,
            ),
        )

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_exists_error(self, mock_region):
        gax_api = self._make_spanner_api()
        gax_api.get_session.side_effect = Unknown("testing")
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        # Exception has request_id attribute added
        with pytest.raises(Unknown) as cm:
            await session.exists()
        # Verify the exception has request_id attribute
        self.assertTrue(hasattr(cm.value, "request_id"))

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.get_session.assert_called_once_with(
            request=GetSessionRequest(name=self.SESSION_NAME),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        self.assertSpanAttributes(
            "CloudSpanner.GetSession",
            status=StatusCode.ERROR,
            attributes=dict(
                TestSession.BASE_ATTRIBUTES, x_goog_spanner_request_id=req_id
            ),
        )

    @CrossSync.pytest
    async def test_ping_wo_session_id(self):
        database = self._make_database()
        session = self._make_one(database)
        with pytest.raises(ValueError):
            await session.ping()

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_ping_hit(self, mock_region):
        gax_api = self._make_spanner_api()
        gax_api.execute_sql.return_value = "1"
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        await session.ping()

        request = ExecuteSqlRequest(
            session=self.SESSION_NAME,
            sql="SELECT 1",
        )

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.execute_sql.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        self.assertSpanAttributes(
            "CloudSpanner.Session.ping",
            attributes=dict(self.BASE_ATTRIBUTES, x_goog_spanner_request_id=req_id),
        )

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_ping_invokes_metrics_capture(self, mock_region):
        gax_api = self._make_spanner_api()
        gax_api.execute_sql.return_value = "1"
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        with mock.patch(
            "google.cloud.spanner_v1._async.session.MetricsCapture"
        ) as mock_capture:
            await session.ping()
            mock_capture.assert_called_once_with(session._resource_info)

    def test_resource_info_fallback_when_database_lacks_resource_info(self):
        database = mock.Mock(spec=["_instance", "database_id"])
        database.database_id = "test-db"
        instance = mock.Mock(spec=["_client", "instance_id"])
        instance.instance_id = "test-inst"
        client = mock.Mock(spec=["project"])
        client.project = "test-proj"
        instance._client = client
        database._instance = instance

        session = self._make_one(database)
        self.assertEqual(
            session._resource_info,
            {"project": "test-proj", "instance": "test-inst", "database": "test-db"},
        )

        session._database = None
        self.assertIsNone(session._resource_info)

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_ping_miss(self, mock_region):
        gax_api = self._make_spanner_api()
        gax_api.execute_sql.side_effect = NotFound("testing")
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        with pytest.raises(NotFound):
            await session.ping()

        request = ExecuteSqlRequest(
            session=self.SESSION_NAME,
            sql="SELECT 1",
        )

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.execute_sql.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        self.assertSpanAttributes(
            "CloudSpanner.Session.ping",
            status=StatusCode.ERROR,
            attributes=dict(self.BASE_ATTRIBUTES, x_goog_spanner_request_id=req_id),
        )

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_ping_error(self, mock_region):
        gax_api = self._make_spanner_api()
        gax_api.execute_sql.side_effect = Unknown("testing")
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        with pytest.raises(Unknown):
            await session.ping()

        request = ExecuteSqlRequest(
            session=self.SESSION_NAME,
            sql="SELECT 1",
        )

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.execute_sql.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        self.assertSpanAttributes(
            "CloudSpanner.Session.ping",
            status=StatusCode.ERROR,
            attributes=dict(self.BASE_ATTRIBUTES, x_goog_spanner_request_id=req_id),
        )

    @CrossSync.pytest
    async def test_delete_wo_session_id(self):
        database = self._make_database()
        session = self._make_one(database)

        with pytest.raises(ValueError):
            await session.delete()

        self.assertNoSpans()

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_delete_hit(self, mock_region):
        gax_api = self._make_spanner_api()
        gax_api.delete_session.return_value = None
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        await session.delete()

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.delete_session.assert_called_once_with(
            request=DeleteSessionRequest(name=self.SESSION_NAME),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        attrs = {"session.id": session._session_id, "session.name": session.name}
        attrs.update(TestSession.BASE_ATTRIBUTES)
        self.assertSpanAttributes(
            "CloudSpanner.DeleteSession",
            attributes=dict(attrs, x_goog_spanner_request_id=req_id),
        )

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_delete_miss(self, mock_region):
        gax_api = self._make_spanner_api()
        gax_api.delete_session.side_effect = NotFound("testing")
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        with pytest.raises(NotFound):
            await session.delete()

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.delete_session.assert_called_once_with(
            request=DeleteSessionRequest(name=self.SESSION_NAME),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        attrs = {
            "session.id": session._session_id,
            "session.name": session.name,
            "x_goog_spanner_request_id": req_id,
        }
        attrs.update(TestSession.BASE_ATTRIBUTES)

        self.assertSpanAttributes(
            "CloudSpanner.DeleteSession",
            status=StatusCode.ERROR,
            attributes=attrs,
        )

    @mock.patch(
        "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
        return_value="global",
    )
    @CrossSync.pytest
    async def test_delete_error(self, mock_region):
        gax_api = self._make_spanner_api()
        gax_api.delete_session.side_effect = Unknown("testing")
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        with pytest.raises(Unknown):
            await session.delete()

        req_id = f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1"
        gax_api.delete_session.assert_called_once_with(
            request=DeleteSessionRequest(name=self.SESSION_NAME),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                (
                    "x-goog-spanner-request-id",
                    req_id,
                ),
            ],
            retry=None,
            timeout=None,
        )

        attrs = {
            "session.id": session._session_id,
            "session.name": session.name,
            "x_goog_spanner_request_id": req_id,
        }
        attrs.update(TestSession.BASE_ATTRIBUTES)

        self.assertSpanAttributes(
            "CloudSpanner.DeleteSession",
            status=StatusCode.ERROR,
            attributes=attrs,
        )

    @CrossSync.pytest
    async def test_snapshot_not_created(self):
        database = self._make_database()
        session = self._make_one(database)

        with pytest.raises(ValueError):
            session.snapshot()

    @CrossSync.pytest
    async def test_snapshot_created(self):
        database = self._make_database()
        session = self._make_one(database)
        session._session_id = "DEADBEEF"  # emulate 'await session.create()'

        snapshot = session.snapshot()

        self.assertIsInstance(snapshot, Snapshot)
        self.assertIs(snapshot._session, session)
        self.assertTrue(snapshot._strong)
        self.assertFalse(snapshot._multi_use)

    @CrossSync.pytest
    async def test_snapshot_created_w_multi_use(self):
        database = self._make_database()
        session = self._make_one(database)
        session._session_id = "DEADBEEF"  # emulate 'await session.create()'

        snapshot = session.snapshot(multi_use=True)

        self.assertIsInstance(snapshot, Snapshot)
        self.assertTrue(snapshot._session is session)
        self.assertTrue(snapshot._strong)
        self.assertTrue(snapshot._multi_use)

    @CrossSync.pytest
    async def test_read_not_created(self):
        TABLE_NAME = "citizens"
        COLUMNS = ["email", "first_name", "last_name", "age"]
        KEYS = ["bharney@example.com", "phred@example.com"]
        KEYSET = KeySet(keys=KEYS)
        database = self._make_database()
        session = self._make_one(database)

        with pytest.raises(ValueError):
            await session.read(TABLE_NAME, COLUMNS, KEYSET)

    @CrossSync.pytest
    async def test_read(self):
        TABLE_NAME = "citizens"
        COLUMNS = ["email", "first_name", "last_name", "age"]
        KEYS = ["bharney@example.com", "phred@example.com"]
        KEYSET = KeySet(keys=KEYS)
        INDEX = "email-address-index"
        LIMIT = 20
        database = self._make_database()
        session = self._make_one(database)
        session._session_id = "DEADBEEF"

        with mock.patch(
            "google.cloud.spanner_v1._async.session.Snapshot", autospec=True
        ) as snapshot:
            found = await session.read(
                TABLE_NAME, COLUMNS, KEYSET, index=INDEX, limit=LIMIT
            )

        self.assertIs(found, snapshot.return_value.read.return_value)

        snapshot.return_value.read.assert_called_once_with(
            TABLE_NAME,
            COLUMNS,
            KEYSET,
            INDEX,
            LIMIT,
            column_info=None,
        )

    @CrossSync.pytest
    async def test_execute_sql_not_created(self):
        SQL = "SELECT first_name, age FROM citizens"
        database = self._make_database()
        session = self._make_one(database)

        with pytest.raises(ValueError):
            await session.execute_sql(SQL)

    @CrossSync.pytest
    async def test_execute_sql_defaults(self):
        SQL = "SELECT first_name, age FROM citizens"
        database = self._make_database()
        session = self._make_one(database)
        session._session_id = "DEADBEEF"

        with mock.patch(
            "google.cloud.spanner_v1._async.session.Snapshot", autospec=True
        ) as snapshot:
            found = await session.execute_sql(SQL)

        self.assertIs(found, snapshot.return_value.execute_sql.return_value)

        snapshot.return_value.execute_sql.assert_called_once_with(
            SQL,
            None,
            None,
            None,
            query_options=None,
            request_options=None,
            timeout=google.api_core.gapic_v1.method.DEFAULT,
            retry=google.api_core.gapic_v1.method.DEFAULT,
            column_info=None,
        )

    @CrossSync.pytest
    async def test_execute_sql_non_default_retry(self):
        SQL = "SELECT first_name, age FROM citizens"
        database = self._make_database()
        session = self._make_one(database)
        session._session_id = "DEADBEEF"

        params = Struct(fields={"foo": Value(string_value="bar")})
        param_types = {"foo": TypeCode.STRING}

        with mock.patch(
            "google.cloud.spanner_v1._async.session.Snapshot", autospec=True
        ) as snapshot:
            found = await session.execute_sql(
                SQL, params, param_types, "PLAN", retry=None, timeout=None
            )

        self.assertIs(found, snapshot.return_value.execute_sql.return_value)

        snapshot.return_value.execute_sql.assert_called_once_with(
            SQL,
            params,
            param_types,
            "PLAN",
            query_options=None,
            request_options=None,
            timeout=None,
            retry=None,
            column_info=None,
        )

    @CrossSync.pytest
    async def test_execute_sql_explicit(self):
        SQL = "SELECT first_name, age FROM citizens"
        database = self._make_database()
        session = self._make_one(database)
        session._session_id = "DEADBEEF"

        params = Struct(fields={"foo": Value(string_value="bar")})
        param_types = {"foo": TypeCode.STRING}

        with mock.patch(
            "google.cloud.spanner_v1._async.session.Snapshot", autospec=True
        ) as snapshot:
            found = await session.execute_sql(SQL, params, param_types, "PLAN")

        self.assertIs(found, snapshot.return_value.execute_sql.return_value)

        snapshot.return_value.execute_sql.assert_called_once_with(
            SQL,
            params,
            param_types,
            "PLAN",
            query_options=None,
            request_options=None,
            timeout=google.api_core.gapic_v1.method.DEFAULT,
            retry=google.api_core.gapic_v1.method.DEFAULT,
            column_info=None,
        )

    @CrossSync.pytest
    async def test_batch_not_created(self):
        database = self._make_database()
        session = self._make_one(database)

        with pytest.raises(ValueError):
            session.batch()

    @CrossSync.pytest
    async def test_batch_created(self):
        database = self._make_database()
        session = self._make_one(database)
        session._session_id = "DEADBEEF"

        batch = session.batch()

        self.assertIsInstance(batch, Batch)
        self.assertIs(batch._session, session)

    @CrossSync.pytest
    async def test_transaction_not_created(self):
        database = self._make_database()
        session = self._make_one(database)

        with pytest.raises(ValueError):
            session.transaction()

    @CrossSync.pytest
    async def test_transaction_created(self):
        database = self._make_database()
        session = self._make_one(database)
        session._session_id = "DEADBEEF"

        transaction = session.transaction()

        self.assertIsInstance(transaction, Transaction)
        self.assertIs(transaction._session, session)

    @CrossSync.pytest
    async def test_transaction_with_previous_transaction_id(self):
        database = self._make_database()
        previous_transaction_id = b"previous-transaction-id"

        multiplexed_session = self._make_one(database, is_multiplexed=True)
        multiplexed_session._session_id = "DEADBEEF"
        multiplexed_transaction = multiplexed_session.transaction(
            _previous_transaction_id=previous_transaction_id
        )
        self.assertEqual(
            multiplexed_transaction._build_transaction_options_pb().read_write.multiplexed_session_previous_transaction_id,
            previous_transaction_id,
        )

        regular_session = self._make_one(database, is_multiplexed=False)
        regular_session._session_id = "DEADBEEF"
        regular_transaction = regular_session.transaction(
            _previous_transaction_id=previous_transaction_id
        )
        self.assertEqual(
            regular_transaction._build_transaction_options_pb().read_write.multiplexed_session_previous_transaction_id,
            b"",
        )

        with self.assertRaisesRegex(TypeError, r"positional arguments"):
            multiplexed_session.transaction(None, previous_transaction_id)

    @CrossSync.pytest
    async def test_run_in_transaction_callback_raises_non_gax_error(self):
        TABLE_NAME = "citizens"
        COLUMNS = ["email", "first_name", "last_name", "age"]
        VALUES = [
            ["phred@exammple.com", "Phred", "Phlyntstone", 32],
            ["bharney@example.com", "Bharney", "Rhubble", 31],
        ]
        TRANSACTION_ID = b"FACEDACE"
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.rollback.return_value = None
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        class Testing(Exception):
            pass

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)
            raise Testing()

        with pytest.raises(Testing):
            await session.run_in_transaction(unit_of_work)

        self.assertEqual(len(called_with), 1)
        txn, args, kw = called_with[0]
        self.assertIsInstance(txn, Transaction)
        self.assertIsNone(txn.committed)
        self.assertTrue(txn.rolled_back)
        self.assertEqual(args, ())
        self.assertEqual(kw, {})
        # Transaction only has mutation operations.
        # Exception was raised before commit, hence transaction did not begin.
        # Therefore rollback and begin transaction were not called.
        gax_api.rollback.assert_not_called()
        gax_api.begin_transaction.assert_not_called()

    @CrossSync.pytest
    async def test_run_in_transaction_callback_raises_non_abort_rpc_error(self):
        TABLE_NAME = "citizens"
        COLUMNS = ["email", "first_name", "last_name", "age"]
        VALUES = [
            ["phred@exammple.com", "Phred", "Phlyntstone", 32],
            ["bharney@example.com", "Bharney", "Rhubble", 31],
        ]
        gax_api = self._make_spanner_api()
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)
            raise Cancelled("error")

        with pytest.raises(Cancelled, match="error"):
            await session.run_in_transaction(unit_of_work)

        self.assertEqual(len(called_with), 1)
        txn, args, kw = called_with[0]
        self.assertIsInstance(txn, Transaction)
        self.assertIsNone(txn.committed)
        self.assertTrue(txn.rolled_back)
        self.assertEqual(args, ())
        self.assertEqual(kw, {})

        # Transaction only buffered mutations and never started on the server,
        # so cleanup marks it rolled back locally without sending Rollback RPC.
        gax_api.rollback.assert_not_called()
        gax_api.begin_transaction.assert_not_called()

    @CrossSync.pytest
    async def test_run_in_transaction_retry_callback_raises_abort(self):
        session = build_session()
        database = session._database

        # Build API responses.
        api = database.spanner_api
        begin_transaction = api.begin_transaction
        streaming_read = api.streaming_read
        streaming_read.side_effect = [_make_rpc_error(Aborted), AsyncIter([])]

        # Run in transaction.
        async def unit_of_work(transaction):
            await transaction.begin()
            async for _ in await transaction.read(TABLE_NAME, COLUMNS, KEYSET):
                pass

        await session.create()
        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.asyncio.sleep"
        ) as sleep_mock:
            await session.run_in_transaction(unit_of_work)

        self.assertEqual(begin_transaction.call_count, 2)
        sleep_mock.assert_called_once()

        begin_transaction.assert_called_with(
            request=BeginTransactionRequest(
                session=session.name,
                options=TransactionOptions(read_write=TransactionOptions.ReadWrite()),
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.4.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_retry_callback_raises_abort_multiplexed(self):
        session = build_session(is_multiplexed=True)
        database = session._database
        api = database.spanner_api

        # Build API responses
        previous_transaction_id = b"transaction-id"
        begin_transaction = api.begin_transaction
        begin_transaction.return_value = build_transaction_pb(
            id=previous_transaction_id
        )

        streaming_read = api.streaming_read
        streaming_read.side_effect = [_make_rpc_error(Aborted), AsyncIter([])]

        # Run in transaction.
        async def unit_of_work(transaction):
            await transaction.begin()
            async for _ in await transaction.read(TABLE_NAME, COLUMNS, KEYSET):
                pass

        await session.create()
        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.asyncio.sleep"
        ) as sleep_mock:
            await session.run_in_transaction(unit_of_work)

        # Verify retried BeginTransaction API call.
        self.assertEqual(begin_transaction.call_count, 2)
        sleep_mock.assert_called_once()

        begin_transaction.assert_called_with(
            request=BeginTransactionRequest(
                session=session.name,
                options=TransactionOptions(
                    read_write=TransactionOptions.ReadWrite(
                        multiplexed_session_previous_transaction_id=previous_transaction_id
                    )
                ),
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.4.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_retry_commit_raises_abort_multiplexed(self):
        session = build_session(is_multiplexed=True)
        database = session._database

        # Build API responses
        api = database.spanner_api
        previous_transaction_id = b"transaction-id"
        begin_transaction = api.begin_transaction
        begin_transaction.return_value = build_transaction_pb(
            id=previous_transaction_id
        )

        commit = api.commit
        commit.side_effect = [_make_rpc_error(Aborted), build_commit_response_pb()]

        # Run in transaction.
        async def unit_of_work(transaction):
            await transaction.begin()
            async for _ in await transaction.read(TABLE_NAME, COLUMNS, KEYSET):
                pass

        await session.create()
        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.asyncio.sleep"
        ) as sleep_mock:
            await session.run_in_transaction(unit_of_work)

        # Verify retried BeginTransaction API call.
        self.assertEqual(begin_transaction.call_count, 2)
        sleep_mock.assert_called_once()

        begin_transaction.assert_called_with(
            request=BeginTransactionRequest(
                session=session.name,
                options=TransactionOptions(
                    read_write=TransactionOptions.ReadWrite(
                        multiplexed_session_previous_transaction_id=previous_transaction_id
                    )
                ),
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.5.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_args_w_kwargs_wo_abort(self):
        VALUES = [
            ["phred@exammple.com", "Phred", "Phlyntstone", 32],
            ["bharney@example.com", "Bharney", "Rhubble", 31],
        ]
        TRANSACTION_ID = b"FACEDACE"
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        response = CommitResponse(commit_timestamp=now_pb)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.return_value = response
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)
            return 42

        return_value = await session.run_in_transaction(
            unit_of_work, "abc", some_arg="def"
        )

        self.assertEqual(len(called_with), 1)
        txn, args, kw = called_with[0]
        self.assertIsInstance(txn, Transaction)
        self.assertEqual(return_value, 42)
        self.assertEqual(args, ("abc",))
        self.assertEqual(kw, {"some_arg": "def"})

        expected_options = TransactionOptions(read_write=TransactionOptions.ReadWrite())
        gax_api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
        )
        gax_api.commit.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_commit_error(self):
        TABLE_NAME = "citizens"
        COLUMNS = ["email", "first_name", "last_name", "age"]
        VALUES = [
            ["phred@exammple.com", "Phred", "Phlyntstone", 32],
            ["bharney@example.com", "Bharney", "Rhubble", 31],
        ]
        database = self._make_database()

        api = database.spanner_api = build_spanner_api()
        begin_transaction = api.begin_transaction
        commit = api.commit

        commit.side_effect = Unknown("error")

        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)

        # Exception has request_id attribute added
        with pytest.raises(Unknown) as context:
            await session.run_in_transaction(unit_of_work)
        self.assertTrue(hasattr(context.value, "request_id"))

        self.assertEqual(len(called_with), 1)
        txn, args, kw = called_with[0]
        self.assertEqual(txn.committed, None)
        self.assertEqual(args, ())
        self.assertEqual(kw, {})

        begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=session.name,
                options=TransactionOptions(read_write=TransactionOptions.ReadWrite()),
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

        api.commit.assert_called_once_with(
            request=CommitRequest(
                session=session.name,
                mutations=txn._mutations,
                transaction_id=begin_transaction.return_value.id,
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_abort_no_retry_metadata(self):
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        aborted = _make_rpc_error(Aborted, trailing_metadata=[])
        response = CommitResponse(commit_timestamp=now_pb)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = [aborted, response]
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)
            return "answer"

        return_value = await session.run_in_transaction(
            unit_of_work, "abc", some_arg="def", default_retry_delay=0
        )

        self.assertEqual(len(called_with), 2)
        for index, (txn, args, kw) in enumerate(called_with):
            self.assertIsInstance(txn, Transaction)
            self.assertEqual(return_value, "answer")
            self.assertEqual(args, ("abc",))
            self.assertEqual(kw, {"some_arg": "def"})

        self.assertEqual(
            gax_api.begin_transaction.call_args_list,
            [
                mock.call(
                    request=BeginTransactionRequest(
                        session=session.name,
                        options=TransactionOptions(
                            read_write=TransactionOptions.ReadWrite()
                        ),
                    ),
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=BeginTransactionRequest(
                        session=session.name,
                        options=TransactionOptions(
                            read_write=TransactionOptions.ReadWrite()
                        ),
                    ),
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.3.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
            ],
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
        )
        self.assertEqual(
            gax_api.commit.call_args_list,
            [
                mock.call(
                    request=request,
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=request,
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.4.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
            ],
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_abort_w_retry_metadata(self):
        RETRY_SECONDS = 12
        RETRY_NANOS = 3456
        retry_info = RetryInfo(
            retry_delay=Duration(seconds=RETRY_SECONDS, nanos=RETRY_NANOS)
        )
        trailing_metadata = [
            ("google.rpc.retryinfo-bin", retry_info.SerializeToString())
        ]
        aborted = _make_rpc_error(Aborted, trailing_metadata=trailing_metadata)
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        response = CommitResponse(commit_timestamp=now_pb)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = [aborted, response]
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)

        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            await session.run_in_transaction(unit_of_work, "abc", some_arg="def")

        sleep_mock.assert_called_once_with(RETRY_SECONDS + RETRY_NANOS / 1.0e9)
        self.assertEqual(len(called_with), 2)

        for index, (txn, args, kw) in enumerate(called_with):
            self.assertIsInstance(txn, Transaction)
            if index == 1:
                self.assertEqual(txn.committed, now)
            else:
                self.assertIsNone(txn.committed)
            self.assertEqual(args, ("abc",))
            self.assertEqual(kw, {"some_arg": "def"})

        self.assertEqual(
            gax_api.begin_transaction.call_args_list,
            [
                mock.call(
                    request=BeginTransactionRequest(
                        session=session.name,
                        options=TransactionOptions(
                            read_write=TransactionOptions.ReadWrite()
                        ),
                    ),
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=BeginTransactionRequest(
                        session=session.name,
                        options=TransactionOptions(
                            read_write=TransactionOptions.ReadWrite()
                        ),
                    ),
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.3.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
            ],
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
        )
        self.assertEqual(
            gax_api.commit.call_args_list,
            [
                mock.call(
                    request=request,
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=request,
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.4.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
            ],
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_callback_raises_abort_wo_metadata(self):
        RETRY_SECONDS = 1
        RETRY_NANOS = 3456
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        response = CommitResponse(commit_timestamp=now_pb)
        retry_info = RetryInfo(
            retry_delay=Duration(seconds=RETRY_SECONDS, nanos=RETRY_NANOS)
        )
        trailing_metadata = [
            ("google.rpc.retryinfo-bin", retry_info.SerializeToString())
        ]
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = [response]
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            if len(called_with) < 2:
                raise _make_rpc_error(Aborted, trailing_metadata)
            txn.insert(TABLE_NAME, COLUMNS, VALUES)

        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            await session.run_in_transaction(unit_of_work)

        sleep_mock.assert_called_once_with(RETRY_SECONDS + RETRY_NANOS / 1.0e9)
        self.assertEqual(len(called_with), 2)
        for index, (txn, args, kw) in enumerate(called_with):
            self.assertIsInstance(txn, Transaction)
            if index == 0:
                self.assertIsNone(txn.committed)
            else:
                self.assertEqual(txn.committed, now)
            self.assertEqual(args, ())
            self.assertEqual(kw, {})

        expected_options = TransactionOptions(read_write=TransactionOptions.ReadWrite())

        # First call was aborted before commit operation, therefore no begin rpc was made during first attempt.
        gax_api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
        )
        gax_api.commit.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_abort_w_retry_metadata_deadline(self):
        RETRY_SECONDS = 1
        RETRY_NANOS = 3456
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        response = CommitResponse(commit_timestamp=now_pb)
        retry_info = RetryInfo(
            retry_delay=Duration(seconds=RETRY_SECONDS, nanos=RETRY_NANOS)
        )
        trailing_metadata = [
            ("google.rpc.retryinfo-bin", retry_info.SerializeToString())
        ]
        aborted = _make_rpc_error(Aborted, trailing_metadata=trailing_metadata)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = [aborted, response]
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)

        main_thread = threading.current_thread()
        _results = [1, 1.5]

        # retry once w/ timeout_secs=1
        def _time():
            if threading.current_thread() is main_thread:
                if len(_results) > 1:
                    return _results.pop(0)
                return _results[0]
            return 1.0

        with mock.patch("google.cloud.spanner_v1._async._helpers.time.time", _time):
            with mock.patch(
                "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
                new_callable=mock.AsyncMock,
            ) as sleep_mock:
                # Exception has request_id attribute added
                with pytest.raises(Aborted) as context:
                    await session.run_in_transaction(
                        unit_of_work, "abc", timeout_secs=1
                    )
                self.assertTrue(hasattr(context.value, "request_id"))

        sleep_mock.assert_not_called()

        self.assertEqual(len(called_with), 1)
        txn, args, kw = called_with[0]
        self.assertIsInstance(txn, Transaction)
        self.assertIsNone(txn.committed)
        self.assertEqual(args, ("abc",))
        self.assertEqual(kw, {})

        expected_options = TransactionOptions(read_write=TransactionOptions.ReadWrite())
        gax_api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
        )
        gax_api.commit.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_timeout(self):
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        aborted = _make_rpc_error(Aborted, trailing_metadata=[])
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = aborted
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)

        main_thread = threading.current_thread()
        current_time = 1.0

        def fake_time():
            return current_time if threading.current_thread() is main_thread else 1.0

        async def fake_sleep(seconds):
            nonlocal current_time
            current_time += seconds

        with (
            mock.patch("google.cloud.spanner_v1._async._helpers.time.time", fake_time),
            mock.patch(
                "google.cloud.spanner_v1._helpers.random.random", return_value=0
            ),
            mock.patch(
                "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
                side_effect=fake_sleep,
            ) as sleep_mock,
        ):
            # Exception has request_id attribute added
            with pytest.raises(Aborted) as context:
                await session.run_in_transaction(unit_of_work, timeout_secs=0.06)
            self.assertTrue(hasattr(context.value, "request_id"))

        # unpacking call args into list
        call_args = [call_[0][0] for call_ in sleep_mock.call_args_list]
        self.assertEqual(len(call_args), 3)
        self.assertAlmostEqual(call_args[0], 0.01)
        self.assertAlmostEqual(call_args[1], 0.013)
        self.assertAlmostEqual(call_args[2], 0.0169)
        self.assertEqual(sleep_mock.call_count, 3)

        self.assertEqual(len(called_with), 4)
        for txn, args, kw in called_with:
            self.assertIsInstance(txn, Transaction)
            self.assertIsNone(txn.committed)
            self.assertEqual(args, ())
            self.assertEqual(kw, {})

        self.assertEqual(
            gax_api.begin_transaction.call_args_list,
            [
                mock.call(
                    request=BeginTransactionRequest(
                        session=session.name,
                        options=TransactionOptions(
                            read_write=TransactionOptions.ReadWrite()
                        ),
                    ),
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=BeginTransactionRequest(
                        session=session.name,
                        options=TransactionOptions(
                            read_write=TransactionOptions.ReadWrite()
                        ),
                    ),
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.3.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=BeginTransactionRequest(
                        session=session.name,
                        options=TransactionOptions(
                            read_write=TransactionOptions.ReadWrite()
                        ),
                    ),
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.5.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=BeginTransactionRequest(
                        session=session.name,
                        options=TransactionOptions(
                            read_write=TransactionOptions.ReadWrite()
                        ),
                    ),
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.7.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
            ],
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
        )
        self.assertEqual(
            gax_api.commit.call_args_list,
            [
                mock.call(
                    request=request,
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=request,
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.4.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=request,
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.6.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=request,
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.8.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
            ],
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_abort_w_structured_retry_info(self):
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        retry_info = RetryInfo(retry_delay=Duration(seconds=0, nanos=250_000_000))
        aborted = Aborted("aborted with details", details=[retry_info])
        response = CommitResponse(commit_timestamp=now_pb)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = [aborted, response]
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(transaction):
            transaction.insert(TABLE_NAME, COLUMNS, VALUES)
            return "ok"

        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            result = await session.run_in_transaction(unit_of_work)

        self.assertEqual(result, "ok")
        sleep_mock.assert_called_once_with(0.25)

    @CrossSync.pytest
    async def test_run_in_transaction_tracing_computes_delay_once(self):
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        aborted = _make_rpc_error(Aborted, trailing_metadata=[])
        response = CommitResponse(commit_timestamp=now_pb)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = [aborted, response]
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        mock_span = mock.Mock()
        mock_span.is_recording.return_value = True

        async def unit_of_work(transaction):
            transaction.insert(TABLE_NAME, COLUMNS, VALUES)
            return "ok"

        with (
            mock.patch(
                "google.cloud.spanner_v1._async.session.get_current_span",
                return_value=mock_span,
            ),
            mock.patch(
                "google.cloud.spanner_v1._helpers.random.random",
                side_effect=[0.2, 0.9],
            ) as random_mock,
            mock.patch(
                "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
                new_callable=mock.AsyncMock,
            ) as sleep_mock,
        ):
            result = await session.run_in_transaction(unit_of_work)

        self.assertEqual(result, "ok")
        self.assertEqual(random_mock.call_count, 1)
        expected_delay = 0.02 * (0.5 + 0.5 * 0.2)
        sleep_mock.assert_called_once()
        self.assertAlmostEqual(sleep_mock.call_args[0][0], expected_delay)
        commit_abort_events = [
            call.args[1]
            for call in mock_span.add_event.call_args_list
            if call.args[0] == "Transaction was aborted during commit, retrying"
        ]
        self.assertEqual(len(commit_abort_events), 1)
        self.assertAlmostEqual(commit_abort_events[0]["delay_seconds"], expected_delay)

    @CrossSync.pytest
    async def test_run_in_transaction_tracing_caps_span_delay_seconds_and_sleep(self):
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        retry_info = RetryInfo(retry_delay=Duration(seconds=60, nanos=0))
        aborted = Aborted("oversized server retry delay", details=[retry_info])
        response = CommitResponse(commit_timestamp=now_pb)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = [aborted, response]
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        mock_span = mock.Mock()
        mock_span.is_recording.return_value = True
        sleep_mock = mock.AsyncMock()
        scoped_asyncio = SimpleNamespace(
            sleep=sleep_mock,
            iscoroutine=asyncio.iscoroutine,
            CancelledError=asyncio.CancelledError,
            create_task=asyncio.create_task,
        )

        async def unit_of_work(transaction):
            transaction.insert(TABLE_NAME, COLUMNS, VALUES)
            return "ok"

        with (
            mock.patch(
                "google.cloud.spanner_v1._async.session.get_current_span",
                return_value=mock_span,
            ),
            mock.patch.object(async_helpers, "asyncio", scoped_asyncio),
        ):
            result = await session.run_in_transaction(unit_of_work, timeout_secs=120)

        self.assertEqual(result, "ok")
        sleep_mock.assert_awaited_once_with(_MAX_RETRY_DELAY_SECS)
        commit_abort_events = [
            call.args[1]
            for call in mock_span.add_event.call_args_list
            if call.args[0] == "Transaction was aborted during commit, retrying"
        ]
        self.assertEqual(len(commit_abort_events), 1)
        self.assertEqual(commit_abort_events[0]["delay_seconds"], _MAX_RETRY_DELAY_SECS)

    @CrossSync.pytest
    async def test_run_in_transaction_rejects_invalid_default_retry_delay_up_front(
        self,
    ):
        gax_api = self._make_spanner_api()
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID
        unit_of_work = mock.AsyncMock()

        with self.assertRaisesRegex(
            ValueError, "default_retry_delay must be a non-negative finite number"
        ):
            await session.run_in_transaction(unit_of_work, default_retry_delay=-1.0)

        unit_of_work.assert_not_awaited()
        gax_api.begin_transaction.assert_not_called()

    @CrossSync.pytest
    async def test_run_in_transaction_preserves_previous_transaction_id_on_pre_begin_abort(
        self,
    ):
        first_transaction_id = b"first-transaction-id"
        third_transaction_id = b"third-transaction-id"
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        aborted = _make_rpc_error(Aborted, trailing_metadata=[])
        response = CommitResponse(commit_timestamp=now_pb)

        for abort_phase in ("user_operation", "commit"):
            with self.subTest(abort_phase=abort_phase):
                gax_api = self._make_spanner_api()
                gax_api.begin_transaction.side_effect = [
                    TransactionPB(id=first_transaction_id),
                    TransactionPB(id=third_transaction_id),
                ]
                gax_api.commit.side_effect = [aborted, response]

                database = self._make_database()
                database.spanner_api = gax_api
                session = self._make_one(database, is_multiplexed=True)
                session._session_id = self.SESSION_ID

                attempt = 0

                async def unit_of_work(transaction):
                    nonlocal attempt
                    attempt += 1
                    if abort_phase == "user_operation":
                        if attempt == 2:
                            raise aborted
                        await transaction.begin()
                    elif attempt == 2:
                        transaction._begin_mutations_only_transaction = mock.AsyncMock(
                            side_effect=aborted
                        )
                    transaction.insert(TABLE_NAME, COLUMNS, VALUES)
                    return "ok"

                with mock.patch(
                    "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
                    new_callable=mock.AsyncMock,
                ) as sleep_mock:
                    result = await session.run_in_transaction(unit_of_work)

                self.assertEqual(result, "ok")
                self.assertEqual(attempt, 3)
                self.assertEqual(sleep_mock.call_count, 2)
                self.assertEqual(gax_api.begin_transaction.call_count, 2)
                first_begin_options = (
                    gax_api.begin_transaction.call_args_list[0]
                    .kwargs["request"]
                    .options
                )
                third_begin_options = (
                    gax_api.begin_transaction.call_args_list[1]
                    .kwargs["request"]
                    .options
                )
                self.assertEqual(
                    first_begin_options.read_write.multiplexed_session_previous_transaction_id,
                    b"",
                )
                self.assertEqual(
                    third_begin_options.read_write.multiplexed_session_previous_transaction_id,
                    first_transaction_id,
                )

    @CrossSync.pytest
    async def test_run_in_transaction_w_commit_stats_success(self):
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        commit_stats = CommitResponse.CommitStats(mutation_count=4)
        response = CommitResponse(commit_timestamp=now_pb, commit_stats=commit_stats)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.return_value = response
        database = self._make_database()
        database.log_commit_stats = True
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)
            return 42

        return_value = await session.run_in_transaction(
            unit_of_work, "abc", some_arg="def"
        )

        self.assertEqual(len(called_with), 1)
        txn, args, kw = called_with[0]
        self.assertIsInstance(txn, Transaction)
        self.assertEqual(return_value, 42)
        self.assertEqual(args, ("abc",))
        self.assertEqual(kw, {"some_arg": "def"})

        expected_options = TransactionOptions(read_write=TransactionOptions.ReadWrite())
        gax_api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
            return_commit_stats=True,
        )
        gax_api.commit.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                ),
            ],
            retry=None,
            timeout=None,
        )
        database.logger.info.assert_called_once_with(
            "CommitStats: mutation_count: 4\n", extra={"commit_stats": commit_stats}
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_commit_stats_error(self):
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = Unknown("testing")
        database = self._make_database()
        database.log_commit_stats = True
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)
            return 42

        # Exception has request_id attribute added
        with pytest.raises(Unknown) as context:
            await session.run_in_transaction(unit_of_work, "abc", some_arg="def")
        self.assertTrue(hasattr(context.value, "request_id"))

        self.assertEqual(len(called_with), 1)
        txn, args, kw = called_with[0]
        self.assertIsInstance(txn, Transaction)
        self.assertEqual(args, ("abc",))
        self.assertEqual(kw, {"some_arg": "def"})

        expected_options = TransactionOptions(read_write=TransactionOptions.ReadWrite())
        gax_api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
            return_commit_stats=True,
        )
        gax_api.commit.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                ),
            ],
            retry=None,
            timeout=None,
        )
        database.logger.info.assert_not_called()

    @CrossSync.pytest
    async def test_run_in_transaction_w_transaction_tag(self):
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        commit_stats = CommitResponse.CommitStats(mutation_count=4)
        response = CommitResponse(commit_timestamp=now_pb, commit_stats=commit_stats)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.return_value = response
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)
            return 42

        transaction_tag = "transaction_tag"
        return_value = await session.run_in_transaction(
            unit_of_work, "abc", some_arg="def", transaction_tag=transaction_tag
        )

        self.assertEqual(len(called_with), 1)
        txn, args, kw = called_with[0]
        self.assertIsInstance(txn, Transaction)
        self.assertEqual(return_value, 42)
        self.assertEqual(args, ("abc",))
        self.assertEqual(kw, {"some_arg": "def"})

        expected_options = TransactionOptions(read_write=TransactionOptions.ReadWrite())
        expected_request_options = RequestOptions(transaction_tag=transaction_tag)
        gax_api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME,
                options=expected_options,
                request_options=expected_request_options,
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
            request_options=RequestOptions(transaction_tag=transaction_tag),
        )
        gax_api.commit.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_exclude_txn_from_change_streams(self):
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        commit_stats = CommitResponse.CommitStats(mutation_count=4)
        response = CommitResponse(commit_timestamp=now_pb, commit_stats=commit_stats)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.return_value = response
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)
            return 42

        return_value = await session.run_in_transaction(
            unit_of_work, "abc", exclude_txn_from_change_streams=True
        )

        self.assertEqual(len(called_with), 1)
        txn, args, kw = called_with[0]
        self.assertIsInstance(txn, Transaction)
        self.assertEqual(return_value, 42)
        self.assertEqual(args, ("abc",))

        expected_options = TransactionOptions(
            read_write=TransactionOptions.ReadWrite(),
            exclude_txn_from_change_streams=True,
        )
        gax_api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
        )
        gax_api.commit.assert_called_once_with(
            request=request,
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_abort_w_retry_metadata_w_exclude_txn_from_change_streams(
        self,
    ):
        RETRY_SECONDS = 12
        RETRY_NANOS = 3456
        retry_info = RetryInfo(
            retry_delay=Duration(seconds=RETRY_SECONDS, nanos=RETRY_NANOS)
        )
        trailing_metadata = [
            ("google.rpc.retryinfo-bin", retry_info.SerializeToString())
        ]
        aborted = _make_rpc_error(Aborted, trailing_metadata=trailing_metadata)
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        response = CommitResponse(commit_timestamp=now_pb)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = [aborted, response]
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        called_with = []

        async def unit_of_work(txn, *args, **kw):
            called_with.append((txn, args, kw))
            txn.insert(TABLE_NAME, COLUMNS, VALUES)

        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            await session.run_in_transaction(
                unit_of_work,
                "abc",
                some_arg="def",
                exclude_txn_from_change_streams=True,
            )

        sleep_mock.assert_called_once_with(RETRY_SECONDS + RETRY_NANOS / 1.0e9)
        self.assertEqual(len(called_with), 2)

        for index, (txn, args, kw) in enumerate(called_with):
            self.assertIsInstance(txn, Transaction)
            if index == 1:
                self.assertEqual(txn.committed, now)
            else:
                self.assertIsNone(txn.committed)
            self.assertEqual(args, ("abc",))
            self.assertEqual(kw, {"some_arg": "def"})

        self.assertEqual(
            gax_api.begin_transaction.call_args_list,
            [
                mock.call(
                    request=BeginTransactionRequest(
                        session=session.name,
                        options=TransactionOptions(
                            read_write=TransactionOptions.ReadWrite(),
                            exclude_txn_from_change_streams=True,
                        ),
                    ),
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=BeginTransactionRequest(
                        session=session.name,
                        options=TransactionOptions(
                            read_write=TransactionOptions.ReadWrite(),
                            exclude_txn_from_change_streams=True,
                        ),
                    ),
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.3.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
            ],
        )
        request = CommitRequest(
            session=self.SESSION_NAME,
            mutations=txn._mutations,
            transaction_id=TRANSACTION_ID,
        )
        self.assertEqual(
            gax_api.commit.call_args_list,
            [
                mock.call(
                    request=request,
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.2.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
                mock.call(
                    request=request,
                    metadata=[
                        ("google-cloud-resource-prefix", database.name),
                        ("x-goog-spanner-route-to-leader", "true"),
                        (
                            "x-goog-spanner-request-id",
                            f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.4.1",
                        ),
                    ],
                    retry=None,
                    timeout=None,
                ),
            ],
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_isolation_level_at_request(self):
        database = self._make_database()
        api = database.spanner_api = build_spanner_api()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(txn, *args, **kw):
            txn.insert("test", [], [])
            return 42

        return_value = await session.run_in_transaction(
            unit_of_work, "abc", isolation_level="SERIALIZABLE"
        )

        self.assertEqual(return_value, 42)

        expected_options = TransactionOptions(
            read_write=TransactionOptions.ReadWrite(),
            isolation_level=TransactionOptions.IsolationLevel.SERIALIZABLE,
        )
        api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_isolation_level_at_client(self):
        database = self._make_database(
            default_transaction_options=DefaultTransactionOptions(
                isolation_level="SERIALIZABLE"
            )
        )
        api = database.spanner_api = build_spanner_api()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(txn, *args, **kw):
            txn.insert("test", [], [])
            return 42

        return_value = await session.run_in_transaction(unit_of_work, "abc")

        self.assertEqual(return_value, 42)

        expected_options = TransactionOptions(
            read_write=TransactionOptions.ReadWrite(),
            isolation_level=TransactionOptions.IsolationLevel.SERIALIZABLE,
        )
        api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_isolation_level_at_request_overrides_client(
        self,
    ):
        database = self._make_database(
            default_transaction_options=DefaultTransactionOptions(
                isolation_level="SERIALIZABLE"
            )
        )
        api = database.spanner_api = build_spanner_api()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(txn, *args, **kw):
            txn.insert("test", [], [])
            return 42

        return_value = await session.run_in_transaction(
            unit_of_work,
            "abc",
            isolation_level=TransactionOptions.IsolationLevel.REPEATABLE_READ,
        )

        self.assertEqual(return_value, 42)

        expected_options = TransactionOptions(
            read_write=TransactionOptions.ReadWrite(),
            isolation_level=TransactionOptions.IsolationLevel.REPEATABLE_READ,
        )
        api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_read_lock_mode_at_request(self):
        database = self._make_database()
        api = database.spanner_api = build_spanner_api()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(txn, *args, **kw):
            txn.insert("test", [], [])
            return 42

        return_value = await session.run_in_transaction(
            unit_of_work, "abc", read_lock_mode="OPTIMISTIC"
        )

        self.assertEqual(return_value, 42)

        expected_options = TransactionOptions(
            read_write=TransactionOptions.ReadWrite(
                read_lock_mode=TransactionOptions.ReadWrite.ReadLockMode.OPTIMISTIC,
            ),
        )
        api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_read_lock_mode_at_client(self):
        database = self._make_database(
            default_transaction_options=DefaultTransactionOptions(
                read_lock_mode="OPTIMISTIC"
            )
        )
        api = database.spanner_api = build_spanner_api()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(txn, *args, **kw):
            txn.insert("test", [], [])
            return 42

        return_value = await session.run_in_transaction(unit_of_work, "abc")

        self.assertEqual(return_value, 42)

        expected_options = TransactionOptions(
            read_write=TransactionOptions.ReadWrite(
                read_lock_mode=TransactionOptions.ReadWrite.ReadLockMode.OPTIMISTIC,
            ),
        )
        api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_read_lock_mode_at_request_overrides_client(
        self,
    ):
        database = self._make_database(
            default_transaction_options=DefaultTransactionOptions(
                read_lock_mode="PESSIMISTIC"
            )
        )
        api = database.spanner_api = build_spanner_api()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(txn, *args, **kw):
            txn.insert("test", [], [])
            return 42

        return_value = await session.run_in_transaction(
            unit_of_work,
            "abc",
            read_lock_mode=TransactionOptions.ReadWrite.ReadLockMode.OPTIMISTIC,
        )

        self.assertEqual(return_value, 42)

        expected_options = TransactionOptions(
            read_write=TransactionOptions.ReadWrite(
                read_lock_mode=TransactionOptions.ReadWrite.ReadLockMode.OPTIMISTIC,
            ),
        )
        api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_isolation_level_and_read_lock_mode_at_request(
        self,
    ):
        database = self._make_database()
        api = database.spanner_api = build_spanner_api()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(txn, *args, **kw):
            txn.insert("test", [], [])
            return 42

        return_value = await session.run_in_transaction(
            unit_of_work,
            "abc",
            read_lock_mode="PESSIMISTIC",
            isolation_level="REPEATABLE_READ",
        )

        self.assertEqual(return_value, 42)

        expected_options = TransactionOptions(
            read_write=TransactionOptions.ReadWrite(
                read_lock_mode=TransactionOptions.ReadWrite.ReadLockMode.PESSIMISTIC,
            ),
            isolation_level=TransactionOptions.IsolationLevel.REPEATABLE_READ,
        )
        api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_isolation_level_and_read_lock_mode_at_client(
        self,
    ):
        database = self._make_database(
            default_transaction_options=DefaultTransactionOptions(
                read_lock_mode="PESSIMISTIC",
                isolation_level="REPEATABLE_READ",
            )
        )
        api = database.spanner_api = build_spanner_api()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(txn, *args, **kw):
            txn.insert("test", [], [])
            return 42

        return_value = await session.run_in_transaction(unit_of_work, "abc")

        self.assertEqual(return_value, 42)

        expected_options = TransactionOptions(
            read_write=TransactionOptions.ReadWrite(
                read_lock_mode=TransactionOptions.ReadWrite.ReadLockMode.PESSIMISTIC,
            ),
            isolation_level=TransactionOptions.IsolationLevel.REPEATABLE_READ,
        )
        api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_run_in_transaction_w_isolation_level_and_read_lock_mode_at_request_overrides_client(
        self,
    ):
        database = self._make_database(
            default_transaction_options=DefaultTransactionOptions(
                read_lock_mode="PESSIMISTIC",
                isolation_level="REPEATABLE_READ",
            )
        )
        api = database.spanner_api = build_spanner_api()
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(txn, *args, **kw):
            txn.insert("test", [], [])
            return 42

        return_value = await session.run_in_transaction(
            unit_of_work,
            "abc",
            read_lock_mode=TransactionOptions.ReadWrite.ReadLockMode.OPTIMISTIC,
            isolation_level=TransactionOptions.IsolationLevel.SERIALIZABLE,
        )

        self.assertEqual(return_value, 42)

        expected_options = TransactionOptions(
            read_write=TransactionOptions.ReadWrite(
                read_lock_mode=TransactionOptions.ReadWrite.ReadLockMode.OPTIMISTIC,
            ),
            isolation_level=TransactionOptions.IsolationLevel.SERIALIZABLE,
        )
        api.begin_transaction.assert_called_once_with(
            request=BeginTransactionRequest(
                session=self.SESSION_NAME, options=expected_options
            ),
            metadata=[
                ("google-cloud-resource-prefix", database.name),
                ("x-goog-spanner-route-to-leader", "true"),
                (
                    "x-goog-spanner-request-id",
                    f"1.{REQ_RAND_PROCESS_ID}.{database._nth_client_id}.{database._channel_id}.1.1",
                ),
            ],
            retry=None,
            timeout=None,
        )

    @CrossSync.pytest
    async def test_delay_helper_w_no_delay(self):
        metadata_mock = CrossSync.Mock()
        metadata_mock.trailing_metadata.return_value = {}

        exc_mock = CrossSync.Mock(errors=[metadata_mock])

        def _time_func():
            return 3

        # check if current time > deadline
        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.time.time", _time_func
        ):
            with pytest.raises(Exception):
                _delay_until_retry(exc_mock, 2, 1, default_retry_delay=0)

        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.time.time", _time_func
        ):
            with mock.patch(
                "google.cloud.spanner_v1._helpers._get_retry_delay"
            ) as get_retry_delay_mock:
                with mock.patch(
                    "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
                    new_callable=mock.AsyncMock,
                ) as sleep_mock:
                    get_retry_delay_mock.return_value = None

                    _delay_until_retry(exc_mock, 6, 1)
                    sleep_mock.assert_not_called()

    @CrossSync.pytest
    async def test_run_in_transaction_tracing_events_attached_to_parent_span(
        self,
    ):
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
            InMemorySpanExporter,
        )
        from opentelemetry.sdk.trace.sampling import ALWAYS_ON

        tracer_provider = TracerProvider(sampler=ALWAYS_ON)
        trace_exporter = InMemorySpanExporter()
        tracer_provider.add_span_processor(SimpleSpanProcessor(trace_exporter))
        tracer = tracer_provider.get_tracer("test")

        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        aborted = _make_rpc_error(Aborted, trailing_metadata=[])
        response = CommitResponse(commit_timestamp=now_pb)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = [aborted, response]
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(transaction, *args, **kwargs):
            transaction.insert(TABLE_NAME, COLUMNS, VALUES)
            return "answer"

        with tracer.start_as_current_span("ParentSpan"):
            return_value = await session.run_in_transaction(
                unit_of_work,
                transaction_tag="test-tag",
                default_retry_delay=0,
            )

        self.assertEqual(return_value, "answer")
        finished_spans = trace_exporter.get_finished_spans()
        self.assertEqual(len(finished_spans), 1)
        parent_span = finished_spans[0]
        self.assertEqual(parent_span.name, "ParentSpan")
        self.assertIsNone(parent_span.attributes.get("transaction.tag"))
        event_names = [event.name for event in parent_span.events]
        self.assertIn(
            "Transaction was aborted during commit, retrying",
            event_names,
        )
        retry_event = next(
            event
            for event in parent_span.events
            if event.name == "Transaction was aborted during commit, retrying"
        )
        self.assertEqual(retry_event.attributes.get("attempt"), 1)

    @CrossSync.pytest
    async def test_run_in_transaction_tracing_events_aborted_without_inner_errors(
        self,
    ):
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
            InMemorySpanExporter,
        )
        from opentelemetry.sdk.trace.sampling import ALWAYS_ON

        tracer_provider = TracerProvider(sampler=ALWAYS_ON)
        trace_exporter = InMemorySpanExporter()
        tracer_provider.add_span_processor(SimpleSpanProcessor(trace_exporter))
        tracer = tracer_provider.get_tracer("test")

        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        now = datetime.datetime.now(timezone.utc).replace(tzinfo=UTC)
        now_pb = _datetime_to_pb_timestamp(now)
        # Aborted raised without inner errors (defaults to empty tuple in GoogleAPICallError)
        aborted = Aborted("aborted without inner errors")
        response = CommitResponse(commit_timestamp=now_pb)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.commit.side_effect = [aborted, response]
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        async def unit_of_work(transaction, *args, **kwargs):
            transaction.insert(TABLE_NAME, COLUMNS, VALUES)
            return "answer"

        with tracer.start_as_current_span("ParentSpan"):
            return_value = await session.run_in_transaction(
                unit_of_work,
                default_retry_delay=0,
            )

        self.assertEqual(return_value, "answer")
        finished_spans = trace_exporter.get_finished_spans()
        self.assertEqual(len(finished_spans), 1)
        parent_span = finished_spans[0]
        event_names = [event.name for event in parent_span.events]
        self.assertIn(
            "Transaction was aborted during commit, retrying",
            event_names,
        )
        retry_event = next(
            event
            for event in parent_span.events
            if event.name == "Transaction was aborted during commit, retrying"
        )
        self.assertEqual(retry_event.attributes.get("attempt"), 1)

    @staticmethod
    def _create_test_tracer():
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
            InMemorySpanExporter,
        )
        from opentelemetry.sdk.trace.sampling import ALWAYS_ON

        tracer_provider = TracerProvider(sampler=ALWAYS_ON)
        trace_exporter = InMemorySpanExporter()
        tracer_provider.add_span_processor(SimpleSpanProcessor(trace_exporter))
        return tracer_provider.get_tracer("test"), trace_exporter

    @contextlib.contextmanager
    def _run_in_transaction_tracing_context(self):
        tracer, trace_exporter = self._create_test_tracer()
        transaction_pb = TransactionPB(id=TRANSACTION_ID)
        gax_api = self._make_spanner_api()
        gax_api.begin_transaction.return_value = transaction_pb
        gax_api.rollback.return_value = None
        database = self._make_database()
        database.spanner_api = gax_api
        session = self._make_one(database)
        session._session_id = self.SESSION_ID

        with (
            mock.patch(
                "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
                return_value="global",
            ),
            mock.patch(
                "google.cloud.spanner_v1.metrics.spanner_metrics_tracer_factory._get_cloud_region",
                return_value="global",
            ),
        ):
            yield tracer, trace_exporter, gax_api, session

    @CrossSync.pytest
    async def test_run_in_transaction_callback_raises_retry_error_rolls_back_best_effort(
        self,
    ):
        retry_error = RetryError("Deadline exceeded", ServiceUnavailable("down"))
        seen_transactions = []

        async def unit_of_work(transaction):
            seen_transactions.append(transaction)
            await transaction.begin()
            raise retry_error

        with self._run_in_transaction_tracing_context() as (
            tracer,
            trace_exporter,
            gax_api,
            session,
        ):
            with tracer.start_as_current_span("ParentSpan"):
                with pytest.raises(RetryError) as raised_context:
                    await session.run_in_transaction(unit_of_work)

        self.assertIs(raised_context.value, retry_error)
        self.assertEqual(len(seen_transactions), 1)
        self.assertTrue(seen_transactions[0].rolled_back)
        self.assertEqual(gax_api.rollback.call_count, 1)
        rollback_kwargs = gax_api.rollback.call_args.kwargs
        self.assertEqual(
            rollback_kwargs["request"],
            RollbackRequest(session=session.name, transaction_id=TRANSACTION_ID),
        )
        self.assertIsNotNone(rollback_kwargs["timeout"])
        self.assertAlmostEqual(rollback_kwargs["timeout"], 10.0, delta=1.0)
        gax_api.commit.assert_not_called()

        finished_spans = trace_exporter.get_finished_spans()
        self.assertEqual(len(finished_spans), 1)
        events = finished_spans[0].events
        self.assertEqual(
            [event.name for event in events],
            ["User operation failed. Invoking Transaction.rollback(), not retrying"],
        )
        self.assertEqual(events[0].attributes.get("attempt"), 1)

    @CrossSync.pytest
    async def test_run_in_transaction_callback_rollback_failure_preserves_original_error(
        self,
    ):
        original_error = ValueError("callback failed")
        seen_transactions = []

        async def unit_of_work(transaction):
            seen_transactions.append(transaction)
            await transaction.begin()
            raise original_error

        with self._run_in_transaction_tracing_context() as (
            tracer,
            trace_exporter,
            gax_api,
            session,
        ):
            gax_api.rollback.side_effect = Unknown("rollback failed")
            with tracer.start_as_current_span("ParentSpan"):
                with pytest.raises(ValueError) as raised_context:
                    await session.run_in_transaction(unit_of_work)

        self.assertIs(raised_context.value, original_error)
        self.assertEqual(len(seen_transactions), 1)
        self.assertFalse(seen_transactions[0].rolled_back)
        self.assertEqual(gax_api.rollback.call_count, 1)
        gax_api.commit.assert_not_called()

        finished_spans = trace_exporter.get_finished_spans()
        self.assertEqual(len(finished_spans), 1)
        events = finished_spans[0].events
        self.assertEqual(
            [event.name for event in events],
            [
                "User operation failed. Invoking Transaction.rollback(), not retrying",
                "Transaction.rollback() failed during cleanup",
            ],
        )
        self.assertEqual(events[0].attributes.get("attempt"), 1)
        self.assertEqual(events[1].attributes.get("attempt"), 1)
        self.assertIn("rollback failed", events[1].attributes.get("cause"))

    @CrossSync.pytest
    async def test_run_in_transaction_callback_already_rolled_back_skips_second_rollback(
        self,
    ):
        original_error = ValueError("after manual rollback")

        async def unit_of_work(transaction):
            await transaction.begin()
            await transaction.rollback()
            raise original_error

        with self._run_in_transaction_tracing_context() as (
            tracer,
            trace_exporter,
            gax_api,
            session,
        ):
            with tracer.start_as_current_span("ParentSpan"):
                with pytest.raises(ValueError) as raised_context:
                    await session.run_in_transaction(unit_of_work)

        self.assertIs(raised_context.value, original_error)
        self.assertEqual(gax_api.rollback.call_count, 1)
        gax_api.commit.assert_not_called()

        finished_spans = trace_exporter.get_finished_spans()
        self.assertEqual(len(finished_spans), 1)
        events = finished_spans[0].events
        self.assertEqual(
            [event.name for event in events],
            ["User operation failed, not retrying"],
        )
        self.assertEqual(events[0].attributes.get("attempt"), 1)

    @CrossSync.pytest
    async def test_run_in_transaction_callback_already_committed_skips_rollback(
        self,
    ):
        now = datetime.datetime.now(timezone.utc)
        commit_response = CommitResponse(
            commit_timestamp=_datetime_to_pb_timestamp(now)
        )
        original_error = ValueError("after manual commit")

        async def unit_of_work(transaction):
            await transaction.begin()
            await transaction.commit()
            raise original_error

        with self._run_in_transaction_tracing_context() as (
            tracer,
            trace_exporter,
            gax_api,
            session,
        ):
            gax_api.commit.return_value = commit_response
            with tracer.start_as_current_span("ParentSpan"):
                with pytest.raises(ValueError) as raised_context:
                    await session.run_in_transaction(unit_of_work)

        self.assertIs(raised_context.value, original_error)
        self.assertEqual(gax_api.commit.call_count, 1)
        gax_api.rollback.assert_not_called()

        finished_spans = trace_exporter.get_finished_spans()
        self.assertEqual(len(finished_spans), 1)
        events = finished_spans[0].events
        self.assertEqual(
            [event.name for event in events],
            ["User operation failed, not retrying"],
        )
        self.assertEqual(events[0].attributes.get("attempt"), 1)

    @CrossSync.pytest
    async def test_run_in_transaction_callback_failure_after_aborted_retry_rolls_back_attempt_two(
        self,
    ):
        first_transaction_id = b"TXN_ATTEMPT_1"
        second_transaction_id = b"TXN_ATTEMPT_2"
        original_error = ValueError("attempt 2 failure")
        seen_transactions = []

        async def unit_of_work(transaction):
            seen_transactions.append(transaction)
            await transaction.begin()
            if len(seen_transactions) == 1:
                raise Aborted("aborted on attempt 1")
            raise original_error

        with self._run_in_transaction_tracing_context() as (
            tracer,
            trace_exporter,
            gax_api,
            session,
        ):
            gax_api.begin_transaction.side_effect = [
                TransactionPB(id=first_transaction_id),
                TransactionPB(id=second_transaction_id),
            ]
            with tracer.start_as_current_span("ParentSpan"):
                with pytest.raises(ValueError) as raised_context:
                    await session.run_in_transaction(
                        unit_of_work, default_retry_delay=0
                    )

        self.assertIs(raised_context.value, original_error)
        self.assertEqual(len(seen_transactions), 2)
        self.assertFalse(seen_transactions[0].rolled_back)
        self.assertTrue(seen_transactions[1].rolled_back)
        self.assertEqual(gax_api.rollback.call_count, 1)
        rollback_kwargs = gax_api.rollback.call_args.kwargs
        self.assertEqual(
            rollback_kwargs["request"],
            RollbackRequest(session=session.name, transaction_id=second_transaction_id),
        )
        self.assertIsNotNone(rollback_kwargs["timeout"])
        self.assertAlmostEqual(rollback_kwargs["timeout"], 10.0, delta=1.0)
        gax_api.commit.assert_not_called()

        finished_spans = trace_exporter.get_finished_spans()
        self.assertEqual(len(finished_spans), 1)
        events = finished_spans[0].events
        self.assertEqual(
            [event.name for event in events],
            [
                "Transaction was aborted in user operation, retrying",
                "User operation failed. Invoking Transaction.rollback(), not retrying",
            ],
        )
        self.assertEqual(events[0].attributes.get("attempt"), 1)
        self.assertEqual(events[1].attributes.get("attempt"), 2)

    @CrossSync.pytest
    async def test_run_in_transaction_commit_raises_retry_error(self):
        retry_error = RetryError("Deadline exceeded", ServiceUnavailable("down"))
        seen_transactions = []

        async def unit_of_work(transaction):
            seen_transactions.append(transaction)
            transaction.insert(TABLE_NAME, COLUMNS, VALUES)

        with self._run_in_transaction_tracing_context() as (
            tracer,
            trace_exporter,
            gax_api,
            session,
        ):
            gax_api.commit.side_effect = retry_error
            with tracer.start_as_current_span("ParentSpan"):
                with pytest.raises(RetryError) as raised_context:
                    await session.run_in_transaction(unit_of_work)

        self.assertIs(raised_context.value, retry_error)
        self.assertEqual(len(seen_transactions), 1)
        self.assertFalse(seen_transactions[0].rolled_back)
        gax_api.rollback.assert_not_called()

        finished_spans = trace_exporter.get_finished_spans()
        self.assertEqual(len(finished_spans), 1)
        events = finished_spans[0].events
        self.assertEqual(
            [event.name for event in events],
            ["Transaction.commit failed due to RetryError, not retrying"],
        )
        self.assertEqual(events[0].attributes.get("attempt"), 1)
