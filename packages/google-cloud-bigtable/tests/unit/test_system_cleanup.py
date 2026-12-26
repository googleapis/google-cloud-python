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


def _make_instance(instance_id, age_days):
    inst = mock.MagicMock()
    inst.name = f"projects/p/instances/{instance_id}"
    inst.display_name = "Test"
    inst.create_time = datetime.now(timezone.utc) - timedelta(days=age_days)
    return inst


def _run_cleanup(monkeypatch, instances, table_client, inst_client=None):
    monkeypatch.delenv("BIGTABLE_EMULATOR_HOST", raising=False)
    inst_client = inst_client or mock.MagicMock()
    inst_client.common_project_path.return_value = "projects/p"
    inst_client.list_instances.return_value = mock.MagicMock(
        instances=instances, next_page_token=""
    )
    with (
        mock.patch(
            "tests.system.utils.admin_v2.BigtableInstanceAdminClient",
            return_value=inst_client,
        ),
        mock.patch(
            "tests.system.utils.admin_v2.BigtableTableAdminClient",
            return_value=table_client,
        ) as table_client_cls,
    ):
        clear_stale_instances("p", older_than_days=1)
    return inst_client, table_client_cls


def test_deletes_backups_before_stale_instance(monkeypatch):
    stale = _make_instance("g-c-p-stale-1", 2)
    stale2 = _make_instance("g-c-p-stale-2", 2)
    backups = []
    for idx in (1, 2, 3):
        b = mock.MagicMock()
        b.name = f"{stale.name}/clusters/c1/backups/b{idx}"
        backups.append(b)

    order = []
    inst_client = mock.MagicMock()
    inst_client.delete_instance.side_effect = lambda name: order.append(
        name.rsplit("/", 1)[-1]
    )

    def _del_backup(name):
        order.append(name.rsplit("/", 1)[-1])
        if name.endswith("b1"):
            raise NotFound("gone")
        if name.endswith("b2"):
            raise RuntimeError("transient")

    table_client = mock.MagicMock()
    table_client.list_backups.side_effect = [backups, []]
    table_client.delete_backup.side_effect = _del_backup

    _, table_client_cls = _run_cleanup(
        monkeypatch, [stale, stale2], table_client, inst_client
    )

    table_client_cls.assert_called_once_with(client_options={"quota_project_id": "p"})
    assert table_client.list_backups.call_args_list == [
        mock.call(parent=f"{stale.name}/clusters/-"),
        mock.call(parent=f"{stale2.name}/clusters/-"),
    ]
    assert order == ["b1", "b2", "b3", "g-c-p-stale-1", "g-c-p-stale-2"]


def test_continues_deleting_instance_when_list_backups_fails(monkeypatch):
    stale = _make_instance("admin-overlay-instance-1", 3)
    table_client = mock.MagicMock()
    table_client.list_backups.side_effect = RuntimeError("list failed")

    inst_client, _ = _run_cleanup(monkeypatch, [stale], table_client)
    table_client.list_backups.assert_called_once_with(parent=f"{stale.name}/clusters/-")
    inst_client.delete_instance.assert_called_once_with(name=stale.name)
