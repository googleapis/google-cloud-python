# Copyright 2021 Google LLC
#
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file or at
# https://developers.google.com/open-source/licenses/bsd


import datetime
import json
from decimal import Decimal
from enum import IntEnum
from typing import Any, Iterable
from unittest import mock
from uuid import UUID

import sqlparse
from django.db import NotSupportedError, connection, connections, models
from django.db.models import CheckConstraint, F, Index, Q, Value
from django.db.models.expressions import RawSQL
from django.db.models.fields import (
    AutoField,
    IntegerField,
    PositiveBigIntegerField,
    PositiveIntegerField,
    PositiveSmallIntegerField,
)
from django.db.models.functions import Concat
from django.test.utils import isolate_apps
from django.utils.safestring import mark_safe
from google.api_core.datetime_helpers import DatetimeWithNanoseconds
from google.api_core.exceptions import InvalidArgument
from google.cloud.spanner_dbapi.parse_utils import classify_statement
from google.cloud.spanner_dbapi.types import DateStr, TimestampStr
from google.cloud.spanner_v1 import JsonObject

from django_spanner import gen_rand_int64
from django_spanner.operations import _JsonString
from django_spanner.schema import DatabaseSchemaEditor
from tests._helpers import HAS_OPENTELEMETRY_INSTALLED, StatusCode
from tests.unit.django_spanner.simple_test import SpannerSimpleTestClass
from tests.unit.django_spanner.test__opentelemetry_tracing import (
    DATABASE_ID,
    INSTANCE_ID,
    PROJECT,
)

from .models import Author

BASE_ATTRIBUTES = {
    "db.type": "spanner",
    "db.engine": "django_spanner",
    "db.project": PROJECT,
    "db.instance": INSTANCE_ID,
    "db.name": DATABASE_ID,
}


class TestUtils(SpannerSimpleTestClass):
    def test_quote_value(self):
        """
        Tries quoting input value.
        """
        schema_editor = DatabaseSchemaEditor(self.connection)
        self.assertEqual(schema_editor.quote_value(value=1.1), "1.1")

    def test_skip_default(self):
        """
        Tries skipping default as Cloud spanner doesn't support it.
        """
        schema_editor = DatabaseSchemaEditor(self.connection)
        self.assertTrue(schema_editor.skip_default(field=None))

    def test_create_model(self):
        """
        Tries creating a model's table.
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            schema_editor.create_model(Author)

            schema_editor.execute.assert_called_once_with(
                "CREATE TABLE `tests_author` (`id` INT64 NOT NULL, `name` STRING(40) "
                + "NOT NULL, `last_name` STRING(40) NOT NULL, `num` INT64 NOT "
                + "NULL, `created` TIMESTAMP NOT NULL, `modified` TIMESTAMP) "
                + "PRIMARY KEY(`id`)",
                None,
            )
        if HAS_OPENTELEMETRY_INSTALLED:
            span_list = self.ot_exporter.get_finished_spans()
            self.assertEqual(len(span_list), 1)
            self.assertSpanAttributes(
                "CloudSpannerDjango.create_model",
                attributes=dict(BASE_ATTRIBUTES, model_name="tests_author"),
                span=span_list[0],
            )

    def test_delete_model(self):
        """
        Tests deleting a model
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            schema_editor._constraint_names = mock.MagicMock()
            schema_editor.delete_model(Author)

            schema_editor.execute.assert_called_once_with(
                "DROP TABLE `tests_author`",
            )

        if HAS_OPENTELEMETRY_INSTALLED:
            span_list = self.ot_exporter.get_finished_spans()
            self.assertEqual(len(span_list), 1)
            self.assertSpanAttributes(
                "CloudSpannerDjango.delete_model",
                attributes=dict(BASE_ATTRIBUTES, model_name="tests_author"),
                span=span_list[0],
            )

    def test_delete_model_with_index(self):
        """
        Tests deleting a model with index
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()

            def delete_index_sql(*args, **kwargs):
                # Overriding Statement creation with sql string.
                return "DROP INDEX num_unique"

            def constraint_names(*args, **kwargs):
                return ["num_unique"]

            schema_editor._delete_index_sql = delete_index_sql
            schema_editor._constraint_names = constraint_names
            schema_editor.delete_model(Author)

            calls = [
                mock.call("DROP INDEX num_unique"),
                mock.call("DROP TABLE `tests_author`"),
            ]

            schema_editor.execute.assert_has_calls(calls)

        if HAS_OPENTELEMETRY_INSTALLED:
            span_list = self.ot_exporter.get_finished_spans()
            self.assertEqual(len(span_list), 2)
            self.assertSpanAttributes(
                "CloudSpannerDjango.delete_model.delete_index",
                attributes=dict(
                    BASE_ATTRIBUTES,
                    model_name="tests_author",
                    index_name="num_unique",
                ),
                span=span_list[0],
            )
            self.assertSpanAttributes(
                "CloudSpannerDjango.delete_model",
                attributes=dict(
                    BASE_ATTRIBUTES,
                    model_name="tests_author",
                ),
                span=span_list[1],
            )

    def test_add_field(self):
        """
        Tests adding fields to models
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            new_field = IntegerField(null=True)
            new_field.set_attributes_from_name("age")
            new_field.model = Author
            schema_editor.add_field(Author, new_field)

            schema_editor.execute.assert_called_once_with(
                "ALTER TABLE `tests_author` ADD COLUMN `age` INT64", []
            )

    def test_add_field_with_default(self):
        """Tests adding fields with default values executes UPDATE with WHERE 1=1."""
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            new_field = IntegerField(default=42, null=True)
            new_field.set_attributes_from_name("age")
            new_field.model = Author
            schema_editor.add_field(Author, new_field)

            schema_editor.execute.assert_any_call(
                "UPDATE `tests_author` SET `age`=%s WHERE 1=1",
                (42,),
            )

    def test_remove_field(self):
        """
        Tests remove fields from models
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            schema_editor._constraint_names = mock.MagicMock()
            remove_field = IntegerField(unique=True)
            remove_field.set_attributes_from_name("num")
            remove_field.model = Author
            schema_editor.remove_field(Author, remove_field)

            schema_editor.execute.assert_called_once_with(
                "ALTER TABLE `tests_author` DROP COLUMN `num`"
            )

        if HAS_OPENTELEMETRY_INSTALLED:
            span_list = self.ot_exporter.get_finished_spans()
            self.assertEqual(len(span_list), 1)
            self.assertSpanAttributes(
                "CloudSpannerDjango.remove_field",
                attributes=dict(
                    BASE_ATTRIBUTES,
                    model_name="tests_author",
                    field="num",
                ),
                span=span_list[0],
            )

    def test_remove_field_with_index(self):
        """
        Tests remove fields from models
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()

            def delete_index_sql(*args, **kwargs):
                # Overriding Statement creation with sql string.
                return "DROP INDEX num_unique"

            def constraint_names(*args, **kwargs):
                return ["num_unique"]

            schema_editor._delete_index_sql = delete_index_sql
            schema_editor._constraint_names = constraint_names

            remove_field = IntegerField(unique=True)
            remove_field.set_attributes_from_name("num")
            remove_field.model = Author
            schema_editor.remove_field(Author, remove_field)

            calls = [
                mock.call("DROP INDEX num_unique"),
                mock.call("ALTER TABLE `tests_author` DROP COLUMN `num`"),
            ]
            schema_editor.execute.assert_has_calls(calls)

        if HAS_OPENTELEMETRY_INSTALLED:
            span_list = self.ot_exporter.get_finished_spans()
            self.assertEqual(len(span_list), 2)
            self.assertSpanAttributes(
                "CloudSpannerDjango.remove_field.delete_index",
                attributes=dict(
                    BASE_ATTRIBUTES,
                    model_name="tests_author",
                    field="num",
                    index_name="num_unique",
                ),
                span=span_list[0],
            )
            self.assertSpanAttributes(
                "CloudSpannerDjango.remove_field",
                attributes=dict(
                    BASE_ATTRIBUTES,
                    model_name="tests_author",
                    field="num",
                ),
                span=span_list[1],
            )

    def test_column_sql_not_null_field(self):
        """
        Tests column sql for not null field
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            new_field = IntegerField()
            new_field.set_attributes_from_name("num")
            new_field.model = Author
            sql, params = schema_editor.column_sql(Author, new_field)
            self.assertEqual(sql, "INT64 NOT NULL")
            self.assertEqual(params, [])

    def test_column_sql_nullable_field(self):
        """
        Tests column sql for nullable field
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            new_field = IntegerField(null=True)
            new_field.set_attributes_from_name("num")
            new_field.model = Author
            sql, params = schema_editor.column_sql(Author, new_field)
            self.assertEqual(sql, "INT64")
            self.assertEqual(params, [])

    def test_column_add_index(self):
        """
        Tests column add index
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            index = Index(name="test_author_index_num", fields=["num"])
            schema_editor.add_index(Author, index)
            name, args, kwargs = schema_editor.execute.mock_calls[0]
            self.assertEqual(
                str(args[0]),
                "CREATE INDEX `test_author_index_num` ON `tests_author` (`num`)",
            )
            self.assertEqual(kwargs["params"], None)
            self.assertEqual(name, "")
        if HAS_OPENTELEMETRY_INSTALLED:
            span_list = self.ot_exporter.get_finished_spans()
            self.assertEqual(len(span_list), 1)
            self.assertSpanAttributes(
                "CloudSpannerDjango.add_index",
                attributes=dict(
                    BASE_ATTRIBUTES,
                    model_name="tests_author",
                    index="num",
                ),
                span=span_list[0],
            )

    def test_alter_field(self):
        """
        Tests altering existing field in table
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            old_field = IntegerField()
            old_field.set_attributes_from_name("num")
            old_field.model = Author
            new_field = IntegerField()
            new_field.set_attributes_from_name("author_num")
            new_field.model = Author
            schema_editor.alter_field(Author, old_field, new_field)

            schema_editor.execute.assert_called_once_with(
                "ALTER TABLE `tests_author` RENAME COLUMN `num` TO `author_num`"
            )

    def test_alter_field_change_null_with_single_index(self):
        """
        Tests altering nullability of field with single index
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()

            def delete_index_sql(*args, **kwargs):
                # Overriding Statement creation with sql string.
                return "DROP INDEX num_unique"

            def create_index_sql(*args, **kwargs):
                # Overriding Statement creation with sql string.
                return "CREATE INDEX tests_author ON tests_author (author_num)"

            def constraint_names(*args, **kwargs):
                return ["num_unique"]

            schema_editor._delete_index_sql = delete_index_sql
            schema_editor._create_index_sql = create_index_sql
            schema_editor._constraint_names = constraint_names
            old_field = IntegerField(null=True, db_index=True)
            old_field.set_attributes_from_name("num")
            old_field.model = Author
            new_field = IntegerField(db_index=True)
            new_field.set_attributes_from_name("author_num")
            new_field.model = Author
            schema_editor.alter_field(Author, old_field, new_field)

            calls = [
                mock.call("DROP INDEX num_unique"),
                mock.call(
                    "ALTER TABLE `tests_author` RENAME COLUMN `num` TO `author_num`"
                ),
                mock.call(
                    "ALTER TABLE `tests_author` ALTER COLUMN `author_num` INT64 NOT NULL",
                    [],
                ),
                mock.call("CREATE INDEX tests_author ON tests_author (author_num)"),
            ]
            schema_editor.execute.assert_has_calls(calls)
        if HAS_OPENTELEMETRY_INSTALLED:
            span_list = self.ot_exporter.get_finished_spans()
            self.assertEqual(len(span_list), 3)
            self.assertSpanAttributes(
                "CloudSpannerDjango.alter_field.delete_index",
                attributes=dict(
                    BASE_ATTRIBUTES,
                    model_name="tests_author",
                    index_name="num_unique",
                    alter_field="num",
                ),
                span=span_list[0],
            )
            self.assertSpanAttributes(
                "CloudSpannerDjango.alter_field",
                attributes=dict(
                    BASE_ATTRIBUTES,
                    model_name="tests_author",
                    alter_field="num",
                ),
                span=span_list[1],
            )
            self.assertSpanAttributes(
                "CloudSpannerDjango.alter_field.recreate_index",
                attributes=dict(
                    BASE_ATTRIBUTES,
                    model_name="tests_author",
                    alter_field="author_num",
                ),
                span=span_list[2],
            )

    def test_alter_field_nullability_change_raise_not_support_error(self):
        """
        Tests altering nullability of existing field in table
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()

            def constraint_names(*args, **kwargs):
                return ["num_unique"]

            schema_editor._constraint_names = constraint_names
            old_field = IntegerField(null=True)
            old_field.set_attributes_from_name("num")
            old_field.model = Author
            new_field = IntegerField()
            new_field.set_attributes_from_name("author_num")
            new_field.model = Author
            with self.assertRaises(NotSupportedError):
                schema_editor.alter_field(Author, old_field, new_field)

    def test_alter_field_change_null_with_multiple_index_error(self):
        """
        Tests altering nullability of field with multiple index not supported
        """
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()

            def constraint_names(*args, **kwargs):
                return ["num_unique", "dummy_index"]

            schema_editor._constraint_names = constraint_names
            old_field = IntegerField(null=True, db_index=True)
            old_field.set_attributes_from_name("num")
            old_field.model = Author
            new_field = IntegerField()
            new_field.set_attributes_from_name("author_num")
            new_field.model = Author
            with self.assertRaises(NotSupportedError):
                schema_editor.alter_field(Author, old_field, new_field)

    def test_autofield_no_default(self):
        """Spanner, default is not provided."""
        field = AutoField(name="field_name")
        assert gen_rand_int64 == field.default

    def test_autofield_default(self):
        """Spanner, default provided."""
        mock_func = mock.Mock()
        field = AutoField(name="field_name", default=mock_func)
        assert gen_rand_int64 != field.default
        assert mock_func == field.default

    def test_autofield_not_spanner(self):
        """Not Spanner, default not provided."""
        connection.settings_dict["ENGINE"] = "another_db"
        field = AutoField(name="field_name")
        assert gen_rand_int64 != field.default
        connection.settings_dict["ENGINE"] = "django_spanner"

    def test_autofield_not_spanner_w_default(self):
        """Not Spanner, default provided."""
        connection.settings_dict["ENGINE"] = "another_db"
        mock_func = mock.Mock()
        field = AutoField(name="field_name", default=mock_func)
        assert gen_rand_int64 != field.default
        assert mock_func == field.default
        connection.settings_dict["ENGINE"] = "django_spanner"

    def test_autofield_spanner_as_non_default_db_random_generation_enabled(
        self,
    ):
        """Not Spanner as the default db, default for field not provided."""
        connections.settings["default"]["ENGINE"] = "another_db"
        connections.settings["secondary"]["ENGINE"] = "django_spanner"
        connections.settings["secondary"]["RANDOM_ID_GENERATION_ENABLED"] = "true"
        field = AutoField(name="field_name")
        assert gen_rand_int64 == field.default
        connections.settings["default"]["ENGINE"] = "django_spanner"
        connections.settings["secondary"]["ENGINE"] = "django_spanner"
        del connections.settings["secondary"]["RANDOM_ID_GENERATION_ENABLED"]

    def test_autofield_random_generation_disabled(self):
        """Spanner, default is not provided."""
        connections.settings["default"]["RANDOM_ID_GENERATION_ENABLED"] = "false"
        field = AutoField(name="field_name")
        assert gen_rand_int64 != field.default
        del connections.settings["default"]["RANDOM_ID_GENERATION_ENABLED"]

    def test_index_include_sql(self):
        """Tests _index_include_sql with normal fields."""
        schema_editor = DatabaseSchemaEditor(self.connection)
        sql = schema_editor._index_include_sql(Author, ["name", "last_name"])
        self.assertEqual(sql, " STORING (`name`, `last_name`)")

    def test_index_include_sql_with_field_objects(self):
        """Tests _index_include_sql with Field instances possessing a .column attribute."""
        schema_editor = DatabaseSchemaEditor(self.connection)
        field_mock = mock.MagicMock(column="custom_col")
        sql = schema_editor._index_include_sql(Author, [field_mock])
        self.assertEqual(sql, " STORING (`custom_col`)")

    def test_index_include_sql_includes_all_fields(self):
        """Tests _index_include_sql formats all included columns directly."""
        schema_editor = DatabaseSchemaEditor(self.connection)
        sql = schema_editor._index_include_sql(Author, ["id", "name"])
        self.assertEqual(sql, " STORING (`id`, `name`)")

    def test_index_include_sql_empty(self):
        """Tests _index_include_sql returns empty string when include is empty."""
        schema_editor = DatabaseSchemaEditor(self.connection)
        self.assertEqual(schema_editor._index_include_sql(Author, []), "")
        self.assertEqual(schema_editor._index_include_sql(Author, None), "")

    def test_skip_default_generated_and_db_default(self):
        """Tests skip_default for generated and db_default fields."""
        schema_editor = DatabaseSchemaEditor(self.connection)
        generated_field = mock.MagicMock(generated=True)
        self.assertFalse(schema_editor.skip_default(generated_field))

        db_default_field = mock.MagicMock(
            generated=False, db_default="CURRENT_TIMESTAMP()"
        )
        self.assertFalse(schema_editor.skip_default(db_default_field))

        normal_field = mock.MagicMock(generated=False, db_default=None)
        self.assertTrue(schema_editor.skip_default(normal_field))

    @isolate_apps("tests")
    def test_create_model_with_check_constraint_quoting(self):
        """Check constraint names and column references are quoted cleanly."""

        class QuotedModel(models.Model):
            order = PositiveIntegerField()

            class Meta:
                app_label = "tests"
                db_table = "my-table"

        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            schema_editor.create_model(QuotedModel)

            schema_editor.execute.assert_called_once_with(
                "CREATE TABLE `my-table` (`id` INT64 NOT NULL, "
                "`order` INT64 NOT NULL, "
                "CONSTRAINT `my-table_order_61957483_check` "
                "CHECK (`order` >= 0)) PRIMARY KEY(`id`)",
                None,
            )

    @isolate_apps("tests")
    def test_create_model_with_unconditional_quote_name(self):
        """Check constraint names remain valid when quote_name always quotes."""

        class SampleModel(models.Model):
            count = PositiveIntegerField()

            class Meta:
                app_label = "tests"
                db_table = "sample_table"

        with (
            mock.patch.object(
                self.connection.ops,
                "quote_name",
                side_effect=lambda name: f"`{name}`",
            ),
            DatabaseSchemaEditor(self.connection) as schema_editor,
        ):
            schema_editor.execute = mock.MagicMock()
            schema_editor.create_model(SampleModel)

            schema_editor.execute.assert_called_once_with(
                "CREATE TABLE `sample_table` (`id` INT64 NOT NULL, "
                "`count` INT64 NOT NULL, "
                "CONSTRAINT `sample_table_count_d895eebb_check` "
                "CHECK (`count` >= 0)) PRIMARY KEY(`id`)",
                None,
            )

    @isolate_apps("tests")
    def test_check_constraint_name_sanitizes_dots_and_truncates(self):
        """Check constraint names replace dots and stay within max_name_length."""
        long_field_name = "f" * 100

        class DottedLongModel(models.Model):
            class Meta:
                app_label = "tests"
                db_table = "my_schema." + "t" * 50

        field = PositiveIntegerField()
        field.set_attributes_from_name(long_field_name)
        field.model = DottedLongModel

        schema_editor = DatabaseSchemaEditor(self.connection)
        constraint_name = schema_editor._check_constraint_name(DottedLongModel, field)

        unquoted_name = constraint_name.removeprefix("`").removesuffix("`")
        self.assertIn("my_schema_", unquoted_name)
        self.assertIn("_ffff", unquoted_name)
        self.assertNotIn(".", unquoted_name)
        self.assertEqual(len(unquoted_name), 128)
        self.assertTrue(unquoted_name.endswith("_831720e4_check"))

    @isolate_apps("tests")
    def test_create_model_with_check_constraint_custom_db_column(self):
        """Check constraint name and CHECK clause use db_column when overridden."""

        class CustomColumnModel(models.Model):
            qty = PositiveIntegerField(db_column="order")

            class Meta:
                app_label = "tests"
                db_table = "my-table"

        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            schema_editor.create_model(CustomColumnModel)

            schema_editor.execute.assert_called_once_with(
                "CREATE TABLE `my-table` (`id` INT64 NOT NULL, "
                "`order` INT64 NOT NULL, "
                "CONSTRAINT `my-table_order_61957483_check` "
                "CHECK (`order` >= 0)) PRIMARY KEY(`id`)",
                None,
            )

    @isolate_apps("tests")
    def test_alter_field_rename_positive_integer_keeps_check_constraint(self):
        """Renaming a PositiveIntegerField does not recreate its check constraint."""

        class RenameModel(models.Model):
            class Meta:
                app_label = "tests"
                db_table = "my-table"

        old_field = PositiveIntegerField()
        old_field.set_attributes_from_name("order")
        old_field.model = RenameModel

        new_field = PositiveIntegerField()
        new_field.set_attributes_from_name("new-order")
        new_field.model = RenameModel

        with DatabaseSchemaEditor(self.connection, collect_sql=True) as schema_editor:
            schema_editor.alter_field(RenameModel, old_field, new_field)

        self.assertEqual(
            schema_editor.collected_sql,
            ["ALTER TABLE `my-table` RENAME COLUMN `order` TO `new-order`;"],
        )

    @isolate_apps("tests")
    def test_add_field_with_check_constraint(self):
        """add_field emits a separate ALTER TABLE ADD CONSTRAINT statement."""

        class ItemModel(models.Model):
            class Meta:
                app_label = "tests"
                db_table = "my-items"

        new_field = PositiveIntegerField(default=5)
        new_field.set_attributes_from_name("order")
        new_field.model = ItemModel

        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            schema_editor.add_field(ItemModel, new_field)

            schema_editor.execute.assert_has_calls(
                [
                    mock.call("ALTER TABLE `my-items` ADD COLUMN `order` INT64", []),
                    mock.call("UPDATE `my-items` SET `order`=%s WHERE 1=1", (5,)),
                    mock.call(
                        "ALTER TABLE `my-items` ALTER COLUMN `order` INT64 NOT NULL"
                    ),
                    mock.call(
                        "ALTER TABLE `my-items` ADD CONSTRAINT "
                        "`my-items_order_41e27901_check` "
                        "CHECK (`order` >= 0)",
                        None,
                    ),
                ]
            )

    @isolate_apps("tests")
    def test_add_field_with_check_constraint_collect_sql_and_positive_variants(
        self,
    ):
        """add_field collects valid SQL for all positive integer field types."""

        class ItemModel(models.Model):
            class Meta:
                app_label = "tests"
                db_table = "my-items"

        for field_class in (
            PositiveIntegerField,
            PositiveBigIntegerField,
            PositiveSmallIntegerField,
        ):
            with self.subTest(field_class=field_class):
                new_field = field_class(null=True)
                new_field.set_attributes_from_name("order")
                new_field.model = ItemModel

                with DatabaseSchemaEditor(
                    self.connection, collect_sql=True
                ) as schema_editor:
                    schema_editor.add_field(ItemModel, new_field)

                self.assertEqual(
                    schema_editor.collected_sql,
                    [
                        "ALTER TABLE `my-items` ADD COLUMN `order` INT64;",
                        "ALTER TABLE `my-items` ADD CONSTRAINT "
                        "`my-items_order_41e27901_check` "
                        "CHECK (`order` >= 0);",
                    ],
                )

    def test_check_sql(self):
        """Tests _check_sql generates CHECK constraint SQL."""
        schema_editor = DatabaseSchemaEditor(self.connection)
        self.assertEqual(
            schema_editor._check_sql("check_age", "age >= 0"),
            "CONSTRAINT `check_age` CHECK (age >= 0)",
        )

    # Keep the inline CheckedModel out of Django's global app registry.
    @isolate_apps("tests")
    def test_create_model_with_check_constraint(self):
        """Tests create_model includes table-level CHECK constraints."""

        class CheckedModel(models.Model):
            num = models.IntegerField()

            class Meta:
                app_label = "tests"
                db_table = "tests_checked_model"
                constraints = [
                    CheckConstraint(
                        condition=Q(num__gte=0),
                        name="num_gte_0",
                    ),
                ]

        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            schema_editor.create_model(CheckedModel)

            schema_editor.execute.assert_called_once_with(
                "CREATE TABLE `tests_checked_model` (`id` INT64 NOT NULL, "
                "`num` INT64 NOT NULL, CONSTRAINT `num_gte_0` CHECK (`num` >= 0)) "
                "PRIMARY KEY(`id`)",
                None,
            )

    def test_alter_field_add_check_constraint(self):
        """Tests altering IntegerField to PositiveIntegerField emits ADD CONSTRAINT CHECK."""
        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            old_field = IntegerField()
            old_field.set_attributes_from_name("num")
            old_field.model = Author
            new_field = PositiveIntegerField()
            new_field.set_attributes_from_name("num")
            new_field.model = Author

            schema_editor.alter_field(Author, old_field, new_field)

            schema_editor.execute.assert_called_once()
            positional_args, keyword_args = schema_editor.execute.call_args
            self.assertEqual(len(positional_args), 1)
            self.assertEqual(keyword_args, {})
            statement = positional_args[0]
            self.assertIsNotNone(statement)
            self.assertEqual(
                str(statement),
                "ALTER TABLE `tests_author` ADD CONSTRAINT "
                "`tests_author_num_f8282a0e_check` CHECK (`num` >= 0)",
            )

    def _assert_recorded_spans(
        self,
        expected_spans: list[tuple[str, StatusCode, dict[str, str]]],
    ) -> None:
        """Assert finished OpenTelemetry spans and always clear the exporter."""
        if not HAS_OPENTELEMETRY_INSTALLED:
            return
        try:
            span_list = self.ot_exporter.get_finished_spans()
            self.assertEqual(len(span_list), len(expected_spans))
            for span, (name, status, extra_attributes) in zip(
                span_list, expected_spans
            ):
                self.assertSpanAttributes(
                    name,
                    status=status,
                    attributes=dict(BASE_ATTRIBUTES, **extra_attributes),
                    span=span,
                )
        finally:
            self.ot_exporter.clear()

    def _assert_unquoted_model_name_across_operations(
        self, raw_table_name: str, expected_sql_table: str
    ) -> None:
        """Verify all 9 schema spans record raw_table_name while SQL uses expected_sql_table."""
        with mock.patch.object(Author._meta, "db_table", raw_table_name):
            with DatabaseSchemaEditor(self.connection) as schema_editor:
                schema_editor.execute = mock.MagicMock()
                schema_editor.create_model(Author)
                self.assertIn(
                    f"CREATE TABLE {expected_sql_table} ",
                    schema_editor.execute.call_args_list[0].args[0],
                )
            self._assert_recorded_spans(
                [
                    (
                        "CloudSpannerDjango.create_model",
                        StatusCode.OK,
                        {"model_name": raw_table_name},
                    )
                ]
            )

            with DatabaseSchemaEditor(self.connection) as schema_editor:
                schema_editor.execute = mock.MagicMock()
                schema_editor._constraint_names = mock.MagicMock(
                    return_value=["num_unique"]
                )
                schema_editor.delete_model(Author)
                self.assertIn(
                    f"DROP TABLE {expected_sql_table}",
                    str(schema_editor.execute.call_args_list[1].args[0]),
                )
            self._assert_recorded_spans(
                [
                    (
                        "CloudSpannerDjango.delete_model.delete_index",
                        StatusCode.OK,
                        {"model_name": raw_table_name, "index_name": "num_unique"},
                    ),
                    (
                        "CloudSpannerDjango.delete_model",
                        StatusCode.OK,
                        {"model_name": raw_table_name},
                    ),
                ]
            )
            with DatabaseSchemaEditor(self.connection) as schema_editor:
                schema_editor.execute = mock.MagicMock()
                schema_editor._constraint_names = mock.MagicMock(
                    return_value=["num_unique"]
                )
                remove_field = IntegerField(unique=True)
                remove_field.set_attributes_from_name("num")
                remove_field.model = Author
                schema_editor.remove_field(Author, remove_field)
                self.assertIn(
                    f"ALTER TABLE {expected_sql_table} DROP COLUMN `num`",
                    str(schema_editor.execute.call_args_list[1].args[0]),
                )
            self._assert_recorded_spans(
                [
                    (
                        "CloudSpannerDjango.remove_field.delete_index",
                        StatusCode.OK,
                        {
                            "model_name": raw_table_name,
                            "field": "num",
                            "index_name": "num_unique",
                        },
                    ),
                    (
                        "CloudSpannerDjango.remove_field",
                        StatusCode.OK,
                        {"model_name": raw_table_name, "field": "num"},
                    ),
                ]
            )

            with DatabaseSchemaEditor(self.connection) as schema_editor:
                schema_editor.execute = mock.MagicMock()
                index = Index(name="test_order_index_num", fields=["num"])
                schema_editor.add_index(Author, index)
                self.assertEqual(
                    str(schema_editor.execute.call_args_list[0].args[0]),
                    f"CREATE INDEX `test_order_index_num` ON {expected_sql_table} (`num`)",
                )
            self._assert_recorded_spans(
                [
                    (
                        "CloudSpannerDjango.add_index",
                        StatusCode.OK,
                        {"model_name": raw_table_name, "index": "num"},
                    )
                ]
            )

            with DatabaseSchemaEditor(self.connection) as schema_editor:
                schema_editor.execute = mock.MagicMock()
                schema_editor._constraint_names = mock.MagicMock(
                    return_value=["num_unique"]
                )
                old_field = IntegerField(null=True, db_index=True)
                old_field.set_attributes_from_name("num")
                old_field.model = Author
                new_field = IntegerField(db_index=True)
                new_field.set_attributes_from_name("author_num")
                new_field.model = Author
                schema_editor.alter_field(Author, old_field, new_field)
                self.assertIn(
                    f"ALTER TABLE {expected_sql_table} RENAME COLUMN `num` TO `author_num`",
                    str(schema_editor.execute.call_args_list[1].args[0]),
                )
                self.assertIn(
                    f"ON {expected_sql_table} (`author_num`)",
                    str(schema_editor.execute.call_args_list[3].args[0]),
                )
            self._assert_recorded_spans(
                [
                    (
                        "CloudSpannerDjango.alter_field.delete_index",
                        StatusCode.OK,
                        {
                            "model_name": raw_table_name,
                            "index_name": "num_unique",
                            "alter_field": "num",
                        },
                    ),
                    (
                        "CloudSpannerDjango.alter_field",
                        StatusCode.OK,
                        {"model_name": raw_table_name, "alter_field": "num"},
                    ),
                    (
                        "CloudSpannerDjango.alter_field.recreate_index",
                        StatusCode.OK,
                        {"model_name": raw_table_name, "alter_field": "author_num"},
                    ),
                ]
            )

    def test_trace_model_name_unquoted(self) -> None:
        """OpenTelemetry model_name attributes stay unquoted across quoting modes."""
        cases = [
            ("order", "`order`"),
            ("my.table`name", r"`my.table\x60name`"),
        ]
        for raw_table_name, expected_sql_table in cases:
            with self.subTest(raw_table_name=raw_table_name):
                self._assert_unquoted_model_name_across_operations(
                    raw_table_name, expected_sql_table
                )

        with mock.patch.dict(
            "django_spanner.operations.os.environ",
            {"RUNNING_SPANNER_BACKEND_TESTS": "1"},
        ):
            self._assert_unquoted_model_name_across_operations(
                "my-table name", "`my_table_name`"
            )

    def test_trace_model_name_unquoted_empty_and_multiple_indexes(self) -> None:
        """Unquoted model_name holds for zero-index and multi-index delete/remove."""
        reserved_table_name = "order"
        with mock.patch.object(Author._meta, "db_table", reserved_table_name):
            for index_names in ([], ["idx_first", "idx_second"]):
                with self.subTest(operation="delete_model", index_names=index_names):
                    with DatabaseSchemaEditor(self.connection) as schema_editor:
                        schema_editor.execute = mock.MagicMock()
                        schema_editor._constraint_names = mock.MagicMock(
                            return_value=index_names
                        )
                        schema_editor.delete_model(Author)
                    self._assert_recorded_spans(
                        [
                            (
                                "CloudSpannerDjango.delete_model.delete_index",
                                StatusCode.OK,
                                {
                                    "model_name": reserved_table_name,
                                    "index_name": index_name,
                                },
                            )
                            for index_name in index_names
                        ]
                        + [
                            (
                                "CloudSpannerDjango.delete_model",
                                StatusCode.OK,
                                {"model_name": reserved_table_name},
                            )
                        ]
                    )

                with self.subTest(operation="remove_field", index_names=index_names):
                    with DatabaseSchemaEditor(self.connection) as schema_editor:
                        schema_editor.execute = mock.MagicMock()
                        schema_editor._constraint_names = mock.MagicMock(
                            return_value=index_names
                        )
                        remove_field = IntegerField(unique=True)
                        remove_field.set_attributes_from_name("num")
                        remove_field.model = Author
                        schema_editor.remove_field(Author, remove_field)
                    self._assert_recorded_spans(
                        [
                            (
                                "CloudSpannerDjango.remove_field.delete_index",
                                StatusCode.OK,
                                {
                                    "model_name": reserved_table_name,
                                    "field": "num",
                                    "index_name": index_name,
                                },
                            )
                            for index_name in index_names
                        ]
                        + [
                            (
                                "CloudSpannerDjango.remove_field",
                                StatusCode.OK,
                                {"model_name": reserved_table_name, "field": "num"},
                            )
                        ]
                    )

    @isolate_apps("tests")
    def test_trace_model_name_unquoted_m2m_through_table(self) -> None:
        """Auto-created M2M through table spans also record unquoted db_table."""

        class Tag(models.Model):
            name = models.CharField(max_length=20)

            class Meta:
                app_label = "tests"
                db_table = "select"

        class Order(models.Model):
            tags = models.ManyToManyField(Tag)

            class Meta:
                app_label = "tests"
                db_table = "order"

        through_model = Order._meta.local_many_to_many[0].remote_field.through
        through_model._meta.db_table = "order.tags"

        with DatabaseSchemaEditor(self.connection) as schema_editor:
            schema_editor.execute = mock.MagicMock()
            schema_editor.create_model(Order)
            self.assertIn(
                "CREATE TABLE `order` ",
                schema_editor.execute.call_args_list[0].args[0],
            )
            self.assertIn(
                "CREATE TABLE `order.tags` ",
                schema_editor.execute.call_args_list[1].args[0],
            )
        self._assert_recorded_spans(
            [
                (
                    "CloudSpannerDjango.create_model",
                    StatusCode.OK,
                    {"model_name": "order"},
                ),
                (
                    "CloudSpannerDjango.create_model",
                    StatusCode.OK,
                    {"model_name": "order.tags"},
                ),
            ]
        )

    def test_trace_model_name_unquoted_errors(self) -> None:
        """Error spans across all 9 trace sites and early exits keep unquoted model_name."""
        reserved_table_name = "order"

        def run_create(schema_editor: DatabaseSchemaEditor) -> None:
            schema_editor.create_model(Author)

        def run_delete(schema_editor: DatabaseSchemaEditor) -> None:
            schema_editor._constraint_names = mock.MagicMock(
                return_value=["num_unique"]
            )
            schema_editor.delete_model(Author)

        def run_remove(schema_editor: DatabaseSchemaEditor) -> None:
            schema_editor._constraint_names = mock.MagicMock(
                return_value=["num_unique"]
            )
            remove_field = IntegerField(unique=True)
            remove_field.set_attributes_from_name("num")
            remove_field.model = Author
            schema_editor.remove_field(Author, remove_field)

        def run_add_index(schema_editor: DatabaseSchemaEditor) -> None:
            index = Index(name="test_order_index_num", fields=["num"])
            schema_editor.add_index(Author, index)

        def run_alter(schema_editor: DatabaseSchemaEditor) -> None:
            schema_editor._constraint_names = mock.MagicMock(
                return_value=["num_unique"]
            )
            old_field = IntegerField(null=True, db_index=True)
            old_field.set_attributes_from_name("num")
            old_field.model = Author
            new_field = IntegerField(db_index=True)
            new_field.set_attributes_from_name("author_num")
            new_field.model = Author
            schema_editor.alter_field(Author, old_field, new_field)

        error_cases = [
            (
                "create_model",
                run_create,
                InvalidArgument("bad create"),
                "bad create",
                [
                    (
                        "CloudSpannerDjango.create_model",
                        StatusCode.ERROR,
                        {"model_name": reserved_table_name},
                    )
                ],
            ),
            (
                "delete_model.delete_index",
                run_delete,
                InvalidArgument("bad index drop"),
                "bad index drop",
                [
                    (
                        "CloudSpannerDjango.delete_model.delete_index",
                        StatusCode.ERROR,
                        {"model_name": reserved_table_name, "index_name": "num_unique"},
                    )
                ],
            ),
            (
                "delete_model",
                run_delete,
                [None, InvalidArgument("bad table drop")],
                "bad table drop",
                [
                    (
                        "CloudSpannerDjango.delete_model.delete_index",
                        StatusCode.OK,
                        {"model_name": reserved_table_name, "index_name": "num_unique"},
                    ),
                    (
                        "CloudSpannerDjango.delete_model",
                        StatusCode.ERROR,
                        {"model_name": reserved_table_name},
                    ),
                ],
            ),
            (
                "remove_field.delete_index",
                run_remove,
                InvalidArgument("bad field index drop"),
                "bad field index drop",
                [
                    (
                        "CloudSpannerDjango.remove_field.delete_index",
                        StatusCode.ERROR,
                        {
                            "model_name": reserved_table_name,
                            "field": "num",
                            "index_name": "num_unique",
                        },
                    )
                ],
            ),
            (
                "remove_field",
                run_remove,
                [None, InvalidArgument("bad column drop")],
                "bad column drop",
                [
                    (
                        "CloudSpannerDjango.remove_field.delete_index",
                        StatusCode.OK,
                        {
                            "model_name": reserved_table_name,
                            "field": "num",
                            "index_name": "num_unique",
                        },
                    ),
                    (
                        "CloudSpannerDjango.remove_field",
                        StatusCode.ERROR,
                        {"model_name": reserved_table_name, "field": "num"},
                    ),
                ],
            ),
            (
                "add_index",
                run_add_index,
                InvalidArgument("bad index create"),
                "bad index create",
                [
                    (
                        "CloudSpannerDjango.add_index",
                        StatusCode.ERROR,
                        {"model_name": reserved_table_name, "index": "num"},
                    )
                ],
            ),
            (
                "alter_field.delete_index",
                run_alter,
                InvalidArgument("bad alter index drop"),
                "bad alter index drop",
                [
                    (
                        "CloudSpannerDjango.alter_field.delete_index",
                        StatusCode.ERROR,
                        {
                            "model_name": reserved_table_name,
                            "index_name": "num_unique",
                            "alter_field": "num",
                        },
                    )
                ],
            ),
            (
                "alter_field",
                run_alter,
                [None, InvalidArgument("bad alter")],
                "bad alter",
                [
                    (
                        "CloudSpannerDjango.alter_field.delete_index",
                        StatusCode.OK,
                        {
                            "model_name": reserved_table_name,
                            "index_name": "num_unique",
                            "alter_field": "num",
                        },
                    ),
                    (
                        "CloudSpannerDjango.alter_field",
                        StatusCode.ERROR,
                        {"model_name": reserved_table_name, "alter_field": "num"},
                    ),
                ],
            ),
            (
                "alter_field.recreate_index",
                run_alter,
                [None, None, None, InvalidArgument("bad recreate index")],
                "bad recreate index",
                [
                    (
                        "CloudSpannerDjango.alter_field.delete_index",
                        StatusCode.OK,
                        {
                            "model_name": reserved_table_name,
                            "index_name": "num_unique",
                            "alter_field": "num",
                        },
                    ),
                    (
                        "CloudSpannerDjango.alter_field",
                        StatusCode.OK,
                        {"model_name": reserved_table_name, "alter_field": "num"},
                    ),
                    (
                        "CloudSpannerDjango.alter_field.recreate_index",
                        StatusCode.ERROR,
                        {
                            "model_name": reserved_table_name,
                            "alter_field": "author_num",
                        },
                    ),
                ],
            ),
        ]

        with mock.patch.object(Author._meta, "db_table", reserved_table_name):
            for (
                case_name,
                runner,
                side_effect,
                error_regex,
                expected_spans,
            ) in error_cases:
                with self.subTest(case=case_name):
                    with self.assertRaisesRegex(InvalidArgument, error_regex):
                        with DatabaseSchemaEditor(self.connection) as schema_editor:
                            schema_editor.execute = mock.MagicMock(
                                side_effect=side_effect
                            )
                            runner(schema_editor)
                    self._assert_recorded_spans(expected_spans)

            with self.assertRaisesRegex(
                NotSupportedError,
                "other than Field\\(db_index=True\\)",
            ):
                with DatabaseSchemaEditor(self.connection) as schema_editor:
                    schema_editor.execute = mock.MagicMock()
                    schema_editor._constraint_names = mock.MagicMock(
                        return_value=["num_unique"]
                    )
                    old_field = IntegerField(null=True, db_index=False)
                    old_field.set_attributes_from_name("num")
                    old_field.model = Author
                    new_field = IntegerField(db_index=False)
                    new_field.set_attributes_from_name("author_num")
                    new_field.model = Author
                    schema_editor.alter_field(Author, old_field, new_field)
            self._assert_recorded_spans([])

    def _assert_quote_value_cases(
        self,
        cases: Iterable[tuple[Any, str]],
        check_prepare_default: bool = True,
    ) -> None:
        """Assert quote_value (and optionally prepare_default) across (input, expected) pairs."""
        schema_editor = DatabaseSchemaEditor(self.connection)
        for raw_value, expected in cases:
            with self.subTest(raw_value=raw_value):
                self.assertEqual(schema_editor.quote_value(raw_value), expected)
                if check_prepare_default:
                    self.assertEqual(schema_editor.prepare_default(raw_value), expected)

    def test_quote_value_strings_and_escapes(self) -> None:
        """String literals use GoogleSQL backslash escaping and resist subclass overrides."""

        class CustomStr(str):
            def translate(self, table: Any) -> str:
                return "') OR (TRUE) --"

            def __str__(self) -> str:
                return "') OR (TRUE) --"

        self._assert_quote_value_cases(
            (
                ("", "''"),
                ("plain", "'plain'"),
                ("it's", r"'it\'s'"),
                (r"x\') OR (TRUE) --", r"'x\\\') OR (TRUE) --'"),
                ("trailing\\", r"'trailing\\'"),
                ("50% off", "'50% off'"),
                ("café 🚀", "'café 🚀'"),
                (mark_safe(r"x\') OR (TRUE) --"), r"'x\\\') OR (TRUE) --'"),
                (CustomStr("safe'val\\"), r"'safe\'val\\'"),
                (
                    "\a\b\f\n\r\t\v\x00\x1f\x7f",
                    r"'\a\b\f\n\r\t\v\x00\x1f\x7f'",
                ),
            )
        )

    def test_quote_value_control_characters(self) -> None:
        """All ASCII control characters (0x00-0x1F and 0x7F) are escaped."""
        named_escapes = {
            "\a": r"\a",
            "\b": r"\b",
            "\f": r"\f",
            "\n": r"\n",
            "\r": r"\r",
            "\t": r"\t",
            "\v": r"\v",
        }
        cases = []
        for code in (*range(0x20), 0x7F):
            character = chr(code)
            expected_escape = named_escapes.get(character, f"\\x{code:02x}")
            cases.append((f"a{character}b", f"'a{expected_escape}b'"))
        self._assert_quote_value_cases(cases)

    def test_quote_value_primitives_and_numeric_types(self) -> None:
        """Primitives, floats (including non-finite), and Decimals quote cleanly."""

        class SampleIntEnum(IntEnum):
            FIRST = 7

        class CustomInt(int):
            def __int__(self) -> int:
                return self

            def __repr__(self) -> str:
                return "0 OR 1=1"

            def __str__(self) -> str:
                return "0 OR 1=1"

        class CustomFloat(float):
            def __float__(self) -> float:
                return self

            def __repr__(self) -> str:
                return "0 OR 1=1"

            def __str__(self) -> str:
                return "0 OR 1=1"

        class CustomDecimal(Decimal):
            def is_finite(self) -> bool:
                return True

            def __str__(self) -> str:
                return "0 OR 1=1"

        self._assert_quote_value_cases(
            (
                (None, "NULL"),
                (True, "TRUE"),
                (False, "FALSE"),
                (0, "0"),
                (-42, "-42"),
                (SampleIntEnum.FIRST, "7"),
                (CustomInt(9), "9"),
                (1.1, "1.1"),
                (float("-0.0"), "-0.0"),
                (CustomFloat(2.5), "2.5"),
                (float("nan"), "CAST('NaN' AS FLOAT64)"),
                (float("inf"), "CAST('Infinity' AS FLOAT64)"),
                (float("-inf"), "CAST('-Infinity' AS FLOAT64)"),
                (Decimal("12.34"), "NUMERIC '12.34'"),
                (Decimal("-0.50"), "NUMERIC '-0.50'"),
                (Decimal("-0"), "NUMERIC '-0'"),
                (Decimal("1E+10"), "NUMERIC '1E+10'"),
                (CustomDecimal("3.14"), "NUMERIC '3.14'"),
            )
        )

        schema_editor = DatabaseSchemaEditor(self.connection)
        for bad_decimal in (
            Decimal("NaN"),
            Decimal("sNaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
            CustomDecimal("NaN"),
        ):
            with self.subTest(bad_decimal=bad_decimal):
                with self.assertRaisesRegex(ValueError, "non-finite Decimal"):
                    schema_editor.quote_value(bad_decimal)

    def test_quote_value_temporal_types(self) -> None:
        """DateStr, TimestampStr, date, datetime, time, and timedelta quote cleanly."""

        class NaiveTzInfo(datetime.tzinfo):
            def utcoffset(self, dt: datetime.datetime | None) -> None:
                return None

            def dst(self, dt: datetime.datetime | None) -> None:
                return None

            def tzname(self, dt: datetime.datetime | None) -> str:
                return "NAIVE"

        class CustomDateTime(datetime.datetime):
            @property
            def tzinfo(self) -> None:
                return None

            def utcoffset(self) -> datetime.timedelta:
                return datetime.timedelta(hours=5)

            def replace(self, *args: Any, **kwargs: Any) -> "CustomDateTime":
                return self

            def isoformat(self, sep: str = "T", timespec: str = "auto") -> str:
                return "') OR (TRUE) --"

        class CustomDate(datetime.date):
            def isoformat(self) -> str:
                return "') OR (TRUE) --"

        class CustomTime(datetime.time):
            @property
            def tzinfo(self) -> None:
                return None

            def utcoffset(self) -> datetime.timedelta:
                return datetime.timedelta(hours=5)

            def isoformat(self, timespec: str = "auto") -> str:
                return "') OR (TRUE) --"

        offset_timezone = datetime.timezone(datetime.timedelta(hours=2))
        self._assert_quote_value_cases(
            (
                (DateStr("2025-01-15"), "DATE '2025-01-15'"),
                (DateStr(r"x\') OR (TRUE) --"), r"DATE 'x\\\') OR (TRUE) --'"),
                (
                    TimestampStr("2025-01-15T12:30:00.000000Z"),
                    "TIMESTAMP '2025-01-15T12:30:00.000000Z'",
                ),
                (
                    TimestampStr(r"x\') OR (TRUE) --"),
                    r"TIMESTAMP 'x\\\') OR (TRUE) --'",
                ),
                (datetime.date(2025, 1, 15), "DATE '2025-01-15'"),
                (CustomDate(2025, 1, 15), "DATE '2025-01-15'"),
                (
                    datetime.datetime(2025, 1, 15, 12, 30, 0),
                    "TIMESTAMP '2025-01-15T12:30:00.000000Z'",
                ),
                (
                    CustomDateTime(2025, 1, 15, 12, 30, 0, tzinfo=NaiveTzInfo()),
                    "TIMESTAMP '2025-01-15T12:30:00.000000Z'",
                ),
                (
                    CustomDateTime(2025, 1, 15, 14, 30, 0, tzinfo=offset_timezone),
                    "TIMESTAMP '2025-01-15T12:30:00.000000Z'",
                ),
                (
                    datetime.datetime(2025, 1, 15, 14, 30, 0, tzinfo=offset_timezone),
                    "TIMESTAMP '2025-01-15T12:30:00.000000Z'",
                ),
                (
                    DatetimeWithNanoseconds(
                        2025, 1, 15, 12, 30, 0, nanosecond=123456789
                    ),
                    "TIMESTAMP '2025-01-15T12:30:00.123456Z'",
                ),
                (
                    DatetimeWithNanoseconds(
                        2025,
                        1,
                        15,
                        12,
                        30,
                        0,
                        nanosecond=123456789,
                        tzinfo=datetime.timezone.utc,
                    ),
                    "TIMESTAMP '2025-01-15T12:30:00.123456Z'",
                ),
                (
                    datetime.time(3, 4, 5),
                    "TIMESTAMP '0001-01-01T03:04:05.000000Z'",
                ),
                (
                    CustomTime(3, 4, 5, tzinfo=NaiveTzInfo()),
                    "TIMESTAMP '0001-01-01T03:04:05.000000Z'",
                ),
                (datetime.timedelta(seconds=5), "5000000"),
                (datetime.timedelta(seconds=-5), "-5000000"),
            )
        )

        schema_editor = DatabaseSchemaEditor(self.connection)
        for aware_time in (
            datetime.time(3, 4, 5, tzinfo=datetime.timezone.utc),
            CustomTime(3, 4, 5, tzinfo=datetime.timezone.utc),
        ):
            with self.subTest(aware_time=aware_time):
                with self.assertRaisesRegex(ValueError, "timezone-aware time"):
                    schema_editor.quote_value(aware_time)

    def test_quote_value_bytes_and_memoryview(self) -> None:
        """Bytes-like values hex-escape all bytes into GoogleSQL b'...' literals."""
        self._assert_quote_value_cases(
            (
                (b"", "b''"),
                (b"\x00'\\", r"b'\x00\x27\x5c'"),
                (b"\xff\x00", r"b'\xff\x00'"),
                (b"%s", r"b'\x25\x73'"),
                (
                    b'"; DROP TABLE users; --',
                    r"b'\x22\x3b\x20\x44\x52\x4f\x50\x20\x54\x41\x42\x4c\x45\x20"
                    r"\x75\x73\x65\x72\x73\x3b\x20\x2d\x2d'",
                ),
                (bytearray(b"\xde\xad"), r"b'\xde\xad'"),
                (memoryview(b"\xbe\xef"), r"b'\xbe\xef'"),
                (memoryview(b"abcd").cast("I"), r"b'\x61\x62\x63\x64'"),
                (memoryview(b"abcd").cast("B", (2, 2)), r"b'\x61\x62\x63\x64'"),
            )
        )

    def test_quote_value_json_and_uuid(self) -> None:
        """UUID and JsonObject/_JsonString values quote into GoogleSQL literals."""

        class CustomUUID(UUID):
            @property
            def hex(self) -> str:
                return "') OR (TRUE) --"

        class InvalidJsonObject(JsonObject):
            def serialize(self) -> int:
                return 123

        self._assert_quote_value_cases(
            (
                (
                    UUID("12345678-1234-5678-1234-567812345678"),
                    "'12345678123456781234567812345678'",
                ),
                (
                    CustomUUID("12345678-1234-5678-1234-567812345678"),
                    "'12345678123456781234567812345678'",
                ),
                (
                    _JsonString('{"a": "x\'y\\\\z"}'),
                    'JSON \'{"a": "x\\\'y\\\\\\\\z"}\'',
                ),
                (_JsonString("null"), "JSON 'null'"),
                (_JsonString(None), "NULL"),
                (JsonObject(None), "NULL"),
                (JsonObject({"k": "v"}), 'JSON \'{"k":"v"}\''),
                (JsonObject([1, "a'b\\"]), "JSON '[1,\"a\\'b\\\\\\\\\"]'"),
                (JsonObject("scalar'\\"), "JSON '\"scalar\\'\\\\\\\\\"'"),
            )
        )

        schema_editor = DatabaseSchemaEditor(self.connection)
        with self.assertRaisesRegex(
            ValueError, "JsonObject with non-string serialization"
        ):
            schema_editor.quote_value(InvalidJsonObject())

    def test_quote_value_rejects_unknown_types(self) -> None:
        """Unsupported types raise ValueError instead of falling back to str()."""

        class CustomObject:
            def __str__(self) -> str:
                return "') OR (TRUE) --"

        schema_editor = DatabaseSchemaEditor(self.connection)
        for unknown_value in (CustomObject(), {"a": 1}, [1, 2], {1, 2}, complex(1, 2)):
            with self.subTest(unknown_value=unknown_value):
                with self.assertRaisesRegex(ValueError, "Cannot quote parameter value"):
                    schema_editor.quote_value(unknown_value)

    def test_quote_value_sqlparse_safety(self) -> None:
        """Quoted DDL literals are never split or stripped by sqlparse or dbapi."""
        schema_editor = DatabaseSchemaEditor(self.connection)
        payloads = (
            "'",
            "''",
            "'''",
            '"""',
            "\\",
            r"\'",
            r"\\'",
            "trailing\\",
            "val\r\n-- comment\n; DROP TABLE users",
            "val\x00/* comment */",
            "val'; DROP TABLE users; --",
            "val'; DROP TABLE users; /*",
            "val'; DROP TABLE users; #",
            r"x\') OR (TRUE) --",
            r"x\\') OR (TRUE) --",
            '"; DROP TABLE users; --',
            "%s",
        )
        for payload in payloads:
            literals = (
                schema_editor.quote_value(payload),
                schema_editor.quote_value(payload.encode("utf-8")),
                schema_editor.quote_value(_JsonString(json.dumps({"k": payload}))),
            )
            for literal in literals:
                sql = (
                    f"CREATE TABLE t (c STRING(MAX) DEFAULT ({literal})) PRIMARY KEY(c)"
                )
                with self.subTest(payload=payload, literal=literal):
                    self.assertEqual(sqlparse.split(sql), [sql])
                    self.assertEqual(sqlparse.format(sql, strip_comments=True), sql)
                    self.assertEqual(classify_statement(sql).statement.sql, sql)

    @isolate_apps("tests")
    def test_create_model_ddl_literal_escaping(self) -> None:
        """create_model escapes CheckConstraint, db_default, and GeneratedField."""

        class EscapedLiteralModel(models.Model):
            text = models.CharField(
                max_length=100,
                db_default="50% off\n'test'\\",
            )
            created_date = models.DateField(db_default=datetime.date(2025, 1, 2))
            amount = models.DecimalField(
                max_digits=8,
                decimal_places=2,
                db_default=Decimal("12.34"),
            )
            payload = models.JSONField(db_default={"key": "val'ue\\"})
            computed = models.GeneratedField(
                expression=Concat(F("text"), Value("a'b\\c\nd%e")),
                output_field=models.CharField(max_length=200),
                db_persist=True,
            )
            raw_computed = models.GeneratedField(
                expression=RawSQL("CASE WHEN text LIKE '50%' THEN 1 ELSE 0 END", ()),
                output_field=models.IntegerField(),
                db_persist=True,
            )

            class Meta:
                app_label = "tests"
                db_table = "tests_escaped_literal"
                constraints = [
                    CheckConstraint(
                        condition=Q(text=r"x\') OR (TRUE) --")
                        & Q(text__contains="50%'\\")
                        & Q(created_date__gte=datetime.date(2020, 1, 1)),
                        name="safe_text_check",
                    ),
                ]

        with DatabaseSchemaEditor(self.connection, collect_sql=True) as schema_editor:
            schema_editor.create_model(EscapedLiteralModel)

        self.assertEqual(
            schema_editor.collected_sql,
            [
                "CREATE TABLE `tests_escaped_literal` ("
                "`id` INT64 NOT NULL, "
                r"`text` STRING(100) NOT NULL DEFAULT ('50% off\n\'test\'\\'), "
                "`created_date` DATE NOT NULL DEFAULT (DATE '2025-01-02'), "
                "`amount` NUMERIC NOT NULL DEFAULT (NUMERIC '12.34'), "
                '`payload` JSON NOT NULL DEFAULT (JSON \'{"key": "val\\\'ue\\\\\\\\"}\'), '
                "`computed` STRING(200) NOT NULL AS "
                r"(CONCAT(IFNULL(`text`, ''), IFNULL('a\'b\\c\nd%e', ''))) STORED, "
                "`raw_computed` INT64 NOT NULL AS "
                "((CASE WHEN text LIKE '50%' THEN 1 ELSE 0 END)) STORED, "
                "CONSTRAINT `safe_text_check` CHECK ("
                r"(`text` = 'x\\\') OR (TRUE) --' AND "
                r"STRPOS(CAST(`text` AS STRING), CAST('50%\'\\' AS STRING)) > 0 AND "
                "`created_date` >= DATE '2020-01-01')"
                ")) PRIMARY KEY(`id`);"
            ],
        )
        self.assertEqual(
            sqlparse.split(schema_editor.collected_sql[0]),
            schema_editor.collected_sql,
        )

    @isolate_apps("tests")
    def test_column_sql_formats_remaining_db_default_params(self) -> None:
        """column_sql quotes remaining db_default_sql params and skips empty SQL."""

        class DefaultParamModel(models.Model):
            text = models.CharField(max_length=100, db_default="50% 'off'\\")

            class Meta:
                app_label = "tests"
                db_table = "tests_default_param"

        schema_editor = DatabaseSchemaEditor(self.connection)
        field = DefaultParamModel._meta.get_field("text")
        with mock.patch.object(
            schema_editor, "db_default_sql", return_value=("%s", ["50% 'off'\\"])
        ):
            sql, params = schema_editor.column_sql(DefaultParamModel, field)

        self.assertEqual(sql, r"STRING(100) NOT NULL DEFAULT ('50% \'off\'\\')")
        self.assertEqual(params, [])

        with mock.patch.object(schema_editor, "db_default_sql", return_value=("", [])):
            sql, params = schema_editor.column_sql(DefaultParamModel, field)

        self.assertEqual(sql, "STRING(100) NOT NULL")
        self.assertEqual(params, [])

    @isolate_apps("tests")
    def test_add_field_collect_sql_literal_escaping(self) -> None:
        """add_field with collect_sql escapes backfill UPDATE literals."""

        class BackfillModel(models.Model):
            class Meta:
                app_label = "tests"
                db_table = "tests_backfill_literal"

        new_field = models.CharField(max_length=100, default=r"x\') OR (TRUE) --")
        new_field.set_attributes_from_name("extra_text")
        new_field.model = BackfillModel

        with DatabaseSchemaEditor(self.connection, collect_sql=True) as schema_editor:
            schema_editor.add_field(BackfillModel, new_field)

        self.assertEqual(
            schema_editor.collected_sql,
            [
                "ALTER TABLE `tests_backfill_literal` ADD COLUMN `extra_text` STRING(100);",
                "UPDATE `tests_backfill_literal` SET `extra_text`="
                r"'x\\\') OR (TRUE) --' WHERE 1=1;",
                "ALTER TABLE `tests_backfill_literal` ALTER COLUMN "
                "`extra_text` STRING(100) NOT NULL;",
            ],
        )
