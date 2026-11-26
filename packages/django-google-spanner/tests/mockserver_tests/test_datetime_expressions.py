# Copyright 2026 Google LLC All rights reserved.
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

import re
import zoneinfo
from datetime import date, datetime, time, timedelta, tzinfo
from datetime import timezone as dt_timezone

import google.cloud.spanner_v1.types.result_set as result_set
import google.cloud.spanner_v1.types.type as spanner_type
from django.db import connection
from django.db.models import CheckConstraint, Count, DateField, Q, TimeField, Value
from django.db.models.functions import (
    Coalesce,
    Extract,
    ExtractHour,
    ExtractIsoYear,
    ExtractWeek,
    ExtractWeekDay,
    ExtractYear,
    Trunc,
    TruncDate,
    TruncDay,
    TruncHour,
    TruncMonth,
    TruncTime,
    TruncWeek,
)
from django.db.utils import OperationalError
from django.test import override_settings
from django.utils import timezone
from google.cloud.spanner_v1 import ExecuteSqlRequest, TypeCode

from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    add_result,
    add_single_result,
)
from tests.mockserver_tests.models import Event


class _MaliciousTimezone(tzinfo):
    def __init__(self, name):
        self._name = name

    def utcoffset(self, dt):
        return timedelta(0)

    def tzname(self, dt):
        return self._name

    def dst(self, dt):
        return timedelta(0)


class TestDatetimeExpressions(MockServerTestBase):
    def get_execute_sql_requests(self) -> list[ExecuteSqlRequest]:
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ExecuteSqlRequest)
        ]

    def assert_single_execute_sql_request(
        self, previous_count: int = 0
    ) -> ExecuteSqlRequest:
        execute_requests = self.get_execute_sql_requests()
        self.assertEqual(
            len(execute_requests),
            previous_count + 1,
            "Expected exactly one new ExecuteSqlRequest in recorded requests",
        )
        return execute_requests[-1]

    def test_extract_hour_parameterized(self):
        sql = (
            "SELECT EXTRACT(hour FROM `tests_event`.`start_time` AT TIME ZONE @a0) "
            "AS `extracted_hour` FROM `tests_event`"
        )
        add_single_result(sql, "extracted_hour", TypeCode.INT64, [("12",)])
        results = list(
            Event.objects.annotate(
                extracted_hour=ExtractHour("start_time")
            ).values_list("extracted_hour", flat=True)
        )
        self.assertEqual(results, [12])
        execute_request = self.assert_single_execute_sql_request()
        self.assertEqual(execute_request.sql, sql)
        self.assertEqual(dict(execute_request.params), {"a0": "UTC"})
        self.assertEqual(execute_request.param_types["a0"].code, TypeCode.STRING)

    def test_extract_named_timezone_parameterized(self):
        new_york_timezone = zoneinfo.ZoneInfo("America/New_York")
        sql = (
            "SELECT EXTRACT(hour FROM `tests_event`.`start_time` AT TIME ZONE @a0) "
            "AS `extracted_hour` FROM `tests_event`"
        )
        add_single_result(sql, "extracted_hour", TypeCode.INT64, [("8",)])
        results = list(
            Event.objects.annotate(
                extracted_hour=ExtractHour("start_time", tzinfo=new_york_timezone)
            ).values_list("extracted_hour", flat=True)
        )
        self.assertEqual(results, [8])
        execute_request = self.assert_single_execute_sql_request()
        self.assertEqual(execute_request.sql, sql)
        self.assertEqual(dict(execute_request.params), {"a0": "America/New_York"})
        self.assertEqual(execute_request.param_types["a0"].code, TypeCode.STRING)

    def test_trunc_day_parameterized(self):
        tokyo_timezone = zoneinfo.ZoneInfo("Asia/Tokyo")
        sql = (
            "SELECT TIMESTAMP_TRUNC(`tests_event`.`start_time`, day, @a0) "
            "AS `truncated_day` FROM `tests_event`"
        )
        add_single_result(
            sql, "truncated_day", TypeCode.TIMESTAMP, [("2026-11-10T00:00:00Z",)]
        )
        results = list(
            Event.objects.annotate(
                truncated_day=TruncDay("start_time", tzinfo=tokyo_timezone)
            ).values_list("truncated_day", flat=True)
        )
        self.assertEqual(results, [datetime(2026, 11, 10, 0, 0, tzinfo=tokyo_timezone)])
        execute_request = self.assert_single_execute_sql_request()
        self.assertEqual(execute_request.sql, sql)
        self.assertEqual(dict(execute_request.params), {"a0": "Asia/Tokyo"})
        self.assertEqual(execute_request.param_types["a0"].code, TypeCode.STRING)

    def test_trunc_week_parameterized(self):
        new_york_timezone = zoneinfo.ZoneInfo("America/New_York")
        sql = (
            "SELECT TIMESTAMP_ADD(TIMESTAMP_TRUNC(TIMESTAMP_SUB(`tests_event`.`start_time`, INTERVAL 1 DAY), "
            "week, @a0), INTERVAL 1 DAY) AS `truncated_week` FROM `tests_event`"
        )
        add_single_result(
            sql, "truncated_week", TypeCode.TIMESTAMP, [("2026-11-09T00:00:00Z",)]
        )
        results = list(
            Event.objects.annotate(
                truncated_week=TruncWeek("start_time", tzinfo=new_york_timezone)
            ).values_list("truncated_week", flat=True)
        )
        self.assertEqual(
            results, [datetime(2026, 11, 9, 0, 0, tzinfo=new_york_timezone)]
        )
        execute_request = self.assert_single_execute_sql_request()
        self.assertEqual(execute_request.sql, sql)
        self.assertEqual(dict(execute_request.params), {"a0": "America/New_York"})
        self.assertEqual(execute_request.param_types["a0"].code, TypeCode.STRING)

    def test_trunc_date_and_time_cast_parameterized(self):
        new_york_timezone = zoneinfo.ZoneInfo("America/New_York")
        sql_date = "SELECT DATE(`tests_event`.`start_time`, @a0) AS `truncated_date` FROM `tests_event`"
        add_single_result(sql_date, "truncated_date", TypeCode.DATE, [("2026-11-10",)])
        results_date = list(
            Event.objects.annotate(
                truncated_date=TruncDate("start_time", tzinfo=new_york_timezone)
            ).values_list("truncated_date", flat=True)
        )
        self.assertEqual(results_date, [date(2026, 11, 10)])
        execute_request_date = self.assert_single_execute_sql_request(0)
        self.assertEqual(execute_request_date.sql, sql_date)
        self.assertEqual(dict(execute_request_date.params), {"a0": "America/New_York"})
        self.assertEqual(execute_request_date.param_types["a0"].code, TypeCode.STRING)

        sql_time = (
            "SELECT TIMESTAMP(FORMAT_TIMESTAMP('%Y-%m-%d %R:%E9S %Z', "
            "`tests_event`.`start_time`, @a0)) AS `truncated_time` FROM `tests_event`"
        )
        add_single_result(
            sql_time, "truncated_time", TypeCode.TIMESTAMP, [("2026-11-10T12:00:00Z",)]
        )
        results_time = list(
            Event.objects.annotate(
                truncated_time=TruncTime("start_time", tzinfo=new_york_timezone)
            ).values_list("truncated_time", flat=True)
        )
        self.assertEqual(results_time, [time(12, 0)])
        execute_request_time = self.assert_single_execute_sql_request(1)
        self.assertEqual(execute_request_time.sql, sql_time)
        self.assertEqual(dict(execute_request_time.params), {"a0": "America/New_York"})
        self.assertEqual(execute_request_time.param_types["a0"].code, TypeCode.STRING)

    def test_extract_compound_expression_preserves_parameter_order(self):
        new_york_timezone = zoneinfo.ZoneInfo("America/New_York")
        fallback_datetime = datetime(2026, 1, 1, 15, 0, tzinfo=dt_timezone.utc)
        sql = (
            "SELECT EXTRACT(hour FROM COALESCE(`tests_event`.`start_time`, @a0) "
            "AT TIME ZONE @a1) AS `extracted_hour` FROM `tests_event`"
        )
        add_single_result(sql, "extracted_hour", TypeCode.INT64, [("10",)])
        results = list(
            Event.objects.annotate(
                extracted_hour=ExtractHour(
                    Coalesce("start_time", Value(fallback_datetime)),
                    tzinfo=new_york_timezone,
                )
            ).values_list("extracted_hour", flat=True)
        )
        self.assertEqual(results, [10])
        execute_request = self.assert_single_execute_sql_request()
        self.assertEqual(execute_request.sql, sql)
        self.assertEqual(
            dict(execute_request.params),
            {"a0": "2026-01-01T15:00:00.000000Z", "a1": "America/New_York"},
        )
        self.assertEqual(execute_request.param_types["a0"].code, TypeCode.TIMESTAMP)
        self.assertEqual(execute_request.param_types["a1"].code, TypeCode.STRING)

    @override_settings(USE_TZ=False)
    def test_extract_use_tz_false_defaults_to_utc(self):
        sql = (
            "SELECT EXTRACT(hour FROM `tests_event`.`start_time` AT TIME ZONE @a0) "
            "AS `extracted_hour_use_tz_false` FROM `tests_event`"
        )
        add_single_result(sql, "extracted_hour_use_tz_false", TypeCode.INT64, [("12",)])
        results = list(
            Event.objects.annotate(
                extracted_hour_use_tz_false=ExtractHour("start_time")
            ).values_list("extracted_hour_use_tz_false", flat=True)
        )
        self.assertEqual(results, [12])
        execute_request = self.assert_single_execute_sql_request()
        self.assertEqual(execute_request.sql, sql)
        self.assertEqual(dict(execute_request.params), {"a0": "UTC"})
        self.assertEqual(execute_request.param_types["a0"].code, TypeCode.STRING)

    def test_tzname_sql_injection_travels_safely_as_parameter(self):
        request_count = 0
        payloads = (
            "UTC'; DROP TABLE tests_event; --",
            'UTC"; DROP TABLE tests_event; --',
            "UTC%s%(foo)s%%",
            "UTC@a0",
            r"UTC\'; DROP TABLE tests_event; --",
            "UTC\x00\n\r/*comment*/#comment",
        )
        for payload in payloads:
            malicious_timezone = _MaliciousTimezone(payload)
            for (
                annotation_name,
                expression,
                expected_sql,
                column_type,
                raw_result_value,
                expected_result_value,
            ) in (
                (
                    "extracted_hour",
                    ExtractHour("start_time", tzinfo=malicious_timezone),
                    (
                        "SELECT EXTRACT(hour FROM `tests_event`.`start_time` AT TIME ZONE @a0) "
                        "AS `extracted_hour` FROM `tests_event`"
                    ),
                    TypeCode.INT64,
                    "1",
                    1,
                ),
                (
                    "truncated_day",
                    TruncDay("start_time", tzinfo=malicious_timezone),
                    (
                        "SELECT TIMESTAMP_TRUNC(`tests_event`.`start_time`, day, @a0) "
                        "AS `truncated_day` FROM `tests_event`"
                    ),
                    TypeCode.TIMESTAMP,
                    "2026-11-10T00:00:00Z",
                    datetime(2026, 11, 10, 0, 0, tzinfo=dt_timezone.utc),
                ),
                (
                    "truncated_week",
                    TruncWeek("start_time", tzinfo=malicious_timezone),
                    (
                        "SELECT TIMESTAMP_ADD(TIMESTAMP_TRUNC(TIMESTAMP_SUB(`tests_event`.`start_time`, "
                        "INTERVAL 1 DAY), week, @a0), INTERVAL 1 DAY) AS `truncated_week` FROM `tests_event`"
                    ),
                    TypeCode.TIMESTAMP,
                    "2026-11-09T00:00:00Z",
                    datetime(2026, 11, 9, 0, 0, tzinfo=dt_timezone.utc),
                ),
                (
                    "truncated_hour_time",
                    TruncHour(
                        "start_time",
                        output_field=TimeField(),
                        tzinfo=malicious_timezone,
                    ),
                    (
                        "SELECT TIMESTAMP_TRUNC(`tests_event`.`start_time`, hour, @a0) "
                        "AS `truncated_hour_time` FROM `tests_event`"
                    ),
                    TypeCode.TIMESTAMP,
                    "0001-01-01T12:00:00Z",
                    time(12, 0),
                ),
                (
                    "truncated_date",
                    TruncDate("start_time", tzinfo=malicious_timezone),
                    (
                        "SELECT DATE(`tests_event`.`start_time`, @a0) "
                        "AS `truncated_date` FROM `tests_event`"
                    ),
                    TypeCode.DATE,
                    "2026-11-10",
                    date(2026, 11, 10),
                ),
                (
                    "truncated_time",
                    TruncTime("start_time", tzinfo=malicious_timezone),
                    (
                        "SELECT TIMESTAMP(FORMAT_TIMESTAMP('%Y-%m-%d %R:%E9S %Z', "
                        "`tests_event`.`start_time`, @a0)) AS `truncated_time` FROM `tests_event`"
                    ),
                    TypeCode.TIMESTAMP,
                    "2026-11-10T12:00:00Z",
                    time(12, 0),
                ),
            ):
                with self.subTest(annotation_name=annotation_name, payload=payload):
                    add_single_result(
                        expected_sql,
                        annotation_name,
                        column_type,
                        [(raw_result_value,)],
                    )
                    query_results = list(
                        Event.objects.annotate(
                            **{annotation_name: expression}
                        ).values_list(annotation_name, flat=True)
                    )
                    self.assertEqual(query_results, [expected_result_value])
                    request = self.assert_single_execute_sql_request(request_count)
                    request_count += 1
                    self.assertEqual(request.sql, expected_sql)
                    self.assertNotIn("DROP TABLE", request.sql)
                    self.assertEqual(dict(request.params), {"a0": payload})
                    self.assertEqual(request.param_types["a0"].code, TypeCode.STRING)

            # date_trunc_sql ignores tzname and never sends or interpolates it.
            with self.subTest(annotation_name="truncated_day_date", payload=payload):
                expected_date_trunc_sql = (
                    "SELECT DATE_TRUNC(CAST(`tests_event`.`start_time` AS DATE), day) "
                    "AS `truncated_day_date` FROM `tests_event`"
                )
                add_single_result(
                    expected_date_trunc_sql,
                    "truncated_day_date",
                    TypeCode.DATE,
                    [("2026-11-10",)],
                )
                query_results = list(
                    Event.objects.annotate(
                        truncated_day_date=TruncDay(
                            "start_time",
                            output_field=DateField(),
                            tzinfo=malicious_timezone,
                        )
                    ).values_list("truncated_day_date", flat=True)
                )
                self.assertEqual(query_results, [date(2026, 11, 10)])
                request = self.assert_single_execute_sql_request(request_count)
                request_count += 1
                self.assertEqual(request.sql, expected_date_trunc_sql)
                self.assertEqual(dict(request.params), {})

    def test_extract_rejects_malicious_and_non_str_lookup_type_before_rpc(self):
        payload = "hour'; DROP TABLE tests_event; --"
        expected_message = rf"^Invalid lookup type: {re.escape(repr(payload))}$"
        for field_name in ("start_time", "start_date", "start_time_of_day"):
            with (
                self.subTest(field_name=field_name, payload=payload),
                self.assertRaisesRegex(ValueError, expected_message),
            ):
                list(
                    Event.objects.annotate(
                        injected=Extract(field_name, payload)
                    ).values_list("injected", flat=True)
                )
            with (
                self.subTest(field_name=field_name, payload=123),
                self.assertRaisesRegex(
                    TypeError, r"^Expected lookup_type to be a str, got int$"
                ),
            ):
                list(
                    Event.objects.annotate(
                        injected=Extract(field_name, 123)
                    ).values_list("injected", flat=True)
                )
        self.assertEqual(
            len(self.get_execute_sql_requests()),
            0,
            "Expected zero ExecuteSqlRequest when lookup_type is invalid",
        )

    def test_trunc_rejects_malicious_and_non_str_lookup_type_before_rpc(self):
        payload = "day'; DROP TABLE tests_event; --"
        expected_message = rf"^Invalid lookup type: {re.escape(repr(payload))}$"
        cases = (
            ("start_time", None),
            ("start_date", None),
            ("start_time_of_day", None),
            ("start_time", DateField()),
            ("start_time", TimeField()),
        )
        for field_name, output_field in cases:
            with (
                self.subTest(
                    field_name=field_name, output_field=output_field, payload=payload
                ),
                self.assertRaisesRegex(OperationalError, expected_message),
            ):
                list(
                    Event.objects.annotate(
                        injected=Trunc(field_name, payload, output_field=output_field)
                    ).values_list("injected", flat=True)
                )
            with (
                self.subTest(
                    field_name=field_name, output_field=output_field, payload=123
                ),
                self.assertRaisesRegex(
                    TypeError, r"^Expected lookup_type to be a str, got int$"
                ),
            ):
                list(
                    Event.objects.annotate(
                        injected=Trunc(field_name, 123, output_field=output_field)
                    ).values_list("injected", flat=True)
                )
        self.assertEqual(
            len(self.get_execute_sql_requests()),
            0,
            "Expected zero ExecuteSqlRequest when lookup_type is invalid",
        )

    def test_date_field_extract_and_trunc(self):
        request_count = 0
        for (
            annotation_name,
            expression,
            expected_sql,
            column_type,
            raw_result_value,
            expected_result_value,
        ) in (
            (
                "extracted_year",
                ExtractYear("start_date"),
                "SELECT EXTRACT(year FROM `tests_event`.`start_date`) AS `extracted_year` FROM `tests_event`",
                TypeCode.INT64,
                "2026",
                2026,
            ),
            (
                "extracted_week",
                ExtractWeek("start_date"),
                "SELECT EXTRACT(isoweek FROM `tests_event`.`start_date`) AS `extracted_week` FROM `tests_event`",
                TypeCode.INT64,
                "20",
                20,
            ),
            (
                "extracted_iso_year",
                ExtractIsoYear("start_date"),
                "SELECT EXTRACT(isoyear FROM `tests_event`.`start_date`) AS `extracted_iso_year` FROM `tests_event`",
                TypeCode.INT64,
                "2026",
                2026,
            ),
            (
                "extracted_week_day",
                ExtractWeekDay("start_date"),
                "SELECT EXTRACT(dayofweek FROM `tests_event`.`start_date`) AS `extracted_week_day` FROM `tests_event`",
                TypeCode.INT64,
                "6",
                6,
            ),
            (
                "truncated_month",
                TruncMonth("start_date"),
                "SELECT DATE_TRUNC(CAST(`tests_event`.`start_date` AS DATE), month) AS `truncated_month` FROM `tests_event`",
                TypeCode.DATE,
                "2026-05-01",
                date(2026, 5, 1),
            ),
            (
                "truncated_week",
                TruncWeek("start_date"),
                (
                    "SELECT DATE_ADD(CAST(DATE_TRUNC(CAST(DATE_SUB(CAST(`tests_event`.`start_date` AS DATE), "
                    "INTERVAL 1 DAY) AS DATE), week) AS DATE), INTERVAL 1 DAY) "
                    "AS `truncated_week` FROM `tests_event`"
                ),
                TypeCode.DATE,
                "2026-05-11",
                date(2026, 5, 11),
            ),
        ):
            with self.subTest(annotation_name=annotation_name):
                add_single_result(
                    expected_sql, annotation_name, column_type, [(raw_result_value,)]
                )
                results = list(
                    Event.objects.annotate(**{annotation_name: expression}).values_list(
                        annotation_name, flat=True
                    )
                )
                self.assertEqual(results, [expected_result_value])
                execute_request = self.assert_single_execute_sql_request(request_count)
                request_count += 1
                self.assertEqual(execute_request.sql, expected_sql)
                self.assertEqual(dict(execute_request.params), {})

    def test_compound_and_nested_expressions_preserve_parameter_order(self):
        new_york_timezone = zoneinfo.ZoneInfo("America/New_York")
        tokyo_timezone = zoneinfo.ZoneInfo("Asia/Tokyo")
        fallback_datetime = datetime(2026, 1, 1, 15, 0, tzinfo=dt_timezone.utc)
        fallback_str = "2026-01-01T15:00:00.000000Z"

        for (
            annotation_name,
            expression,
            expected_sql,
            column_type,
            raw_result_value,
            expected_result_value,
            expected_params,
            expected_types,
        ) in (
            (
                "truncated_day",
                TruncDay(
                    Coalesce("start_time", Value(fallback_datetime)),
                    tzinfo=new_york_timezone,
                ),
                (
                    "SELECT TIMESTAMP_TRUNC(COALESCE(`tests_event`.`start_time`, @a0), day, @a1) "
                    "AS `truncated_day` FROM `tests_event`"
                ),
                TypeCode.TIMESTAMP,
                "2026-01-01T05:00:00Z",
                datetime(2026, 1, 1, 5, 0, tzinfo=new_york_timezone),
                {"a0": fallback_str, "a1": "America/New_York"},
                {"a0": TypeCode.TIMESTAMP, "a1": TypeCode.STRING},
            ),
            (
                "truncated_week",
                TruncWeek(
                    Coalesce("start_time", Value(fallback_datetime)),
                    tzinfo=new_york_timezone,
                ),
                (
                    "SELECT TIMESTAMP_ADD(TIMESTAMP_TRUNC(TIMESTAMP_SUB("
                    "COALESCE(`tests_event`.`start_time`, @a0), INTERVAL 1 DAY), week, @a1), "
                    "INTERVAL 1 DAY) AS `truncated_week` FROM `tests_event`"
                ),
                TypeCode.TIMESTAMP,
                "2025-12-29T05:00:00Z",
                datetime(2025, 12, 29, 5, 0, tzinfo=new_york_timezone),
                {"a0": fallback_str, "a1": "America/New_York"},
                {"a0": TypeCode.TIMESTAMP, "a1": TypeCode.STRING},
            ),
            (
                "truncated_hour_time",
                TruncHour(
                    Coalesce("start_time", Value(fallback_datetime)),
                    output_field=TimeField(),
                    tzinfo=new_york_timezone,
                ),
                (
                    "SELECT TIMESTAMP_TRUNC(COALESCE(`tests_event`.`start_time`, @a0), hour, @a1) "
                    "AS `truncated_hour_time` FROM `tests_event`"
                ),
                TypeCode.TIMESTAMP,
                "0001-01-01T10:00:00Z",
                time(10, 0),
                {"a0": fallback_str, "a1": "America/New_York"},
                {"a0": TypeCode.TIMESTAMP, "a1": TypeCode.STRING},
            ),
            (
                "truncated_date",
                TruncDate(
                    Coalesce("start_time", Value(fallback_datetime)),
                    tzinfo=new_york_timezone,
                ),
                (
                    "SELECT DATE(COALESCE(`tests_event`.`start_time`, @a0), @a1) "
                    "AS `truncated_date` FROM `tests_event`"
                ),
                TypeCode.DATE,
                "2026-01-01",
                date(2026, 1, 1),
                {"a0": fallback_str, "a1": "America/New_York"},
                {"a0": TypeCode.TIMESTAMP, "a1": TypeCode.STRING},
            ),
            (
                "truncated_time",
                TruncTime(
                    Coalesce("start_time", Value(fallback_datetime)),
                    tzinfo=new_york_timezone,
                ),
                (
                    "SELECT TIMESTAMP(FORMAT_TIMESTAMP('%Y-%m-%d %R:%E9S %Z', "
                    "COALESCE(`tests_event`.`start_time`, @a0), @a1)) "
                    "AS `truncated_time` FROM `tests_event`"
                ),
                TypeCode.TIMESTAMP,
                "2026-01-01T15:00:00Z",
                time(15, 0),
                {"a0": fallback_str, "a1": "America/New_York"},
                {"a0": TypeCode.TIMESTAMP, "a1": TypeCode.STRING},
            ),
            (
                "nested_trunc",
                TruncHour(
                    TruncDay("start_time", tzinfo=new_york_timezone),
                    tzinfo=tokyo_timezone,
                ),
                (
                    "SELECT TIMESTAMP_TRUNC(TIMESTAMP_TRUNC(`tests_event`.`start_time`, day, @a0), "
                    "hour, @a1) AS `nested_trunc` FROM `tests_event`"
                ),
                TypeCode.TIMESTAMP,
                "2026-01-01T05:00:00Z",
                datetime(2026, 1, 1, 5, 0, tzinfo=tokyo_timezone),
                {"a0": "America/New_York", "a1": "Asia/Tokyo"},
                {"a0": TypeCode.STRING, "a1": TypeCode.STRING},
            ),
            (
                "nested_extract_time",
                ExtractHour(TruncTime("start_time", tzinfo=new_york_timezone)),
                (
                    "SELECT EXTRACT(hour FROM TIMESTAMP(FORMAT_TIMESTAMP('%Y-%m-%d %R:%E9S %Z', "
                    "`tests_event`.`start_time`, @a0)) AT TIME ZONE 'UTC') "
                    "AS `nested_extract_time` FROM `tests_event`"
                ),
                TypeCode.INT64,
                "15",
                15,
                {"a0": "America/New_York"},
                {"a0": TypeCode.STRING},
            ),
        ):
            with self.subTest(annotation_name=annotation_name):
                previous_count = len(self.get_execute_sql_requests())
                add_single_result(
                    expected_sql, annotation_name, column_type, [(raw_result_value,)]
                )
                results = list(
                    Event.objects.annotate(**{annotation_name: expression}).values_list(
                        annotation_name, flat=True
                    )
                )
                self.assertEqual(results, [expected_result_value])
                execute_request = self.assert_single_execute_sql_request(previous_count)
                self.assertEqual(execute_request.sql, expected_sql)
                self.assertEqual(dict(execute_request.params), expected_params)
                for key, expected_code in expected_types.items():
                    self.assertEqual(
                        execute_request.param_types[key].code, expected_code
                    )

    def test_where_filters_group_by_dates_and_datetimes(self):
        new_york_timezone = zoneinfo.ZoneInfo("America/New_York")

        filter_sql = (
            "SELECT `tests_event`.`id` AS `id` FROM `tests_event` WHERE ("
            "DATE(`tests_event`.`start_time`, @a0) = @a1 AND "
            "EXTRACT(hour FROM `tests_event`.`start_time` AT TIME ZONE @a2) = @a3 AND "
            "TIMESTAMP(FORMAT_TIMESTAMP('%Y-%m-%d %R:%E9S %Z', `tests_event`.`start_time`, @a4)) >= @a5)"
        )
        add_single_result(filter_sql, "id", TypeCode.INT64, [("42",)])
        ids = list(
            Event.objects.filter(
                start_time__date=date(2026, 1, 1),
                start_time__hour=12,
                start_time__time__gte=time(9, 0),
            ).values_list("id", flat=True)
        )
        self.assertEqual(ids, [42])
        filter_request = self.assert_single_execute_sql_request(0)
        self.assertEqual(filter_request.sql, filter_sql)
        self.assertEqual(
            dict(filter_request.params),
            {
                "a0": "UTC",
                "a1": "2026-01-01",
                "a2": "UTC",
                "a3": "12",
                "a4": "UTC",
                "a5": "0001-01-01T09:00:00.000000Z",
            },
        )
        self.assertEqual(filter_request.param_types["a0"].code, TypeCode.STRING)
        self.assertEqual(filter_request.param_types["a1"].code, TypeCode.DATE)
        self.assertEqual(filter_request.param_types["a2"].code, TypeCode.STRING)
        self.assertEqual(filter_request.param_types["a3"].code, TypeCode.INT64)
        self.assertEqual(filter_request.param_types["a4"].code, TypeCode.STRING)
        self.assertEqual(filter_request.param_types["a5"].code, TypeCode.TIMESTAMP)

        group_by_sql = (
            "SELECT TIMESTAMP_TRUNC(`tests_event`.`start_time`, day, @a0) AS `day`, "
            "COUNT(`tests_event`.`id`) AS `event_count` FROM `tests_event` GROUP BY 1"
        )
        add_result(
            group_by_sql,
            result_set.ResultSet(
                dict(
                    metadata=result_set.ResultSetMetadata(
                        dict(
                            row_type=spanner_type.StructType(
                                dict(
                                    fields=[
                                        spanner_type.StructType.Field(
                                            dict(
                                                name="day",
                                                type=spanner_type.Type(
                                                    dict(code=TypeCode.TIMESTAMP)
                                                ),
                                            )
                                        ),
                                        spanner_type.StructType.Field(
                                            dict(
                                                name="event_count",
                                                type=spanner_type.Type(
                                                    dict(code=TypeCode.INT64)
                                                ),
                                            )
                                        ),
                                    ]
                                )
                            )
                        )
                    ),
                    rows=[("2026-01-01T05:00:00Z", "3")],
                )
            ),
        )
        grouped = list(
            Event.objects.annotate(day=TruncDay("start_time", tzinfo=new_york_timezone))
            .values("day")
            .annotate(event_count=Count("id"))
        )
        self.assertEqual(
            grouped,
            [
                {
                    "day": datetime(2026, 1, 1, 5, 0, tzinfo=new_york_timezone),
                    "event_count": 3,
                }
            ],
        )
        group_by_request = self.assert_single_execute_sql_request(1)
        self.assertEqual(group_by_request.sql, group_by_sql)
        self.assertEqual(dict(group_by_request.params), {"a0": "America/New_York"})
        self.assertEqual(group_by_request.param_types["a0"].code, TypeCode.STRING)

        dates_sql = (
            "SELECT DISTINCT DATE_TRUNC(CAST(`tests_event`.`start_time` AS DATE), day) "
            "AS `datefield` FROM `tests_event` WHERE `tests_event`.`start_time` IS NOT NULL "
            "ORDER BY 1 ASC"
        )
        add_single_result(dates_sql, "datefield", TypeCode.DATE, [("2026-01-01",)])
        self.assertEqual(
            list(Event.objects.dates("start_time", "day")),
            [date(2026, 1, 1)],
        )
        dates_request = self.assert_single_execute_sql_request(2)
        self.assertEqual(dates_request.sql, dates_sql)
        self.assertEqual(dict(dates_request.params), {})

        datetimes_sql = (
            "SELECT DISTINCT TIMESTAMP_TRUNC(`tests_event`.`start_time`, hour, @a0) "
            "AS `datetimefield` FROM `tests_event` WHERE `tests_event`.`start_time` IS NOT NULL "
            "ORDER BY 1 ASC"
        )
        add_single_result(
            datetimes_sql,
            "datetimefield",
            TypeCode.TIMESTAMP,
            [("2026-01-01T15:00:00Z",)],
        )
        self.assertEqual(
            list(
                Event.objects.datetimes("start_time", "hour", tzinfo=new_york_timezone)
            ),
            [datetime(2026, 1, 1, 15, 0, tzinfo=new_york_timezone)],
        )
        datetimes_request = self.assert_single_execute_sql_request(3)
        self.assertEqual(datetimes_request.sql, datetimes_sql)
        self.assertEqual(dict(datetimes_request.params), {"a0": "America/New_York"})
        self.assertEqual(datetimes_request.param_types["a0"].code, TypeCode.STRING)

    def test_trunc_time_queryset_str_and_check_constraint(self):
        new_york_timezone = zoneinfo.ZoneInfo("America/New_York")
        queryset = Event.objects.annotate(
            truncated_time=TruncTime("start_time", tzinfo=new_york_timezone)
        )
        self.assertIn(
            "TIMESTAMP(FORMAT_TIMESTAMP('%Y-%m-%d %R:%E9S %Z', "
            "`tests_event`.`start_time`, America/New_York))",
            str(queryset.query),
        )

        percent_queryset = Event.objects.annotate(
            truncated_time=TruncTime("start_time", tzinfo=_MaliciousTimezone("UTC%s"))
        )
        self.assertIn(
            "TIMESTAMP(FORMAT_TIMESTAMP('%Y-%m-%d %R:%E9S %Z', "
            "`tests_event`.`start_time`, UTC%s))",
            str(percent_queryset.query),
        )

        time_constraint = CheckConstraint(
            condition=Q(start_time__time__gte=time(9, 0)),
            name="chk_event_start_time",
        )
        injected_constraint = CheckConstraint(
            condition=Q(
                start_time__gte=TruncDay(
                    "start_time",
                    tzinfo=_MaliciousTimezone("UTC'; DROP TABLE tests_event; --"),
                )
            ),
            name="chk_event_tz_escaped",
        )
        with connection.schema_editor(collect_sql=True) as editor:
            self.assertEqual(
                time_constraint.constraint_sql(Event, editor),
                "CONSTRAINT `chk_event_start_time` CHECK ("
                "TIMESTAMP(FORMAT_TIMESTAMP('%Y-%m-%d %R:%E9S %Z', `start_time`, 'UTC')) "
                ">= TIMESTAMP '0001-01-01T09:00:00.000000Z')",
            )
            self.assertEqual(
                injected_constraint.constraint_sql(Event, editor),
                "CONSTRAINT `chk_event_tz_escaped` CHECK ("
                "`start_time` >= (TIMESTAMP_TRUNC(`start_time`, day, "
                r"'UTC\'; DROP TABLE tests_event; --')))",
            )
        self.assertEqual(len(self.get_execute_sql_requests()), 0)

    def test_trunc_timefield_defaults_to_utc(self):
        sql = (
            "SELECT TIMESTAMP_TRUNC(`tests_event`.`start_time_of_day`, hour, @a0) "
            "AS `truncated_hour` FROM `tests_event`"
        )
        add_single_result(
            sql, "truncated_hour", TypeCode.TIMESTAMP, [("0001-01-01T10:00:00Z",)]
        )
        results = list(
            Event.objects.annotate(
                truncated_hour=TruncHour("start_time_of_day")
            ).values_list("truncated_hour", flat=True)
        )
        self.assertEqual(results, [time(10, 0)])
        execute_request = self.assert_single_execute_sql_request()
        self.assertEqual(execute_request.sql, sql)
        self.assertEqual(dict(execute_request.params), {"a0": "UTC"})
        self.assertEqual(execute_request.param_types["a0"].code, TypeCode.STRING)

    def test_extract_timefield_defaults_to_utc(self):
        sql = (
            "SELECT EXTRACT(hour FROM `tests_event`.`start_time_of_day` AT TIME ZONE 'UTC') "
            "AS `extracted_hour` FROM `tests_event`"
        )
        add_single_result(sql, "extracted_hour", TypeCode.INT64, [("10",)])
        results = list(
            Event.objects.annotate(
                extracted_hour=ExtractHour("start_time_of_day")
            ).values_list("extracted_hour", flat=True)
        )
        self.assertEqual(results, [10])
        execute_request = self.assert_single_execute_sql_request()
        self.assertEqual(execute_request.sql, sql)
        self.assertEqual(dict(execute_request.params), {})

    @override_settings(USE_TZ=False)
    def test_cast_date_and_time_use_tz_false(self):
        sql_date = "SELECT DATE(`tests_event`.`start_time`, @a0) AS `truncated_date` FROM `tests_event`"
        add_single_result(sql_date, "truncated_date", TypeCode.DATE, [("2026-11-10",)])
        results_date = list(
            Event.objects.annotate(truncated_date=TruncDate("start_time")).values_list(
                "truncated_date", flat=True
            )
        )
        self.assertEqual(results_date, [date(2026, 11, 10)])
        execute_request_date = self.assert_single_execute_sql_request(0)
        self.assertEqual(execute_request_date.sql, sql_date)
        self.assertEqual(dict(execute_request_date.params), {"a0": "UTC"})
        self.assertEqual(execute_request_date.param_types["a0"].code, TypeCode.STRING)

        sql_time = (
            "SELECT TIMESTAMP(FORMAT_TIMESTAMP('%Y-%m-%d %R:%E9S %Z', "
            "`tests_event`.`start_time`, @a0)) AS `truncated_time` FROM `tests_event`"
        )
        add_single_result(
            sql_time, "truncated_time", TypeCode.TIMESTAMP, [("2026-11-10T12:00:00Z",)]
        )
        results_time = list(
            Event.objects.annotate(truncated_time=TruncTime("start_time")).values_list(
                "truncated_time", flat=True
            )
        )
        self.assertEqual(results_time, [time(12, 0)])
        execute_request_time = self.assert_single_execute_sql_request(1)
        self.assertEqual(execute_request_time.sql, sql_time)
        self.assertEqual(dict(execute_request_time.params), {"a0": "UTC"})
        self.assertEqual(execute_request_time.param_types["a0"].code, TypeCode.STRING)

    @override_settings(USE_TZ=False)
    def test_trunc_hour_use_tz_false(self):
        sql = (
            "SELECT TIMESTAMP_TRUNC(`tests_event`.`start_time`, hour, @a0) "
            "AS `truncated_hour` FROM `tests_event`"
        )
        add_single_result(
            sql, "truncated_hour", TypeCode.TIMESTAMP, [("2026-11-10T12:00:00Z",)]
        )
        results = list(
            Event.objects.annotate(truncated_hour=TruncHour("start_time")).values_list(
                "truncated_hour", flat=True
            )
        )
        self.assertEqual(results, [datetime(2026, 11, 10, 12, 0)])
        execute_request = self.assert_single_execute_sql_request()
        self.assertEqual(execute_request.sql, sql)
        self.assertEqual(dict(execute_request.params), {"a0": "UTC"})
        self.assertEqual(execute_request.param_types["a0"].code, TypeCode.STRING)

    @override_settings(USE_TZ=False)
    def test_extract_and_trunc_use_tz_false_with_explicit_timezone(self):
        # Under USE_TZ=False, Django ORM's get_tzname() returns None even if tzinfo
        # is specified on the expression. Our backend then defaults the timezone parameter to 'UTC'.
        fixed_offset_timezone = timezone.get_fixed_timezone(-300)
        sql_extract = (
            "SELECT EXTRACT(hour FROM `tests_event`.`start_time` AT TIME ZONE @a0) "
            "AS `extracted_hour` FROM `tests_event`"
        )
        add_single_result(sql_extract, "extracted_hour", TypeCode.INT64, [("12",)])
        results_extract = list(
            Event.objects.annotate(
                extracted_hour=ExtractHour("start_time", tzinfo=fixed_offset_timezone)
            ).values_list("extracted_hour", flat=True)
        )
        self.assertEqual(results_extract, [12])
        execute_request_extract = self.assert_single_execute_sql_request(0)
        self.assertEqual(execute_request_extract.sql, sql_extract)
        self.assertEqual(dict(execute_request_extract.params), {"a0": "UTC"})
        self.assertEqual(
            execute_request_extract.param_types["a0"].code, TypeCode.STRING
        )

        sql_trunc = (
            "SELECT TIMESTAMP_TRUNC(`tests_event`.`start_time`, hour, @a0) "
            "AS `truncated_hour` FROM `tests_event`"
        )
        add_single_result(
            sql_trunc, "truncated_hour", TypeCode.TIMESTAMP, [("2026-11-10T12:00:00Z",)]
        )
        results_trunc = list(
            Event.objects.annotate(
                truncated_hour=TruncHour("start_time", tzinfo=fixed_offset_timezone)
            ).values_list("truncated_hour", flat=True)
        )
        self.assertEqual(results_trunc, [datetime(2026, 11, 10, 12, 0)])
        execute_request_trunc = self.assert_single_execute_sql_request(1)
        self.assertEqual(execute_request_trunc.sql, sql_trunc)
        self.assertEqual(dict(execute_request_trunc.params), {"a0": "UTC"})
        self.assertEqual(execute_request_trunc.param_types["a0"].code, TypeCode.STRING)
