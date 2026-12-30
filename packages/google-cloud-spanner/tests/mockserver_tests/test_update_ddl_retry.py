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

import re

from google.api_core.exceptions import AlreadyExists, FailedPrecondition
from google.protobuf import empty_pb2
from google.rpc import code_pb2, status_pb2

from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    unavailable_status,
)

DDL_CREATE_TABLE = [
    "CREATE TABLE binary_literals_test (id INT64 NOT NULL) PRIMARY KEY (id)"
]
_AUTO_OP_ID_RE = re.compile(r"^r[0-9a-f]{32}$")


class TestUpdateDdlRetry(MockServerTestBase):
    def test_update_ddl_lost_response_retries_idempotently(self):
        self.database_admin_service.add_lost_response_error(unavailable_status())

        result = self.database.update_ddl(DDL_CREATE_TABLE).result()

        self.assertEqual(result, empty_pb2.Empty())
        self.assertEqual(2, len(self.database_admin_service.requests))
        first_op_id = self.database_admin_service.requests[0].operation_id
        second_op_id = self.database_admin_service.requests[1].operation_id
        self.assertIsNotNone(_AUTO_OP_ID_RE.match(first_op_id))
        self.assertEqual(first_op_id, second_op_id)
        self.assertEqual(1, len(self.database_admin_service.get_operation_requests))
        self.assertEqual(
            f"{self.database.name}/operations/{first_op_id}",
            self.database_admin_service.get_operation_requests[0].name,
        )

    def test_update_ddl_lost_response_resumed_operation_propagates_error(self):
        self.database_admin_service.add_operation_error(
            status_pb2.Status(
                code=code_pb2.FAILED_PRECONDITION,
                message="Cannot alter table while index is backfilling.",
            )
        )
        self.database_admin_service.add_lost_response_error(unavailable_status())

        operation = self.database.update_ddl(DDL_CREATE_TABLE)

        with self.assertRaises(FailedPrecondition) as ctx:
            operation.result()
        self.assertIn(
            "Cannot alter table while index is backfilling.", str(ctx.exception)
        )
        self.assertEqual(2, len(self.database_admin_service.requests))
        self.assertEqual(1, len(self.database_admin_service.get_operation_requests))

    def test_update_ddl_explicit_operation_id_already_exists_raises(self):
        self.database.update_ddl(
            DDL_CREATE_TABLE, operation_id="my_explicit_op"
        ).result()

        with self.assertRaises(AlreadyExists):
            self.database.update_ddl(DDL_CREATE_TABLE, operation_id="my_explicit_op")

        self.assertEqual(0, len(self.database_admin_service.get_operation_requests))


class TestAsyncUpdateDdlRetry(AsyncMockServerTestBase):
    async def test_update_ddl_lost_response_retries_idempotently(self):
        self.database_admin_service.add_lost_response_error(unavailable_status())
        database = await self.get_database()

        operation = await database.update_ddl(DDL_CREATE_TABLE)
        result = await operation.result()

        self.assertEqual(result, empty_pb2.Empty())
        self.assertEqual(2, len(self.database_admin_service.requests))
        first_op_id = self.database_admin_service.requests[0].operation_id
        second_op_id = self.database_admin_service.requests[1].operation_id
        self.assertIsNotNone(_AUTO_OP_ID_RE.match(first_op_id))
        self.assertEqual(first_op_id, second_op_id)
        self.assertEqual(1, len(self.database_admin_service.get_operation_requests))
        self.assertEqual(
            f"{database.name}/operations/{first_op_id}",
            self.database_admin_service.get_operation_requests[0].name,
        )
