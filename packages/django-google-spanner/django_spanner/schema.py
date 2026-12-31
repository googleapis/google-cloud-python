# Copyright 2020 Google LLC
#
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file or at
# https://developers.google.com/open-source/licenses/bsd
import datetime
import math
import os
from decimal import Decimal
from typing import Any
from uuid import UUID

import django
from django.core.exceptions import ImproperlyConfigured
from django.db import NotSupportedError
from django.db.backends.base.schema import BaseDatabaseSchemaEditor
from django.db.models.fields import NOT_PROVIDED
from django.utils.duration import duration_microseconds
from google.cloud.spanner_dbapi import parse_utils
from google.cloud.spanner_dbapi.parsed_statement import StatementType
from google.cloud.spanner_dbapi.types import DateStr, TimestampStr
from google.cloud.spanner_v1 import JsonObject

from django_spanner._opentelemetry_tracing import trace_call

# GoogleSQL uses backslash escapes inside single-quoted string literals ('...')
# and rejects raw newlines and unescaped ASCII control characters (0x00-0x1F and
# 0x7F). Unlike ANSI SQL, doubling quotes ('') does not escape a quote in
# GoogleSQL; instead, values like r"x\') OR (TRUE) --" would treat \' as an
# escaped quote and close the literal early if backslashes are left unescaped.
#
# This translation table is used by _quote_string_literal() and
# DatabaseSchemaEditor.quote_value() (and by extension prepare_default(),
# CheckConstraint DDL, GeneratedField AS (...) expressions, db_default
# DEFAULT (...) expressions, and collect_sql / sqlmigrate output) to escape \, ',
# and ASCII control characters in one pass.
_STRING_ESCAPE_TABLE = str.maketrans(
    {
        **{chr(code): f"\\x{code:02x}" for code in (*range(0x20), 0x7F)},
        "\\": r"\\",
        "'": r"\'",
        "\a": r"\a",
        "\b": r"\b",
        "\f": r"\f",
        "\n": r"\n",
        "\r": r"\r",
        "\t": r"\t",
        "\v": r"\v",
    }
)


def _quote_string_literal(value: str) -> str:
    r"""Escape and wrap ``value`` as a single-quoted GoogleSQL string literal.

    Uses ``str.translate`` directly so ``str`` subclasses (such as Django's
    ``SafeString``) cannot override translation behavior.

    Example:
        ``_quote_string_literal(r"x\') OR (TRUE) --")`` returns
        ``r"'x\\\') OR (TRUE) --'"``; ``_quote_string_literal("a\nb")`` returns
        ``r"'a\nb'"``.
    """
    return f"'{str.translate(value, _STRING_ESCAPE_TABLE)}'"


class DatabaseSchemaEditor(BaseDatabaseSchemaEditor):
    """
    The database abstraction layer that turns things like “create a model” or
    “delete a field” into SQL.
    """

    sql_create_table = (
        "CREATE TABLE %(table)s (%(definition)s) PRIMARY KEY(%(primary_key)s)"
    )
    sql_delete_table = "DROP TABLE %(table)s"
    if os.environ.get("RUNNING_SPANNER_BACKEND_TESTS") == "1":
        sql_create_fk = None
    else:
        sql_create_fk = (
            "ALTER TABLE %(table)s ADD CONSTRAINT %(name)s FOREIGN KEY (%(column)s) "
            "REFERENCES %(to_table)s (%(to_column)s)"
        )
    # Spanner doesn't support partial indexes. This string omits the
    # %(condition)s placeholder so that partial indexes are ignored.
    sql_create_index = (
        "CREATE INDEX %(name)s ON %(table)s%(using)s (%(columns)s)%(include)s%(extra)s"
    )
    sql_create_index_include = " STORING (%(columns)s)"
    sql_create_unique = (
        "CREATE UNIQUE NULL_FILTERED INDEX %(name)s ON %(table)s (%(columns)s)"
    )
    sql_delete_unique = "DROP INDEX %(name)s"

    # Cloud Spanner requires when changing if a column is NULLABLE,
    # that it should get redefined with its type and size.
    # See
    # https://cloud.google.com/spanner/docs/schema-updates#updates-that-require-validation  # noqa
    sql_alter_column_null = "ALTER COLUMN %(column)s %(type)s"
    sql_alter_column_not_null = "ALTER COLUMN %(column)s %(type)s NOT NULL"
    sql_alter_column_type = "ALTER COLUMN %(column)s %(type)s"

    sql_delete_column = "ALTER TABLE %(table)s DROP COLUMN %(column)s"
    # Spanner does not suppport ON DELETE CASCADE for foreign keys.
    # This can cause failures in django, hence sql_create_inline_fk is disabled.
    # sql_create_inline_fk = "CONSTRAINT FK_%(to_table)s_%(to_column)s_%(from_table)s_%(from_column)s FOREIGN KEY (%(from_column_norm)s) REFERENCES %(to_table_norm)s  (%(to_column_norm)s)"  # noqa
    sql_create_inline_fk = None

    def __init__(self, connection, collect_sql=False, atomic=True):
        """Initialize the schema editor and validate OPTIONS['batch_ddl']."""
        super().__init__(connection, collect_sql=collect_sql, atomic=atomic)
        # BaseDatabaseSchemaEditor folds atomic into atomic_migration
        # (= can_rollback_ddl and atomic), which is always False on Spanner;
        # use the caller's atomic argument to decide whether DDL batching is
        # permitted.
        raw_batch_ddl = (self.connection.settings_dict.get("OPTIONS") or {}).get(
            "batch_ddl", False
        )
        if not isinstance(raw_batch_ddl, bool):
            raise ImproperlyConfigured("OPTIONS['batch_ddl'] must be a bool")
        self.batch_ddl = atomic and not collect_sql and raw_batch_ddl
        self.execute_wrapper_cm = None

    def __enter__(self):
        super().__enter__()
        # Disable DDL batching if the connection is already inside an atomic
        # block or manual transaction mode when entering the schema editor.
        self.batch_ddl = (
            self.batch_ddl
            and not self.connection.in_atomic_block
            and self.connection.get_autocommit()
        )
        if self.batch_ddl:
            # Register a connection-level execute_wrapper so that all SQL run
            # inside the schema_editor context—including direct ORM queries
            # (e.g., Model.objects.create()) and introspection queries that
            # bypass schema_editor.execute()—flushes any buffered DDLs before
            # executing non-DDL statements.
            self.execute_wrapper_cm = self.connection.execute_wrapper(
                self.ddl_batch_wrapper
            )
            self.execute_wrapper_cm.__enter__()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        has_exception = exc_type is not None
        try:
            # Executes any statements queued in self.deferred_sql via self.execute().
            return super().__exit__(exc_type, exc_value, traceback)
        except BaseException:
            has_exception = True
            raise
        finally:
            try:
                if self.batch_ddl:
                    if has_exception:
                        # Only discard buffered DDLs and restore autocommit when
                        # Django is still in autocommit mode (so a caller's own
                        # manual transaction opened mid-block is not rolled back).
                        if (
                            self.connection.autocommit
                            and self.connection.connection is not None
                            and not self.connection.connection.autocommit
                        ):
                            try:
                                # Discard buffered DDL statements in DB-API before
                                # restoring autocommit=True (otherwise setting
                                # autocommit=True would commit them).
                                self.connection.connection.rollback()
                            finally:
                                self.connection.connection.autocommit = True
                    else:
                        # Flush all buffered DDL statements in a single batch.
                        self.flush_ddl_batch()
            finally:
                if self.execute_wrapper_cm is not None:
                    self.execute_wrapper_cm.__exit__(exc_type, exc_value, traceback)
                    self.execute_wrapper_cm = None

    def ddl_batch_wrapper(self, execute, sql, params, many, context):
        """Wrap cursor execution to batch consecutive DDL statements."""
        # Bypass DDL batching when running inside an explicit transaction block
        # or manual transaction mode entered mid-block.
        if self.connection.in_atomic_block or not self.connection.get_autocommit():
            return execute(sql, params, many, context)

        parsed = (
            parse_utils.classify_statement(str(sql))
            if not many and sql is not None
            else None
        )
        if parsed is None or parsed.statement_type != StatementType.DDL:
            # Flush any prior buffered DDLs before running a non-DDL statement
            # (e.g., an ORM query, introspection query, or UPDATE in add_field)
            # so non-DDL statements run in autocommit=True mode without leaving
            # an uncommitted Spanner read-write transaction open.
            self.flush_ddl_batch()
            return execute(sql, params, many, context)

        # Turn off DB-API autocommit before executing DDL so spanner_dbapi
        # buffers consecutive DDL statements instead of running each immediately.
        self.connection.ensure_connection()
        if self.connection.connection.autocommit:
            self.connection.connection.autocommit = False
        return execute(sql, params, many, context)

    def flush_ddl_batch(self):
        """Flush buffered DDL statements via run_prior_DDL_statements() and restore autocommit."""
        self.connection.flush_ddl_batch()

    def _check_constraint_name(self, model, field):
        """Build a quoted, deterministic check constraint identifier."""
        return self.quote_name(
            self._create_index_name(
                model._meta.db_table.replace(".", "_"),
                [field.column.replace(".", "_")],
                suffix="_check",
            )
        )

    def create_model(self, model):
        """
        Create a table and any accompanying indexes or unique constraints for
        the given `model`.

        :type model: :class:`~django.db.migrations.operations.models.ModelOperation`
        :param model: A model for creating a table.
        """
        # Create column SQL, add FK deferreds if needed
        column_sqls = []
        params = []
        for field in model._meta.local_fields:
            # SQL
            definition, extra_params = self.column_sql(model, field)
            if definition is None:
                continue
            # Check constraints can go on the column SQL here
            db_params = field.db_parameters(connection=self.connection)
            if db_params["check"]:
                constraint_name = self._check_constraint_name(model, field)
                definition += ", " + self.sql_constraint % {
                    "name": constraint_name,
                    "constraint": self.sql_check_constraint % db_params,
                }
            # Autoincrement SQL (for backends with inline variant)
            col_type_suffix = field.db_type_suffix(connection=self.connection)
            if col_type_suffix:
                definition += " %s" % col_type_suffix
            params.extend(extra_params)
            # FK
            if field.remote_field and field.db_constraint:
                from_table = field.model._meta.db_table
                from_column = field.column
                to_table = field.remote_field.model._meta.db_table
                to_column = field.remote_field.model._meta.get_field(
                    field.remote_field.field_name
                ).column
                if self.sql_create_inline_fk:
                    definition += ", " + self.sql_create_inline_fk % {
                        "from_table": from_table,
                        "from_column": from_column,
                        "to_table": to_table,
                        "to_column": to_column,
                        "from_column_norm": self.quote_name(from_column),
                        "to_table_norm": self.quote_name(to_table),
                        "to_column_norm": self.quote_name(to_column),
                    }
                elif self.connection.features.supports_foreign_keys:
                    self.deferred_sql.append(
                        self._create_fk_sql(
                            model, field, "_fk_%(to_table)s_%(to_column)s"
                        )
                    )
            # Add the SQL to our big list
            column_sqls.append("%s %s" % (self.quote_name(field.column), definition))
            # allow them inline on a column.
            if field.unique and not field.primary_key:
                self.deferred_sql.append(self._create_unique_sql(model, [field]))

        # Add any unique_togethers (always deferred, as some fields might be
        # created afterwards, like geometry fields with some backends)
        for fields in model._meta.unique_together:
            columns = [model._meta.get_field(field) for field in fields]
            sql = self._create_unique_sql(model, columns)
            if sql:
                self.deferred_sql.append(sql)
        constraints = []
        for constraint in model._meta.constraints:
            if isinstance(constraint, django.db.models.UniqueConstraint):
                sql = constraint.create_sql(model, self)
                if sql:
                    self.deferred_sql.append(sql)
            else:
                c_sql = constraint.constraint_sql(model, self)
                if c_sql:
                    constraints.append(c_sql)
        if model._meta.pk.is_relation:
            pk_column = self.quote_name(model._meta.pk.column)
        else:
            # Handle CompositePrimaryKey
            # In Django 5.2+, model._meta.pk might be a CompositePrimaryKey.
            # We assume regular fields have .column, composite have .columns (or similar mechanism).
            # Actually, standard Django Field has .column.
            # If it is a CompositePrimaryKey, it won't have a single .column.
            # We check if it relies on multiple columns.
            columns = (
                model._meta.pk.columns
                if hasattr(model._meta.pk, "columns")
                else [model._meta.pk.column]
            )
            pk_column = ", ".join(self.quote_name(col) for col in columns)

        # Make the table
        sql = self.sql_create_table % {
            "table": self.quote_name(model._meta.db_table),
            "definition": ", ".join(
                constraint for constraint in (*column_sqls, *constraints) if constraint
            ),
            "primary_key": pk_column,
        }
        if model._meta.db_tablespace:
            tablespace_sql = self.connection.ops.tablespace_sql(
                model._meta.db_tablespace
            )
            if tablespace_sql:
                sql += " " + tablespace_sql
        # Prevent using [] as params, in the case a literal '%' is used in the
        # definition
        trace_attributes = {"model_name": model._meta.db_table}

        with trace_call(
            "CloudSpannerDjango.create_model",
            self.connection,
            trace_attributes,
        ):
            self.execute(sql, params or None)

        # Add any field index and index_together's (deferred as SQLite
        # _remake_table needs it)
        self.deferred_sql.extend(self._model_indexes_sql(model))

        # Make M2M tables
        for field in model._meta.local_many_to_many:
            if field.remote_field.through._meta.auto_created:
                self.create_model(field.remote_field.through)

    def delete_model(self, model):
        """
        Drop the model's table in the database along with any unique constraints
        or indexes it has.

        :type model: :class:`~django.db.migrations.operations.models.ModelOperation`
        :param model: A model for creating a table.
        """
        # Spanner requires dropping all of a table's indexes before dropping
        # the table.
        index_names = self._constraint_names(model, index=True, primary_key=False)
        for index_name in index_names:
            trace_attributes = {
                "model_name": model._meta.db_table,
                "index_name": index_name,
            }
            with trace_call(
                "CloudSpannerDjango.delete_model.delete_index",
                self.connection,
                trace_attributes,
            ):
                self.execute(self._delete_index_sql(model, index_name))
        trace_attributes = {"model_name": model._meta.db_table}
        with trace_call(
            "CloudSpannerDjango.delete_model",
            self.connection,
            trace_attributes,
        ):
            super().delete_model(model)

    def add_field(self, model, field):
        """
        Add a column (or sometimes multiple) to the model's table to
        represent the field. This will also add indexes or a unique constraint
        if the field has db_index=True or unique=True. If the field is a
        ManyToManyField without a value for through, instead of creating a
        column, it will make a table to represent the relationship. If through
        is provided, it is a no-op. If the field is a ForeignKey, this will
        also add the foreign key constraint to the column.

        :type model: :class:`~django.db.migrations.operations.models.ModelOperation`
        :param model: A model for creating a table.

        :type field: :class:`~django.db.migrations.operations.models.fields.FieldOperation`
        :param field: The field of the table.
        """
        # Special-case implicit M2M tables
        if field.many_to_many and field.remote_field.through._meta.auto_created:
            return self.create_model(field.remote_field.through)
        # Get the column's definition
        definition, params = self.column_sql(model, field, exclude_not_null=True)
        # It might not actually have a column behind it
        if definition is None:
            return
        db_params = field.db_parameters(connection=self.connection)
        # Build the SQL and run it
        sql = self.sql_create_column % {
            "table": self.quote_name(model._meta.db_table),
            "column": self.quote_name(field.column),
            "definition": definition,
        }
        self.execute(sql, params)
        # Set defaults values on existing rows. (Django usually uses-database
        # defaults for this but Spanner doesn't support them.)
        effective_default = self.effective_default(field)
        if effective_default is not None:
            self.execute(
                "UPDATE %(table)s SET %(column)s=%%s WHERE 1=1"
                % {
                    "table": self.quote_name(model._meta.db_table),
                    "column": self.quote_name(field.column),
                },
                (effective_default,),
            )
        # Spanner doesn't support adding NOT NULL columns to existing tables.
        if not field.null:
            self.execute(
                self.sql_alter_column
                % {
                    "table": self.quote_name(model._meta.db_table),
                    "changes": self.sql_alter_column_not_null
                    % {
                        "column": self.quote_name(field.column),
                        "type": db_params["type"],
                    },
                }
            )
        # Spanner does not allow inline constraints in ALTER TABLE ADD COLUMN.
        if db_params["check"]:
            constraint_name = self._check_constraint_name(model, field)
            self.execute(
                self.sql_create_check
                % {
                    "table": self.quote_name(model._meta.db_table),
                    "name": constraint_name,
                    "check": db_params["check"],
                },
                None,
            )
        # Add an index, if required
        self.deferred_sql.extend(self._field_indexes_sql(model, field))
        # Create a unique constraint separately because Spanner doesn't allow
        # them inline on a column.
        if field.unique and not field.primary_key:
            self.deferred_sql.append(self._create_unique_sql(model, [field]))
        # Add any FK constraints later
        if (
            field.remote_field
            and self.connection.features.supports_foreign_keys
            and field.db_constraint
        ):
            self.deferred_sql.append(
                self._create_fk_sql(model, field, "_fk_%(to_table)s_%(to_column)s")
            )

    def remove_field(self, model, field):
        """
        Remove the column(s) representing the field from the model's table,
        along with any unique constraints, foreign key constraints, or indexes
        caused by that field. If the field is a ManyToManyField without a
        value for through, it will remove the table created to track the
        relationship. If through is provided, it is a no-op.

        :type model: :class:`~django.db.migrations.operations.models.ModelOperation`
        :param model: A model for creating a table.

        :type field: :class:`~django.db.migrations.operations.models.fields.FieldOperation`
        :param field: The field of the table.
        """
        # Spanner requires dropping a column's indexes before dropping the
        # column.
        index_names = self._constraint_names(model, [field.column], index=True)
        for index_name in index_names:
            trace_attributes = {
                "model_name": model._meta.db_table,
                "field": field.column,
                "index_name": index_name,
            }
            with trace_call(
                "CloudSpannerDjango.remove_field.delete_index",
                self.connection,
                trace_attributes,
            ):
                self.execute(self._delete_index_sql(model, index_name))

        trace_attributes = {
            "model_name": model._meta.db_table,
            "field": field.column,
        }
        with trace_call(
            "CloudSpannerDjango.remove_field",
            self.connection,
            trace_attributes,
        ):
            super().remove_field(model, field)

    def column_sql(self, model, field, include_default=False, exclude_not_null=False):
        """
        Take a field and return its column definition.
        The field must already have had set_attributes_from_name() called.

        :type model: :class:`~django.db.migrations.operations.models.ModelOperation`
        :param model: A model for creating a table.

        :type field: :class:`~django.db.migrations.operations.models.fields.FieldOperation`
        :param field: The field of the table.

        :type include_default: bool
        :param include_default: (Optional) Flag for including default fields.

        :type exclude_not_null: bool
        :param exclude_not_null: (Optional) Flag for excluding not null fields.
        """
        # Get the column's type and use that as the basis of the SQL
        db_params = field.db_parameters(connection=self.connection)
        sql = db_params["type"]
        params = []
        # Check for fields that aren't actually columns (e.g. M2M)
        if sql is None:
            return None, None
        # Work out nullability
        null = field.null
        # Oracle treats the empty string ('') as null, so coerce the null
        # option whenever '' is a possible value.
        if (
            field.empty_strings_allowed
            and not field.primary_key
            and self.connection.features.interprets_empty_strings_as_nulls
        ):
            null = True
        if not null and not exclude_not_null:
            sql += " NOT NULL"
        # Optionally add the tablespace if it's an implicitly indexed column
        tablespace = field.db_tablespace or model._meta.db_tablespace
        if (
            tablespace
            and self.connection.features.supports_tablespaces
            and field.unique
        ):
            sql += " %s" % self.connection.ops.tablespace_sql(tablespace, inline=True)

        # Handle GeneratedField
        if getattr(field, "generated", False):
            generated_sql, generated_params = field.generated_sql(self.connection)
            if generated_params:
                generated_sql = generated_sql % tuple(
                    self.quote_value(parameter) for parameter in generated_params
                )
            sql += " AS (%s) STORED" % generated_sql

        # Handle db_default
        db_default = getattr(field, "db_default", None)
        if db_default is not None and db_default is not NOT_PROVIDED:
            default_sql, default_params = self.db_default_sql(field)
            if default_sql:
                # db_default_sql() already substitutes params when
                # requires_literal_defaults is True; only format remaining params.
                if default_params:
                    default_sql = default_sql % tuple(
                        self.quote_value(parameter) for parameter in default_params
                    )
                sql += " DEFAULT (%s)" % default_sql

        # Return the sql
        return sql, params

    def add_index(self, model, index):
        """Add index to model's table.

        :type model: :class:`~django.db.migrations.operations.models.ModelOperation`
        :param model: A model for creating a table.

        :type index: :class:`~django.db.migrations.operations.models.Index`
        :param index: An index to add.
        """
        # Work around a bug in Django where a space isn't inserting before
        # DESC: https://code.djangoproject.com/ticket/30961
        # This method can be removed in Django 3.1.
        index.fields_orders = [
            (field_name, " DESC" if order == "DESC" else "")
            for field_name, order in index.fields_orders
        ]
        trace_attributes = {
            "model_name": model._meta.db_table,
            "index": "|".join(index.fields),
        }
        with trace_call(
            "CloudSpannerDjango.add_index",
            self.connection,
            trace_attributes,
        ):
            super().add_index(model, index)

    def quote_value(self, value: Any) -> str:
        r"""Return a GoogleSQL-escaped literal representation of ``value``.

        Used by Django when inlining literal values into DDL or collected SQL
        (for example ``CheckConstraint`` expressions, ``db_default`` and
        ``GeneratedField`` definitions, and ``collect_sql`` / ``sqlmigrate``).
        Percent signs (``%``) are intentionally not doubled to ``%%`` because
        callers emit the returned literal directly without another ``%`` pass.

        Example:
            ``quote_value("it's")`` -> ``r"'it\'s'"``;
            ``quote_value(Decimal("12.34"))`` -> ``"NUMERIC '12.34'"``;
            ``quote_value(b"\x00'")`` -> ``r"b'\x00\x27'"``.
        """
        if value is None:
            return "NULL"
        # Check bool before int because bool is a subclass of int in Python.
        if isinstance(value, bool):
            return "TRUE" if value else "FALSE"
        # Use base-type methods/descriptors (int.__repr__, float.__repr__,
        # Decimal.*, datetime.*.*, UUID.hex.fget) so subclasses overriding
        # __str__/__repr__/isoformat/hex/etc. cannot inject arbitrary SQL.
        if isinstance(value, int):
            return int.__repr__(value)
        if isinstance(value, float):
            if math.isnan(value):
                return "CAST('NaN' AS FLOAT64)"
            if math.isinf(value):
                return (
                    "CAST('-Infinity' AS FLOAT64)"
                    if value < 0
                    else "CAST('Infinity' AS FLOAT64)"
                )
            return float.__repr__(value)
        if isinstance(value, Decimal):
            if not Decimal.is_finite(value):
                raise ValueError(f"Cannot quote non-finite Decimal value: {value!r}")
            # Emit typed NUMERIC literals to avoid FLOAT64 precision loss/coercion.
            return f"NUMERIC '{Decimal.__str__(value)}'"
        # DateStr and TimestampStr subclass str, so check them before str.
        if isinstance(value, DateStr):
            return f"DATE {_quote_string_literal(value)}"
        if isinstance(value, TimestampStr):
            return f"TIMESTAMP {_quote_string_literal(value)}"
        # Check datetime.datetime before datetime.date (datetime subclasses date).
        if isinstance(value, datetime.datetime):
            if datetime.datetime.utcoffset(value) is not None:
                value = datetime.datetime.replace(
                    datetime.datetime.astimezone(value, datetime.timezone.utc),
                    tzinfo=None,
                )
            formatted = datetime.datetime.isoformat(value, timespec="microseconds")
            return f"TIMESTAMP '{formatted}Z'"
        if isinstance(value, datetime.date):
            return f"DATE '{datetime.date.isoformat(value)}'"
        if isinstance(value, datetime.time):
            if datetime.time.utcoffset(value) is not None:
                raise ValueError(f"Cannot quote timezone-aware time value: {value!r}")
            # Spanner has no TIME type; TimeField stores TIMESTAMP on 0001-01-01 UTC.
            formatted = datetime.time.isoformat(value, timespec="microseconds")
            return f"TIMESTAMP '0001-01-01T{formatted}Z'"
        if isinstance(value, datetime.timedelta):
            # DurationField maps to INT64 microseconds in django-spanner.
            return str(int(duration_microseconds(value)))
        if isinstance(value, UUID):
            # UUIDField maps to STRING(32) storing 32-char lowercase hex.
            return f"'{UUID.hex.fget(value)}'"
        # JSONField adapts values via DatabaseOperations.adapt_json_value() into
        # _JsonString (a JsonObject subclass); plain dicts raise below.
        if isinstance(value, JsonObject):
            serialized = value.serialize()
            if serialized is None:
                return "NULL"
            if not isinstance(serialized, str):
                raise ValueError(
                    "Cannot quote JsonObject with non-string serialization: "
                    f"{serialized!r}"
                )
            return f"JSON {_quote_string_literal(serialized)}"
        if isinstance(value, str):
            return _quote_string_literal(value)
        if isinstance(value, (bytes, bytearray, memoryview)):
            # Hex-escape every byte inside b'...' so embedded quotes, %, ;,
            # comments, control bytes, and non-UTF-8 bytes are always safe.
            hex_escaped = "".join(f"\\x{byte:02x}" for byte in bytes(value))
            return f"b'{hex_escaped}'"
        raise ValueError(
            f"Cannot quote parameter value {value!r} of type {type(value).__name__}"
        )

    def prepare_default(self, value: Any) -> str:
        """Return a GoogleSQL literal suitable for a column DEFAULT clause."""
        return self.quote_value(value)

    def _alter_field(
        self,
        model,
        old_field,
        new_field,
        old_type,
        new_type,
        old_db_params,
        new_db_params,
        strict=False,
    ):
        # Spanner requires dropping indexes before changing the nullability
        # of a column.
        nullability_changed = old_field.null != new_field.null
        if nullability_changed:
            index_names = self._constraint_names(model, [old_field.column], index=True)
            if index_names and not old_field.db_index:
                raise NotSupportedError(
                    "Changing nullability of a field with an index other than "
                    "Field(db_index=True) isn't yet supported."
                )
            if len(index_names) > 1:
                raise NotSupportedError(
                    "Changing nullability of a field with more than one "
                    "index isn't yet supported."
                )
            for index_name in index_names:
                trace_attributes = {
                    "model_name": model._meta.db_table,
                    "alter_field": old_field.column,
                    "index_name": index_name,
                }
                with trace_call(
                    "CloudSpannerDjango.alter_field.delete_index",
                    self.connection,
                    trace_attributes,
                ):
                    self.execute(self._delete_index_sql(model, index_name))
        trace_attributes = {
            "model_name": model._meta.db_table,
            "alter_field": old_field.column,
        }
        with trace_call(
            "CloudSpannerDjango.alter_field",
            self.connection,
            trace_attributes,
        ):
            super()._alter_field(
                model,
                old_field,
                new_field,
                old_type,
                new_type,
                old_db_params,
                new_db_params,
                strict=False,
            )
        # Recreate the index that was dropped earlier.
        if nullability_changed and new_field.db_index:
            trace_attributes = {
                "model_name": model._meta.db_table,
                "alter_field": new_field.column,
            }
            with trace_call(
                "CloudSpannerDjango.alter_field.recreate_index",
                self.connection,
                trace_attributes,
            ):
                self.execute(self._create_index_sql(model, fields=[new_field]))

    def _alter_column_type_sql(
        self,
        model,
        old_field,
        new_field,
        new_type,
        old_collation=None,
        new_collation=None,
    ):
        # Spanner needs to use sql_alter_column_not_null if the field is
        # NOT NULL, otherwise the constraint is dropped.
        sql = (
            self.sql_alter_column_type
            if new_field.null
            else self.sql_alter_column_not_null
        )
        return (
            (
                sql
                % {
                    "column": self.quote_name(new_field.column),
                    "type": new_type,
                },
                [],
            ),
            [],
        )

    def _unique_sql(
        self,
        model,
        fields,
        name,
        condition=None,
        deferrable=None,
        include=None,
        opclasses=None,
        expressions=None,
        nulls_distinct=None,
    ):
        # Inline constraints aren't supported, so create the index separately.
        sql = self._create_unique_sql(
            model,
            fields,
            name=name,
            condition=condition,
            deferrable=deferrable,
            include=include,
            opclasses=opclasses,
            expressions=expressions,
            nulls_distinct=nulls_distinct,
        )
        if sql:
            self.deferred_sql.append(sql)
        return None

    def skip_default(self, field):
        """
        Cloud Spanner doesn't support column defaults, except for
        GeneratedFields or when db_default is explicitly set (if supported).
        """
        # Django 5.0+ GeneratedField
        if getattr(field, "generated", False):
            return False
        # Django 5.0+ db_default
        if getattr(field, "db_default", None) is not None:
            return False
        return True

    def _index_include_sql(self, model, include):
        if not include:
            return ""
        columns = [
            self.quote_name(
                field.column
                if hasattr(field, "column")
                else model._meta.get_field(field).column
            )
            for field in include
        ]
        return self.sql_create_index_include % {"columns": ", ".join(columns)}
