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

"""Base interface and shared types for DB-API transactions and batches.

Private to ``google.cloud.spanner_dbapi``; not part of the public API.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any, Optional, Union

from google.cloud.spanner_dbapi.exceptions import OperationalError, ProgrammingError

if TYPE_CHECKING:  # pragma: NO COVER
    from collections.abc import Iterator, Mapping, Sequence
    from datetime import datetime

    from google.cloud.spanner_dbapi.parsed_statement import Statement
    from google.cloud.spanner_v1 import ExecuteSqlRequest

_ABORTED_TRANSACTION_ERROR = (
    "This transaction has already been aborted. "
    "Rollback this transaction to start a new one."
)


class UnitOfWorkType(Enum):
    """Whether a unit of work is a transaction or a DDL/DML batch."""

    TRANSACTION = "TRANSACTION"
    BATCH = "BATCH"


class UnitOfWorkState(Enum):
    """Execution state of a single transaction or batch.

    Every unit of work starts in ``STARTED``. Transactions end in
    ``COMMITTED``, ``COMMIT_FAILED``, ``ROLLED_BACK``, or ``ABORTED`` (where an
    aborted transaction blocks further work until ``rollback()`` transitions it
    to ``ROLLED_BACK``). Batches end in ``RAN``, ``RUN_FAILED``, or ``ABORTED``
    (where ``ABORTED`` means the caller called ``abort_batch()`` and ends the
    batch immediately).
    """

    STARTED = "STARTED"
    COMMITTED = "COMMITTED"
    COMMIT_FAILED = "COMMIT_FAILED"
    ROLLED_BACK = "ROLLED_BACK"
    RAN = "RAN"
    RUN_FAILED = "RUN_FAILED"
    ABORTED = "ABORTED"

    @property
    def is_active(self) -> bool:
        """Return True while statements can still run in this unit of work."""
        return self is UnitOfWorkState.STARTED


_ALLOWED_TRANSITIONS: dict[
    UnitOfWorkType, dict[UnitOfWorkState, frozenset[UnitOfWorkState]]
] = {
    UnitOfWorkType.TRANSACTION: {
        UnitOfWorkState.STARTED: frozenset(
            {
                UnitOfWorkState.COMMITTED,
                UnitOfWorkState.COMMIT_FAILED,
                UnitOfWorkState.ROLLED_BACK,
                UnitOfWorkState.ABORTED,
            }
        ),
        UnitOfWorkState.ABORTED: frozenset({UnitOfWorkState.ROLLED_BACK}),
    },
    UnitOfWorkType.BATCH: {
        UnitOfWorkState.STARTED: frozenset(
            {
                UnitOfWorkState.RAN,
                UnitOfWorkState.RUN_FAILED,
                UnitOfWorkState.ABORTED,
            }
        ),
    },
}


@dataclass(frozen=True, slots=True)
class ExecutionResult:
    """Result returned to a cursor after running a statement or batch.

    Attributes:
        result_set: Streamed result object carrying ``metadata`` and ``stats``
            for queries and row-returning DML, or ``None`` for plain DML,
            batch DML without row output, and DDL.
        iterator: Row iterator consumed by cursor ``fetch*()`` methods. The
            cursor owns closing ``iterator`` when reset or closed.
        row_count: Affected row count for plain DML, summed row count for a
            DML batch, or ``None`` when no static count applies (such as
            queries or row-returning DML whose count comes from ``stats``).
        batch_row_counts: Per-statement row counts returned by a DML batch, or
            ``None`` for non-batch statements.
    """

    result_set: Optional[Any] = None
    iterator: Optional[Iterator[Any]] = None
    row_count: Optional[int] = None
    batch_row_counts: Optional[tuple[int, ...]] = None


class UnitOfWork(ABC):
    """Common interface for synchronous DB-API transactions and batches.

    A connection holds at most one active unit of work at a time (or a short
    stack when a DML batch runs inside a transaction) and runs operations on it
    synchronously on the connection's thread. Execution settings such as timeouts
    and tags are read from the connection's ``ConnectionState`` rather than
    passed repeatedly on each method call.

    Subclasses implement :attr:`unit_type`, :attr:`name`, and
    :attr:`is_read_only`, and override only the operations they support; all
    other operations raise :class:`ProgrammingError` by default.
    """

    __slots__ = ("_state", "_aborted_error")

    def __init__(self) -> None:
        self._state: UnitOfWorkState = UnitOfWorkState.STARTED
        self._aborted_error: Optional[Exception] = None

    @property
    @abstractmethod
    def unit_type(self) -> UnitOfWorkType:
        """Whether this unit of work is a transaction or a batch."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Short human-readable name used in error messages (such as ``DDL batch``)."""

    @property
    @abstractmethod
    def is_read_only(self) -> bool:
        """Whether this unit of work allows read operations only."""

    @property
    def state(self) -> UnitOfWorkState:
        """Current state of this unit of work."""
        return self._state

    @property
    def is_active(self) -> bool:
        """Return True while this unit of work is in the ``STARTED`` state.

        Connection coordinators must also check :attr:`is_single_use` so a
        single-use transaction is never reused, and keep an ``ABORTED``
        transaction attached until ``rollback()`` clears it so later
        statements fail instead of silently starting a fresh transaction.
        """
        return self._state.is_active

    @property
    def aborted_error(self) -> Optional[Exception]:
        """Root-cause exception that aborted this transaction, if any."""
        return self._aborted_error

    @property
    def is_single_use(self) -> bool:
        """Whether this transaction handles only a single statement."""
        return False

    @property
    def read_timestamp(self) -> Optional[datetime]:
        """Read timestamp of this transaction, or ``None`` if unavailable."""
        return None

    @property
    def commit_timestamp(self) -> Optional[datetime]:
        """Commit timestamp of this transaction, or ``None`` if unavailable."""
        return None

    def _ensure_active(self, operation: str, *, allow_aborted: bool = False) -> None:
        """Ensure this unit of work can still accept ``operation``.

        An aborted transaction normally raises :class:`OperationalError`
        chained from :attr:`aborted_error` so callers must roll back first; pass
        ``allow_aborted=True`` from ``rollback()`` implementations so rolling
        back an aborted transaction succeeds. An aborted batch or any finished
        unit of work raises :class:`ProgrammingError`.
        """
        if (
            self._state is UnitOfWorkState.ABORTED
            and self.unit_type is UnitOfWorkType.TRANSACTION
        ):
            if allow_aborted:
                return
            raise OperationalError(_ABORTED_TRANSACTION_ERROR) from self._aborted_error
        if not self._state.is_active:
            raise ProgrammingError(
                f"Cannot {operation}: this {self.name} is no longer active "
                f"(state={self._state.value})."
            )

    def _transition_state(self, new_state: UnitOfWorkState) -> None:
        """Move this unit of work to ``new_state`` if permitted for its type."""
        if not isinstance(new_state, UnitOfWorkState):
            raise TypeError("new_state must be a UnitOfWorkState.")
        allowed = _ALLOWED_TRANSITIONS[self.unit_type].get(self._state, frozenset())
        if new_state not in allowed:
            raise ValueError(
                f"Invalid UnitOfWork state transition for {self.name}: "
                f"{self._state.value} -> {new_state.value}."
            )
        self._state = new_state
        if new_state is not UnitOfWorkState.ABORTED:
            self._aborted_error = None

    def _mark_aborted(self, error: Optional[Exception] = None) -> None:
        """Transition an active transaction to ``ABORTED`` and store its cause.

        Repeated calls on an already-aborted transaction preserve the original
        abort state without backfilling or overwriting :attr:`aborted_error`.
        """
        if self.unit_type is not UnitOfWorkType.TRANSACTION:
            raise ValueError(
                f"Cannot mark {self.name} as an aborted transaction; "
                "use _transition_state(UnitOfWorkState.ABORTED) for batches."
            )
        if error is not None and not isinstance(error, Exception):
            raise TypeError("aborted error must be an Exception or None.")
        if self._state is UnitOfWorkState.ABORTED:
            return
        self._transition_state(UnitOfWorkState.ABORTED)
        self._aborted_error = error

    def _unsupported_operation_error(self, operation: str) -> ProgrammingError:
        """Return a :class:`ProgrammingError` explaining that ``operation`` is not allowed."""
        return ProgrammingError(f"{operation} is not supported for {self.name}.")

    def execute_query(self, statement: Statement) -> ExecutionResult:
        """Run a query. Raises :class:`ProgrammingError` unless overridden."""
        raise self._unsupported_operation_error("Executing queries")

    def execute_update(self, statement: Statement) -> ExecutionResult:
        """Run a single DML statement (including ``THEN RETURN`` / ``RETURNING``).

        Raises :class:`ProgrammingError` unless overridden.
        """
        raise self._unsupported_operation_error("Executing DML updates")

    def execute_batch_update(self, statements: Sequence[Statement]) -> ExecutionResult:
        """Run a batch of DML statements. Raises :class:`ProgrammingError` unless overridden."""
        raise self._unsupported_operation_error("Executing batch DML updates")

    def execute_ddl(self, sql: str) -> None:
        """Run or buffer one or more semicolon-separated DDL statements.

        Raises :class:`ProgrammingError` unless overridden.
        """
        raise self._unsupported_operation_error("Executing DDL statements")

    def partition_query(
        self,
        statement: Statement,
        query_options: Optional[
            Union[Mapping[str, Any], ExecuteSqlRequest.QueryOptions]
        ] = None,
    ) -> list[str]:
        """Partition a query into encoded partition IDs.

        ``query_options`` is a temporary internal parameter until optimizer
        properties move into ``ConnectionState``. Raises
        :class:`ProgrammingError` unless overridden.
        """
        raise self._unsupported_operation_error("Partitioning queries")

    def run_partitioned_query(self, statement: Statement) -> ExecutionResult:
        """Run a partitioned query. Raises :class:`ProgrammingError` unless overridden."""
        raise self._unsupported_operation_error("Running partitioned queries")

    def commit(self) -> None:
        """Commit this transaction (closing the snapshot on read-only transactions).

        A failure during commit transitions a transaction to ``COMMIT_FAILED``;
        calling ``commit()`` on an already-``ABORTED`` transaction raises
        :class:`OperationalError` and leaves it aborted until ``rollback()``.
        Raises :class:`ProgrammingError` unless overridden.
        """
        raise self._unsupported_operation_error("Commit")

    def rollback(self) -> None:
        """Roll back this transaction (closing the snapshot on read-only transactions).

        Valid when the transaction is ``STARTED`` or ``ABORTED``. Raises
        :class:`ProgrammingError` unless overridden.
        """
        raise self._unsupported_operation_error("Rollback")

    def run_batch(self) -> ExecutionResult:
        """Run the buffered batch statements. Raises :class:`ProgrammingError` unless overridden."""
        raise self._unsupported_operation_error("Running a batch")

    def abort_batch(self) -> None:
        """Discard the buffered batch statements. Raises :class:`ProgrammingError` unless overridden."""
        raise self._unsupported_operation_error("Aborting a batch")

    def close(self) -> None:
        """Release local resources such as sessions or snapshots.

        Performs local cleanup only—does not send commit or rollback RPCs and
        does not change :attr:`state`. Safe to call multiple times, including
        after the unit of work has already ended.
        """
        return None
