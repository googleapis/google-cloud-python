# Copyright 2021 Google LLC All rights reserved.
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

import operator
import os
import time
import uuid
import warnings
from concurrent import futures

from google.api_core import datetime_helpers, exceptions
from google.api_core import retry as api_retry
from test_utils import retry

from google.cloud.spanner_admin_database_v1 import DatabaseAdminClient
from google.cloud.spanner_v1 import instance as instance_mod
from tests import _fixtures

CREATE_INSTANCE_ENVVAR = "GOOGLE_CLOUD_TESTS_CREATE_SPANNER_INSTANCE"
CREATE_INSTANCE = os.getenv(CREATE_INSTANCE_ENVVAR, "false").lower() == "true"

INSTANCE_ID_ENVVAR = "GOOGLE_CLOUD_TESTS_SPANNER_INSTANCE"
INSTANCE_ID_DEFAULT = "google-cloud-python-systest"
INSTANCE_ID = os.environ.get(INSTANCE_ID_ENVVAR, INSTANCE_ID_DEFAULT)

API_ENDPOINT_ENVVAR = "GOOGLE_CLOUD_TESTS_SPANNER_HOST"
API_ENDPOINT = os.getenv(API_ENDPOINT_ENVVAR)

SKIP_BACKUP_TESTS_ENVVAR = "SKIP_BACKUP_TESTS"
SKIP_BACKUP_TESTS = os.getenv(SKIP_BACKUP_TESTS_ENVVAR) is not None

INSTANCE_OPERATION_TIMEOUT_IN_SECONDS = int(
    os.getenv("SPANNER_INSTANCE_OPERATION_TIMEOUT_IN_SECONDS", 560)
)
# Async LRO polling caps sleep at 60s without clamping to remaining budget, so
# the effective wait can be as low as (timeout - 60s).
DATABASE_OPERATION_TIMEOUT_IN_SECONDS = int(
    os.getenv("SPANNER_DATABASE_OPERATION_TIMEOUT_IN_SECONDS", 240)
)
BACKUP_OPERATION_TIMEOUT_IN_SECONDS = int(
    os.getenv("SPANNER_BACKUP_OPERATION_TIMEOUT_IN_SECONDS", 1200)
)
DATABASE_CLEANUP_CUTOFF_IN_SECONDS = int(
    os.getenv("SPANNER_DATABASE_CLEANUP_CUTOFF_IN_SECONDS", 3 * 60 * 60)
)

USE_EMULATOR_ENVVAR = "SPANNER_EMULATOR_HOST"
USE_EMULATOR = os.getenv(USE_EMULATOR_ENVVAR) is not None

DATABASE_DIALECT_ENVVAR = "SPANNER_DATABASE_DIALECT"
DATABASE_DIALECT = os.getenv(DATABASE_DIALECT_ENVVAR)

EMULATOR_PROJECT_ENVVAR = "GCLOUD_PROJECT"
EMULATOR_PROJECT_DEFAULT = "emulator-test-project"
EMULATOR_PROJECT = os.getenv(EMULATOR_PROJECT_ENVVAR, EMULATOR_PROJECT_DEFAULT)

USE_SPANNER_OMNI_ENVVAR = "SPANNER_OMNI"
SPANNER_OMNI = os.getenv(USE_SPANNER_OMNI_ENVVAR)
USE_SPANNER_OMNI = SPANNER_OMNI is not None

CA_CERTIFICATE_ENVVAR = "CA_CERTIFICATE"
CA_CERTIFICATE = os.getenv(CA_CERTIFICATE_ENVVAR)
CLIENT_CERTIFICATE_ENVVAR = "CLIENT_CERTIFICATE"
CLIENT_CERTIFICATE = os.getenv(CLIENT_CERTIFICATE_ENVVAR)
CLIENT_KEY_ENVVAR = "CLIENT_KEY"
CLIENT_KEY = os.getenv(CLIENT_KEY_ENVVAR)
USE_PLAIN_TEXT = CA_CERTIFICATE is None

SPANNER_OMNI_USER_ENVVAR = "SPANNER_OMNI_USER"
SPANNER_OMNI_USER = os.getenv(SPANNER_OMNI_USER_ENVVAR)
SPANNER_OMNI_PASSWORD_ENVVAR = "SPANNER_OMNI_PASSWORD"
SPANNER_OMNI_PASSWORD = os.getenv(SPANNER_OMNI_PASSWORD_ENVVAR)

SPANNER_OMNI_INSTANCE = "default"

DDL_STATEMENTS = (
    _fixtures.PG_DDL_STATEMENTS
    if DATABASE_DIALECT == "POSTGRESQL"
    else (
        _fixtures.EMULATOR_DDL_STATEMENTS if USE_EMULATOR else _fixtures.DDL_STATEMENTS
    )
)

PROTO_COLUMNS_DDL_STATEMENTS = _fixtures.PROTO_COLUMNS_DDL_STATEMENTS

retry_true = retry.RetryResult(operator.truth)
retry_false = retry.RetryResult(operator.not_)

retry_503 = retry.RetryErrors(exceptions.ServiceUnavailable)
retry_429_503 = api_retry.Retry(
    predicate=api_retry.if_exception_type(
        exceptions.TooManyRequests, exceptions.ServiceUnavailable
    ),
    initial=1.0,
    maximum=10.0,
    multiplier=2.0,
    timeout=60.0,
)
retry_maybe_aborted_txn = retry.RetryErrors(exceptions.Aborted)
retry_maybe_conflict = retry.RetryErrors(exceptions.Conflict)


def _has_all_ddl(database):
    # Predicate to test for EC completion.
    return len(database.ddl_statements) == len(DDL_STATEMENTS)


retry_has_all_dll = retry.RetryInstanceState(_has_all_ddl)


def _resolve_database(to_scrub, db_name):
    parts = DatabaseAdminClient.parse_database_path(db_name)
    if parts:
        owning_instance = (
            to_scrub
            if parts["instance"] == to_scrub.instance_id
            else to_scrub._client.instance(parts["instance"])
        )
        return owning_instance.database(parts["database"])
    return to_scrub.database(db_name.split("/")[-1])


def _resolve_backup(to_scrub, backup_name):
    parts = DatabaseAdminClient.parse_backup_path(backup_name)
    if parts:
        owning_instance = (
            to_scrub
            if parts["instance"] == to_scrub.instance_id
            else to_scrub._client.instance(parts["instance"])
        )
        return owning_instance.backup(parts["backup"])
    return to_scrub.backup(backup_name.split("/")[-1])


def _disable_databases_drop_protection(
    database_entries, timeout=DATABASE_OPERATION_TIMEOUT_IN_SECONDS
):
    """Disable drop protection on databases, waiting for reconciling updates."""
    pending_ops = []
    reconciling_dbs = []
    retried_after_precondition = set()

    for db, database_pb in database_entries:
        if database_pb is None or database_pb.reconciling:
            reconciling_dbs.append(db)
            continue
        if not database_pb.enable_drop_protection:
            continue
        try:
            db.enable_drop_protection = False
            operation = retry_429_503(db.update)(["enable_drop_protection"])
            pending_ops.append((db, operation, time.monotonic() + timeout))
        except exceptions.NotFound:
            pass
        except exceptions.FailedPrecondition:
            retried_after_precondition.add(db.name)
            reconciling_dbs.append(db)
        except Exception as exc:
            warnings.warn(
                f"Failed to disable drop protection for database {db.name}: {exc}"
            )

    deadline = time.monotonic() + timeout
    delay = 1.0
    pending_reconciling = list(reconciling_dbs)
    while pending_reconciling:
        still_reconciling = []
        for db in pending_reconciling:
            api = db._instance._client.database_admin_api
            try:
                database_pb = retry_429_503(api.get_database)(name=db.name)
            except exceptions.NotFound:
                continue
            except Exception as exc:
                warnings.warn(
                    f"Failed to poll database {db.name} while reconciling: {exc}"
                )
                continue

            if database_pb.reconciling:
                retried_after_precondition.discard(db.name)
                still_reconciling.append(db)
            elif database_pb.enable_drop_protection:
                try:
                    db.enable_drop_protection = False
                    operation = retry_429_503(db.update)(["enable_drop_protection"])
                    pending_ops.append((db, operation, time.monotonic() + timeout))
                except exceptions.NotFound:
                    pass
                except exceptions.FailedPrecondition as exc:
                    if db.name not in retried_after_precondition:
                        retried_after_precondition.add(db.name)
                        still_reconciling.append(db)
                    else:
                        warnings.warn(
                            f"Failed to disable drop protection for database {db.name}: {exc}"
                        )
                except Exception as exc:
                    warnings.warn(
                        f"Failed to disable drop protection for database {db.name}: {exc}"
                    )

        if not still_reconciling:
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            for db in still_reconciling:
                warnings.warn(
                    f"Timed out waiting for database {db.name} to finish reconciling"
                )
            break
        time.sleep(min(delay, remaining))
        delay = min(delay * 2.0, 10.0)
        pending_reconciling = still_reconciling

    for db, operation, op_deadline in pending_ops:
        try:
            operation.result(max(0.0, op_deadline - time.monotonic()))
        except exceptions.NotFound:
            pass
        except Exception as exc:
            warnings.warn(
                f"Failed to disable drop protection for database {db.name}: {exc}"
            )


def scrub_referencing_databases(to_scrub, db_list):
    for db_name in db_list:
        db = _resolve_database(to_scrub, db_name)
        try:
            retry_429_503(db.drop)()
        except exceptions.NotFound:  # lost the race
            pass
        except exceptions.FailedPrecondition:
            _disable_databases_drop_protection([(db, None)])
            try:
                retry_429_503(db.drop)()
            except exceptions.NotFound:
                pass
            except Exception as exc:
                warnings.warn(f"Failed to drop referencing database {db.name}: {exc}")
        except Exception as exc:
            warnings.warn(f"Failed to drop referencing database {db.name}: {exc}")


def scrub_referencing_backups(to_scrub, backup_list):
    for backup_name in backup_list:
        bkp = _resolve_backup(to_scrub, backup_name)
        try:
            retry_429_503(bkp.delete)()
        except exceptions.NotFound:  # lost the race
            pass
        except Exception as exc:
            warnings.warn(f"Failed to delete referencing backup {bkp.name}: {exc}")


def scrub_instance_backups(to_scrub):
    try:
        for backup_pb in to_scrub.list_backups():
            try:
                # Backup cannot be deleted while referencing databases or backups exist.
                scrub_referencing_databases(to_scrub, backup_pb.referencing_databases)
                scrub_referencing_backups(to_scrub, backup_pb.referencing_backups)
                bkp = instance_mod.Backup.from_pb(backup_pb, to_scrub)
                # Instance cannot be deleted while backups exist.
                retry_429_503(bkp.delete)()
            except exceptions.NotFound:  # lost the race
                pass
            except Exception as exc:
                warnings.warn(f"Failed to delete backup {backup_pb.name}: {exc}")
    except (exceptions.MethodNotImplemented, exceptions.NotFound):
        # The CI emulator raises 501, and NotFound means the instance is gone.
        pass
    except Exception as exc:
        warnings.warn(f"Failed to list backups for instance {to_scrub.name}: {exc}")


def scrub_instance_ignore_not_found(to_scrub):
    """Helper for func:`cleanup_old_instances`"""
    try:
        retry_429_503(to_scrub.delete)()
        return
    except exceptions.NotFound:
        return
    except exceptions.FailedPrecondition:
        pass

    try:
        database_entries = [
            (to_scrub.database(database_pb.name.split("/")[-1]), database_pb)
            for database_pb in to_scrub.list_databases()
        ]
    except exceptions.NotFound:
        return
    except Exception as exc:
        warnings.warn(f"Failed to list databases for instance {to_scrub.name}: {exc}")
        database_entries = []

    if database_entries:
        _disable_databases_drop_protection(database_entries)

    scrub_instance_backups(to_scrub)

    try:
        retry_429_503(to_scrub.delete)()
    except exceptions.NotFound:
        pass


def _scrub_old_instance(instance):
    try:
        scrub_instance_ignore_not_found(instance)
    except Exception as exc:
        warnings.warn(f"Failed to scrub stale instance {instance.name}: {exc}")


def cleanup_old_instances(spanner_client):
    cutoff = int(time.time()) - 3 * 60 * 60  # three hour ago
    instance_filter = "labels.python-spanner-systests:true"
    stale_instances = []

    for instance_pb in spanner_client.list_instances(filter_=instance_filter):
        instance = instance_mod.Instance.from_pb(instance_pb, spanner_client)

        if "created" in instance.labels:
            try:
                create_time = int(instance.labels["created"])
            except ValueError:
                continue

            if create_time <= cutoff:
                stale_instances.append(instance)

    if not stale_instances:
        return

    if len(stale_instances) == 1:
        _scrub_old_instance(stale_instances[0])
        return

    # Initialize database_admin_api before spawning worker threads to avoid
    # concurrent lazy initialization races if fallback scrubbing triggers.
    getattr(spanner_client, "database_admin_api", None)
    max_workers = min(4, len(stale_instances))
    with futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        list(executor.map(_scrub_old_instance, stale_instances))


def cleanup_stale_databases(
    instance, cutoff_seconds=DATABASE_CLEANUP_CUTOFF_IN_SECONDS
):
    """Delete stale databases in the given instance older than cutoff_seconds."""
    cutoff_milliseconds = (int(time.time()) - cutoff_seconds) * 1000
    stale_entries = []

    for database_pb in instance.list_databases():
        if database_pb.create_time is not None:
            create_time_milliseconds = datetime_helpers.to_milliseconds(
                database_pb.create_time
            )

            if create_time_milliseconds < cutoff_milliseconds:
                database = instance.database(database_pb.name.split("/")[-1])
                stale_entries.append((database, database_pb))

    if not stale_entries:
        return

    _disable_databases_drop_protection(stale_entries)

    for database, _ in stale_entries:
        try:
            database.drop()
        except exceptions.NotFound:
            pass
        except exceptions.GoogleAPIError:
            # Ignore other API errors during cleanup
            pass


def unique_id(prefix, separator="-"):
    # Database name size: Spanner database names are limited to 30 characters.
    # See: https://docs.cloud.google.com/spanner/docs/reference/rpc/google.spanner.admin.database.v1#createdatabaserequest
    return f"{prefix}{separator}{uuid.uuid4().hex[:13]}"


class FauxCall:
    def __init__(self, code, details="FauxCall"):
        self._code = code
        self._details = details

    def initial_metadata(self):
        return {}

    def trailing_metadata(self):
        return {}

    def code(self):
        return self._code

    def details(self):
        return self._details
