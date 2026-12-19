# Copyright 2026 Google LLC
#
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file or at
# https://developers.google.com/open-source/licenses/bsd

import os
from unittest import mock

from django_spanner.creation import DatabaseCreation
from django_spanner.features import DatabaseFeatures
from tests.unit.django_spanner.simple_test import SpannerSimpleTestClass


class TestFeatures(SpannerSimpleTestClass):
    def test_introspected_field_types(self):
        features = DatabaseFeatures(self.connection)
        field_types = features.introspected_field_types
        self.assertEqual(field_types["BigIntegerField"], "IntegerField")
        self.assertEqual(field_types["BigAutoField"], "AutoField")
        self.assertEqual(field_types["SmallAutoField"], "AutoField")
        self.assertEqual(field_types["SmallIntegerField"], "IntegerField")
        self.assertEqual(field_types["PositiveBigIntegerField"], "IntegerField")
        self.assertEqual(field_types["PositiveIntegerField"], "IntegerField")
        self.assertEqual(field_types["PositiveSmallIntegerField"], "IntegerField")
        self.assertEqual(field_types["DurationField"], "IntegerField")

    def test_spanner_specific_feature_flags(self):
        features = DatabaseFeatures(self.connection)
        self.assertTrue(features.supports_any_value)
        self.assertTrue(features.supports_covering_indexes)
        self.assertTrue(features.supports_stored_generated_columns)
        self.assertTrue(features.supports_composite_primary_keys)
        self.assertFalse(features.supports_subqueries_in_group_by)
        self.assertFalse(features.supports_order_by_nulls_modifier)
        self.assertFalse(features.supports_expression_indexes)
        self.assertFalse(features.uses_savepoints)
        self.assertFalse(features.can_rollback_tests)
        self.assertEqual(features.max_query_params, 900)
        self.assertTrue(features.requires_literal_defaults)
        self.assertTrue(features.has_native_json_field)
        self.assertTrue(features.supports_json_field)
        self.assertTrue(features.supports_primitives_in_json_field)
        self.assertFalse(features.supports_json_field_contains)
        self.assertTrue(features.supports_column_check_constraints)
        self.assertTrue(features.supports_table_check_constraints)
        self.assertEqual(features.bare_select_suffix, " FROM UNNEST([1])")

    def test_check_constraint_validate_not_skipped(self):
        features = DatabaseFeatures(self.connection)
        for test_name in (
            "constraints.tests.CheckConstraintTests.test_validate",
            "constraints.tests.CheckConstraintTests.test_validate_boolean_expressions",
            "constraints.tests.CheckConstraintTests.test_validate_custom_error",
            "constraints.tests.CheckConstraintTests.test_validate_generated_field_stored",
            "constraints.tests.CheckConstraintTests.test_validate_pk_field",
        ):
            self.assertNotIn(test_name, features.skip_tests)
        self.assertIn(
            "constraints.tests.CheckConstraintTests.test_validate_jsonfield_exact",
            features.skip_tests,
        )

    def test_running_spanner_backend_tests_gating(self):
        creation = DatabaseCreation(self.connection)
        for env_val, should_mark in (("1", True), ("0", False)):
            with self.subTest(env_val=env_val):
                with (
                    mock.patch.dict(
                        os.environ,
                        {"RUNNING_SPANNER_BACKEND_TESTS": env_val},
                        clear=False,
                    ),
                    mock.patch.object(creation, "mark_skips") as mock_mark_skips,
                    mock.patch(
                        "django.db.backends.base.creation.BaseDatabaseCreation.create_test_db",
                        return_value="test_db",
                    ) as mock_super_create,
                ):
                    result = creation.create_test_db(verbosity=0)

                self.assertIsNone(result)
                mock_super_create.assert_called_once_with(verbosity=0)
                if should_mark:
                    mock_mark_skips.assert_called_once_with()
                else:
                    mock_mark_skips.assert_not_called()
