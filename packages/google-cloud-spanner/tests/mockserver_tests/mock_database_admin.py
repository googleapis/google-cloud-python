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

import threading

from google.longrunning import operations_pb2 as operations_pb2
from google.protobuf import empty_pb2

import tests.mockserver_tests.spanner_database_admin_pb2_grpc as database_admin_grpc
from google.cloud.spanner_admin_database_v1.types import (
    DatabaseDialect,
    spanner_database_admin,
)


# An in-memory mock DatabaseAdmin server that can be used for testing.
class DatabaseAdminServicer(database_admin_grpc.DatabaseAdminServicer):
    def __init__(self):
        self._lock = threading.Lock()
        self._requests = []
        self._errors = []
        self._operation_errors = []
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

    def add_error(self, error):
        with self._lock:
            self._errors.append(error)

    def add_operation_error(self, error):
        with self._lock:
            self._operation_errors.append(error)

    def clear_requests(self):
        with self._lock:
            self._requests = []
            self._errors = []
            self._operation_errors = []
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
            operation_error = (
                self._operation_errors.pop(0)
                if error is None and self._operation_errors
                else None
            )
        if error is not None:
            context.abort_with_status(error)
        operation = operations_pb2.Operation()
        operation.done = True
        operation.name = "projects/test-project/operations/test-operation"
        if operation_error is not None:
            operation.error.CopyFrom(operation_error)
        else:
            operation.response.Pack(empty_pb2.Empty())
        return operation
