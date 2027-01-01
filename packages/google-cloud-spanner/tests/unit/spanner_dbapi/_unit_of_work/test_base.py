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

"""Unit tests for base unit-of-work types and state transitions."""

import re
import unittest
from dataclasses import FrozenInstanceError

import google.cloud.spanner_dbapi._unit_of_work as unit_of_work_package
from google.cloud.spanner_dbapi._unit_of_work import (
    ExecutionResult,
    UnitOfWork,
    UnitOfWorkState,
    UnitOfWorkType,
)
from google.cloud.spanner_dbapi._unit_of_work.base import _ABORTED_TRANSACTION_ERROR
from google.cloud.spanner_dbapi.exceptions import OperationalError, ProgrammingError
from google.cloud.spanner_dbapi.parsed_statement import Statement


class _StubUnitOfWork(UnitOfWork):
    """Minimal concrete UnitOfWork for testing base-class behavior."""

    def __init__(
        self,
        unit_type: UnitOfWorkType = UnitOfWorkType.TRANSACTION,
        name: str = "read-write transaction",
        is_read_only: bool = False,
    ) -> None:
        super().__init__()
        self._unit_type = unit_type
        self._name = name
        self._is_read_only = is_read_only

    @property
    def unit_type(self) -> UnitOfWorkType:
        return self._unit_type

    @property
    def name(self) -> str:
        return self._name

    @property
    def is_read_only(self) -> bool:
        return self._is_read_only


class _StubSingleUseUnitOfWork(_StubUnitOfWork):
    @property
    def is_single_use(self) -> bool:
        return True


class TestUnitOfWorkBase(unittest.TestCase):
    def test_package_exports(self):
        self.assertEqual(
            set(unit_of_work_package.__all__),
            {
                "ExecutionResult",
                "UnitOfWork",
                "UnitOfWorkState",
                "UnitOfWorkType",
            },
        )
        self.assertIs(unit_of_work_package.UnitOfWork, UnitOfWork)
        self.assertIs(unit_of_work_package.ExecutionResult, ExecutionResult)
        self.assertIs(unit_of_work_package.UnitOfWorkState, UnitOfWorkState)
        self.assertIs(unit_of_work_package.UnitOfWorkType, UnitOfWorkType)

    def test_unit_of_work_state_is_active(self):
        for state in UnitOfWorkState:
            with self.subTest(state=state):
                self.assertEqual(state.is_active, state is UnitOfWorkState.STARTED)

    def test_execution_result_defaults_and_immutability(self):
        empty_result = ExecutionResult()
        self.assertIsNone(empty_result.result_set)
        self.assertIsNone(empty_result.iterator)
        self.assertIsNone(empty_result.row_count)
        self.assertIsNone(empty_result.batch_row_counts)

        iterator = iter([(1,)])
        populated_result = ExecutionResult(
            result_set="result_set",
            iterator=iterator,
            row_count=3,
            batch_row_counts=(1, 2),
        )
        self.assertEqual(populated_result.result_set, "result_set")
        self.assertIs(populated_result.iterator, iterator)
        self.assertEqual(populated_result.row_count, 3)
        self.assertEqual(populated_result.batch_row_counts, (1, 2))

        with self.assertRaisesRegex(
            FrozenInstanceError, "cannot assign to field 'row_count'"
        ):
            populated_result.row_count = 4  # type: ignore[misc]

    def test_unit_of_work_is_abstract(self):
        with self.assertRaisesRegex(
            TypeError, "Can't instantiate abstract class UnitOfWork"
        ):
            UnitOfWork()  # type: ignore[abstract]

    def test_unit_of_work_defaults_and_properties(self):
        multi_use = _StubUnitOfWork(
            unit_type=UnitOfWorkType.TRANSACTION,
            name="read-only transaction",
            is_read_only=True,
        )
        self.assertIs(multi_use.unit_type, UnitOfWorkType.TRANSACTION)
        self.assertEqual(multi_use.name, "read-only transaction")
        self.assertTrue(multi_use.is_read_only)
        self.assertIs(multi_use.state, UnitOfWorkState.STARTED)
        self.assertTrue(multi_use.is_active)
        self.assertIsNone(multi_use.aborted_error)
        self.assertFalse(multi_use.is_single_use)
        self.assertIsNone(multi_use.read_timestamp)
        self.assertIsNone(multi_use.commit_timestamp)
        self.assertIsNone(multi_use.close())
        self.assertIsNone(multi_use.close())
        self.assertIs(multi_use.state, UnitOfWorkState.STARTED)

        multi_use._transition_state(UnitOfWorkState.COMMITTED)
        self.assertIsNone(multi_use.close())
        self.assertIs(multi_use.state, UnitOfWorkState.COMMITTED)

        single_use = _StubSingleUseUnitOfWork(
            unit_type=UnitOfWorkType.TRANSACTION,
            name="single-use transaction",
        )
        self.assertTrue(single_use.is_single_use)

    def test_unit_of_work_default_operations_raise_programming_error(self):
        unit = _StubUnitOfWork(
            unit_type=UnitOfWorkType.TRANSACTION,
            name="read-only transaction",
            is_read_only=True,
        )
        statement = Statement("SELECT 1")
        operations = (
            ("Executing queries", lambda: unit.execute_query(statement)),
            ("Executing DML updates", lambda: unit.execute_update(statement)),
            (
                "Executing batch DML updates",
                lambda: unit.execute_batch_update([statement]),
            ),
            ("Executing DDL statements", lambda: unit.execute_ddl("DROP TABLE t")),
            (
                "Partitioning queries",
                lambda: unit.partition_query(statement, query_options={"key": "val"}),
            ),
            (
                "Running partitioned queries",
                lambda: unit.run_partitioned_query(statement),
            ),
            ("Commit", unit.commit),
            ("Rollback", unit.rollback),
            ("Running a batch", unit.run_batch),
            ("Aborting a batch", unit.abort_batch),
        )
        for operation_label, call in operations:
            with self.subTest(operation=operation_label):
                with self.assertRaisesRegex(
                    ProgrammingError,
                    f"{operation_label} is not supported for read-only transaction",
                ):
                    call()

    def test_ensure_active_accepts_started_and_rejects_inactive_states(self):
        started_unit = _StubUnitOfWork()
        started_unit._ensure_active("execute query")
        started_unit._ensure_active("roll back", allow_aborted=True)

        # An aborted batch was ended via abort_batch(), not rolled back as a transaction.
        aborted_batch = _StubUnitOfWork(
            unit_type=UnitOfWorkType.BATCH,
            name="DDL batch",
        )
        aborted_batch._transition_state(UnitOfWorkState.ABORTED)
        for allow_aborted in (False, True):
            with self.subTest(allow_aborted=allow_aborted):
                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Cannot execute statement: this DDL batch is no longer active "
                    "\\(state=ABORTED\\)",
                ):
                    aborted_batch._ensure_active(
                        "execute statement", allow_aborted=allow_aborted
                    )

        for unit_type, name, inactive_state in (
            (
                UnitOfWorkType.TRANSACTION,
                "read-write transaction",
                UnitOfWorkState.COMMITTED,
            ),
            (
                UnitOfWorkType.TRANSACTION,
                "read-write transaction",
                UnitOfWorkState.COMMIT_FAILED,
            ),
            (
                UnitOfWorkType.TRANSACTION,
                "read-write transaction",
                UnitOfWorkState.ROLLED_BACK,
            ),
            (UnitOfWorkType.BATCH, "DML batch", UnitOfWorkState.RAN),
            (UnitOfWorkType.BATCH, "DML batch", UnitOfWorkState.RUN_FAILED),
        ):
            for allow_aborted in (False, True):
                with self.subTest(
                    unit_type=unit_type,
                    state=inactive_state,
                    allow_aborted=allow_aborted,
                ):
                    unit = _StubUnitOfWork(unit_type=unit_type, name=name)
                    unit._transition_state(inactive_state)
                    with self.assertRaisesRegex(
                        ProgrammingError,
                        f"Cannot run operation: this {name} is no longer active "
                        f"\\(state={inactive_state.value}\\)",
                    ):
                        unit._ensure_active(
                            "run operation", allow_aborted=allow_aborted
                        )

    def test_mark_aborted_tracks_and_preserves_cause_and_clears_on_rollback(self):
        root_error = RuntimeError("aborted by backend")
        transaction = _StubUnitOfWork(
            unit_type=UnitOfWorkType.TRANSACTION,
            name="read-write transaction",
        )

        transaction._mark_aborted(root_error)
        self.assertIs(transaction.state, UnitOfWorkState.ABORTED)
        self.assertFalse(transaction.is_active)
        self.assertIs(transaction.aborted_error, root_error)

        # Repeated _mark_aborted preserves the original cause.
        transaction._mark_aborted(RuntimeError("secondary error"))
        self.assertIs(transaction.aborted_error, root_error)

        # Invalid error type on an already-aborted transaction leaves state untouched.
        with self.assertRaisesRegex(
            TypeError, "aborted error must be an Exception or None"
        ):
            transaction._mark_aborted("not an exception")  # type: ignore[arg-type]
        self.assertIs(transaction.state, UnitOfWorkState.ABORTED)
        self.assertIs(transaction.aborted_error, root_error)

        with self.assertRaisesRegex(
            OperationalError, re.escape(_ABORTED_TRANSACTION_ERROR)
        ) as raised:
            transaction._ensure_active("commit")
        self.assertIs(raised.exception.__cause__, root_error)

        transaction._ensure_active("roll back", allow_aborted=True)
        transaction._transition_state(UnitOfWorkState.ROLLED_BACK)
        self.assertIs(transaction.state, UnitOfWorkState.ROLLED_BACK)
        self.assertIsNone(transaction.aborted_error)

    def test_mark_aborted_without_cause_does_not_backfill(self):
        transaction = _StubUnitOfWork(
            unit_type=UnitOfWorkType.TRANSACTION,
            name="read-write transaction",
        )

        transaction._mark_aborted()
        self.assertIs(transaction.state, UnitOfWorkState.ABORTED)
        self.assertIsNone(transaction.aborted_error)

        # A follow-up call cannot attach an unrelated error after the initial abort.
        transaction._mark_aborted(RuntimeError("later error"))
        self.assertIsNone(transaction.aborted_error)

        with self.assertRaisesRegex(
            OperationalError, re.escape(_ABORTED_TRANSACTION_ERROR)
        ) as raised:
            transaction._ensure_active("execute query")
        self.assertIsNone(raised.exception.__cause__)

    def test_mark_aborted_validation_errors(self):
        batch = _StubUnitOfWork(unit_type=UnitOfWorkType.BATCH, name="DDL batch")
        with self.assertRaisesRegex(
            ValueError, "Cannot mark DDL batch as an aborted transaction"
        ):
            batch._mark_aborted(RuntimeError("aborted"))
        self.assertIs(batch.state, UnitOfWorkState.STARTED)
        self.assertIsNone(batch.aborted_error)

        transaction = _StubUnitOfWork(
            unit_type=UnitOfWorkType.TRANSACTION,
            name="read-write transaction",
        )
        for invalid_error in ("not an exception", KeyboardInterrupt()):
            with self.subTest(invalid_error=type(invalid_error).__name__):
                with self.assertRaisesRegex(
                    TypeError, "aborted error must be an Exception or None"
                ):
                    transaction._mark_aborted(invalid_error)  # type: ignore[arg-type]
                self.assertIs(transaction.state, UnitOfWorkState.STARTED)
                self.assertIsNone(transaction.aborted_error)

        transaction._transition_state(UnitOfWorkState.COMMITTED)
        with self.assertRaisesRegex(
            ValueError,
            "Invalid UnitOfWork state transition for read-write transaction: "
            "COMMITTED -> ABORTED",
        ):
            transaction._mark_aborted(RuntimeError("too late"))
        self.assertIs(transaction.state, UnitOfWorkState.COMMITTED)
        self.assertIsNone(transaction.aborted_error)

    def test_transition_state_exhaustive_matrix(self):
        allowed_by_type = {
            UnitOfWorkType.TRANSACTION: {
                UnitOfWorkState.STARTED: {
                    UnitOfWorkState.COMMITTED,
                    UnitOfWorkState.COMMIT_FAILED,
                    UnitOfWorkState.ROLLED_BACK,
                    UnitOfWorkState.ABORTED,
                },
                UnitOfWorkState.COMMITTED: set(),
                UnitOfWorkState.COMMIT_FAILED: set(),
                UnitOfWorkState.ROLLED_BACK: set(),
                UnitOfWorkState.ABORTED: {UnitOfWorkState.ROLLED_BACK},
            },
            UnitOfWorkType.BATCH: {
                UnitOfWorkState.STARTED: {
                    UnitOfWorkState.RAN,
                    UnitOfWorkState.RUN_FAILED,
                    UnitOfWorkState.ABORTED,
                },
                UnitOfWorkState.RAN: set(),
                UnitOfWorkState.RUN_FAILED: set(),
                UnitOfWorkState.ABORTED: set(),
            },
        }
        name_by_type = {
            UnitOfWorkType.TRANSACTION: "read-write transaction",
            UnitOfWorkType.BATCH: "DDL batch",
        }

        for unit_type, state_map in allowed_by_type.items():
            unit_name = name_by_type[unit_type]
            for from_state, allowed_targets in state_map.items():
                for to_state in UnitOfWorkState:
                    with self.subTest(
                        unit_type=unit_type.value,
                        from_state=from_state.value,
                        to_state=to_state.value,
                    ):
                        unit = _StubUnitOfWork(unit_type=unit_type, name=unit_name)
                        if from_state is not UnitOfWorkState.STARTED:
                            unit._transition_state(from_state)

                        if to_state in allowed_targets:
                            unit._transition_state(to_state)
                            self.assertIs(unit.state, to_state)
                            self.assertFalse(unit.is_active)
                        else:
                            with self.assertRaisesRegex(
                                ValueError,
                                f"Invalid UnitOfWork state transition for {unit_name}: "
                                f"{from_state.value} -> {to_state.value}",
                            ):
                                unit._transition_state(to_state)
                            self.assertIs(unit.state, from_state)

        unit = _StubUnitOfWork()
        with self.assertRaisesRegex(TypeError, "new_state must be a UnitOfWorkState"):
            unit._transition_state("COMMITTED")  # type: ignore[arg-type]
        self.assertIs(unit.state, UnitOfWorkState.STARTED)
