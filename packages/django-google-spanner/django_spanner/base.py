# Copyright 2020 Google LLC
#
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file or at
# https://developers.google.com/open-source/licenses/bsd

import os

from asgiref.sync import sync_to_async
from django.db import IntegrityError, OperationalError, ProgrammingError
from django.db.backends.base.base import BaseDatabaseWrapper
from google.api_core.exceptions import (
    AlreadyExists,
    FailedPrecondition,
    GoogleAPICallError,
    InvalidArgument,
    OutOfRange,
)
from google.cloud import spanner_dbapi

from .client import DatabaseClient
from .creation import DatabaseCreation
from .features import DatabaseFeatures
from .introspection import DatabaseIntrospection
from .operations import DatabaseOperations
from .schema import DatabaseSchemaEditor
from .version import __version__


class DatabaseWrapper(BaseDatabaseWrapper):
    vendor = "spanner"
    display_name = "Cloud Spanner"

    # Mapping of Field objects to their column types.
    # https://cloud.google.com/spanner/docs/data-types#date-type
    data_types = {
        "AutoField": "INT64",
        "BigAutoField": "INT64",
        "BinaryField": "BYTES(MAX)",
        "BooleanField": "BOOL",
        "CharField": "STRING(%(max_length)s)",
        "DateField": "DATE",
        "DateTimeField": "TIMESTAMP",
        "DecimalField": "NUMERIC",
        "JSONField": "JSON",
        "DurationField": "INT64",
        "EmailField": "STRING(%(max_length)s)",
        "FileField": "STRING(%(max_length)s)",
        "FilePathField": "STRING(%(max_length)s)",
        "FloatField": "FLOAT64",
        "IntegerField": "INT64",
        "BigIntegerField": "INT64",
        "IPAddressField": "STRING(15)",
        "GenericIPAddressField": "STRING(39)",
        "NullBooleanField": "BOOL",
        "OneToOneField": "INT64",
        "PositiveBigIntegerField": "INT64",
        "PositiveIntegerField": "INT64",
        "PositiveSmallIntegerField": "INT64",
        "SlugField": "STRING(%(max_length)s)",
        "SmallAutoField": "INT64",
        "SmallIntegerField": "INT64",
        "TextField": "STRING(MAX)",
        "TimeField": "TIMESTAMP",
        "UUIDField": "STRING(32)",
    }
    operators = {
        "exact": "= %s",
        "iexact": "= UPPER(CAST(%s AS STRING))",
        # Pattern lookups (contains, startswith, endswith, and case-insensitive
        # variants) use function-based expressions in django_spanner.lookups.
        "gt": "> %s",
        "gte": ">= %s",
        "lt": "< %s",
        "lte": "<= %s",
        "regex": "REGEXP_CONTAINS(%s, %%%%s)",
        "iregex": "REGEXP_CONTAINS(%s, %%%%s)",
    }

    data_type_check_constraints = {
        "PositiveBigIntegerField": "%(qn_column)s >= 0",
        "PositiveIntegerField": "%(qn_column)s >= 0",
        "PositiveSmallIntegerField": "%(qn_column)s >= 0",
    }

    Database = spanner_dbapi
    SchemaEditorClass = DatabaseSchemaEditor
    creation_class = DatabaseCreation
    features_class = DatabaseFeatures
    introspection_class = DatabaseIntrospection
    ops_class = DatabaseOperations
    client_class = DatabaseClient

    def _get_project_id(self):
        return (
            self.settings_dict.get("PROJECT")
            or os.environ.get("GOOGLE_CLOUD_PROJECT")
            or None
        )

    @property
    def instance(self):
        """Reference to a Cloud Spanner Instance containing the Database.

        :rtype: :class:`~google.cloud.spanner_v1.instance.Instance`
        :returns: A Spanner Instance configured from this wrapper's settings.
        """
        if self.connection is not None and not self.connection.is_closed:
            return self.connection.instance
        conn_params = self.get_connection_params()
        conn_params["database_id"] = None
        return self.Database.connect(**conn_params).instance

    @property
    def allow_transactions_in_auto_commit(self):
        if "ALLOW_TRANSACTIONS_IN_AUTO_COMMIT" in self.settings_dict:
            return self.settings_dict["ALLOW_TRANSACTIONS_IN_AUTO_COMMIT"]
        return True

    @property
    def _nodb_connection(self):
        raise NotImplementedError('Spanner does not have a "no db" connection.')

    def get_connection_params(self):
        """Retrieve the connection parameters.

        :rtype: dict
        :returns: A dictionary containing the Spanner connection parameters
                  in Django Spanner format.
        """
        options = dict(self.settings_dict.get("OPTIONS") or {})
        # batch_ddl is a django-spanner DatabaseSchemaEditor option, not a
        # spanner_dbapi connection variable.
        options.pop("batch_ddl", None)
        return {
            "project": self._get_project_id(),
            "instance_id": self.settings_dict["INSTANCE"],
            "database_id": self.settings_dict["NAME"],
            "user_agent": f"django_spanner/{__version__}",
            **options,
        }

    def get_new_connection(self, conn_params):
        """Create a new connection with corresponding connection parameters.

        :type conn_params: dict
        :param conn_params: A dictionary of connection parameters for
                            :class:`~google.cloud.spanner_dbapi.connection.Connection`

        :rtype: :class:`google.cloud.spanner_dbapi.connection.Connection`
        :returns: A new Spanner DB API Connection object associated with the
                  given Google Cloud Spanner resource.

        :raises: :class:`ValueError` in case the given instance/database
                 doesn't exist.
        """
        return self.Database.connect(**conn_params)

    def create_cursor(self, name=None):
        """Create a new Database cursor.

        :type name: str
        :param name: Currently not used.

        :rtype: :class:`~google.cloud.spanner_dbapi.cursor.Cursor`
        :returns: The Cursor for this connection.
        """
        return self.connection.cursor()

    def flush_ddl_batch(self):
        """Flush any DDL statements buffered on the underlying DB-API connection.

        Restores DB-API autocommit to ``True`` in ``finally`` when Django
        autocommit is enabled.

        :raises: :class:`~django.db.IntegrityError` on ``AlreadyExists``,
                 ``FailedPrecondition``, or ``OutOfRange`` errors.
        :raises: :class:`~django.db.ProgrammingError` on ``InvalidArgument``
                 errors.
        :raises: :class:`~django.db.OperationalError` on other
                 ``GoogleAPICallError`` errors.
        """
        if self.connection is not None and not self.connection.autocommit:
            try:
                self.connection.run_prior_DDL_statements()
            except (AlreadyExists, FailedPrecondition, OutOfRange) as exc:
                raise IntegrityError(getattr(exc, "details", None) or exc) from exc
            except InvalidArgument as exc:
                raise ProgrammingError(getattr(exc, "details", None) or exc) from exc
            except GoogleAPICallError as exc:
                raise OperationalError(getattr(exc, "details", None) or exc) from exc
            finally:
                if self.autocommit:
                    self.connection.autocommit = True

    def _set_autocommit(self, autocommit):
        """Set the Spanner transaction autocommit flag.

        :type autocommit: bool
        :param autocommit: The new value of the autocommit flag.
        """
        if not autocommit and self.autocommit and not self.connection.autocommit:
            # If DatabaseSchemaEditor set DB-API autocommit=False to buffer
            # DDL statements while Django's autocommit remained True, flush
            # the buffered DDLs via run_prior_DDL_statements() before disabling
            # autocommit via transaction.set_autocommit(False).
            self.flush_ddl_batch()
        with self.wrap_database_errors:
            self.connection.autocommit = autocommit

    async def _a_set_autocommit(self, autocommit):
        return await sync_to_async(self._set_autocommit, thread_sensitive=True)(
            autocommit
        )

    def is_usable(self):
        """Check whether the connection is valid.

        :rtype: bool
        :returns: True if the connection is open, otherwise False.
        """
        if self.connection is None or self.connection.is_closed:
            return False

        try:
            # Use a cursor directly, bypassing Django's utilities.
            self.connection.cursor().execute("SELECT 1")
        except self.Database.Error:
            return False

        return True

    def _start_transaction_under_autocommit(self):
        """
        Start a transaction explicitly in autocommit mode.
        """
        if self.autocommit and not self.connection.autocommit:
            # Flush any DDLs buffered by DatabaseSchemaEditor before starting
            # an explicit transaction block (e.g., transaction.atomic()).
            self.flush_ddl_batch()
        if self.allow_transactions_in_auto_commit:
            self.connection.cursor().execute("BEGIN")
        else:
            # transactions in autocommit mode for Django 3.2.
            self.connection.cursor().execute("SELECT 1")
