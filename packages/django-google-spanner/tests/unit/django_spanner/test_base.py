# Copyright 2020 Google LLC
#
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file or at
# https://developers.google.com/open-source/licenses/bsd

from unittest import mock

from tests.unit.django_spanner.simple_test import SpannerSimpleTestClass


def _make_database_wrapper(instance_id, database_id, project=None, options=None):
    from django_spanner.base import DatabaseWrapper

    settings = {
        "INSTANCE": instance_id,
        "NAME": database_id,
        "OPTIONS": options if options is not None else {},
    }
    if project is not None:
        settings["PROJECT"] = project
    return DatabaseWrapper(settings)


class TestBase(SpannerSimpleTestClass):
    def setUp(self):
        super().setUp()
        from google.cloud import spanner_dbapi

        self.db_wrapper.Database = spanner_dbapi
        self.db_wrapper.connection = None
        self.client_patcher = mock.patch("google.cloud.spanner_v1.Client")
        self.mock_client = self.client_patcher.start()
        self.mock_client.return_value.instance.return_value.instance_id = (
            self.INSTANCE_ID
        )
        self.addCleanup(self.client_patcher.stop)

    def test_property_instance(self):
        instance = self.db_wrapper.instance
        self.mock_client.assert_called_once()
        self.mock_client.return_value.instance.assert_called_once_with(self.INSTANCE_ID)
        self.mock_client.return_value.instance.return_value.database.assert_not_called()
        self.assertIs(instance, self.mock_client.return_value.instance.return_value)

    def test_property_instance_reuses_open_connection_instance(self):
        open_connection = mock.MagicMock()
        open_connection.is_closed = False
        self.db_wrapper.connection = open_connection
        self.assertIs(self.db_wrapper.instance, open_connection.instance)
        self.mock_client.assert_not_called()

    def test_property_nodb_connection(self):
        with self.assertRaises(NotImplementedError):
            self.db_wrapper._nodb_connection()

    def test_get_connection_params(self):
        params = self.db_wrapper.get_connection_params()

        self.assertEqual(params["project"], self.PROJECT)
        self.assertEqual(params["instance_id"], self.INSTANCE_ID)
        self.assertEqual(params["database_id"], self.DATABASE_ID)
        self.assertEqual(params["user_agent"], self.USER_AGENT)
        self.assertEqual(params["option"], self.OPTIONS["option"])

    def test_get_new_connection(self):
        self.db_wrapper.Database = mock_database = mock.MagicMock()
        mock_database.connect = mock_connection = mock.MagicMock()
        conn_params = {"test_param": "dummy"}
        self.db_wrapper.get_new_connection(conn_params)
        mock_connection.assert_called_once_with(**conn_params)

    def test_init_connection_state(self):
        from google.cloud.spanner_dbapi.connection import Connection

        original_instance = self.db_wrapper.instance
        database = original_instance.database("dummy_db")
        self.db_wrapper.connection = mock_connection = Connection(
            original_instance, database
        )
        mock_connection.autocommit = True
        with mock.patch.object(
            mock_connection, "close", wraps=mock_connection.close
        ) as mock_close:
            self.db_wrapper.init_connection_state()
            mock_close.assert_called_once_with()

        self.assertEqual(self.mock_client.call_count, 1)
        self.assertFalse(self.db_wrapper.connection.is_closed)
        self.assertTrue(self.db_wrapper.connection.autocommit)
        self.assertIs(self.db_wrapper.connection.instance, original_instance)
        self.assertIs(self.db_wrapper.connection.database, database)

    def test_create_cursor(self):
        self.db_wrapper.connection = mock_connection = mock.MagicMock()
        mock_connection.cursor = mock_cursor = mock.MagicMock()
        self.db_wrapper.create_cursor()
        mock_cursor.assert_called_once_with()

    def test_set_autocommit(self):
        self.db_wrapper.connection = mock_connection = mock.MagicMock()
        mock_connection.autocommit = False
        self.db_wrapper._set_autocommit(True)
        self.assertEqual(mock_connection.autocommit, True)

    def test_is_usable(self):
        self.db_wrapper.connection = None
        self.assertFalse(self.db_wrapper.is_usable())

        self.db_wrapper.connection = mock_connection = mock.MagicMock()
        mock_connection.is_closed = True
        self.assertFalse(self.db_wrapper.is_usable())

        mock_connection.is_closed = False
        self.assertTrue(self.db_wrapper.is_usable())

    def test_is_usable_with_error(self):
        from google.cloud.spanner_dbapi.exceptions import Error

        self.db_wrapper.connection = mock_connection = mock.MagicMock()
        mock_connection.cursor = mock.MagicMock(side_effect=Error)
        self.assertFalse(self.db_wrapper.is_usable())

    def test_start_transaction_under_autocommit(self):
        self.db_wrapper.connection = mock_connection = mock.MagicMock()
        mock_connection.cursor = mock_cursor = mock.MagicMock()
        self.db_wrapper._start_transaction_under_autocommit()
        mock_cursor.assert_called_once_with()

    def test_project_setting_overrides_env_var(self):
        with mock.patch.dict(
            "django_spanner.base.os.environ",
            {"GOOGLE_CLOUD_PROJECT": "env-project"},
        ):
            wrapper = _make_database_wrapper(
                self.INSTANCE_ID, self.DATABASE_ID, project="settings-project"
            )
            params = wrapper.get_connection_params()
            self.assertEqual(params["project"], "settings-project")
            wrapper.get_new_connection(params)
            self.assertEqual(
                self.mock_client.call_args.kwargs["project"],
                "settings-project",
            )

    def test_options_project_overrides_settings_project(self):
        wrapper = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="settings-project",
            options={"project": "options-project"},
        )
        params = wrapper.get_connection_params()
        self.assertEqual(params["project"], "options-project")
        wrapper.get_new_connection(params)
        self.assertEqual(
            self.mock_client.call_args.kwargs["project"],
            "options-project",
        )

    def test_project_falls_back_to_env_then_none(self):
        with mock.patch.dict(
            "django_spanner.base.os.environ",
            {"GOOGLE_CLOUD_PROJECT": "env-project"},
        ):
            wrapper = _make_database_wrapper(
                self.INSTANCE_ID, self.DATABASE_ID, project=None
            )
            wrapper.get_new_connection(wrapper.get_connection_params())
            self.assertEqual(
                self.mock_client.call_args.kwargs["project"],
                "env-project",
            )

        with mock.patch.dict("django_spanner.base.os.environ", {}, clear=True):
            wrapper = _make_database_wrapper(
                self.INSTANCE_ID, self.DATABASE_ID, project=None
            )
            wrapper.get_new_connection(wrapper.get_connection_params())
            self.assertIsNone(self.mock_client.call_args.kwargs["project"])

    def test_empty_string_project_and_env_handled(self):
        with mock.patch.dict(
            "django_spanner.base.os.environ",
            {"GOOGLE_CLOUD_PROJECT": "env-project"},
        ):
            wrapper = _make_database_wrapper(
                self.INSTANCE_ID, self.DATABASE_ID, project=""
            )
            self.assertEqual(wrapper.get_connection_params()["project"], "env-project")

        with mock.patch.dict(
            "django_spanner.base.os.environ",
            {"GOOGLE_CLOUD_PROJECT": ""},
            clear=True,
        ):
            wrapper = _make_database_wrapper(
                self.INSTANCE_ID, self.DATABASE_ID, project=""
            )
            self.assertIsNone(wrapper.get_connection_params()["project"])

    def test_missing_or_none_options_handled(self):
        from django_spanner.base import DatabaseWrapper

        for extra_settings in ({}, {"OPTIONS": None}):
            wrapper = DatabaseWrapper(
                {
                    "PROJECT": "proj",
                    "INSTANCE": self.INSTANCE_ID,
                    "NAME": self.DATABASE_ID,
                    **extra_settings,
                }
            )
            params = wrapper.get_connection_params()
            self.assertEqual(params["project"], "proj")
            self.assertEqual(params["instance_id"], self.INSTANCE_ID)
            self.assertEqual(params["database_id"], self.DATABASE_ID)

    def test_property_instance_reconnects_when_connection_closed(self):
        closed_connection = mock.MagicMock()
        closed_connection.is_closed = True
        self.db_wrapper.connection = closed_connection
        instance = self.db_wrapper.instance
        self.mock_client.assert_called_once()
        self.assertIs(instance, self.mock_client.return_value.instance.return_value)

    def test_property_instance_with_custom_client_and_options_database_id(self):
        custom_client = mock.MagicMock()
        custom_client.project = "custom-proj"
        wrapper = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="custom-proj",
            options={"client": custom_client, "database_id": "ignored-db"},
        )
        wrapper.Database = self.db_wrapper.Database
        instance = wrapper.instance
        self.mock_client.assert_not_called()
        custom_client.instance.assert_called_once_with(self.INSTANCE_ID)
        custom_client.instance.return_value.database.assert_not_called()
        self.assertIs(instance, custom_client.instance.return_value)

    def test_settings_mutation_between_connections_uses_new_config(self):
        from google.auth.credentials import Credentials

        credentials_1 = mock.create_autospec(Credentials, instance=True)
        credentials_2 = mock.create_autospec(Credentials, instance=True)
        self.mock_client.side_effect = [mock.MagicMock(), mock.MagicMock()]

        wrapper = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj-1",
            options={"credentials": credentials_1},
        )
        connection_1 = wrapper.get_new_connection(wrapper.get_connection_params())

        wrapper.settings_dict["PROJECT"] = "proj-2"
        wrapper.settings_dict["OPTIONS"]["credentials"] = credentials_2
        wrapper.settings_dict["OPTIONS"]["client_options"] = {
            "api_endpoint": "new-host:443"
        }
        connection_2 = wrapper.get_new_connection(wrapper.get_connection_params())

        self.assertIsNot(connection_1.spanner_client, connection_2.spanner_client)
        self.assertEqual(self.mock_client.call_args_list[0].kwargs["project"], "proj-1")
        self.assertIs(
            self.mock_client.call_args_list[0].kwargs["credentials"], credentials_1
        )
        self.assertEqual(self.mock_client.call_args_list[1].kwargs["project"], "proj-2")
        self.assertIs(
            self.mock_client.call_args_list[1].kwargs["credentials"], credentials_2
        )
        self.assertEqual(
            self.mock_client.call_args_list[1].kwargs["client_options"],
            {"api_endpoint": "new-host:443"},
        )

    def test_distinct_credentials_get_distinct_clients(self):
        from google.auth.credentials import Credentials

        credentials_a = mock.create_autospec(Credentials, instance=True)
        credentials_b = mock.create_autospec(Credentials, instance=True)
        self.mock_client.side_effect = [mock.MagicMock(), mock.MagicMock()]

        wrapper_a = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj-a",
            options={"credentials": credentials_a},
        )
        wrapper_b = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj-b",
            options={"credentials": credentials_b},
        )

        connection_a = wrapper_a.get_new_connection(wrapper_a.get_connection_params())
        connection_b = wrapper_b.get_new_connection(wrapper_b.get_connection_params())

        self.assertIsNot(connection_a.spanner_client, connection_b.spanner_client)
        self.assertEqual(self.mock_client.call_count, 2)
        self.assertEqual(self.mock_client.call_args_list[0].kwargs["project"], "proj-a")
        self.assertIs(
            self.mock_client.call_args_list[0].kwargs["credentials"], credentials_a
        )
        self.assertEqual(self.mock_client.call_args_list[1].kwargs["project"], "proj-b")
        self.assertIs(
            self.mock_client.call_args_list[1].kwargs["credentials"], credentials_b
        )

    def test_service_account_json_path_uses_factory(self):
        wrapper = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="sa-project",
            options={
                "credentials": "/path/to/sa.json",
                "client_options": {"api_endpoint": "sa-host:443"},
                "route_to_leader_enabled": False,
            },
        )
        wrapper.get_new_connection(wrapper.get_connection_params())
        self.mock_client.assert_not_called()
        self.mock_client.from_service_account_json.assert_called_once()
        call = self.mock_client.from_service_account_json.call_args
        self.assertEqual(call.args[0], "/path/to/sa.json")
        self.assertEqual(call.kwargs["project"], "sa-project")
        self.assertEqual(call.kwargs["client_options"], {"api_endpoint": "sa-host:443"})
        self.assertFalse(call.kwargs["route_to_leader_enabled"])

    def test_client_options_forwarded_per_alias(self):
        from google.api_core.client_options import ClientOptions
        from google.cloud import spanner_dbapi

        client_options_b = ClientOptions(
            api_endpoint="host2:443", universe_domain="custom.example"
        )
        wrapper_a = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj-a",
            options={"client_options": {"api_endpoint": "host1:443"}},
        )
        wrapper_b = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj-a",
            options={"client_options": client_options_b},
        )

        self.mock_client.side_effect = [mock.MagicMock(), mock.MagicMock()]

        with mock.patch.object(
            wrapper_a.Database, "connect", wraps=spanner_dbapi.connect
        ) as connect_a:
            connection_a = wrapper_a.get_new_connection(
                wrapper_a.get_connection_params()
            )
        with mock.patch.object(
            wrapper_b.Database, "connect", wraps=spanner_dbapi.connect
        ) as connect_b:
            connection_b = wrapper_b.get_new_connection(
                wrapper_b.get_connection_params()
            )

        self.assertEqual(
            connect_a.call_args.kwargs["client_options"],
            {"api_endpoint": "host1:443"},
        )
        self.assertIs(connect_b.call_args.kwargs["client_options"], client_options_b)
        self.assertIsNot(connection_a.spanner_client, connection_b.spanner_client)
        self.assertEqual(
            self.mock_client.call_args_list[0].kwargs["client_options"],
            {"api_endpoint": "host1:443"},
        )
        self.assertIs(
            self.mock_client.call_args_list[1].kwargs["client_options"],
            client_options_b,
        )

    def test_tls_omni_and_route_options_forwarded_per_alias(self):
        from google.cloud.spanner_v1.omni.credentials import SpannerOmniCredentials

        self.mock_client.side_effect = [mock.MagicMock(), mock.MagicMock()]

        wrapper_omni = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="ignored",
            options={
                "instance_type": "omni",
                "client_options": {"api_endpoint": "omni:15000"},
                "ca_certificate": "/ca1.pem",
                "client_certificate": "/c1.pem",
                "client_key": "/k1.key",
                "username": "reader",
                "password": "pw1",
                "route_to_leader_enabled": False,
            },
        )
        wrapper_plain = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="ignored",
            options={
                "instance_type": "omni",
                "client_options": {"api_endpoint": "omni-plain:15000"},
                "use_plain_text": True,
            },
        )

        connection_omni = wrapper_omni.get_new_connection(
            wrapper_omni.get_connection_params()
        )
        connection_plain = wrapper_plain.get_new_connection(
            wrapper_plain.get_connection_params()
        )

        self.assertIsNot(
            connection_omni.spanner_client, connection_plain.spanner_client
        )
        omni_kwargs = self.mock_client.call_args_list[0].kwargs
        self.assertEqual(omni_kwargs["instance_type"], "omni")
        self.assertEqual(omni_kwargs["ca_certificate"], "/ca1.pem")
        self.assertEqual(omni_kwargs["client_certificate"], "/c1.pem")
        self.assertEqual(omni_kwargs["client_key"], "/k1.key")
        self.assertFalse(omni_kwargs["route_to_leader_enabled"])
        self.assertIsInstance(omni_kwargs["credentials"], SpannerOmniCredentials)
        self.assertEqual(omni_kwargs["credentials"].username, "reader")

        plain_kwargs = self.mock_client.call_args_list[1].kwargs
        self.assertTrue(plain_kwargs["use_plain_text"])

    def test_custom_client_option_and_project_validation(self):
        custom_client = mock.MagicMock()
        custom_client.project = "custom-proj"
        custom_client.instance.return_value._client = custom_client

        wrapper_ok = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="custom-proj",
            options={"client": custom_client},
        )
        params_ok = wrapper_ok.get_connection_params()
        self.assertEqual(params_ok["project"], "custom-proj")
        connection = wrapper_ok.get_new_connection(params_ok)
        self.assertIs(connection.spanner_client, custom_client)
        custom_client.instance.assert_called_once_with(self.INSTANCE_ID)

        # Without PROJECT or GOOGLE_CLOUD_PROJECT, custom_client still works.
        with mock.patch.dict("django_spanner.base.os.environ", {}, clear=True):
            custom_client.instance.reset_mock()
            wrapper_no_proj = _make_database_wrapper(
                self.INSTANCE_ID,
                self.DATABASE_ID,
                project=None,
                options={"client": custom_client},
            )
            connection_no_proj = wrapper_no_proj.get_new_connection(
                wrapper_no_proj.get_connection_params()
            )
            self.assertIs(connection_no_proj.spanner_client, custom_client)

        wrapper_mismatch = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="other-proj",
            options={"client": custom_client},
        )
        with self.assertRaisesRegex(
            ValueError, "project in url does not match client object project"
        ):
            wrapper_mismatch.get_new_connection(
                wrapper_mismatch.get_connection_params()
            )

    def test_explicit_none_client_option_creates_client(self):
        wrapper = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj",
            options={"client": None},
        )
        wrapper.get_new_connection(wrapper.get_connection_params())
        self.mock_client.assert_called_once()


class TestRealClientIntegration(SpannerSimpleTestClass):
    """Tests exercising real spanner.Client and spanner_dbapi.connect without mocking Client."""

    def setUp(self):
        super().setUp()
        import google.cloud.spanner_v1.client as client_mod
        from google.cloud.spanner_v1.metrics.spanner_metrics_tracer_factory import (
            SpannerMetricsTracerFactory,
        )

        original_metrics_initialized = client_mod._metrics_monitor_initialized
        original_tracer_factory = SpannerMetricsTracerFactory._metrics_tracer_factory
        original_tracer_enabled = (
            getattr(original_tracer_factory, "enabled", None)
            if original_tracer_factory is not None
            else None
        )

        def _restore_metrics_state():
            client_mod._metrics_monitor_initialized = original_metrics_initialized
            SpannerMetricsTracerFactory._metrics_tracer_factory = (
                original_tracer_factory
            )
            if (
                original_tracer_factory is not None
                and original_tracer_enabled is not None
            ):
                original_tracer_factory.enabled = original_tracer_enabled

        self.addCleanup(_restore_metrics_state)
        env_patcher = mock.patch.dict("django_spanner.base.os.environ", {}, clear=True)
        env_patcher.start()
        self.addCleanup(env_patcher.stop)

    def test_real_clients_isolated_per_alias_credentials_and_endpoints(self):
        from google.oauth2.credentials import Credentials

        credentials_a = Credentials("token-a")
        credentials_b = Credentials("token-b")

        wrapper_a = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj-a",
            options={
                "credentials": credentials_a,
                "client_options": {"api_endpoint": "host-a.example:443"},
                "route_to_leader_enabled": False,
            },
        )
        wrapper_b = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj-b",
            options={
                "credentials": credentials_b,
                "client_options": {"api_endpoint": "host-b.example:443"},
                "route_to_leader_enabled": True,
            },
        )

        connection_a = wrapper_a.get_new_connection(wrapper_a.get_connection_params())
        connection_b = wrapper_b.get_new_connection(wrapper_b.get_connection_params())

        client_a = connection_a.spanner_client
        client_b = connection_b.spanner_client
        self.assertIsNot(client_a, client_b)
        self.assertEqual(client_a.project, "proj-a")
        self.assertEqual(client_b.project, "proj-b")
        self.assertIs(client_a.credentials, credentials_a)
        self.assertIs(client_b.credentials, credentials_b)
        self.assertEqual(client_a._host, "host-a.example:443")
        self.assertEqual(client_b._host, "host-b.example:443")
        self.assertFalse(client_a.route_to_leader_enabled)
        self.assertTrue(client_b.route_to_leader_enabled)

    def test_real_omni_tls_and_mtls_clients_isolated(self):
        from google.cloud.spanner_v1.omni.credentials import SpannerOmniCredentials

        wrapper_mtls = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="ignored",
            options={
                "instance_type": "omni",
                "client_options": {"api_endpoint": "omni-a.example:15000"},
                "ca_certificate": "/ca-a.pem",
                "client_certificate": "/client-a.pem",
                "client_key": "/key-a.key",
                "username": "reader",
                "password": "secret-a",
            },
        )
        wrapper_plain = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="ignored",
            options={
                "instance_type": "omni",
                "client_options": {"api_endpoint": "omni-b.example:15000"},
                "use_plain_text": True,
            },
        )

        connection_mtls = wrapper_mtls.get_new_connection(
            wrapper_mtls.get_connection_params()
        )
        connection_plain = wrapper_plain.get_new_connection(
            wrapper_plain.get_connection_params()
        )

        client_mtls = connection_mtls.spanner_client
        client_plain = connection_plain.spanner_client
        self.assertIsNot(client_mtls, client_plain)
        self.assertEqual(client_mtls.project, "default")
        self.assertEqual(client_mtls._host, "omni-a.example:15000")
        self.assertEqual(client_mtls._ca_certificate, "/ca-a.pem")
        self.assertEqual(client_mtls._client_certificate, "/client-a.pem")
        self.assertEqual(client_mtls._client_key, "/key-a.key")
        self.assertFalse(client_mtls._use_plain_text)
        self.assertIsInstance(client_mtls.credentials, SpannerOmniCredentials)
        self.assertEqual(client_mtls.credentials.username, "reader")

        self.assertEqual(client_plain.project, "default")
        self.assertEqual(client_plain._host, "omni-b.example:15000")
        self.assertTrue(client_plain._use_plain_text)

    def test_unhappy_paths_fail_closed(self):
        from google.cloud import spanner_dbapi
        from google.oauth2.credentials import Credentials

        # Non-existent service-account JSON file fails instead of falling back to ADC.
        wrapper_missing_sa = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj",
            options={"credentials": "/nonexistent/path/service-account.json"},
        )
        with self.assertRaisesRegex(
            FileNotFoundError, "nonexistent/path/service-account.json"
        ):
            wrapper_missing_sa.get_new_connection(
                wrapper_missing_sa.get_connection_params()
            )

        # Invalid instance_type fails closed.
        wrapper_bad_type = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj",
            options={"instance_type": "invalid"},
        )
        with self.assertRaisesRegex(
            ValueError, "instance_type must be one of 'cloud' or 'omni'"
        ):
            wrapper_bad_type.get_new_connection(
                wrapper_bad_type.get_connection_params()
            )

        # Omni without endpoint fails closed.
        wrapper_no_host = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj",
            options={"instance_type": "omni"},
        )
        with self.assertRaisesRegex(
            ValueError, "Host must be set for connecting to Spanner Omni instances"
        ):
            wrapper_no_host.get_new_connection(wrapper_no_host.get_connection_params())

        # Partial Omni auth fails closed.
        for bad_auth in ({"username": "reader"}, {"password": "secret"}):
            wrapper_partial_auth = _make_database_wrapper(
                self.INSTANCE_ID,
                self.DATABASE_ID,
                project="proj",
                options={
                    "instance_type": "omni",
                    "client_options": {"api_endpoint": "omni:15000"},
                    **bad_auth,
                },
            )
            with self.assertRaisesRegex(
                ValueError,
                "Both username and password must be specified for Omni authentication",
            ):
                wrapper_partial_auth.get_new_connection(
                    wrapper_partial_auth.get_connection_params()
                )

        # Invalid client_options type fails closed.
        wrapper_bad_opts = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj",
            options={"client_options": "not-a-dict-or-ClientOptions"},
        )
        with self.assertRaisesRegex(
            TypeError, "client_options must be a ClientOptions instance or dict"
        ):
            wrapper_bad_opts.get_new_connection(
                wrapper_bad_opts.get_connection_params()
            )

        # Custom client + client_options fails closed.
        custom_client = spanner_dbapi.connect(
            self.INSTANCE_ID,
            project="proj",
            credentials=Credentials("tok"),
            client_options={"api_endpoint": "host:443"},
        ).spanner_client
        wrapper_conflict = _make_database_wrapper(
            self.INSTANCE_ID,
            self.DATABASE_ID,
            project="proj",
            options={
                "client": custom_client,
                "client_options": {"api_endpoint": "other:443"},
            },
        )
        with self.assertRaisesRegex(
            ValueError,
            "client_options cannot be specified when a custom client is provided",
        ):
            wrapper_conflict.get_new_connection(
                wrapper_conflict.get_connection_params()
            )
