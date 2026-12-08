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

import unittest
import warnings
from unittest import mock

from google.cloud.spanner_v1._async.database import Database
from google.cloud.spanner_v1._async.instance import Instance


class TestInstanceExtra(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = mock.MagicMock()
        self.client.project = "project-id"
        self.client.project_name = "projects/project-id"
        self.instance = Instance("instance-id", self.client)

    async def test_exists(self):
        # coverage for lines 335-352
        self.client.instance_admin_api.get_instance = mock.AsyncMock()
        self.assertTrue(await self.instance.exists())

        from google.cloud.exceptions import NotFound

        self.client.instance_admin_api.get_instance.side_effect = NotFound("not found")
        self.assertFalse(await self.instance.exists())

    async def test_create(self):
        # coverage for lines 292-332
        self.client.instance_admin_api.create_instance = mock.AsyncMock()
        await self.instance.create()
        self.assertTrue(self.client.instance_admin_api.create_instance.called)

    async def test_update(self):
        # coverage for lines 371-413
        self.client.instance_admin_api.update_instance = mock.AsyncMock()
        await self.instance.update()
        self.assertTrue(self.client.instance_admin_api.update_instance.called)

    async def test_delete(self):
        # coverage for lines 416-434
        self.client.instance_admin_api.delete_instance = mock.AsyncMock()
        await self.instance.delete()
        self.assertTrue(self.client.instance_admin_api.delete_instance.called)

    async def test_list_databases(self):
        # coverage for lines 527-549
        self.client.database_admin_api.list_databases = mock.AsyncMock()
        await self.instance.list_databases()
        self.assertTrue(self.client.database_admin_api.list_databases.called)

    async def test_list_backups(self):
        # coverage for lines 646-673
        self.client.database_admin_api.list_backups = mock.AsyncMock()
        await self.instance.list_backups()
        self.assertTrue(self.client.database_admin_api.list_backups.called)

    async def test_database(self):
        db = await self.instance.database("db-id")
        self.assertIsInstance(db, Database)
        self.assertEqual(db.database_id, "db-id")

    async def test_database_enable_interceptors_in_tests_deprecated(self):
        proto_descriptors = b"descriptors"
        with warnings.catch_warnings(record=True) as recorded_warnings:
            warnings.simplefilter("always")
            omitted_database = await self.instance.database("db-id-default")
            default_database = await self.instance.database(
                "db-id",
                enable_interceptors_in_tests=False,
            )
        self.assertEqual(
            [
                warning
                for warning in recorded_warnings
                if issubclass(warning.category, DeprecationWarning)
            ],
            [],
        )
        self.assertIs(type(omitted_database), Database)
        self.assertIs(type(default_database), Database)
        self.assertFalse(hasattr(default_database, "_interceptors"))

        pool = mock.MagicMock()
        pool.database_role = None
        pool.bind.return_value = None
        with self.assertWarnsRegex(
            DeprecationWarning,
            "enable_interceptors_in_tests is deprecated and is now a no-op.",
        ) as warning_context:
            database = await self.instance.database(
                "db-id-2",
                (),
                pool,
                None,
                None,
                None,
                None,
                False,
                True,
                proto_descriptors,
            )

        self.assertEqual(warning_context.filename, __file__)

        self.assertIs(type(database), Database)
        self.assertFalse(hasattr(database, "_interceptors"))
        self.assertFalse(hasattr(database, "reset"))
        self.assertEqual(database.database_id, "db-id-2")
        self.assertEqual(database._proto_descriptors, proto_descriptors)
        pool.bind.assert_called_once_with(database)

        with self.assertWarnsRegex(
            DeprecationWarning,
            "enable_interceptors_in_tests is deprecated and is now a no-op.",
        ) as keyword_warning_context:
            keyword_database = await self.instance.database(
                "db-id-3",
                enable_interceptors_in_tests=True,
                proto_descriptors=proto_descriptors,
            )

        self.assertEqual(keyword_warning_context.filename, __file__)
        self.assertIs(type(keyword_database), Database)
        self.assertFalse(hasattr(keyword_database, "_interceptors"))
        self.assertEqual(keyword_database._proto_descriptors, proto_descriptors)

    async def test_database_pool_database_role(self):
        pool = mock.MagicMock()
        pool.database_role = "pool-role"
        pool.bind.return_value = None

        database = await self.instance.database("db-id", pool=pool)
        self.assertIs(database._pool, pool)
        self.assertEqual(pool.database_role, "pool-role")
        pool.bind.assert_called_once_with(database)

    async def test_database_pool_inherits_database_role(self):
        pool = mock.MagicMock()
        pool.database_role = None

        def _mock_bind(db):
            pool.database_role = pool.database_role or db.database_role

        pool.bind.side_effect = _mock_bind

        database = await self.instance.database(
            "db-id", pool=pool, database_role="db-role"
        )
        self.assertEqual(database.database_role, "db-role")
        self.assertEqual(pool.database_role, "db-role")
        pool.bind.assert_called_once_with(database)

    async def test_database_pool_database_role_precedence(self):
        pool = mock.MagicMock()
        pool.database_role = "pool-role"

        def _mock_bind(db):
            pool.database_role = pool.database_role or db.database_role

        pool.bind.side_effect = _mock_bind

        database = await self.instance.database(
            "db-id", pool=pool, database_role="db-role"
        )
        self.assertEqual(database.database_role, "db-role")
        self.assertEqual(pool.database_role, "pool-role")
        pool.bind.assert_called_once_with(database)

    def test_backup(self):
        # coverage for lines 551-608
        backup = self.instance.backup("backup-id")
        self.assertEqual(backup.backup_id, "backup-id")

        # test with database object
        db = mock.MagicMock()
        db.name = "db-name"
        backup2 = self.instance.backup("backup-id-2", database=db)
        self.assertEqual(backup2.database, "db-name")

    async def test_reload(self):
        # coverage for lines 355-369
        self.client.instance_admin_api.get_instance = mock.AsyncMock()
        resp = mock.MagicMock()
        resp.display_name = "new name"
        resp.config = "config"
        resp.node_count = 1
        resp.processing_units = 1000
        resp.labels = {}
        self.client.instance_admin_api.get_instance.return_value = resp
        await self.instance.reload()
        self.assertEqual(self.instance.display_name, "new name")

    def test_copy_backup(self):
        # coverage for lines 610-643
        backup = self.instance.copy_backup("copy-id", "source-backup")
        self.assertEqual(backup.backup_id, "copy-id")

    async def test_list_backup_operations(self):
        # coverage for lines 676-704
        self.client.database_admin_api.list_backup_operations = mock.AsyncMock()

        # Test mapping logic
        op_pb = mock.MagicMock()
        op_pb.metadata.type_url = "type.googleapis.com/google.spanner.admin.database.v1.CreateDatabaseMetadata"
        self.client.database_admin_api.list_backup_operations.return_value = [op_pb]

        from google.api_core.operation import Operation

        with mock.patch(
            "google.api_core.operation.from_gapic",
            return_value=mock.MagicMock(spec=Operation),
        ):
            res = await self.instance.list_backup_operations()
            list(res)
        self.assertTrue(self.client.database_admin_api.list_backup_operations.called)

    async def test_list_database_operations(self):
        # coverage for lines 707-735
        self.client.database_admin_api.list_database_operations = mock.AsyncMock()
        self.client.database_admin_api.list_database_operations.return_value = []
        res = await self.instance.list_database_operations()
        self.assertTrue(
            hasattr(res, "__iter__") or hasattr(res, "__next__") or isinstance(res, map)
        )

    def test_processing_units_setter(self):
        # coverage for lines 229-236
        self.instance.processing_units = 2000
        self.assertEqual(self.instance.node_count, 2)

    def test_node_count_setter(self):
        # coverage for lines 249-256
        self.instance.node_count = 3
        self.assertEqual(self.instance.processing_units, 3000)

    def test_copy(self):
        # coverage for lines 272-289
        copied_client = mock.MagicMock()
        self.client.copy.return_value = copied_client
        inst_copy = self.instance.copy()
        self.assertEqual(inst_copy.instance_id, self.instance.instance_id)
        self.client.copy.assert_called_once_with()
        self.assertIs(inst_copy._client, copied_client)

    async def test_copy_preserves_emulator_host_and_labels(self):
        import grpc
        from google.auth.credentials import AnonymousCredentials

        from google.cloud.spanner_v1._async.client import Client
        from tests._builders import hermetic_endpoint_env

        emulator_cases = [
            (
                "emulator_env_with_labels",
                {"SPANNER_EMULATOR_HOST": "localhost:9010"},
                None,
                None,
                {"env": "test"},
            ),
            (
                "anonymous_credentials_api_endpoint",
                {},
                AnonymousCredentials(),
                {"api_endpoint": "localhost:9010"},
                {"env": "anon"},
            ),
        ]

        for case_name, row_env, creds, client_options, labels in emulator_cases:
            with self.subTest(case=case_name):
                transports = []
                with hermetic_endpoint_env(row_env):
                    try:
                        client = Client(
                            project="project-id",
                            credentials=creds,
                            client_options=client_options,
                        )
                        instance = client.instance("instance-id", labels=labels)
                        copied_instance = instance.copy()
                        self.assertEqual(
                            copied_instance.emulator_host, "localhost:9010"
                        )
                        self.assertEqual(copied_instance.labels, labels)
                        self.assertIsNot(copied_instance.labels, instance.labels)

                        created = []
                        real_aio_insecure_channel = grpc.aio.insecure_channel

                        def _record_channel(target, *args, **kwargs):
                            channel = real_aio_insecure_channel(target, *args, **kwargs)
                            created.append((target, channel))
                            return channel

                        database = await copied_instance.database("db-id")
                        with mock.patch.object(
                            grpc.aio, "insecure_channel", side_effect=_record_channel
                        ):
                            api = database.spanner_api
                        transports.append(api.transport)
                        self.assertEqual(
                            [target for target, _ in created], ["localhost:9010"]
                        )
                        self.assertIs(api.transport.grpc_channel, created[0][1])
                    finally:
                        for transport in transports:
                            await transport.close()

    def test_copy_copies_labels_without_aliasing(self):
        cases = [
            ("dict_labels", {"env": "test"}, {"env": "test"}),
            ("empty_labels", {}, {}),
            ("none_labels", None, {}),
        ]

        self.client.copy.return_value = self.client
        for case_name, initial_labels, expected_labels in cases:
            with self.subTest(case=case_name):
                instance = Instance("instance-id", self.client)
                instance.labels = initial_labels
                copied_instance = instance.copy()
                self.assertIsInstance(copied_instance.labels, dict)
                self.assertEqual(copied_instance.labels, expected_labels)
                self.assertIsNot(copied_instance.labels, initial_labels)

    def test_copy_copies_reloaded_proto_labels_without_aliasing(self):
        from google.cloud.spanner_admin_instance_v1 import Instance as InstancePB

        self.client.copy.return_value = self.client
        instance = Instance.from_pb(
            InstancePB(
                name="projects/project-id/instances/instance-id",
                display_name="display-name",
                labels={"env": "prod"},
            ),
            self.client,
        )

        copied_instance = instance.copy()

        self.assertEqual(copied_instance.labels, {"env": "prod"})
        self.assertIsInstance(copied_instance.labels, dict)
        copied_instance.labels["env"] = "dev"
        self.assertEqual(instance.labels["env"], "prod")

    async def test_init_validation(self):
        # coverage for lines 133-137
        from google.api_core.exceptions import InvalidArgument

        with self.assertRaises(InvalidArgument):
            Instance("id", self.client, node_count=1, processing_units=2000)

        # branch at 144
        inst = Instance("id", self.client, processing_units=500)
        self.assertEqual(inst.node_count, 0)

    def test_from_pb(self):
        # coverage for lines 168-200
        from google.cloud.spanner_admin_instance_v1 import Instance as InstancePB

        pb = InstancePB(
            name="projects/project-id/instances/id",
            config="config",
            display_name="display name",
            node_count=1,
            processing_units=1000,
            labels={},
        )
        inst = Instance.from_pb(pb, self.client)
        self.assertEqual(inst.instance_id, "id")

        # error cases
        pb.name = "wrong/name"
        with self.assertRaises(ValueError):
            Instance.from_pb(pb, self.client)

        pb.name = "projects/other/instances/id"
        with self.assertRaises(ValueError):
            Instance.from_pb(pb, self.client)

        pb.name = "projects/project-id/instances/id"
        pb.display_name = ""
        with self.assertRaises(ValueError):
            Instance.from_pb(pb, self.client)

    def test___eq__(self):
        # coverage for lines 259-267
        other = Instance("instance-id", self.client)
        self.assertTrue(self.instance == other)
        self.assertFalse(self.instance == object())
        self.assertFalse(self.instance != other)

    async def test_reload_failure(self):
        # coverage for line 361
        from google.cloud.exceptions import NotFound

        self.client.instance_admin_api.get_instance = mock.AsyncMock(
            side_effect=NotFound("not found")
        )
        with self.assertRaises(NotFound):
            await self.instance.reload()
