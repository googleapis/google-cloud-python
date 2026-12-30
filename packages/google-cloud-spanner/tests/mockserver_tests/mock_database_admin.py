# Copyright 2024 Google LLC All rights reserved.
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
import threading

import grpc
from google.longrunning import operations_pb2, operations_pb2_grpc
from google.protobuf import empty_pb2
from google.rpc import code_pb2, status_pb2

import tests.mockserver_tests.spanner_database_admin_pb2_grpc as database_admin_grpc
from google.cloud.spanner_admin_database_v1.types import (
    DatabaseDialect,
    spanner_database_admin,
)

_CREATE_TABLE_RE = re.compile(
    r"^\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?`?([A-Za-z_][A-Za-z0-9_]*)`?",
    re.IGNORECASE,
)


# An in-memory mock DatabaseAdmin server that can be used for testing.
class DatabaseAdminServicer(database_admin_grpc.DatabaseAdminServicer):
    def __init__(self):
        self._lock = threading.Lock()
        self._requests = []
        self._errors = []
        self._lost_response_errors = []
        self._operation_errors = []
        self._applied_operations = {}
        self._applied_unkeyed_statements = set()
        self._get_operation_requests = []
        self._database_dialect = DatabaseDialect.GOOGLE_STANDARD_SQL
        self._ddl_statements = []

    @property
    def database_dialect(self):
        with self._lock:
            return self._database_dialect

    @database_dialect.setter
    def database_dialect(self, value):
        with self._lock:
            self._database_dialect = value

    @property
    def ddl_statements(self):
        with self._lock:
            return list(self._ddl_statements)

    @ddl_statements.setter
    def ddl_statements(self, value):
        with self._lock:
            self._ddl_statements = list(value)

    @property
    def requests(self):
        with self._lock:
            return list(self._requests)

    @property
    def get_operation_requests(self):
        with self._lock:
            return list(self._get_operation_requests)

    def add_error(self, error):
        with self._lock:
            self._errors.append(error)

    def add_lost_response_error(self, error):
        """Queue an error that aborts AFTER applying the DDL request."""
        with self._lock:
            self._lost_response_errors.append(error)

    def add_operation_error(self, error):
        with self._lock:
            self._operation_errors.append(error)

    def clear_requests(self):
        with self._lock:
            self._requests = []
            self._errors = []
            self._lost_response_errors = []
            self._operation_errors = []
            self._applied_operations = {}
            self._applied_unkeyed_statements = set()
            self._get_operation_requests = []
            self._database_dialect = DatabaseDialect.GOOGLE_STANDARD_SQL
            self._ddl_statements = []

    def GetDatabase(self, request, context):
        with self._lock:
            self._requests.append(request)
            database_dialect = self._database_dialect
        return spanner_database_admin.Database(
            name=request.name,
            state=spanner_database_admin.Database.State.READY,
            database_dialect=database_dialect,
        )

    def GetDatabaseDdl(self, request, context):
        with self._lock:
            self._requests.append(request)
            ddl_statements = list(self._ddl_statements)
        return spanner_database_admin.GetDatabaseDdlResponse(
            statements=ddl_statements,
        )

    def UpdateDatabaseDdl(self, request, context):
        with self._lock:
            self._requests.append(request)
            error = self._errors.pop(0) if self._errors else None
            if error is not None:
                context.abort_with_status(error)

            op_id = request.operation_id
            op_name = (
                f"{request.database}/operations/{op_id}"
                if op_id
                else "projects/test-project/operations/test-operation"
            )
            if op_id and op_name in self._applied_operations:
                context.abort(
                    grpc.StatusCode.ALREADY_EXISTS,
                    f"Operation already exists: {op_name}",
                )

            statements_key = tuple(request.statements)
            if not op_id and statements_key in self._applied_unkeyed_statements:
                table_name = "unknown"
                for stmt in request.statements:
                    match = _CREATE_TABLE_RE.match(stmt)
                    if match:
                        table_name = match.group(1)
                        break
                operation_error = status_pb2.Status(
                    code=code_pb2.FAILED_PRECONDITION,
                    message=f"Duplicate name in schema: {table_name}.",
                )
            else:
                operation_error = (
                    self._operation_errors.pop(0) if self._operation_errors else None
                )

            operation = operations_pb2.Operation()
            operation.done = True
            operation.name = op_name
            if operation_error is not None:
                operation.error.CopyFrom(operation_error)
            else:
                operation.response.Pack(empty_pb2.Empty())

            if op_id:
                stored = operations_pb2.Operation()
                stored.CopyFrom(operation)
                self._applied_operations[op_name] = stored

            lost_response_error = (
                self._lost_response_errors.pop(0)
                if self._lost_response_errors
                else None
            )
            if lost_response_error is not None and not op_id:
                self._applied_unkeyed_statements.add(statements_key)

        if lost_response_error is not None:
            context.abort_with_status(lost_response_error)
        return operation

    def get_stored_operation(self, request, context):
        with self._lock:
            self._get_operation_requests.append(request)
            stored = self._applied_operations.get(request.name)
        if stored is None:
            context.abort(
                grpc.StatusCode.NOT_FOUND,
                f"Operation not found: {request.name}",
            )
        result = operations_pb2.Operation()
        result.CopyFrom(stored)
        return result


class OperationsServicer(operations_pb2_grpc.OperationsServicer):
    """Minimal google.longrunning.Operations servicer backed by DatabaseAdminServicer."""

    def __init__(self, database_admin_servicer: DatabaseAdminServicer):
        self._database_admin_servicer = database_admin_servicer

    def GetOperation(self, request, context):
        return self._database_admin_servicer.get_stored_operation(request, context)
