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

from datetime import datetime, timedelta, timezone
from unittest import mock

from google.api_core.exceptions import NotFound

from tests.system.utils import clear_stale_instances


def _make_instance(instance_id, age_days, display_name="Test"):
    inst = mock.MagicMock()
    inst.name = f"projects/test-proj/instances/{instance_id}"
    inst.display_name = display_name
    inst.create_time = datetime.now(timezone.utc) - timedelta(days=age_days)
    return inst


def test_clear_stale_instances_deletes_backups_before_instance(monkeypatch):
    monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)
    stale = _make_instance("g-c-p-stale-1", age_days=2)
    fresh = _make_instance("g-c-p-fresh-1", age_days=0)
    unrelated = _make_instance("keep-me", age_days=10, display_name="Production")

    backup = mock.MagicMock()
    backup.name = f"{stale.name}/clusters/c1/backups/b1"

    call_order = []

    instance_client = mock.MagicMock()
    instance_client.common_project_path.return_value = "projects/test-proj"
    instance_client.list_instances.return_value = mock.MagicMock(
        instances=[stale, fresh, unrelated],
        next_page_token="",
    )
    instance_client.delete_instance.side_effect = lambda name: call_order.append(
        ("delete_instance", name)
    )

    table_client = mock.MagicMock()
    table_client.list_backups.return_value = [backup]
    table_client.delete_backup.side_effect = lambda name: call_order.append(
        ("delete_backup", name)
    )

    with (
        mock.patch(
            "tests.system.utils.admin_v2.BigtableInstanceAdminClient",
            return_value=instance_client,
        ),
        mock.patch(
            "tests.system.utils.admin_v2.BigtableTableAdminClient",
            return_value=table_client,
        ),
    ):
        clear_stale_instances("test-proj", older_than_days=1)

    table_client.list_backups.assert_called_once_with(parent=f"{stale.name}/clusters/-")
    assert call_order == [
        ("delete_backup", backup.name),
        ("delete_instance", stale.name),
    ]


def test_clear_stale_instances_continues_when_backup_cleanup_fails(monkeypatch):
    monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)
    stale = _make_instance("admin-overlay-instance-1", age_days=3)

    instance_client = mock.MagicMock()
    instance_client.common_project_path.return_value = "projects/test-proj"
    instance_client.list_instances.return_value = mock.MagicMock(
        instances=[stale],
        next_page_token="",
    )

    table_client = mock.MagicMock()
    table_client.list_backups.side_effect = RuntimeError("transient list error")

    with (
        mock.patch(
            "tests.system.utils.admin_v2.BigtableInstanceAdminClient",
            return_value=instance_client,
        ),
        mock.patch(
            "tests.system.utils.admin_v2.BigtableTableAdminClient",
            return_value=table_client,
        ),
    ):
        clear_stale_instances("test-proj", older_than_days=1)

    instance_client.delete_instance.assert_called_once_with(name=stale.name)


def test_clear_stale_instances_ignores_backup_delete_errors(monkeypatch):
    monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)
    stale = _make_instance("python-bigtable-tests-1", age_days=2)
    b1 = mock.MagicMock(name="b1")
    b1.name = f"{stale.name}/clusters/c1/backups/b1"
    b2 = mock.MagicMock(name="b2")
    b2.name = f"{stale.name}/clusters/c1/backups/b2"
    b3 = mock.MagicMock(name="b3")
    b3.name = f"{stale.name}/clusters/c1/backups/b3"

    instance_client = mock.MagicMock()
    instance_client.common_project_path.return_value = "projects/test-proj"
    instance_client.list_instances.return_value = mock.MagicMock(
        instances=[stale],
        next_page_token="",
    )

    table_client = mock.MagicMock()
    table_client.list_backups.return_value = [b1, b2, b3]
    table_client.delete_backup.side_effect = [
        NotFound("gone"),
        RuntimeError("transient delete error"),
        None,
    ]

    with (
        mock.patch(
            "tests.system.utils.admin_v2.BigtableInstanceAdminClient",
            return_value=instance_client,
        ),
        mock.patch(
            "tests.system.utils.admin_v2.BigtableTableAdminClient",
            return_value=table_client,
        ),
    ):
        clear_stale_instances("test-proj", older_than_days=1)

    assert table_client.delete_backup.call_count == 3
    instance_client.delete_instance.assert_called_once_with(name=stale.name)
