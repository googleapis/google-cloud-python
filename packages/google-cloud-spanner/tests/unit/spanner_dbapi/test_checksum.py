# Copyright 2020 Google LLC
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

import datetime
import re
import unittest
from decimal import Decimal
from unittest import mock
from uuid import UUID

import grpc
from google.api_core import datetime_helpers as api_core_datetime_helpers
from google.api_core.exceptions import (
    Aborted,
    AlreadyExists,
    DeadlineExceeded,
    GoogleAPICallError,
    InternalServerError,
    InvalidArgument,
    OutOfRange,
    Unknown,
    from_grpc_error,
)
from proto import datetime_helpers as proto_datetime_helpers

from google.cloud.spanner_dbapi.checksum import (
    RETRY_ABORTED_ERROR,
    ChecksumIterator,
    ResultsChecksum,
    _compare_checksums,
    _errors_equal_for_retry,
)
from google.cloud.spanner_dbapi.exceptions import (
    IntegrityError,
    InterfaceError,
    OperationalError,
    RetryAborted,
)
from google.cloud.spanner_v1.data_types import Interval, JsonObject
from google.cloud.spanner_v1.exceptions import wrap_with_request_id


class Test_compare_checksums(unittest.TestCase):
    def test_equal(self):
        original = ResultsChecksum()
        original.consume_result(5)

        retried = ResultsChecksum()
        retried.consume_result(5)

        self.assertIsNone(_compare_checksums(original, retried))

    def test_less_results(self):
        original = ResultsChecksum()
        original.consume_result(5)

        retried = ResultsChecksum()

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            _compare_checksums(original, retried)

    def test_more_results(self):
        original = ResultsChecksum()
        original.consume_result(5)

        retried = ResultsChecksum()
        retried.consume_result(5)
        retried.consume_result(2)

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            _compare_checksums(original, retried)

    def test_mismatch(self):
        original = ResultsChecksum()
        original.consume_result(5)

        retried = ResultsChecksum()
        retried.consume_result(2)

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            _compare_checksums(original, retried)


def _checksum_for(*results):
    checksum = ResultsChecksum()
    for result in results:
        checksum.consume_result(result)
    return checksum


class _ApiCoreDatetimeSubclass(api_core_datetime_helpers.DatetimeWithNanoseconds):
    pass


class _ProtoDatetimeSubclass(proto_datetime_helpers.DatetimeWithNanoseconds):
    pass


_DATETIME_WITH_NANOSECONDS_CLASSES = (
    ("api_core", api_core_datetime_helpers.DatetimeWithNanoseconds),
    ("proto", proto_datetime_helpers.DatetimeWithNanoseconds),
)


def _make_timestamp(datetime_class, **overrides):
    defaults = {
        "year": 2025,
        "month": 6,
        "day": 15,
        "hour": 10,
        "minute": 20,
        "second": 30,
        "nanosecond": 123456789,
        "tzinfo": datetime.timezone.utc,
    }
    defaults.update(overrides)
    return datetime_class(**defaults)


class TestResultsChecksum(unittest.TestCase):
    def test_equality_with_non_checksum_returns_false(self):
        checksum = _checksum_for(1)
        for other in (None, 1, "checksum"):
            with self.subTest(other=other):
                self.assertIs(checksum.__eq__(other), NotImplemented)
                self.assertNotEqual(checksum, other)

    def test_datetime_with_nanoseconds_utc_sub_microsecond_differences(self):
        for implementation, datetime_class in _DATETIME_WITH_NANOSECONDS_CLASSES:
            with self.subTest(implementation=implementation):
                first = _make_timestamp(datetime_class)
                same = _make_timestamp(datetime_class)
                plus_one_nanosecond = _make_timestamp(
                    datetime_class, nanosecond=123456790
                )

                self.assertEqual(_checksum_for([first]), _checksum_for([same]))
                self.assertNotEqual(
                    _checksum_for([first]), _checksum_for([plus_one_nanosecond])
                )

    def test_datetime_with_nanoseconds_nanosecond_modulo_boundaries(self):
        edge_values = (0, 1, 100, 256, 500, 501, 999, 1000, 999_999_999)
        for implementation, datetime_class in _DATETIME_WITH_NANOSECONDS_CLASSES:
            with self.subTest(implementation=implementation):
                edge_digests = {
                    _checksum_for(
                        [_make_timestamp(datetime_class, nanosecond=nanosecond)]
                    ).checksum.digest()
                    for nanosecond in edge_values
                }
                self.assertEqual(len(edge_digests), len(edge_values))

    def test_nested_datetime_with_nanoseconds_sub_microsecond_differences(self):
        for implementation, datetime_class in _DATETIME_WITH_NANOSECONDS_CLASSES:
            with self.subTest(implementation=implementation):
                first = _make_timestamp(datetime_class)
                same = _make_timestamp(datetime_class)
                plus_one_nanosecond = _make_timestamp(
                    datetime_class, nanosecond=123456790
                )

                self.assertEqual(_checksum_for([[first]]), _checksum_for([[same]]))
                self.assertNotEqual(
                    _checksum_for([[first]]), _checksum_for([[plus_one_nanosecond]])
                )
                self.assertEqual(
                    _checksum_for([{"nested": [first]}]),
                    _checksum_for([{"nested": [same]}]),
                )
                self.assertNotEqual(
                    _checksum_for([{"nested": [first]}]),
                    _checksum_for([{"nested": [plus_one_nanosecond]}]),
                )

    def test_datetime_with_nanoseconds_non_utc_sub_microsecond_differences(self):
        plus_two_hours = datetime.timezone(datetime.timedelta(hours=2))
        for implementation, datetime_class in _DATETIME_WITH_NANOSECONDS_CLASSES:
            for timezone_label, timezone in (
                ("naive", None),
                ("offset", plus_two_hours),
            ):
                with self.subTest(
                    implementation=implementation, timezone=timezone_label
                ):
                    first = _make_timestamp(
                        datetime_class, nanosecond=123456789, tzinfo=timezone
                    )
                    second = _make_timestamp(
                        datetime_class, nanosecond=123456790, tzinfo=timezone
                    )
                    self.assertNotEqual(_checksum_for([first]), _checksum_for([second]))

    def test_datetime_with_nanoseconds_microsecond_equivalent_to_nanosecond(self):
        for implementation, datetime_class in _DATETIME_WITH_NANOSECONDS_CLASSES:
            with self.subTest(implementation=implementation):
                microsecond_only = datetime_class(
                    2025, 6, 15, 10, 20, 30, microsecond=5, tzinfo=datetime.timezone.utc
                )
                microsecond_other = datetime_class(
                    2025, 6, 15, 10, 20, 30, microsecond=6, tzinfo=datetime.timezone.utc
                )
                nanosecond_equivalent = _make_timestamp(datetime_class, nanosecond=5000)

                self.assertNotEqual(
                    _checksum_for([microsecond_only]),
                    _checksum_for([microsecond_other]),
                )
                self.assertEqual(
                    _checksum_for([microsecond_only]),
                    _checksum_for([nanosecond_equivalent]),
                )

    def test_datetime_with_nanoseconds_distinct_from_plain_datetime(self):
        for implementation, datetime_class in _DATETIME_WITH_NANOSECONDS_CLASSES:
            with self.subTest(implementation=implementation):
                nanosecond_value = datetime_class(
                    2025, 6, 15, 10, 20, 30, microsecond=5, tzinfo=datetime.timezone.utc
                )
                plain_datetime = datetime.datetime(
                    2025, 6, 15, 10, 20, 30, microsecond=5, tzinfo=datetime.timezone.utc
                )
                self.assertNotEqual(
                    _checksum_for([nanosecond_value]),
                    _checksum_for([plain_datetime]),
                )

    def test_datetime_with_nanoseconds_single_field_differences(self):
        field_overrides = (
            ("year", {"year": 2026}),
            ("month", {"month": 7}),
            ("day", {"day": 16}),
            ("hour", {"hour": 11}),
            ("minute", {"minute": 21}),
            ("second", {"second": 31}),
            ("nanosecond", {"nanosecond": 123456790}),
            ("fold", {"fold": 1}),
        )
        for implementation, datetime_class in _DATETIME_WITH_NANOSECONDS_CLASSES:
            baseline = _checksum_for([_make_timestamp(datetime_class)])
            for field_name, overrides in field_overrides:
                with self.subTest(implementation=implementation, field=field_name):
                    variant = _make_timestamp(datetime_class, **overrides)
                    self.assertNotEqual(baseline, _checksum_for([variant]))

    def test_datetime_with_nanoseconds_subclasses_preserve_nanoseconds_and_type(self):
        for implementation, base_class, subclass in (
            (
                "api_core",
                api_core_datetime_helpers.DatetimeWithNanoseconds,
                _ApiCoreDatetimeSubclass,
            ),
            (
                "proto",
                proto_datetime_helpers.DatetimeWithNanoseconds,
                _ProtoDatetimeSubclass,
            ),
        ):
            with self.subTest(implementation=implementation):
                base_value = _make_timestamp(base_class, nanosecond=1)
                subclass_first = _make_timestamp(subclass, nanosecond=1)
                subclass_second = _make_timestamp(subclass, nanosecond=2)
                self.assertNotEqual(
                    _checksum_for([subclass_first]),
                    _checksum_for([subclass_second]),
                )
                self.assertNotEqual(
                    _checksum_for([subclass_first]),
                    _checksum_for([base_value]),
                )

    def test_datetime_with_nanoseconds_api_core_and_proto_distinguished(self):
        api_core_timestamp = _make_timestamp(
            api_core_datetime_helpers.DatetimeWithNanoseconds
        )
        proto_timestamp = _make_timestamp(
            proto_datetime_helpers.DatetimeWithNanoseconds
        )
        self.assertNotEqual(
            _checksum_for([api_core_timestamp]), _checksum_for([proto_timestamp])
        )

    def test_datetime_with_nanoseconds_timezones_distinguished(self):
        for implementation, datetime_class in _DATETIME_WITH_NANOSECONDS_CLASSES:
            with self.subTest(implementation=implementation):
                # Distinct object with offset 0 (equal under ==, not under `is`),
                # guarding the tzinfo is _UTC optimization branch.
                utc_distinct_timezone = datetime.timezone(
                    datetime.timedelta(0), "UTC+0"
                )
                self.assertIsNot(utc_distinct_timezone, datetime.timezone.utc)

                distinct_samples = [
                    _make_timestamp(datetime_class, tzinfo=None),
                    _make_timestamp(datetime_class, tzinfo=datetime.timezone.utc),
                    _make_timestamp(datetime_class, tzinfo=utc_distinct_timezone),
                    _make_timestamp(
                        datetime_class,
                        tzinfo=datetime.timezone(datetime.timedelta(hours=2)),
                    ),
                ]
                digests = {
                    _checksum_for(sample).checksum.digest()
                    for sample in distinct_samples
                }
                self.assertEqual(len(digests), len(distinct_samples))

    def test_copyreg_registered_types_still_supported(self):
        self.assertEqual(
            _checksum_for(re.compile("abc")),
            _checksum_for(re.compile("abc")),
        )
        self.assertNotEqual(
            _checksum_for(re.compile("abc")),
            _checksum_for(re.compile("def")),
        )

    def test_shared_object_references_hash_identically_to_equal_distinct_objects(self):
        first = "repeated value " * 4
        second = "".join(["repeated value "] * 4)
        self.assertIsNot(first, second)
        self.assertEqual(_checksum_for([first, first]), _checksum_for([first, second]))

    def test_large_bytes_multi_chunk_parity_and_differences(self):
        large_bytes = b"x" * (128 * 1024)
        large_bytes_copy = bytes(bytearray(large_bytes))
        self.assertIsNot(large_bytes, large_bytes_copy)

        large_bytes_different_head = b"y" + (b"x" * (128 * 1024 - 1))
        large_bytes_different_tail = (b"x" * (128 * 1024 - 1)) + b"y"
        self.assertEqual(
            _checksum_for([large_bytes]), _checksum_for([large_bytes_copy])
        )
        self.assertNotEqual(
            _checksum_for([large_bytes]), _checksum_for([large_bytes_different_head])
        )
        self.assertNotEqual(
            _checksum_for([large_bytes]), _checksum_for([large_bytes_different_tail])
        )


class TestErrorsEqualForRetry(unittest.TestCase):
    def test_none_inputs(self):
        err = ValueError("boom")
        self.assertFalse(_errors_equal_for_retry(None, None))
        self.assertFalse(_errors_equal_for_retry(err, None))
        self.assertFalse(_errors_equal_for_retry(None, err))

    def test_same_instance(self):
        err = ValueError("boom")
        self.assertTrue(_errors_equal_for_retry(err, err))

    def test_same_grpc_status_code_matching_and_different_messages(self):
        self.assertTrue(
            _errors_equal_for_retry(
                InternalServerError("same"),
                InternalServerError("same"),
            )
        )
        self.assertTrue(
            _errors_equal_for_retry(
                DeadlineExceeded("timeout"),
                DeadlineExceeded("timeout"),
            )
        )
        self.assertFalse(
            _errors_equal_for_retry(
                InternalServerError("req-1"),
                InternalServerError("req-2"),
            )
        )
        self.assertFalse(
            _errors_equal_for_retry(
                InvalidArgument("bad 1"),
                InvalidArgument("bad 2"),
            )
        )
        self.assertFalse(
            _errors_equal_for_retry(
                DeadlineExceeded("timeout 1"),
                DeadlineExceeded("timeout 2"),
            )
        )

    def test_different_grpc_status_codes(self):
        self.assertFalse(
            _errors_equal_for_retry(
                InvalidArgument("same"),
                InternalServerError("same"),
            )
        )

    def test_wrapped_dbapi_cause_grpc_status_code(self):
        first_cause = InternalServerError("same cause message")
        first_error = OperationalError(["detail-1"])
        first_error.__cause__ = first_cause

        second_cause = InternalServerError("same cause message")
        second_error = OperationalError(["detail-2"])
        second_error.__cause__ = second_cause

        self.assertTrue(_errors_equal_for_retry(first_error, second_error))

        different_cause = InternalServerError("different cause message")
        different_error = OperationalError(["detail-1"])
        different_error.__cause__ = different_cause
        self.assertFalse(_errors_equal_for_retry(first_error, different_error))

        third_cause = AlreadyExists("dup")
        third_error = IntegrityError([])
        third_error.__cause__ = third_cause

        fourth_cause = OutOfRange("oob")
        fourth_error = IntegrityError([])
        fourth_error.__cause__ = fourth_cause

        self.assertFalse(_errors_equal_for_retry(third_error, fourth_error))

        error_without_cause = IntegrityError([])
        self.assertFalse(_errors_equal_for_retry(third_error, error_without_cause))
        self.assertFalse(_errors_equal_for_retry(error_without_cause, fourth_error))

    def test_unknown_ok_and_rpc_details_matching(self):
        self.assertFalse(
            _errors_equal_for_retry(
                Unknown("err-1"),
                Unknown("err-2"),
            )
        )
        self.assertTrue(
            _errors_equal_for_retry(
                Unknown("same"),
                Unknown("same"),
            )
        )

        class FakeRpcError(Exception):
            def __init__(self, message, status_code):
                super().__init__(message)
                self._status_code = status_code

            def code(self):
                return self._status_code

        class FakeRpcErrorWithDetails(FakeRpcError):
            def __init__(self, message, status_code, details_text):
                super().__init__(message, status_code)
                self._details_text = details_text

            def details(self):
                return self._details_text

        self.assertFalse(
            _errors_equal_for_retry(
                FakeRpcError("ok-1", grpc.StatusCode.OK),
                FakeRpcError("ok-2", grpc.StatusCode.OK),
            )
        )
        self.assertFalse(
            _errors_equal_for_retry(
                FakeRpcErrorWithDetails("arg-1", grpc.StatusCode.OK, "same"),
                FakeRpcErrorWithDetails("arg-2", grpc.StatusCode.OK, "same"),
            )
        )
        self.assertTrue(
            _errors_equal_for_retry(
                FakeRpcError("unavail", grpc.StatusCode.UNAVAILABLE),
                FakeRpcError("unavail", grpc.StatusCode.UNAVAILABLE),
            )
        )
        self.assertFalse(
            _errors_equal_for_retry(
                FakeRpcError("unavail-1", grpc.StatusCode.UNAVAILABLE),
                FakeRpcError("unavail-2", grpc.StatusCode.UNAVAILABLE),
            )
        )
        self.assertTrue(
            _errors_equal_for_retry(
                FakeRpcErrorWithDetails(
                    "wrapper-1", grpc.StatusCode.UNAVAILABLE, "same details"
                ),
                FakeRpcErrorWithDetails(
                    "wrapper-2", grpc.StatusCode.UNAVAILABLE, "same details"
                ),
            )
        )
        self.assertFalse(
            _errors_equal_for_retry(
                FakeRpcErrorWithDetails(
                    "same", grpc.StatusCode.UNAVAILABLE, "details-1"
                ),
                FakeRpcErrorWithDetails(
                    "same", grpc.StatusCode.UNAVAILABLE, "details-2"
                ),
            )
        )

    def test_non_grpc_exceptions_fallback_to_type_and_args(self):
        self.assertTrue(
            _errors_equal_for_retry(
                GoogleAPICallError("same"),
                GoogleAPICallError("same"),
            )
        )
        self.assertFalse(
            _errors_equal_for_retry(
                GoogleAPICallError("one"),
                GoogleAPICallError("two"),
            )
        )
        self.assertTrue(_errors_equal_for_retry(ValueError("a"), ValueError("a")))
        self.assertFalse(_errors_equal_for_retry(ValueError("a"), ValueError("b")))
        self.assertFalse(_errors_equal_for_retry(ValueError("a"), TypeError("a")))

    def test_google_api_call_error_response_code_and_non_status_code(self):
        class FakeResponse:
            def __init__(self, status_code):
                self._status_code = status_code

            def code(self):
                return self._status_code

        class NonStatusCodeError(Exception):
            def code(self):
                return 500

        self.assertTrue(
            _errors_equal_for_retry(
                GoogleAPICallError(
                    "msg", response=FakeResponse(grpc.StatusCode.UNAVAILABLE)
                ),
                GoogleAPICallError(
                    "msg", response=FakeResponse(grpc.StatusCode.UNAVAILABLE)
                ),
            )
        )
        self.assertFalse(
            _errors_equal_for_retry(
                GoogleAPICallError(
                    "msg-1", response=FakeResponse(grpc.StatusCode.UNAVAILABLE)
                ),
                GoogleAPICallError(
                    "msg-2", response=FakeResponse(grpc.StatusCode.UNAVAILABLE)
                ),
            )
        )
        self.assertFalse(
            _errors_equal_for_retry(
                GoogleAPICallError("msg-1", response=FakeResponse(503)),
                GoogleAPICallError("msg-2", response=FakeResponse(503)),
            )
        )
        self.assertFalse(
            _errors_equal_for_retry(
                NonStatusCodeError("err-1"),
                NonStatusCodeError("err-2"),
            )
        )

    def test_from_grpc_error_with_request_id_matches_raw_grpc_status(self):
        class StubRpcError(grpc.RpcError):
            def __init__(self, status_code, details_message):
                super().__init__()
                self._status_code = status_code
                self._details_message = details_message

            def code(self):
                return self._status_code

            def details(self):
                return self._details_message

            def trailing_metadata(self):
                return ()

        error_1 = wrap_with_request_id(
            from_grpc_error(
                StubRpcError(grpc.StatusCode.INVALID_ARGUMENT, "Division by zero")
            ),
            "1.1.1.1.1",
        )
        error_2 = wrap_with_request_id(
            from_grpc_error(
                StubRpcError(grpc.StatusCode.INVALID_ARGUMENT, "Division by zero")
            ),
            "1.1.1.1.2",
        )
        error_diff_msg = wrap_with_request_id(
            from_grpc_error(
                StubRpcError(grpc.StatusCode.INVALID_ARGUMENT, "Out of range")
            ),
            "1.1.1.1.3",
        )

        self.assertTrue(_errors_equal_for_retry(error_1, error_2))
        self.assertFalse(_errors_equal_for_retry(error_1, error_diff_msg))

        wrapped_1 = IntegrityError([])
        wrapped_1.__cause__ = error_1
        wrapped_2 = IntegrityError([])
        wrapped_2.__cause__ = error_2
        self.assertTrue(_errors_equal_for_retry(wrapped_1, wrapped_2))

    def test_grpc_error_none_details_falls_back_to_error_message(self):
        class NoneDetailsRpcError(grpc.RpcError):
            def __init__(self, status_code, details_message, string_repr):
                super().__init__()
                self._status_code = status_code
                self._details_message = details_message
                self._string_repr = string_repr

            def code(self):
                return self._status_code

            def details(self):
                return self._details_message

            def __str__(self):
                return self._string_repr

        first_api_error = InvalidArgument(
            "Division by zero",
            response=NoneDetailsRpcError(
                grpc.StatusCode.INVALID_ARGUMENT, None, "unused"
            ),
        )
        second_api_error = InvalidArgument(
            "Out of range",
            response=NoneDetailsRpcError(
                grpc.StatusCode.INVALID_ARGUMENT, None, "unused"
            ),
        )
        self.assertFalse(_errors_equal_for_retry(first_api_error, second_api_error))
        self.assertTrue(
            _errors_equal_for_retry(
                first_api_error,
                InvalidArgument(
                    "Division by zero",
                    response=NoneDetailsRpcError(
                        grpc.StatusCode.INVALID_ARGUMENT, None, "unused"
                    ),
                ),
            )
        )

        # Empty string details should still be used verbatim rather than replaced
        # with GoogleAPICallError.message.
        self.assertTrue(
            _errors_equal_for_retry(
                InvalidArgument(
                    "ignored-1",
                    response=NoneDetailsRpcError(
                        grpc.StatusCode.INVALID_ARGUMENT, "", "unused"
                    ),
                ),
                InvalidArgument(
                    "ignored-2",
                    response=NoneDetailsRpcError(
                        grpc.StatusCode.INVALID_ARGUMENT, "", "unused"
                    ),
                ),
            )
        )

        first_rpc_error = NoneDetailsRpcError(
            grpc.StatusCode.INVALID_ARGUMENT, None, "rpc detail A"
        )
        second_rpc_error = NoneDetailsRpcError(
            grpc.StatusCode.INVALID_ARGUMENT, None, "rpc detail B"
        )
        self.assertFalse(_errors_equal_for_retry(first_rpc_error, second_rpc_error))
        self.assertTrue(
            _errors_equal_for_retry(
                first_rpc_error,
                NoneDetailsRpcError(
                    grpc.StatusCode.INVALID_ARGUMENT, None, "rpc detail A"
                ),
            )
        )

    def test_cyclic_cause_chain_terminates_cleanly(self):
        first_error = OperationalError(["same"])
        second_error = OperationalError(["cause"])
        first_error.__cause__ = second_error
        second_error.__cause__ = first_error

        matching_first = OperationalError(["same"])
        matching_second = OperationalError(["cause"])
        matching_first.__cause__ = matching_second
        matching_second.__cause__ = matching_first

        different_error = OperationalError(["other"])
        different_error.__cause__ = different_error

        self.assertTrue(_errors_equal_for_retry(first_error, matching_first))
        self.assertFalse(_errors_equal_for_retry(first_error, different_error))


def _iter_with_error(rows, error):
    for row in rows:
        yield row
    raise error


class _CloseableIterator:
    def __init__(self, rows):
        self._iter = iter(rows)
        self.close_count = 0

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._iter)

    def close(self):
        self.close_count += 1


class _CloseableErrorIterator(_CloseableIterator):
    def __init__(self, rows, error):
        super().__init__(rows)
        self._error = error

    def __next__(self):
        try:
            return super().__next__()
        except StopIteration:
            raise self._error


def _traceback_depth(exc):
    depth = 0
    traceback = exc.__traceback__
    while traceback is not None:
        depth += 1
        traceback = traceback.tb_next
    return depth


class TestChecksumIterator(unittest.TestCase):
    def test_none_iterator_raises(self):
        with self.assertRaisesRegex(ValueError, "iterator must not be None"):
            ChecksumIterator(None)

    def test_iterate_all_rows_and_eof_sticky(self):
        rows = [(1, "a"), (2, "b")]
        checksum_iterator = ChecksumIterator(iter(rows))
        self.assertIs(iter(checksum_iterator), checksum_iterator)

        consumed = list(checksum_iterator)
        self.assertEqual(consumed, rows)
        self.assertEqual(checksum_iterator.next_count, 3)
        self.assertTrue(checksum_iterator.eof_reached)
        self.assertIsNone(checksum_iterator.error)
        self.assertIsNone(checksum_iterator.error_index)

        # Calling next() again after EOF must not advance next_count.
        with self.assertRaises(StopIteration):
            next(checksum_iterator)
        self.assertEqual(checksum_iterator.next_count, 3)

    def test_non_aborted_error_recorded_and_sticky(self):
        rows = [(1,), (2,)]
        original_error = InternalServerError("mid-stream boom")
        checksum_iterator = ChecksumIterator(_iter_with_error(rows, original_error))

        self.assertEqual(next(checksum_iterator), (1,))
        self.assertEqual(next(checksum_iterator), (2,))
        with self.assertRaisesRegex(InternalServerError, "mid-stream boom"):
            next(checksum_iterator)

        self.assertEqual(checksum_iterator.next_count, 3)
        self.assertIs(checksum_iterator.error, original_error)
        self.assertEqual(checksum_iterator.error_index, 2)
        self.assertFalse(checksum_iterator.eof_reached)
        self.assertEqual(len(checksum_iterator.checksum), 2)

        # Subsequent next() calls re-raise the same error without advancing next_count.
        with self.assertRaisesRegex(InternalServerError, "mid-stream boom"):
            next(checksum_iterator)
        self.assertEqual(checksum_iterator.next_count, 3)

    def test_aborted_without_callback_does_not_mutate_state(self):
        checksum_iterator = ChecksumIterator(_iter_with_error([(1,)], Aborted("abort")))

        self.assertEqual(next(checksum_iterator), (1,))
        with self.assertRaisesRegex(Aborted, "abort"):
            next(checksum_iterator)

        self.assertEqual(checksum_iterator.next_count, 1)
        self.assertIsNone(checksum_iterator.error)
        self.assertIsNone(checksum_iterator.error_index)
        self.assertFalse(checksum_iterator.eof_reached)

    def test_aborted_with_retry_callback_resumes(self):
        retry_callback = mock.Mock()
        aborted_error = Aborted("abort")

        def on_retry(exception):
            self.assertIs(exception, aborted_error)
            checksum_iterator.retry(iter([(1,), (2,), (3,)]))

        retry_callback.side_effect = on_retry
        checksum_iterator = ChecksumIterator(
            _iter_with_error([(1,)], aborted_error),
            retry_callback=retry_callback,
        )

        self.assertEqual(list(checksum_iterator), [(1,), (2,), (3,)])
        retry_callback.assert_called_once_with(aborted_error)
        self.assertEqual(checksum_iterator.next_count, 4)
        self.assertTrue(checksum_iterator.eof_reached)

    def test_detach_retry_disables_retry_callback(self):
        retry_callback = mock.Mock()
        aborted_error = Aborted("stale abort")
        underlying = _CloseableErrorIterator([(1,)], aborted_error)
        checksum_iterator = ChecksumIterator(
            underlying,
            retry_callback=retry_callback,
        )

        self.assertEqual(next(checksum_iterator), (1,))
        checksum_iterator.detach_retry()

        with self.assertRaises(Aborted) as raised:
            next(checksum_iterator)

        self.assertIs(raised.exception, aborted_error)
        self.assertEqual(underlying.close_count, 1)
        retry_callback.assert_not_called()
        self.assertEqual(checksum_iterator.next_count, 1)
        self.assertIsNone(checksum_iterator.error)

    def test_aborted_reraises_when_retry_callback_does_not_swap_iterator(self):
        retry_callback = mock.Mock()
        aborted_error = Aborted("unswapped abort")
        underlying = _CloseableErrorIterator([(1,)], aborted_error)
        checksum_iterator = ChecksumIterator(
            underlying,
            retry_callback=retry_callback,
        )

        self.assertEqual(next(checksum_iterator), (1,))
        with self.assertRaises(Aborted) as raised:
            next(checksum_iterator)

        self.assertIs(raised.exception, aborted_error)
        self.assertEqual(underlying.close_count, 1)
        self.assertIsNone(checksum_iterator._retry_callback)
        retry_callback.assert_called_once_with(aborted_error)
        self.assertEqual(checksum_iterator.next_count, 1)
        self.assertIsNone(checksum_iterator.error)

    def test_aborted_with_failing_retry_callback_propagates_retry_aborted(self):
        retry_callback = mock.Mock(side_effect=RetryAborted(RETRY_ABORTED_ERROR))
        underlying = _CloseableErrorIterator([(1,)], Aborted("abort"))
        checksum_iterator = ChecksumIterator(
            underlying,
            retry_callback=retry_callback,
        )

        self.assertEqual(next(checksum_iterator), (1,))
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            next(checksum_iterator)

        self.assertEqual(underlying.close_count, 1)
        self.assertIsNone(checksum_iterator._retry_callback)
        self.assertEqual(retry_callback.call_count, 1)
        self.assertEqual(checksum_iterator.next_count, 1)
        self.assertIsNone(checksum_iterator.error)

    def test_aborted_when_retry_callback_closes_and_raises_does_not_double_close(self):
        underlying = _CloseableErrorIterator([(1,)], Aborted("abort"))

        def close_and_raise(_aborted_exception):
            checksum_iterator.close()
            raise RetryAborted(RETRY_ABORTED_ERROR)

        checksum_iterator = ChecksumIterator(
            underlying,
            retry_callback=close_and_raise,
        )

        self.assertEqual(next(checksum_iterator), (1,))
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            next(checksum_iterator)

        self.assertEqual(underlying.close_count, 1)
        self.assertIsNone(checksum_iterator._retry_callback)

    def test_eof_clears_retry_callback(self):
        checksum_iterator = ChecksumIterator(iter([(1,)]), retry_callback=mock.Mock())

        self.assertEqual(next(checksum_iterator), (1,))
        with self.assertRaises(StopIteration):
            next(checksum_iterator)

        self.assertIsNone(checksum_iterator._retry_callback)

    def test_non_aborted_error_closes_iterator_and_clears_callback(self):
        underlying = _CloseableErrorIterator(
            [(1,)], InternalServerError("mid-stream failure")
        )
        checksum_iterator = ChecksumIterator(underlying, retry_callback=mock.Mock())

        self.assertEqual(next(checksum_iterator), (1,))
        with self.assertRaisesRegex(InternalServerError, "mid-stream failure"):
            next(checksum_iterator)

        self.assertEqual(underlying.close_count, 1)
        self.assertIsNone(checksum_iterator._retry_callback)

    def test_retry_zero_consumed(self):
        old_iterator = iter([(1,), (2,)])
        new_iterator = iter([(1,), (2,), (3,)])
        checksum_iterator = ChecksumIterator(old_iterator)

        checksum_iterator.retry(new_iterator)

        self.assertIs(checksum_iterator.iterator, new_iterator)
        self.assertEqual(list(checksum_iterator), [(1,), (2,), (3,)])

    def test_retry_none_new_iterator_raises(self):
        checksum_iterator = ChecksumIterator(iter([(1,)]))
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(None)

    def test_retry_partial_consumption_success(self):
        old_gen = (row for row in [(1,), (2,), (3,)])
        new_gen = (row for row in [(1,), (2,), (3,), (4,)])
        checksum_iterator = ChecksumIterator(old_gen)

        self.assertEqual(next(checksum_iterator), (1,))
        self.assertEqual(next(checksum_iterator), (2,))

        checksum_iterator.retry(new_gen)

        self.assertIs(checksum_iterator.iterator, new_gen)
        # Old generator was closed upon swap.
        self.assertIsNone(old_gen.gi_frame)
        self.assertEqual(list(checksum_iterator), [(3,), (4,)])

    def test_retry_partial_consumption_checksum_mismatch_keeps_old_iterator(self):
        old_iterator = iter([(1,), (2,)])
        new_gen = (row for row in [(1,), (99,)])
        checksum_iterator = ChecksumIterator(old_iterator)

        self.assertEqual(next(checksum_iterator), (1,))
        self.assertEqual(next(checksum_iterator), (2,))

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(new_gen)

        self.assertIs(checksum_iterator.iterator, old_iterator)
        self.assertIsNone(new_gen.gi_frame)

    def test_retry_partial_consumption_unexpected_eof(self):
        checksum_iterator = ChecksumIterator(iter([(1,), (2,), (3,)]))
        self.assertEqual(next(checksum_iterator), (1,))
        self.assertEqual(next(checksum_iterator), (2,))

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(iter([(1,)]))

    def test_retry_partial_consumption_unexpected_error(self):
        checksum_iterator = ChecksumIterator(iter([(1,), (2,)]))
        self.assertEqual(next(checksum_iterator), (1,))
        self.assertEqual(next(checksum_iterator), (2,))

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(_iter_with_error([(1,)], ValueError("unexpected")))

    def test_retry_partial_consumption_aborted_propagates(self):
        old_iterator = iter([(1,), (2,)])
        checksum_iterator = ChecksumIterator(old_iterator)
        self.assertEqual(next(checksum_iterator), (1,))

        with self.assertRaisesRegex(Aborted, "retry aborted"):
            checksum_iterator.retry(_iter_with_error([], Aborted("retry aborted")))

        self.assertIs(checksum_iterator.iterator, old_iterator)

    def test_retry_eof_verification(self):
        original_iterator = iter([(1,), (2,)])
        checksum_iterator = ChecksumIterator(original_iterator)
        self.assertEqual(list(checksum_iterator), [(1,), (2,)])

        # Exact match succeeds and closes the unneeded replacement iterator.
        new_iterator = _CloseableIterator([(1,), (2,)])
        checksum_iterator.retry(new_iterator)
        self.assertIs(checksum_iterator.iterator, original_iterator)
        self.assertEqual(new_iterator.close_count, 1)

        # Concurrent insert past EOF fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(iter([(1,), (2,), (3,)]))

        # Concurrent delete (earlier EOF) fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(iter([(1,)]))

        # Concurrent modification with same row count fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(iter([(1,), (99,)]))

    def test_retry_empty_result_set_eof_detects_concurrent_insert(self):
        checksum_iterator = ChecksumIterator(iter([]))
        self.assertEqual(list(checksum_iterator), [])
        self.assertTrue(checksum_iterator.eof_reached)
        self.assertEqual(checksum_iterator.next_count, 1)

        # Still empty succeeds.
        checksum_iterator.retry(iter([]))

        # Newly inserted row fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(iter([(1,)]))

    def test_retry_mid_stream_error_matching(self):
        original_iterator = _iter_with_error(
            [(1,), (2,)], InternalServerError("mid-stream err")
        )
        checksum_iterator = ChecksumIterator(original_iterator)
        self.assertEqual(next(checksum_iterator), (1,))
        self.assertEqual(next(checksum_iterator), (2,))
        with self.assertRaisesRegex(InternalServerError, "mid-stream err"):
            next(checksum_iterator)

        # Same prefix and matching gRPC status code + message at error_index
        # succeeds and closes the unneeded replacement iterator.
        new_iterator = _CloseableErrorIterator(
            [(1,), (2,)], InternalServerError("mid-stream err")
        )
        checksum_iterator.retry(new_iterator)
        self.assertIs(checksum_iterator.iterator, original_iterator)
        self.assertEqual(new_iterator.close_count, 1)

        # Different prefix row fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(
                _iter_with_error([(1,), (99,)], InternalServerError("mid-stream err"))
            )

        # Replay succeeds past error_index fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(iter([(1,), (2,), (3,)]))

        # Replay reaches EOF at error_index fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(iter([(1,), (2,)]))

        # Replay raises same status code with different message fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(
                _iter_with_error([(1,), (2,)], InternalServerError("different msg"))
            )

        # Replay raises different error code at error_index fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(
                _iter_with_error([(1,), (2,)], InvalidArgument("mid-stream err"))
            )

        # Replay raises same error at earlier index fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(
                _iter_with_error([(1,)], InternalServerError("mid-stream err"))
            )

    def test_retry_error_on_first_row(self):
        checksum_iterator = ChecksumIterator(
            _iter_with_error([], InvalidArgument("bad arg"))
        )
        with self.assertRaisesRegex(InvalidArgument, "bad arg"):
            next(checksum_iterator)

        checksum_iterator.retry(_iter_with_error([], InvalidArgument("bad arg")))

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(_iter_with_error([], InvalidArgument("other arg")))

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(iter([(1,)]))

    def test_retry_terminal_state_aborted_propagates(self):
        eof_iterator = ChecksumIterator(iter([(1,)]))
        self.assertEqual(list(eof_iterator), [(1,)])

        with self.assertRaisesRegex(Aborted, "abort at eof"):
            eof_iterator.retry(_iter_with_error([(1,)], Aborted("abort at eof")))

        error_iterator = ChecksumIterator(
            _iter_with_error([(1,)], InternalServerError("req-1"))
        )
        self.assertEqual(next(error_iterator), (1,))
        with self.assertRaisesRegex(InternalServerError, "req-1"):
            next(error_iterator)

        with self.assertRaisesRegex(Aborted, "abort at err"):
            error_iterator.retry(_iter_with_error([(1,)], Aborted("abort at err")))

    def test_close_marks_closed_and_closes_closeable_iterator(self):
        underlying = _CloseableIterator([(1,), (2,)])
        checksum_iterator = ChecksumIterator(underlying)
        self.assertFalse(checksum_iterator.is_closed)
        self.assertEqual(next(checksum_iterator), (1,))

        checksum_iterator.close()
        checksum_iterator.close()  # Idempotent.

        self.assertTrue(checksum_iterator.is_closed)
        self.assertEqual(underlying.close_count, 1)
        with self.assertRaisesRegex(
            InterfaceError, "ChecksumIterator is already closed."
        ):
            next(checksum_iterator)

    def test_retry_when_closed_verifies_and_closes_new_iterator(self):
        original = _CloseableIterator([(1,), (2,)])
        checksum_iterator = ChecksumIterator(original)
        self.assertEqual(next(checksum_iterator), (1,))
        checksum_iterator.close()

        replacement = _CloseableIterator([(1,), (2,)])
        checksum_iterator.retry(replacement)

        self.assertTrue(checksum_iterator.is_closed)
        self.assertIs(checksum_iterator.iterator, original)
        self.assertEqual(replacement.close_count, 1)

        mismatched = _CloseableIterator([(99,), (2,)])
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(mismatched)
        self.assertEqual(mismatched.close_count, 1)

    def test_close_iterator_exception_logged_and_does_not_mask_retry_error(self):
        class FailingCloseIterator:
            def __init__(self, rows):
                self._iter = iter(rows)

            def __iter__(self):
                return self

            def __next__(self):
                return next(self._iter)

            def close(self):
                raise RuntimeError("close failure")

        checksum_iterator = ChecksumIterator(FailingCloseIterator([(1,)]))
        self.assertEqual(next(checksum_iterator), (1,))

        with self.assertLogs(
            "google.cloud.spanner_dbapi.utils", level="WARNING"
        ) as captured_logs:
            with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                checksum_iterator.retry(FailingCloseIterator([(99,)]))

        self.assertIn(
            "Failed to close iterator: close failure", captured_logs.output[0]
        )

        with self.assertLogs(
            "google.cloud.spanner_dbapi.utils", level="WARNING"
        ) as close_logs:
            checksum_iterator.close()

        self.assertIn("Failed to close iterator: close failure", close_logs.output[0])

    def test_next_raises_if_closed_during_retry_callback(self):
        def close_during_retry(_aborted_exception):
            checksum_iterator.close()

        checksum_iterator = ChecksumIterator(
            _iter_with_error([(1,)], Aborted("abort")),
            retry_callback=close_during_retry,
        )

        self.assertEqual(next(checksum_iterator), (1,))
        with self.assertRaisesRegex(
            InterfaceError, "ChecksumIterator is already closed."
        ):
            next(checksum_iterator)

    def test_close_after_eof_and_after_error_raises_interface_error_on_next(self):
        eof_iterator = ChecksumIterator(iter([(1,)]))
        self.assertEqual(next(eof_iterator), (1,))
        with self.assertRaises(StopIteration):
            next(eof_iterator)
        eof_iterator.close()
        with self.assertRaisesRegex(
            InterfaceError, "ChecksumIterator is already closed."
        ):
            next(eof_iterator)

        error_iterator = ChecksumIterator(
            _iter_with_error([(1,)], InternalServerError("mid-stream boom"))
        )
        self.assertEqual(next(error_iterator), (1,))
        with self.assertRaisesRegex(InternalServerError, "mid-stream boom"):
            next(error_iterator)
        error_iterator.close()
        with self.assertRaisesRegex(
            InterfaceError, "ChecksumIterator is already closed."
        ):
            next(error_iterator)

    def test_next_multiple_aborted_retries_during_consumption(self):
        seen_aborts = []

        def retry_callback(aborted_exception):
            seen_aborts.append(aborted_exception.message)
            if len(seen_aborts) == 1:
                checksum_iterator.retry(
                    _iter_with_error([(1,), (2,), (3,)], Aborted("abort-2"))
                )
            else:
                checksum_iterator.retry(iter([(1,), (2,), (3,), (4,)]))

        checksum_iterator = ChecksumIterator(
            _iter_with_error([(1,)], Aborted("abort-1")),
            retry_callback=retry_callback,
        )

        self.assertEqual(list(checksum_iterator), [(1,), (2,), (3,), (4,)])
        self.assertEqual(seen_aborts, ["abort-1", "abort-2"])

    def test_aborted_without_callback_sticks_on_subsequent_next(self):
        aborted_without_callback = Aborted("abort without callback")
        iterator_without_callback = ChecksumIterator(
            _iter_with_error([(1,)], aborted_without_callback)
        )
        self.assertEqual(next(iterator_without_callback), (1,))
        for _ in range(2):
            with self.assertRaises(Aborted) as raised:
                next(iterator_without_callback)
            self.assertIs(raised.exception, aborted_without_callback)
        self.assertFalse(iterator_without_callback.eof_reached)

    def test_aborted_failing_callback_sticks_on_subsequent_next(self):
        retry_aborted = RetryAborted(RETRY_ABORTED_ERROR)
        iterator_with_failing_callback = ChecksumIterator(
            _iter_with_error([(1,)], Aborted("abort")),
            retry_callback=mock.Mock(side_effect=retry_aborted),
        )
        self.assertEqual(next(iterator_with_failing_callback), (1,))
        for _ in range(2):
            with self.assertRaises(RetryAborted) as raised:
                next(iterator_with_failing_callback)
            self.assertIs(raised.exception, retry_aborted)

    def test_aborted_unswapped_callback_sticks_on_subsequent_next(self):
        unswapped_abort = Aborted("unswapped")
        iterator_with_unswapped_callback = ChecksumIterator(
            _iter_with_error([(1,)], unswapped_abort),
            retry_callback=mock.Mock(),
        )
        self.assertEqual(next(iterator_with_unswapped_callback), (1,))
        for _ in range(2):
            with self.assertRaises(Aborted) as raised:
                next(iterator_with_unswapped_callback)
            self.assertIs(raised.exception, unswapped_abort)

    def test_aborted_callback_marking_aborted_and_raising_sticks_marked_error(self):
        retry_aborted = RetryAborted(RETRY_ABORTED_ERROR)
        marked_error = OperationalError("Transaction already aborted")
        marked_iterator = None

        def _mark_and_fail(_aborted):
            marked_iterator.mark_aborted(marked_error)
            raise retry_aborted

        marked_iterator = ChecksumIterator(
            _iter_with_error([(1,)], Aborted("abort")),
            retry_callback=_mark_and_fail,
        )
        self.assertEqual(next(marked_iterator), (1,))
        with self.assertRaises(RetryAborted) as raised:
            next(marked_iterator)
        self.assertIs(raised.exception, retry_aborted)
        with self.assertRaises(OperationalError) as raised:
            next(marked_iterator)
        self.assertIs(raised.exception, marked_error)

    def test_aborted_callback_marking_aborted_without_raising_raises_marked_error(self):
        marked_error = OperationalError("Transaction already aborted")
        silent_mark_iterator = None

        def _mark_without_raising(_aborted):
            silent_mark_iterator.mark_aborted(marked_error)

        silent_mark_iterator = ChecksumIterator(
            _iter_with_error([(1,)], Aborted("abort")),
            retry_callback=_mark_without_raising,
        )
        self.assertEqual(next(silent_mark_iterator), (1,))
        with self.assertRaises(OperationalError) as raised:
            next(silent_mark_iterator)
        self.assertIs(raised.exception, marked_error)

    def test_mark_aborted_closes_iterator_and_blocks_buffered_rows(self):
        terminal_error = OperationalError("Transaction already aborted")
        retry_callback = mock.Mock()
        underlying = _CloseableIterator([(1,), (2,), (3,)])
        buffered_iterator = ChecksumIterator(underlying, retry_callback=retry_callback)

        self.assertEqual(next(buffered_iterator), (1,))
        buffered_iterator.mark_aborted(terminal_error)
        self.assertEqual(underlying.close_count, 1)
        with self.assertRaises(OperationalError) as raised:
            next(buffered_iterator)
        self.assertIs(raised.exception, terminal_error)
        retry_callback.assert_not_called()

    def test_close_after_mark_aborted_raises_interface_error(self):
        terminal_error = OperationalError("Transaction already aborted")
        checksum_iterator = ChecksumIterator(iter([(1,), (2,)]))
        checksum_iterator.mark_aborted(terminal_error)
        checksum_iterator.close()

        with self.assertRaisesRegex(InterfaceError, "already closed"):
            next(checksum_iterator)

    def test_mark_aborted_overrides_eof(self):
        terminal_error = OperationalError("Transaction already aborted")
        eof_iterator = ChecksumIterator(iter([(1,)]))
        self.assertEqual(list(eof_iterator), [(1,)])
        eof_iterator.mark_aborted(terminal_error)

        with self.assertRaises(OperationalError) as raised:
            next(eof_iterator)
        self.assertIs(raised.exception, terminal_error)

    def test_mark_aborted_overrides_recorded_error(self):
        terminal_error = OperationalError("Transaction already aborted")
        error_iterator = ChecksumIterator(
            _iter_with_error([(1,)], InternalServerError("mid-stream boom"))
        )
        self.assertEqual(next(error_iterator), (1,))
        with self.assertRaisesRegex(InternalServerError, "mid-stream boom"):
            next(error_iterator)
        error_iterator.mark_aborted(terminal_error)

        with self.assertRaises(OperationalError) as raised:
            next(error_iterator)
        self.assertIs(raised.exception, terminal_error)

    def test_retry_closes_new_iterator_on_extra_row_past_eof(self):
        eof_checksum = ChecksumIterator(iter([(1,)]))
        self.assertEqual(list(eof_checksum), [(1,)])
        extra_row_iterator = _CloseableIterator([(1,), (2,)])

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            eof_checksum.retry(extra_row_iterator)
        self.assertEqual(extra_row_iterator.close_count, 1)

    def test_retry_closes_new_iterator_on_unexpected_early_eof(self):
        prefix_checksum = ChecksumIterator(iter([(1,), (2,)]))
        self.assertEqual(next(prefix_checksum), (1,))
        self.assertEqual(next(prefix_checksum), (2,))
        short_iterator = _CloseableIterator([(1,)])

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            prefix_checksum.retry(short_iterator)
        self.assertEqual(short_iterator.close_count, 1)

    def test_retry_closes_new_iterator_on_prefix_error(self):
        prefix_checksum = ChecksumIterator(iter([(1,), (2,)]))
        self.assertEqual(next(prefix_checksum), (1,))
        self.assertEqual(next(prefix_checksum), (2,))
        error_during_prefix = _CloseableErrorIterator(
            [(1,)], InternalServerError("replay boom")
        )

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            prefix_checksum.retry(error_during_prefix)
        self.assertEqual(error_during_prefix.close_count, 1)

    def test_retry_closes_new_iterator_on_prefix_aborted(self):
        prefix_checksum = ChecksumIterator(iter([(1,), (2,)]))
        self.assertEqual(next(prefix_checksum), (1,))
        self.assertEqual(next(prefix_checksum), (2,))
        aborted_during_prefix = _CloseableErrorIterator([(1,)], Aborted("prefix abort"))

        with self.assertRaisesRegex(Aborted, "prefix abort"):
            prefix_checksum.retry(aborted_during_prefix)
        self.assertEqual(aborted_during_prefix.close_count, 1)

    def test_retry_closes_new_iterator_on_eof_aborted(self):
        eof_checksum = ChecksumIterator(iter([(1,)]))
        self.assertEqual(list(eof_checksum), [(1,)])
        aborted_at_eof = _CloseableErrorIterator([(1,)], Aborted("eof abort"))

        with self.assertRaisesRegex(Aborted, "eof abort"):
            eof_checksum.retry(aborted_at_eof)
        self.assertEqual(aborted_at_eof.close_count, 1)

    def test_repeated_recorded_error_does_not_grow_traceback(self):
        error_iterator = ChecksumIterator(
            _iter_with_error([(1,)], InternalServerError("mid-stream boom"))
        )
        self.assertEqual(next(error_iterator), (1,))
        depths = []
        for _ in range(5):
            try:
                next(error_iterator)
                self.fail("Expected InternalServerError")
            except InternalServerError as exc:
                depths.append(_traceback_depth(exc))
        # All subsequent re-raises must have the same bounded depth (no growth).
        self.assertGreater(depths[1], 0)
        self.assertEqual(len(set(depths[1:])), 1)
        self.assertLessEqual(depths[-1], depths[0])

    def test_repeated_shared_terminal_error_does_not_grow_traceback(self):
        shared_error = OperationalError("Transaction already aborted")
        iter_a = ChecksumIterator(iter([(1,)]))
        iter_b = ChecksumIterator(iter([(2,)]))
        iter_a.mark_aborted(shared_error)
        iter_b.mark_aborted(shared_error)
        terminal_depths = []
        for iterator in (iter_a, iter_b, iter_a, iter_b, iter_a):
            try:
                next(iterator)
                self.fail("Expected OperationalError")
            except OperationalError as exc:
                terminal_depths.append(_traceback_depth(exc))
        self.assertGreater(terminal_depths[0], 0)
        self.assertEqual(len(set(terminal_depths)), 1)

    def test_spanner_types_checksum_retry_parity(self):
        row_non_null = (
            True,
            42,
            3.14,
            Decimal("12.34"),
            "hello",
            b"bytes-1",
            datetime.date(2025, 1, 2),
            api_core_datetime_helpers.DatetimeWithNanoseconds(
                2025,
                1,
                2,
                3,
                4,
                5,
                nanosecond=123456789,
                tzinfo=datetime.timezone.utc,
            ),
            Interval(months=1, days=2, nanos=3),
            UUID("12345678-1234-5678-1234-567812345678"),
            JsonObject({"color": "red", "count": 1}),
            [True, None, False],
            [1, None, 2],
            ["a", None, "b"],
            [Decimal("1.0"), None, Decimal("2.5")],
            [1, "x"],
        )
        row_different = (
            False,
            99,
            6.28,
            Decimal("56.78"),
            "world",
            b"bytes-2",
            datetime.date(2025, 6, 7),
            api_core_datetime_helpers.DatetimeWithNanoseconds(
                2025,
                1,
                2,
                3,
                4,
                5,
                nanosecond=123456790,
                tzinfo=datetime.timezone.utc,
            ),
            Interval(months=1, days=2, nanos=4),
            UUID("12345678-1234-5678-1234-567812345679"),
            JsonObject({"color": "blue", "count": 2}),
            [False, None, True],
            [3, None, 4],
            ["c", None, "d"],
            [Decimal("3.0"), None, Decimal("4.5")],
            [1, "y"],
        )
        row_all_null = tuple(None for _ in row_non_null)

        checksum_iterator = ChecksumIterator(iter([row_non_null, row_all_null]))
        self.assertEqual(next(checksum_iterator), row_non_null)
        self.assertEqual(next(checksum_iterator), row_all_null)

        # Identical rows succeed.
        checksum_iterator.retry(iter([row_non_null, row_all_null]))

        # Swapped row order fails.
        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            checksum_iterator.retry(iter([row_all_null, row_non_null]))

        for index in range(len(row_non_null)):
            with self.subTest(column_index=index):
                # Non-null -> different non-null.
                modified_non_null = list(row_non_null)
                modified_non_null[index] = row_different[index]
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    checksum_iterator.retry(
                        iter([tuple(modified_non_null), row_all_null])
                    )

                # Non-null -> None.
                modified_to_null = list(row_non_null)
                modified_to_null[index] = None
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    checksum_iterator.retry(
                        iter([tuple(modified_to_null), row_all_null])
                    )

                # None -> non-null.
                modified_from_null = list(row_all_null)
                modified_from_null[index] = row_non_null[index]
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    checksum_iterator.retry(
                        iter([row_non_null, tuple(modified_from_null)])
                    )
