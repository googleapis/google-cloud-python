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

"""Internal layered, optionally transactional ConnectionState store.

Private to ``google.cloud.spanner_dbapi``; not part of the public API.
"""

from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from types import MappingProxyType
from typing import Any, Optional, TypeVar, Union, cast

from google.cloud.spanner_dbapi._connection_state._normalization import (
    _copy_property_map,
    _normalize_aliases,
    _normalize_initial_values,
    _normalize_properties,
    _pop_from_layer,
)
from google.cloud.spanner_dbapi._connection_state.connection_property import (
    ConnectionProperty,
    ConnectionPropertyValue,
    _check_property_mutable,
    _validate_connection_property,
)
from google.cloud.spanner_dbapi._connection_state.types import (
    _CONNECTION_STATE_TYPE_KEY,
    ConnectionStateType,
    PropertyAlias,
    PropertyContext,
    _identity_string_converter,
    _normalize_extension,
    _normalize_identifier,
    _PropertyOperation,
    _unknown_property_error,
    _ValueScope,
)
from google.cloud.spanner_dbapi.exceptions import ProgrammingError

T = TypeVar("T")


class ConnectionState:
    """Layered, optionally transactional connection property store.

    Property values are resolved across four layers from highest to lowest
    precedence:

    1. Statement-scoped properties (highest precedence, managed via
       :meth:`statement_scope`, :meth:`set_statement_scoped_value`, and
       :meth:`clear_statement_scoped_values`). Preserved across :meth:`commit`
       and :meth:`rollback` so committing or rolling back a transaction does
       not discard active statement overrides; cleared on :meth:`reset`.
    2. Transaction-local properties (``SET LOCAL`` / per-transaction overrides;
       cleared on both :meth:`commit` and :meth:`rollback`).
    3. Transaction-staged properties (used when :attr:`state_type` is
       :attr:`ConnectionStateType.TRANSACTIONAL`; promoted on :meth:`commit`
       and discarded on :meth:`rollback`).
    4. Connection properties (committed connection-lifetime state).

    Startup-only (:attr:`PropertyContext.STARTUP`) and ``sensitive`` properties
    are configured exclusively through ``initial_values`` at construction time
    and cannot be modified afterward. Namespaced properties of the form
    ``extension.name`` (such as PostgreSQL custom settings set via
    ``SET my_extension.my_property = 'value'``) do not need to be
    pre-registered; setting an unregistered ``extension.name`` property creates
    a string-valued property on the fly and removes it when reset.

    Not thread-safe: callers must serialize access per connection, matching
    PEP 249 ``threadsafety = 1`` and :class:`google.cloud.spanner_dbapi.Connection`.
    """

    __slots__ = (
        "_state_type",
        "_properties",
        "_transaction_properties",
        "_local_properties",
        "_statement_scoped_properties",
        "_statement_scoped_stack",
        "_aliases",
    )

    def __init__(
        self,
        properties: Optional[Mapping[str, ConnectionProperty[Any]]] = None,
        initial_values: Optional[Mapping[str, ConnectionPropertyValue[Any]]] = None,
        default_type: ConnectionStateType = ConnectionStateType.NON_TRANSACTIONAL,
        aliases: Optional[
            Mapping[str, Union[str, PropertyAlias, tuple[str, bool]]]
        ] = None,
    ) -> None:
        if not isinstance(default_type, ConnectionStateType):
            raise TypeError("default_type must be a ConnectionStateType.")
        if default_type is ConnectionStateType.DEFAULT:
            raise ValueError("default_type must be TRANSACTIONAL or NON_TRANSACTIONAL.")

        normalized_initial_values = _normalize_initial_values(initial_values)
        registered_properties = _normalize_properties(properties)
        normalized_aliases = _normalize_aliases(aliases)

        self._properties: dict[str, ConnectionPropertyValue[Any]] = {}
        self._transaction_properties: Optional[
            dict[str, ConnectionPropertyValue[Any]]
        ] = None
        self._local_properties: Optional[dict[str, ConnectionPropertyValue[Any]]] = None
        self._statement_scoped_properties: Optional[
            dict[str, ConnectionPropertyValue[Any]]
        ] = None
        self._statement_scoped_stack: list[
            Optional[dict[str, ConnectionPropertyValue[Any]]]
        ] = []
        self._aliases: dict[str, PropertyAlias] = normalized_aliases

        for key, connection_property in registered_properties.items():
            self._properties[key] = connection_property.create_initial_value(
                normalized_initial_values.get(key)
            )

        for key, initial_value in normalized_initial_values.items():
            if key in self._properties:
                continue
            connection_property = initial_value.property
            if (
                not connection_property.has_extension
                and not connection_property.internal
            ):
                raise _unknown_property_error(key)
            self._properties[key] = connection_property.create_initial_value(
                initial_value
            )

        for alias_name in self._aliases:
            if alias_name in self._properties:
                raise ValueError(
                    f'Alias "{alias_name}" collides with registered connection '
                    f'property "{alias_name}".'
                )

        self._state_type: ConnectionStateType = self._resolve_initial_state_type(
            default_type
        )

    @property
    def state_type(self) -> ConnectionStateType:
        """Return the immutable :class:`ConnectionStateType` for this store.

        Determined once at initialization: if a ``connection_state_type``
        property is configured to :attr:`ConnectionStateType.TRANSACTIONAL` or
        :attr:`ConnectionStateType.NON_TRANSACTIONAL`, that value is used.
        Otherwise uses the ``default_type`` passed at construction (defaulting
        to :attr:`ConnectionStateType.NON_TRANSACTIONAL`).
        """
        return self._state_type

    def has_transactional_changes(self) -> bool:
        """Return True if uncommitted transaction-staged or ``SET LOCAL`` overrides exist."""
        return bool(self._transaction_properties or self._local_properties)

    def add_alias(self, name: str, target: str, *, read_only: bool = False) -> None:
        """Map an unqualified alias ``name`` to ``target``, replacing any prior mapping.

        Raises :class:`ValueError` if ``name`` targets itself or collides with
        a registered property key.
        """
        property_alias = PropertyAlias(name=name, target=target, read_only=read_only)
        if property_alias.name in self._properties:
            raise ValueError(
                f'Alias "{property_alias.name}" collides with registered '
                f'connection property "{property_alias.name}".'
            )
        self._aliases[property_alias.name] = property_alias

    def get_all_values(
        self,
        *,
        include_uncommitted: bool = False,
        include_sensitive: bool = False,
        include_internal: bool = False,
    ) -> Mapping[str, ConnectionPropertyValue[Any]]:
        """Return a read-only mapping of property values.

        By default, ``sensitive=True`` and ``internal=True`` properties are
        excluded unless explicitly requested. When ``include_uncommitted=False``
        (default), returns committed connection state only; when
        ``include_uncommitted=True``, applies transaction-staged,
        transaction-local, and statement-scoped overrides from lowest to
        highest precedence and omits removed entries.
        """
        if include_uncommitted:
            merged: dict[str, ConnectionPropertyValue[Any]] = dict(self._properties)
            for layer in (
                self._transaction_properties,
                self._local_properties,
                self._statement_scoped_properties,
            ):
                if layer is not None:
                    merged.update(layer)
        else:
            merged = self._properties

        filtered = {
            key: property_value
            for key, property_value in merged.items()
            if not property_value.removed
            and (include_sensitive or not property_value.property.sensitive)
            and (include_internal or not property_value.property.internal)
        }
        return MappingProxyType(filtered)

    def get_value(self, connection_property: ConnectionProperty[T]) -> T:
        """Resolve the active value of ``connection_property`` across all four layers.

        Searches statement-scoped, local, transaction-staged, and connection
        layers in order, raising :class:`ProgrammingError` if the property is
        unknown or currently marked as removed.
        """
        _validate_connection_property(connection_property)
        existing = self._find_existing_property_value(connection_property.key)
        if existing is None or existing.removed:
            raise _unknown_property_error(connection_property.key)
        return existing.value

    def try_get_value(
        self, connection_property: ConnectionProperty[T]
    ) -> Optional[ConnectionPropertyValue[T]]:
        """Look up ``connection_property`` across all layers, returning its :class:`ConnectionPropertyValue` or ``None``.

        Returns ``None`` instead of raising when the property is unregistered or
        marked as removed.
        """
        _validate_connection_property(connection_property)
        existing = self._find_existing_property_value(connection_property.key)
        if existing is None or existing.removed:
            return None
        return cast(ConnectionPropertyValue[T], existing)

    def get_property_value(
        self, connection_property: ConnectionProperty[T]
    ) -> ConnectionPropertyValue[T]:
        """Look up ``connection_property`` across all layers and return its :class:`ConnectionPropertyValue`.

        Unlike :meth:`try_get_value`, raises :class:`ProgrammingError` when the
        property is undefined or marked as removed.
        """
        property_value = self.try_get_value(connection_property)
        if property_value is None:
            raise _unknown_property_error(connection_property.key)
        return property_value

    def set_value(
        self,
        connection_property: ConnectionProperty[T],
        value: T,
        *,
        in_transaction: bool,
    ) -> None:
        """Write ``value`` to connection state, or stage it for commit if in a transaction.

        Stages into the transaction layer when ``in_transaction=True`` and
        :attr:`state_type` is :attr:`ConnectionStateType.TRANSACTIONAL`;
        otherwise updates connection state directly. Any shadowing ``SET LOCAL``
        override for the same key is cleared.
        """
        self._update_property(
            connection_property,
            value,
            operation=_PropertyOperation.SET,
            scope=_ValueScope.CONNECTION,
            in_transaction=in_transaction,
            allow_read_only=False,
        )

    def set_internal_value(
        self,
        connection_property: ConnectionProperty[T],
        value: T,
        *,
        in_transaction: bool,
    ) -> None:
        """Update a ``read_only`` runtime property or driver-internal property.

        Bypasses ``read_only`` guards while still enforcing value validation
        and rejecting ``STARTUP`` and ``sensitive`` properties.
        """
        self._update_property(
            connection_property,
            value,
            operation=_PropertyOperation.SET,
            scope=_ValueScope.CONNECTION,
            in_transaction=in_transaction,
            allow_read_only=True,
        )

    def set_internal_default_value(
        self,
        connection_property: ConnectionProperty[T],
        *,
        in_transaction: bool,
    ) -> None:
        """Clear a ``read_only`` runtime property or driver-internal property to its default.

        Restores ``connection_property.default_value`` and sets ``has_value`` to
        ``connection_property.has_default_value`` (allowing runtime properties
        such as ``commit_timestamp`` and ``read_timestamp`` to return to an
        unset ``has_value=False`` state). Bypasses ``read_only`` guards while
        still rejecting ``STARTUP`` and ``sensitive`` properties.
        """
        self._update_property(
            connection_property,
            None,
            operation=_PropertyOperation.DEFAULT,
            scope=_ValueScope.CONNECTION,
            in_transaction=in_transaction,
            allow_read_only=True,
        )

    def set_default_value(
        self,
        connection_property: ConnectionProperty[T],
        *,
        in_transaction: bool,
    ) -> None:
        """Clear ``connection_property`` to its built-in definition default (``SET prop = NULL``).

        Unlike :meth:`reset_value`, ignores any startup value passed when the
        connection was created and applies ``connection_property.default_value``.
        """
        self._update_property(
            connection_property,
            None,
            operation=_PropertyOperation.DEFAULT,
            scope=_ValueScope.CONNECTION,
            in_transaction=in_transaction,
            allow_read_only=False,
        )

    def set_local_value(
        self,
        connection_property: ConnectionProperty[T],
        value: T,
        *,
        in_transaction: bool,
    ) -> None:
        """Override ``connection_property`` for the remainder of the current transaction.

        Local overrides are discarded on both :meth:`commit` and
        :meth:`rollback` regardless of :attr:`state_type`. When
        ``in_transaction=False``, guards and value validation still run and the
        call completes as a no-op (matching PostgreSQL ``SET LOCAL``).
        """
        self._update_property(
            connection_property,
            value,
            operation=_PropertyOperation.SET,
            scope=_ValueScope.LOCAL,
            in_transaction=in_transaction,
            allow_read_only=False,
        )

    def set_local_default_value(
        self,
        connection_property: ConnectionProperty[T],
        *,
        in_transaction: bool,
    ) -> None:
        """Override ``connection_property`` locally to its built-in default (``SET LOCAL prop = NULL``).

        Applies only for the current transaction (cleared on commit and
        rollback) and validates as a no-op when ``in_transaction=False``.
        """
        self._update_property(
            connection_property,
            None,
            operation=_PropertyOperation.DEFAULT,
            scope=_ValueScope.LOCAL,
            in_transaction=in_transaction,
            allow_read_only=False,
        )

    def set_statement_scoped_value(
        self, connection_property: ConnectionProperty[T], value: T
    ) -> None:
        """Override ``connection_property`` in the highest-precedence statement layer.

        Remains active until cleared by :meth:`statement_scope` exit,
        :meth:`clear_statement_scoped_values`, or :meth:`reset`. Preserved
        across :meth:`commit` and :meth:`rollback`.
        """
        self._update_property(
            connection_property,
            value,
            operation=_PropertyOperation.SET,
            scope=_ValueScope.STATEMENT,
            in_transaction=False,
            allow_read_only=False,
        )

    def set_statement_scoped_default_value(
        self, connection_property: ConnectionProperty[T]
    ) -> None:
        """Override ``connection_property`` for the current statement to its built-in default."""
        self._update_property(
            connection_property,
            None,
            operation=_PropertyOperation.DEFAULT,
            scope=_ValueScope.STATEMENT,
            in_transaction=False,
            allow_read_only=False,
        )

    def reset_value(
        self,
        connection_property: ConnectionProperty[T],
        *,
        in_transaction: bool,
    ) -> None:
        """Restore ``connection_property`` to the value it had at connection startup.

        Unlike :meth:`set_default_value`, preserves startup overrides rather
        than reverting to ``default_value``. Unregistered ``extension.name``
        properties added after startup are removed (or marked as removed until
        commit when transactional).
        """
        self._update_property(
            connection_property,
            None,
            operation=_PropertyOperation.RESET,
            scope=_ValueScope.CONNECTION,
            in_transaction=in_transaction,
            allow_read_only=False,
        )

    def reset_local_value(
        self,
        connection_property: ConnectionProperty[T],
        *,
        in_transaction: bool,
    ) -> None:
        """Restore ``connection_property`` to its startup value for the current transaction only.

        Matches ``SET LOCAL prop = DEFAULT``: hides any connection/transaction
        value until commit or rollback, and validates as a no-op when
        ``in_transaction=False``.
        """
        self._update_property(
            connection_property,
            None,
            operation=_PropertyOperation.RESET,
            scope=_ValueScope.LOCAL,
            in_transaction=in_transaction,
            allow_read_only=False,
        )

    def reset_statement_scoped_value(
        self, connection_property: ConnectionProperty[T]
    ) -> None:
        """Restore ``connection_property`` to its startup value for the current statement only."""
        self._update_property(
            connection_property,
            None,
            operation=_PropertyOperation.RESET,
            scope=_ValueScope.STATEMENT,
            in_transaction=False,
            allow_read_only=False,
        )

    def find_property(
        self, extension: Optional[str], name: str
    ) -> ConnectionProperty[Any]:
        """Resolve a :class:`ConnectionProperty` by ``extension`` and ``name``.

        Unqualified names (``extension`` is ``None`` or empty) are checked
        against registered aliases first. Internal properties are hidden and
        rejected as unrecognized. Unregistered two-part ``extension.name`` keys
        yield a string-valued user-context property on the fly.
        """
        normalized_extension, normalized_name = self._normalize_lookup_parts(
            extension, name
        )
        key, _ = self._resolve_key_and_alias(normalized_extension, normalized_name)
        existing = self._find_existing_property_value(key)
        if existing is not None:
            if existing.property.internal:
                raise _unknown_property_error(key)
            if not existing.removed:
                return existing.property
        if "." in key:
            return self._create_dynamic_extension_for_key(key)
        raise _unknown_property_error(key)

    def get_property_value_by_name(
        self, extension: Optional[str], name: str
    ) -> ConnectionPropertyValue[Any]:
        """Look up a property's current :class:`ConnectionPropertyValue` by string name for SQL ``SHOW``.

        Resolves aliases for unqualified names, rejects ``sensitive`` and
        ``internal`` properties with :class:`ProgrammingError`, and returns the
        :class:`ConnectionPropertyValue` preserving ``property`` metadata,
        ``value``, and ``has_value``.
        """
        normalized_extension, normalized_name = self._normalize_lookup_parts(
            extension, name
        )
        key, _ = self._resolve_key_and_alias(normalized_extension, normalized_name)
        existing = self._find_existing_property_value(key)
        if existing is None or existing.removed or existing.property.internal:
            raise _unknown_property_error(key)
        if existing.property.sensitive:
            raise ProgrammingError(
                f'Cannot read sensitive connection property "{existing.property.key}".'
            )
        return existing

    def set_string_value(
        self,
        extension: Optional[str],
        name: str,
        raw_value: str,
        *,
        in_transaction: bool,
        allow_special_keywords: bool = True,
    ) -> None:
        """Parse and apply a SQL ``SET`` value in the connection or transaction layer.

        Resolves registered aliases for unqualified names. When
        ``allow_special_keywords=True``, case-insensitive ``"null"`` clears to
        the property's built-in default and ``"default"`` resets to the startup
        value. Pass ``allow_special_keywords=False`` for quoted string literals
        such as ``SET prop = 'default'``.
        """
        self._set_string_value_for_scope(
            extension,
            name,
            raw_value,
            in_transaction=in_transaction,
            scope=_ValueScope.CONNECTION,
            allow_special_keywords=allow_special_keywords,
        )

    def set_local_string_value(
        self,
        extension: Optional[str],
        name: str,
        raw_value: str,
        *,
        in_transaction: bool,
        allow_special_keywords: bool = True,
    ) -> None:
        """Parse and apply a SQL ``SET LOCAL`` value for the current transaction.

        Resolves registered aliases for unqualified names, supports ``"null"``
        and ``"default"`` keywords when ``allow_special_keywords=True``, and
        validates as a no-op when ``in_transaction=False``.
        """
        self._set_string_value_for_scope(
            extension,
            name,
            raw_value,
            in_transaction=in_transaction,
            scope=_ValueScope.LOCAL,
            allow_special_keywords=allow_special_keywords,
        )

    def set_statement_scoped_string_value(
        self,
        extension: Optional[str],
        name: str,
        raw_value: str,
        *,
        allow_special_keywords: bool = True,
    ) -> None:
        """Parse and apply a string value in the statement-scoped layer.

        Resolves registered aliases for unqualified names and supports
        ``"null"`` and ``"default"`` keywords when
        ``allow_special_keywords=True``.
        """
        self._set_string_value_for_scope(
            extension,
            name,
            raw_value,
            in_transaction=False,
            scope=_ValueScope.STATEMENT,
            allow_special_keywords=allow_special_keywords,
        )

    def reset_string_value(
        self,
        extension: Optional[str],
        name: str,
        *,
        in_transaction: bool,
    ) -> None:
        """Handle SQL ``RESET [extension.]name``, restoring the property's startup value.

        Resolves aliases for unqualified names and removes unregistered
        ``extension.name`` properties added after startup.
        """
        self._update_property_from_string(
            extension,
            name,
            operation=_PropertyOperation.RESET,
            raw_value="",
            in_transaction=in_transaction,
            scope=_ValueScope.CONNECTION,
        )

    def commit(self) -> None:
        """Apply staged transactional changes to connection state and clear transaction layers.

        Extension properties marked as removed in the transaction layer are
        deleted from connection state and transaction-local (``SET LOCAL``)
        overrides are discarded. Statement-scoped overrides and active
        :meth:`statement_scope` frames are preserved (cleaning up any
        statement-scoped removal markers that are no longer needed) so commits
        occurring inside a statement scope do not drop active statement
        overrides. Safe to call when no transactional changes are staged.
        """
        if self._transaction_properties is not None:
            for key, property_value in self._transaction_properties.items():
                if property_value.removed:
                    self._properties.pop(key, None)
                else:
                    self._properties[key] = property_value
        self._transaction_properties = None
        self._local_properties = None
        self._prune_statement_removal_markers()

    def rollback(self) -> None:
        """Discard staged transactional and transaction-local (``SET LOCAL``) overrides.

        Committed connection state, statement-scoped overrides, and active
        :meth:`statement_scope` frames are preserved (cleaning up any
        statement-scoped removal markers that are no longer needed). Safe to
        call when no transactional changes are staged.
        """
        self._transaction_properties = None
        self._local_properties = None
        self._prune_statement_removal_markers()

    def clear_statement_scoped_values(self) -> None:
        """Drop overrides in the active statement frame without altering enclosing frames."""
        self._statement_scoped_properties = None

    @contextmanager
    def statement_scope(
        self,
        overrides: Optional[Mapping[ConnectionProperty[Any], Any]] = None,
        *,
        inherit: bool = True,
    ) -> Generator[None, None, None]:
        """Temporarily apply statement-scoped overrides for the duration of a ``with`` block.

        Any ``overrides`` are validated atomically before the scope is entered.
        Statement-scoped frames survive :meth:`commit` and :meth:`rollback`,
        whereas :meth:`reset` clears both the active frame and saved enclosing
        frames. Do not hold a ``statement_scope`` open across a ``yield``;
        nested scopes must exit in last-in, first-out order.

        Args:
            overrides: Optional mapping of :class:`ConnectionProperty` to value
                to overlay for the duration of the scope.
            inherit: When ``True`` (default), an outermost scope adopts any
                pre-staged statement-scoped properties and clears them on exit,
                while a nested scope inherits and restores the enclosing frame.
                When ``False``, the scope starts from a clean statement-scoped
                layer and restores the caller's frame on exit.
        """
        if overrides is not None and not isinstance(overrides, Mapping):
            raise TypeError("Statement scope overrides must be a mapping.")

        self._enter_statement_scope(overrides, inherit=inherit)
        expected_depth = len(self._statement_scoped_stack)
        try:
            yield
        finally:
            if len(self._statement_scoped_stack) != expected_depth:
                raise RuntimeError(
                    "statement_scope exited out of order; do not hold a "
                    "statement_scope across a yield."
                )
            self._statement_scoped_properties = self._statement_scoped_stack.pop()

    def reset(self) -> None:
        """Reset all mutable properties back to their connection-startup state.

        Clears all transient layers (transactional, local, and statement-scoped,
        including saved :meth:`statement_scope` frames). For every committed
        ``USER``-context property (including ``read_only`` runtime properties
        such as timestamps so they clear on pool return), removes
        ``remove_at_reset`` dynamic extensions and restores remaining
        properties to their startup value.
        """
        self._transaction_properties = None
        self._local_properties = None
        self._clear_statement_scoped_state()
        for key, property_value in list(self._properties.items()):
            if property_value.property.context is not PropertyContext.USER:
                continue
            if property_value.remove_at_reset:
                del self._properties[key]
            else:
                self._properties[key] = property_value._with_reset()

    def snapshot(self) -> "ConnectionState":
        """Clone all four property layers and aliases into an independent state copy.

        Intended for long-lived objects (such as open result sets) that need a
        point-in-time read-only view unaffected by subsequent connection
        mutations. Because :class:`ConnectionPropertyValue` instances are
        immutable, layer dicts are shallow-copied without copying individual
        entries (stored values must be treated as immutable). Snapshots start
        with an empty :meth:`statement_scope` frame stack, so entering
        :meth:`statement_scope` on a snapshot treats captured statement-scoped
        entries as pre-staged values for that scope.
        """
        copied_state = object.__new__(type(self))
        copied_state._state_type = self._state_type
        copied_state._properties = dict(self._properties)
        copied_state._transaction_properties = _copy_property_map(
            self._transaction_properties
        )
        copied_state._local_properties = _copy_property_map(self._local_properties)
        copied_state._statement_scoped_properties = _copy_property_map(
            self._statement_scoped_properties
        )
        copied_state._statement_scoped_stack = []
        copied_state._aliases = dict(self._aliases)
        return copied_state

    def _resolve_initial_state_type(
        self, default_type: ConnectionStateType
    ) -> ConnectionStateType:
        """Determine the immutable :class:`ConnectionStateType` during initialization."""
        configured_entry = self._properties.get(_CONNECTION_STATE_TYPE_KEY)
        if configured_entry is None or configured_entry.value is None:
            return default_type
        configured_type = configured_entry.value
        if not isinstance(configured_type, ConnectionStateType):
            raise ProgrammingError(
                f'Invalid value for connection property "{_CONNECTION_STATE_TYPE_KEY}".'
            )
        if configured_type is ConnectionStateType.DEFAULT:
            return default_type
        return configured_type

    def _prune_statement_frame(
        self, frame: Optional[dict[str, ConnectionPropertyValue[Any]]]
    ) -> Optional[dict[str, ConnectionPropertyValue[Any]]]:
        """Drop statement-scoped removal markers that no longer hide an entry in ``_properties``."""
        if frame is None:
            return None
        pruned = {
            key: property_value
            for key, property_value in frame.items()
            if not (property_value.removed and key not in self._properties)
        }
        return pruned or None

    def _update_statement_frames(
        self,
        transform: Callable[
            [Optional[dict[str, ConnectionPropertyValue[Any]]]],
            Optional[dict[str, ConnectionPropertyValue[Any]]],
        ],
    ) -> None:
        """Apply ``transform`` to the active statement frame and every saved enclosing frame."""
        self._statement_scoped_properties = transform(self._statement_scoped_properties)
        if self._statement_scoped_stack:
            self._statement_scoped_stack = [
                transform(frame) for frame in self._statement_scoped_stack
            ]

    def _prune_statement_removal_markers(self) -> None:
        """Clean up statement-scoped removal markers no longer needed after ``commit()`` or ``rollback()``."""
        self._update_statement_frames(self._prune_statement_frame)

    @staticmethod
    def _prune_key_removal_marker_from_frame(
        frame: Optional[dict[str, ConnectionPropertyValue[Any]]],
        property_key: str,
    ) -> Optional[dict[str, ConnectionPropertyValue[Any]]]:
        """Drop a removal marker for ``property_key`` from one statement-scoped frame."""
        if frame is not None:
            entry = frame.get(property_key)
            if entry is not None and entry.removed:
                return _pop_from_layer(frame, property_key)
        return frame

    def _prune_statement_key_removal_marker(self, property_key: str) -> None:
        """Drop a statement-scoped removal marker for ``property_key`` after a lower-layer ``RESET``.

        Called only after ``_local_properties`` and live
        ``_transaction_properties`` no longer contain ``property_key``. If
        ``property_key`` still exists in ``_properties``, any statement-scoped
        removal marker is kept so a later transaction rollback does not make
        the committed entry visible again.
        """
        if property_key in self._properties:
            return
        self._update_statement_frames(
            lambda frame: self._prune_key_removal_marker_from_frame(frame, property_key)
        )

    def _clear_statement_scoped_state(self) -> None:
        """Clear active statement overrides and null out saved enclosing stack frames.

        Preserving ``len(self._statement_scoped_stack)`` (by replacing each
        saved frame with ``None`` instead of clearing the list) ensures active
        :meth:`statement_scope` blocks still exit cleanly without restoring
        pre-reset overrides.
        """
        self._statement_scoped_properties = None
        if self._statement_scoped_stack:
            self._statement_scoped_stack = [None] * len(self._statement_scoped_stack)

    @staticmethod
    def _create_dynamic_extension_for_key(key: str) -> ConnectionProperty[Any]:
        """Create a default string-valued ``USER`` property definition for an unregistered ``extension.name`` key."""
        # Both _normalize_lookup_parts and PropertyAlias reject embedded dots
        # in each segment, so key contains at most one ".".
        extension, name = key.split(".", 1)
        return ConnectionProperty(
            name=name,
            extension=extension,
            description=f"Custom extension property {extension}.{name}.",
            default_value=None,
            has_default_value=False,
            value_type=str,
            null_allowed=True,
            context=PropertyContext.USER,
            converter=_identity_string_converter,
        )

    def _normalize_lookup_parts(
        self, extension: Optional[str], name: str
    ) -> tuple[Optional[str], str]:
        """Normalize SQL lookup identifiers, translating invalid identifier values into :class:`ProgrammingError`."""
        try:
            normalized_extension = _normalize_extension(extension)
            normalized_name = _normalize_identifier(name, field_label="property name")
        except ValueError as error:
            raise ProgrammingError(str(error)) from error
        return normalized_extension, normalized_name

    def _resolve_key_and_alias(
        self, normalized_extension: Optional[str], normalized_name: str
    ) -> tuple[str, Optional[PropertyAlias]]:
        """Resolve the normalized property key and optional matching alias for SQL string lookups.

        Aliases apply only to unqualified names (``normalized_extension is None``)
        and are not resolved recursively (an alias cannot chain to another alias).
        """
        if normalized_extension is None:
            property_alias = self._aliases.get(normalized_name)
            if property_alias is not None:
                return property_alias.target, property_alias
            return normalized_name, None
        return f"{normalized_extension}.{normalized_name}", None

    @staticmethod
    def _find_in_layers(
        property_key: str,
        search_layers: tuple[Optional[dict[str, ConnectionPropertyValue[Any]]], ...],
    ) -> Optional[ConnectionPropertyValue[Any]]:
        """Return the first matching entry (including entries marked as removed) in ``search_layers``."""
        for layer in search_layers:
            if layer is not None:
                entry = layer.get(property_key)
                if entry is not None:
                    return entry
        return None

    def _find_existing_property_value(
        self, property_key: str
    ) -> Optional[ConnectionPropertyValue[Any]]:
        """Look up ``property_key`` across all four layers from highest to lowest precedence."""
        return self._find_in_layers(
            property_key,
            (
                self._statement_scoped_properties,
                self._local_properties,
                self._transaction_properties,
                self._properties,
            ),
        )

    def _should_write_directly(
        self,
        scope: _ValueScope,
        *,
        in_transaction: bool,
    ) -> bool:
        """Return True if an update should write straight to ``_properties``."""
        return scope is _ValueScope.CONNECTION and (
            not in_transaction
            or self._state_type is ConnectionStateType.NON_TRANSACTIONAL
        )

    def _find_connection_entry(
        self, property_key: str, *, write_directly: bool
    ) -> Optional[ConnectionPropertyValue[Any]]:
        """Locate the active entry for a connection-level update.

        Direct writes include committed and staged entries regardless of
        transactional removal markers. Staged transactional writes treat a
        transactional removal marker as absent and fall back to any live
        transaction-local override so ``RESET`` can clear a local-only entry.
        """
        if write_directly:
            return self._find_in_layers(
                property_key,
                (
                    self._properties,
                    self._transaction_properties,
                    self._local_properties,
                ),
            )
        existing = self._find_in_layers(
            property_key, (self._transaction_properties, self._properties)
        )
        if existing is not None and not existing.removed:
            return existing
        if (
            self._local_properties is not None
            and property_key in self._local_properties
        ):
            return self._local_properties[property_key]
        return None

    def _resolve_scope_entry(
        self,
        property_key: str,
        *,
        scope: _ValueScope,
        write_directly: bool,
    ) -> Optional[ConnectionPropertyValue[Any]]:
        """Locate the active entry for an update targeting ``scope``.

        Delegates ``CONNECTION`` lookups to :meth:`_find_connection_entry`.
        For ``LOCAL`` and ``STATEMENT`` scopes, searches from that layer down to
        ``_properties`` and treats removed entries as absent.
        """
        if scope is _ValueScope.CONNECTION:
            return self._find_connection_entry(
                property_key, write_directly=write_directly
            )

        search_layers: tuple[Optional[dict[str, ConnectionPropertyValue[Any]]], ...] = (
            (
                self._local_properties,
                self._transaction_properties,
                self._properties,
            )
            if scope is _ValueScope.LOCAL
            else (
                self._statement_scoped_properties,
                self._local_properties,
                self._transaction_properties,
                self._properties,
            )
        )
        existing = self._find_in_layers(property_key, search_layers)
        if existing is not None and not existing.removed:
            return existing
        return None

    @staticmethod
    def _build_updated_value(
        authoritative_property: ConnectionProperty[T],
        existing: Optional[ConnectionPropertyValue[Any]],
        value: Any,
        *,
        operation: _PropertyOperation,
    ) -> ConnectionPropertyValue[T]:
        """Build an updated :class:`ConnectionPropertyValue` from ``existing`` (or fresh defaults).

        Callers must enforce mutability checks and validate ``value`` (for
        ``_PropertyOperation.SET``) against ``authoritative_property`` first.
        """
        base_value: ConnectionPropertyValue[T] = (
            existing
            if existing is not None
            else ConnectionPropertyValue(
                property=authoritative_property,
                reset_value=authoritative_property.default_value,
                has_reset_value=authoritative_property.has_default_value,
                value=authoritative_property.default_value,
                has_value=authoritative_property.has_default_value,
                remove_at_reset=not authoritative_property.internal,
                removed=False,
            )
        )

        if operation is _PropertyOperation.SET:
            return base_value._with_value(value)
        if operation is _PropertyOperation.DEFAULT:
            return base_value._with_default()
        return base_value._with_reset()

    @staticmethod
    def _resolve_authoritative_property(
        connection_property: ConnectionProperty[Any],
        existing: Optional[ConnectionPropertyValue[Any]],
    ) -> ConnectionProperty[Any]:
        """Return the stored definition when present, or allow unregistered extension/internal definitions."""
        if existing is not None:
            return existing.property
        if connection_property.has_extension or connection_property.internal:
            return connection_property
        raise _unknown_property_error(connection_property.key)

    def _enter_statement_scope(
        self,
        overrides: Optional[Mapping[ConnectionProperty[Any], Any]],
        *,
        inherit: bool,
    ) -> None:
        """Validate ``overrides`` atomically and push a new statement-scoped frame."""
        previous_properties = self._statement_scoped_properties
        is_outermost = not self._statement_scoped_stack
        # Outermost inheriting scopes adopt any pre-staged statement overrides
        # (such as cursor.request_tag) and clear them on exit; nested or
        # non-inheriting scopes restore the previous frame as-is.
        restore_on_exit = None if (is_outermost and inherit) else previous_properties
        next_properties = _copy_property_map(previous_properties) if inherit else None

        if overrides is not None:
            for connection_property, override_value in overrides.items():
                _validate_connection_property(connection_property)
                existing = self._find_in_layers(
                    connection_property.key,
                    (
                        next_properties,
                        self._local_properties,
                        self._transaction_properties,
                        self._properties,
                    ),
                )
                live_existing = (
                    existing if existing is not None and not existing.removed else None
                )
                authoritative_property = self._resolve_authoritative_property(
                    connection_property, live_existing
                )

                _check_property_mutable(authoritative_property, allow_read_only=False)
                authoritative_property.validate_value(override_value)
                candidate = self._build_updated_value(
                    authoritative_property,
                    live_existing,
                    override_value,
                    operation=_PropertyOperation.SET,
                )
                if next_properties is None:
                    next_properties = {}
                next_properties[authoritative_property.key] = candidate

        self._statement_scoped_properties = next_properties
        self._statement_scoped_stack.append(restore_on_exit)

    def _update_property(
        self,
        connection_property: ConnectionProperty[Any],
        value: Any,
        *,
        operation: _PropertyOperation,
        scope: _ValueScope,
        in_transaction: bool,
        allow_read_only: bool,
    ) -> None:
        """Resolve a typed property definition and apply an update to ``scope``."""
        _validate_connection_property(connection_property)

        write_directly = self._should_write_directly(
            scope, in_transaction=in_transaction
        )
        existing = self._resolve_scope_entry(
            connection_property.key,
            scope=scope,
            write_directly=write_directly,
        )
        authoritative_property = self._resolve_authoritative_property(
            connection_property, existing
        )

        self._apply_resolved_update(
            authoritative_property,
            existing,
            value,
            operation=operation,
            scope=scope,
            in_transaction=in_transaction,
            write_directly=write_directly,
            allow_read_only=allow_read_only,
        )

    def _apply_resolved_update(
        self,
        authoritative_property: ConnectionProperty[Any],
        existing: Optional[ConnectionPropertyValue[Any]],
        value: Any,
        *,
        operation: _PropertyOperation,
        scope: _ValueScope,
        in_transaction: bool,
        write_directly: bool,
        allow_read_only: bool,
        property_alias: Optional[PropertyAlias] = None,
        convert_from_string: bool = False,
    ) -> None:
        """Enforce guards, validate or convert ``value``, and write to ``scope``."""
        _check_property_mutable(
            authoritative_property,
            allow_read_only=allow_read_only,
            property_alias=property_alias,
        )
        if (
            existing is None
            and operation is _PropertyOperation.RESET
            and not authoritative_property.internal
        ):
            raise _unknown_property_error(authoritative_property.key)

        resolved_value = value
        if operation is _PropertyOperation.SET:
            if convert_from_string:
                resolved_value = authoritative_property.convert(value)
            else:
                authoritative_property.validate_value(value)

        self._write_to_scope(
            scope=scope,
            authoritative_property=authoritative_property,
            existing=existing,
            value=resolved_value,
            operation=operation,
            in_transaction=in_transaction,
            write_directly=write_directly,
        )

    def _write_to_scope(
        self,
        *,
        scope: _ValueScope,
        authoritative_property: ConnectionProperty[Any],
        existing: Optional[ConnectionPropertyValue[Any]],
        value: Any,
        operation: _PropertyOperation,
        in_transaction: bool,
        write_directly: bool,
    ) -> None:
        """Dispatch a checked property change to the connection or override layer writer."""
        if scope is _ValueScope.CONNECTION:
            self._write_connection_property(
                authoritative_property,
                existing,
                value,
                operation=operation,
                write_directly=write_directly,
            )
        else:
            self._write_override_property(
                scope,
                authoritative_property,
                existing,
                value,
                operation=operation,
                in_transaction=in_transaction,
            )

    def _write_connection_property(
        self,
        authoritative_property: ConnectionProperty[Any],
        existing: Optional[ConnectionPropertyValue[Any]],
        value: Any,
        *,
        operation: _PropertyOperation,
        write_directly: bool,
    ) -> None:
        """Write a connection-level property change into ``_properties`` or ``_transaction_properties``.

        Always clears any shadowing entry in ``_local_properties`` (and, for
        direct writes, any staged entry in ``_transaction_properties``).
        """
        property_key = authoritative_property.key
        candidate = self._build_updated_value(
            authoritative_property, existing, value, operation=operation
        )
        if write_directly:
            if candidate.removed:
                self._properties.pop(property_key, None)
            else:
                self._properties[property_key] = candidate
            self._transaction_properties = _pop_from_layer(
                self._transaction_properties, property_key
            )
        elif candidate.removed and property_key not in self._properties:
            self._transaction_properties = _pop_from_layer(
                self._transaction_properties, property_key
            )
        else:
            if self._transaction_properties is None:
                self._transaction_properties = {}
            self._transaction_properties[property_key] = candidate

        self._local_properties = _pop_from_layer(self._local_properties, property_key)
        if candidate.removed:
            self._prune_statement_key_removal_marker(property_key)

    def _write_override_property(
        self,
        scope: _ValueScope,
        authoritative_property: ConnectionProperty[Any],
        existing: Optional[ConnectionPropertyValue[Any]],
        value: Any,
        *,
        operation: _PropertyOperation,
        in_transaction: bool,
    ) -> None:
        """Write a ``LOCAL`` or ``STATEMENT`` property change and clean up unneeded removal markers.

        For ``LOCAL`` updates with ``in_transaction=False``, returns as a no-op
        after all permission and value checks have already run (matching
        PostgreSQL ``SET LOCAL``). When resetting a ``remove_at_reset``
        extension, a removal marker is stored only if a live lower-layer entry
        exists to hide; otherwise the key is removed and an empty layer dict
        collapses back to ``None``.
        """
        if scope is _ValueScope.LOCAL and not in_transaction:
            return

        property_key = authoritative_property.key
        candidate = self._build_updated_value(
            authoritative_property, existing, value, operation=operation
        )
        if scope is _ValueScope.LOCAL:
            lower_layers: tuple[
                Optional[dict[str, ConnectionPropertyValue[Any]]], ...
            ] = (self._transaction_properties, self._properties)
            target_layer = self._local_properties
        else:
            lower_layers = (
                self._local_properties,
                self._transaction_properties,
                self._properties,
            )
            target_layer = self._statement_scoped_properties

        should_prune = False
        if candidate.removed:
            lower_existing = self._find_in_layers(property_key, lower_layers)
            should_prune = lower_existing is None or lower_existing.removed

        if should_prune:
            updated_layer = _pop_from_layer(target_layer, property_key)
        else:
            updated_layer = {} if target_layer is None else target_layer
            updated_layer[property_key] = candidate

        if scope is _ValueScope.LOCAL:
            self._local_properties = updated_layer
            if should_prune:
                self._prune_statement_key_removal_marker(property_key)
        else:
            self._statement_scoped_properties = updated_layer

    def _set_string_value_for_scope(
        self,
        extension: Optional[str],
        name: str,
        raw_value: str,
        *,
        in_transaction: bool,
        scope: _ValueScope,
        allow_special_keywords: bool = True,
    ) -> None:
        """Handle SQL ``"null"`` / ``"default"`` keywords (when enabled) and apply a string update."""
        if not isinstance(raw_value, str):
            raise TypeError("Property string value must be a str.")
        trimmed_lower = raw_value.strip().lower()
        if allow_special_keywords and trimmed_lower == "null":
            operation = _PropertyOperation.DEFAULT
        elif allow_special_keywords and trimmed_lower == "default":
            operation = _PropertyOperation.RESET
        else:
            operation = _PropertyOperation.SET
        self._update_property_from_string(
            extension,
            name,
            operation=operation,
            raw_value=raw_value,
            in_transaction=in_transaction,
            scope=scope,
        )

    def _update_property_from_string(
        self,
        extension: Optional[str],
        name: str,
        *,
        operation: _PropertyOperation,
        raw_value: str,
        in_transaction: bool,
        scope: _ValueScope,
    ) -> None:
        """Resolve a property or alias by string name and apply an update to ``scope``."""
        normalized_extension, normalized_name = self._normalize_lookup_parts(
            extension, name
        )
        write_directly = self._should_write_directly(
            scope, in_transaction=in_transaction
        )
        key, property_alias = self._resolve_key_and_alias(
            normalized_extension, normalized_name
        )
        existing = self._resolve_scope_entry(
            key,
            scope=scope,
            write_directly=write_directly,
        )
        if existing is not None:
            if existing.property.internal:
                raise _unknown_property_error(key)
            authoritative_property = existing.property
        elif "." in key:
            authoritative_property = self._create_dynamic_extension_for_key(key)
        else:
            raise _unknown_property_error(key)

        self._apply_resolved_update(
            authoritative_property,
            existing,
            raw_value,
            operation=operation,
            scope=scope,
            in_transaction=in_transaction,
            write_directly=write_directly,
            allow_read_only=False,
            property_alias=property_alias,
            convert_from_string=True,
        )
