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

from typing import Optional

import pytest
from google.cloud.spanner_v1 import (
    BeginTransactionRequest,
    CommitRequest,
    CreateSessionRequest,
    ExecuteSqlRequest,
    TransactionOptions,
)
from sqlalchemy import Engine, create_engine, insert, select
from sqlalchemy.orm import Session
from sqlalchemy.testing import eq_, is_instance_of

from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    add_singer_query_result,
    add_update_count,
)


class TestReadOnlyTransaction(MockServerTestBase):
    _READ_ONLY_OPTIONS = TransactionOptions(
        dict(
            read_only=TransactionOptions.ReadOnly(
                dict(
                    strong=True,
                    return_read_timestamp=True,
                )
            )
        )
    )
    _READ_WRITE_OPTIONS = TransactionOptions(
        dict(read_write=TransactionOptions.ReadWrite())
    )

    def _create_engine_with_read_only(self, read_only: Optional[bool]) -> Engine:
        connect_args = {
            "client": self.client,
            "logger": MockServerTestBase.logger,
        }
        if read_only is not None:
            connect_args["read_only"] = read_only
        return create_engine(
            "spanner:///projects/p/instances/i/databases/d",
            connect_args=connect_args,
        )

    def _requests_of_type(self, request_type):
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, request_type)
        ]

    def test_read_only_transaction(self):
        from tests.mockserver_tests.read_only_model import Singer

        add_singer_query_result("SELECT singers.id, singers.name \n" + "FROM singers")
        engine = self.create_engine()

        for i in range(2):
            with Session(engine.execution_options(read_only=True)) as session:
                # Execute two queries in a read-only transaction.
                session.scalars(select(Singer)).all()
                session.scalars(select(Singer)).all()

        # Verify the requests that we got.
        requests = self.spanner_service.requests
        eq_(7, len(requests))
        is_instance_of(requests[0], CreateSessionRequest)
        is_instance_of(requests[1], BeginTransactionRequest)
        is_instance_of(requests[2], ExecuteSqlRequest)
        is_instance_of(requests[3], ExecuteSqlRequest)
        is_instance_of(requests[4], BeginTransactionRequest)
        is_instance_of(requests[5], ExecuteSqlRequest)
        is_instance_of(requests[6], ExecuteSqlRequest)
        # Verify that the transaction is a read-only transaction.
        for index in [1, 4]:
            begin_request: BeginTransactionRequest = requests[index]
            eq_(self._READ_ONLY_OPTIONS, begin_request.options)

    def test_read_only_connect_args_preserved_across_pooled_checkouts(self):
        from tests.mockserver_tests.read_only_model import Singer

        add_singer_query_result("SELECT singers.id, singers.name \n" + "FROM singers")
        # MockSpanner handles ExecuteStreamingSql generically without rejecting
        # DML in read-only snapshots; the wire assertions below verify that the
        # client routes the INSERT through a read-only transaction with no Commit.
        add_update_count(
            "INSERT INTO singers (id, name) VALUES (@a0, @a1)",
            1,
        )
        engine = self._create_engine_with_read_only(True)
        try:
            dbapi_connections = []
            for _ in range(2):
                with Session(engine) as session:
                    dbapi_connections.append(
                        session.connection().connection.dbapi_connection
                    )
                    session.scalars(select(Singer)).all()

            with engine.connect() as connection:
                dbapi_connections.append(connection.connection.dbapi_connection)
                connection.execute(insert(Singer).values(id=1, name="Test"))
                connection.commit()
        finally:
            engine.dispose()

        assert dbapi_connections[1] is dbapi_connections[0]
        assert dbapi_connections[2] is dbapi_connections[0]

        begin_requests = self._requests_of_type(BeginTransactionRequest)
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        eq_(1, len(self._requests_of_type(CreateSessionRequest)))
        eq_(3, len(begin_requests))
        eq_(3, len(execute_requests))
        eq_(0, len(self._requests_of_type(CommitRequest)))
        for begin_request in begin_requests:
            eq_(self._READ_ONLY_OPTIONS, begin_request.options)
        for execute_request in execute_requests:
            eq_(TransactionOptions(), execute_request.transaction.begin)

    @pytest.mark.parametrize(
        "initial_read_only,override_read_only",
        [
            (True, False),
            (None, True),
        ],
    )
    def test_pooled_connection_restores_read_only_after_execution_option_override(
        self, initial_read_only: Optional[bool], override_read_only: bool
    ):
        from tests.mockserver_tests.read_only_model import Singer

        add_singer_query_result("SELECT singers.id, singers.name \n" + "FROM singers")
        engine = self._create_engine_with_read_only(initial_read_only)
        try:
            with Session(
                engine.execution_options(read_only=override_read_only)
            ) as session:
                first_dbapi_connection = (
                    session.connection().connection.dbapi_connection
                )
                session.scalars(select(Singer)).all()

            with Session(engine) as session:
                second_dbapi_connection = (
                    session.connection().connection.dbapi_connection
                )
                session.scalars(select(Singer)).all()
        finally:
            engine.dispose()

        assert second_dbapi_connection is first_dbapi_connection

        begin_requests = self._requests_of_type(BeginTransactionRequest)
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        eq_(1, len(self._requests_of_type(CreateSessionRequest)))
        eq_(1, len(begin_requests))
        eq_(2, len(execute_requests))
        eq_(0, len(self._requests_of_type(CommitRequest)))
        eq_(self._READ_ONLY_OPTIONS, begin_requests[0].options)
        if override_read_only:
            eq_(TransactionOptions(), execute_requests[0].transaction.begin)
            eq_(self._READ_WRITE_OPTIONS, execute_requests[1].transaction.begin)
        else:
            eq_(self._READ_WRITE_OPTIONS, execute_requests[0].transaction.begin)
            eq_(TransactionOptions(), execute_requests[1].transaction.begin)

    def test_raw_connection_active_read_only_snapshot_reused_after_close(self):
        from tests.mockserver_tests.read_only_model import Singer

        add_singer_query_result("SELECT singers.id, singers.name \nFROM singers")
        engine = self._create_engine_with_read_only(None)
        try:
            raw_connection = engine.raw_connection()
            try:
                spanner_connection = raw_connection.dbapi_connection
                spanner_connection.read_only = True
                cursor = raw_connection.cursor()
                try:
                    cursor.execute("SELECT singers.id, singers.name \nFROM singers")
                    eq_(2, len(cursor.fetchall()))
                finally:
                    cursor.close()
                assert spanner_connection._spanner_transaction_started is True
            finally:
                raw_connection.close()

            assert spanner_connection.is_closed is False
            assert spanner_connection.read_only is False
            assert spanner_connection._spanner_transaction_started is False

            with Session(engine) as session:
                reused_connection = session.connection().connection.dbapi_connection
                session.scalars(select(Singer)).all()
        finally:
            engine.dispose()

        assert reused_connection is spanner_connection
        begin_requests = self._requests_of_type(BeginTransactionRequest)
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        eq_(1, len(self._requests_of_type(CreateSessionRequest)))
        eq_(1, len(begin_requests))
        eq_(self._READ_ONLY_OPTIONS, begin_requests[0].options)
        eq_(2, len(execute_requests))
        eq_(TransactionOptions(), execute_requests[0].transaction.begin)
        eq_(self._READ_WRITE_OPTIONS, execute_requests[1].transaction.begin)
