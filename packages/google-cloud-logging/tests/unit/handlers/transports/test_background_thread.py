# Copyright 2016 Google LLC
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

import contextlib
import logging
import queue
import re
import time
import unittest
from io import StringIO

import mock


class TestBackgroundThreadHandler(unittest.TestCase):
    PROJECT = "PROJECT"

    @staticmethod
    def _get_target_class():
        from google.cloud.logging.handlers.transports import BackgroundThreadTransport

        return BackgroundThreadTransport

    def _make_one(self, *args, **kw):
        worker_patch = mock.patch(
            "google.cloud.logging_v2.handlers.transports.background_thread._Worker",
            autospec=True,
        )
        with worker_patch as worker_mock:
            return self._get_target_class()(*args, **kw), worker_mock

    def test_constructor(self):
        client = _Client(self.PROJECT)
        name = "python_logger"

        transport, worker = self._make_one(client, name)

        (logger,) = worker.call_args[0]  # call_args[0] is *args.
        self.assertEqual(logger.name, name)

    def test_send(self):
        from google.cloud.logging_v2.logger import _GLOBAL_RESOURCE

        client = _Client(self.PROJECT)
        name = "python_logger"

        transport, _ = self._make_one(client, name)

        python_logger_name = "mylogger"
        message = "hello world"

        record = logging.LogRecord(
            python_logger_name, logging.INFO, None, None, message, None, None
        )

        transport.send(record, message, resource=_GLOBAL_RESOURCE)

        transport.worker.enqueue.assert_called_once_with(
            record,
            message,
            resource=_GLOBAL_RESOURCE,
        )

    def test_send_json(self):
        from google.cloud.logging_v2.logger import _GLOBAL_RESOURCE

        client = _Client(self.PROJECT)
        name = "python_logger"

        transport, _ = self._make_one(client, name)

        python_logger_name = "mylogger"
        message = {"hello": {"world": "!"}}

        record = logging.LogRecord(
            python_logger_name, logging.INFO, None, None, message, None, None
        )

        transport.send(record, message, resource=_GLOBAL_RESOURCE)

        transport.worker.enqueue.assert_called_once_with(
            record,
            message,
            resource=_GLOBAL_RESOURCE,
        )

    def test_trace_send(self):
        from google.cloud.logging_v2.logger import _GLOBAL_RESOURCE

        client = _Client(self.PROJECT)
        name = "python_logger"

        transport, _ = self._make_one(client, name)

        python_logger_name = "mylogger"
        message = "hello world"
        trace = "the-project/trace/longlogTraceid"

        record = logging.LogRecord(
            python_logger_name, logging.INFO, None, None, message, None, None
        )

        transport.send(record, message, resource=_GLOBAL_RESOURCE, trace=trace)

        transport.worker.enqueue.assert_called_once_with(
            record,
            message,
            resource=_GLOBAL_RESOURCE,
            trace=trace,
        )

    def test_span_send(self):
        from google.cloud.logging_v2.logger import _GLOBAL_RESOURCE

        client = _Client(self.PROJECT)
        name = "python_logger"

        transport, _ = self._make_one(client, name)

        python_logger_name = "mylogger"
        message = "hello world"
        span_id = "the-project/trace/longlogTraceid/span/123456789012abbacdac"

        record = logging.LogRecord(
            python_logger_name, logging.INFO, None, None, message, None, None
        )

        transport.send(record, message, resource=_GLOBAL_RESOURCE, span_id=span_id)

        transport.worker.enqueue.assert_called_once_with(
            record,
            message,
            resource=_GLOBAL_RESOURCE,
            span_id=span_id,
        )

    def test_flush(self):
        client = _Client(self.PROJECT)
        name = "python_logger"

        transport, _ = self._make_one(client, name)

        transport.flush()

        transport.worker.flush.assert_called()

    def test_worker(self):
        client = _Client(self.PROJECT)
        name = "python_logger"
        batch_size = 30
        grace_period = 20.0
        max_latency = 0.1
        transport, worker = self._make_one(
            client,
            name,
            grace_period=grace_period,
            batch_size=batch_size,
            max_latency=max_latency,
        )
        worker_grace_period = worker.call_args[1]["grace_period"]  # **kwargs.
        worker_batch_size = worker.call_args[1]["max_batch_size"]
        worker_max_latency = worker.call_args[1]["max_latency"]
        self.assertEqual(worker_grace_period, grace_period)
        self.assertEqual(worker_batch_size, batch_size)
        self.assertEqual(worker_max_latency, max_latency)


class Test_Worker(unittest.TestCase):
    NAME = "python_logger"

    def setUp(self):
        import sys

        print("In method", self._testMethodName, file=sys.stderr)

    @staticmethod
    def _get_target_class():
        from google.cloud.logging_v2.handlers.transports import background_thread

        return background_thread._Worker

    def _make_one(self, *args, **kw):
        return self._get_target_class()(*args, **kw)

    def _start_with_thread_patch(self, worker):
        with mock.patch("threading.Thread", new=_Thread) as thread_mock:
            worker.start()
            return thread_mock

    @staticmethod
    @contextlib.contextmanager
    def _init_atexit_mock():
        atexit_mock = _AtexitMock()
        with mock.patch.multiple(
            "atexit", register=atexit_mock.register, unregister=atexit_mock.unregister
        ):
            yield atexit_mock

    @staticmethod
    @contextlib.contextmanager
    def _init_main_thread_is_alive_mock(is_alive):
        with mock.patch("threading.main_thread") as main_thread_func_mock:
            main_thread_obj_mock = mock.Mock()
            main_thread_func_mock.return_value = main_thread_obj_mock
            main_thread_obj_mock.is_alive = mock.Mock(return_value=is_alive)
            yield

    def test_constructor(self):
        logger = _Logger(self.NAME)
        grace_period = 50
        max_batch_size = 50
        max_latency = 0.1

        worker = self._make_one(
            logger,
            grace_period=grace_period,
            max_batch_size=max_batch_size,
            max_latency=max_latency,
        )

        self.assertEqual(worker._cloud_logger, logger)
        self.assertEqual(worker._grace_period, grace_period)
        self.assertEqual(worker._max_batch_size, max_batch_size)
        self.assertEqual(worker._max_latency, max_latency)
        self.assertFalse(worker.is_alive)
        self.assertIsNone(worker._thread)

    def test_constructor_backoff_queue_limit(self):
        from google.cloud.logging_v2.handlers.transports import background_thread

        worker = self._make_one(_Logger(self.NAME))
        self.assertEqual(
            worker._backoff_queue_limit, background_thread._DEFAULT_BACKOFF_QUEUE_LIMIT
        )

        worker = self._make_one(_Logger(self.NAME), backoff_queue_limit=1)
        self.assertEqual(worker._backoff_queue_limit, 1)

        for invalid in (0, -1, None, True, False, 1.5, "2"):
            with self.assertRaises(ValueError):
                self._make_one(_Logger(self.NAME), backoff_queue_limit=invalid)

    def test_start_resets_failure_state(self):
        worker = self._make_one(_Logger(self.NAME))
        worker._failing = True
        worker._overflow_dropped = 4

        with self._init_atexit_mock():
            self._start_with_thread_patch(worker)

        self.assertFalse(worker._failing)
        self.assertEqual(worker._overflow_dropped, 0)

    def test_start(self):
        from google.cloud.logging_v2.handlers.transports import background_thread

        worker = self._make_one(_Logger(self.NAME))

        with self._init_atexit_mock() as atexit_mock:
            self._start_with_thread_patch(worker)

        self.assertTrue(worker.is_alive)
        self.assertIsNotNone(worker._thread)
        self.assertTrue(worker._thread.daemon)
        self.assertEqual(worker._thread._target, worker._thread_main)
        self.assertEqual(worker._thread._name, background_thread._WORKER_THREAD_NAME)
        self.assertIn(worker._handle_exit, atexit_mock.registered_funcs)

        # Calling start again should not start a new thread.
        current_thread = worker._thread
        self._start_with_thread_patch(worker)
        self.assertIs(current_thread, worker._thread)

    def test_stop(self):
        from google.cloud.logging_v2.handlers.transports import background_thread

        grace_period = 5.0
        worker = self._make_one(_Logger(self.NAME))

        self._start_with_thread_patch(worker)
        thread = worker._thread

        worker.stop(grace_period=grace_period)

        self.assertEqual(worker._queue.qsize(), 1)
        self.assertEqual(worker._queue.get(), background_thread._WORKER_TERMINATOR)
        self.assertFalse(worker.is_alive)
        self.assertIsNone(worker._thread)
        self.assertEqual(thread._timeout, grace_period)

        # Stopping twice should not be an error
        worker.stop()

    def test_start_clears_stop_event_after_stop(self):
        worker = self._make_one(_Logger(self.NAME))

        with self._init_atexit_mock():
            self._start_with_thread_patch(worker)
            worker.stop()
            self.assertTrue(worker._stop_event.is_set())

            self._start_with_thread_patch(worker)
            self.assertFalse(worker._stop_event.is_set())

    def test_concurrent_stop_does_not_raise(self):
        import threading

        in_join = threading.Event()
        t2_checked_alive = threading.Event()
        release_join = threading.Event()
        worker = self._make_one(_Logger(self.NAME))

        class _SlowJoinThread(_Thread):
            def is_alive(self):
                if in_join.is_set() and not release_join.is_set():
                    t2_checked_alive.set()
                return super().is_alive()

            def join(self, timeout=None):
                in_join.set()
                release_join.wait(timeout=5.0)
                super().join(timeout=timeout)

        with self._init_atexit_mock():
            with mock.patch("threading.Thread", new=_SlowJoinThread):
                worker.start()

            errors = []

            def _call_stop():
                try:
                    worker.stop(grace_period=1.0)
                except Exception as exc:
                    errors.append(exc)

            t1 = threading.Thread(target=_call_stop)
            t2 = threading.Thread(target=_call_stop)
            t1.start()
            self.assertTrue(in_join.wait(timeout=2.0))
            t2.start()
            self.assertTrue(t2_checked_alive.wait(timeout=2.0))
            release_join.set()
            t1.join(timeout=2.0)
            t2.join(timeout=2.0)

        self.assertEqual(errors, [])

    def test_stop_no_grace(self):
        worker = self._make_one(_Logger(self.NAME))

        self._start_with_thread_patch(worker)
        thread = worker._thread

        worker.stop()

        self.assertEqual(thread._timeout, None)

    def test__close(self):
        worker = self._make_one(_Logger(self.NAME))

        self._start_with_thread_patch(worker)
        worker._close("")

        self.assertFalse(worker.is_alive)

        # Calling twice should not be an error
        worker._close("")

    def test__close_non_empty_queue(self):
        worker = self._make_one(_Logger(self.NAME))
        msg = "My Message"

        self._start_with_thread_patch(worker)
        record = mock.Mock()
        record.created = time.time()
        worker.enqueue(record, "")

        with mock.patch("sys.stderr", new_callable=StringIO) as stderr_mock:
            worker._close(msg)
            self.assertIn(msg, stderr_mock.getvalue())

        self.assertFalse(worker.is_alive)

    def test__close_did_not_join(self):
        worker = self._make_one(_Logger(self.NAME))

        self._start_with_thread_patch(worker)
        worker._thread._terminate_on_join = False
        record = mock.Mock()
        record.created = time.time()
        worker.enqueue(record, "")
        worker._close("")

        self.assertFalse(worker.is_alive)

    def test__handle_exit(self):
        from google.cloud.logging_v2.handlers.transports.background_thread import (
            _CLOSE_THREAD_SHUTDOWN_ERROR_MSG,
        )

        worker = self._make_one(_Logger(self.NAME))

        with mock.patch("sys.stderr", new_callable=StringIO) as stderr_mock:
            with self._init_main_thread_is_alive_mock(False):
                with self._init_atexit_mock():
                    self._start_with_thread_patch(worker)
                    self._enqueue_record(worker, "test")
                    worker._handle_exit()

            self.assertRegex(
                stderr_mock.getvalue(),
                re.compile("^%s$" % _CLOSE_THREAD_SHUTDOWN_ERROR_MSG, re.MULTILINE),
            )

            self.assertRegex(
                stderr_mock.getvalue(),
                re.compile(
                    r"^Failed to send %d pending logs\.$" % worker._queue.qsize(),
                    re.MULTILINE,
                ),
            )

    def test__handle_exit_no_items(self):
        worker = self._make_one(_Logger(self.NAME))

        with mock.patch("sys.stderr", new_callable=StringIO) as stderr_mock:
            with self._init_main_thread_is_alive_mock(False):
                with self._init_atexit_mock():
                    self._start_with_thread_patch(worker)
                    worker._handle_exit()

            self.assertEqual(stderr_mock.getvalue(), "")

    def test__handle_exit_wakes_worker_from_backoff(self):
        import itertools
        import threading

        from google.api_core.exceptions import ResourceExhausted

        from google.cloud.logging_v2.handlers.transports import background_thread

        entered_backoff = threading.Event()
        commit_attempts = []
        logger = _Logger(self.NAME)

        class _FailingBatch(_Batch):
            def commit(self):
                commit_attempts.append(len(self.entries))
                raise ResourceExhausted("quota exceeded")

        logger._batch_cls = _FailingBatch
        worker = self._make_one(logger, max_batch_size=1)

        orig_wait = worker._stop_event.wait

        def _signaling_wait(timeout=None):
            entered_backoff.set()
            return orig_wait(timeout=timeout)

        flushed = threading.Event()

        def _do_flush():
            worker.flush()
            flushed.set()

        flush_thread = threading.Thread(target=_do_flush, daemon=True)

        with self._init_atexit_mock():
            with mock.patch(
                "google.cloud.logging_v2.handlers.transports.background_thread.exponential_sleep_generator",
                return_value=itertools.repeat(30.0),
            ):
                with mock.patch.object(
                    worker._stop_event, "wait", side_effect=_signaling_wait
                ):
                    worker.start()
                    worker_thread = worker._thread
                    try:
                        for i in range(5):
                            self._enqueue_record(worker, str(i))
                        self.assertTrue(entered_backoff.wait(timeout=2.0))

                        # At interpreter exit the main thread has stopped, the
                        # exit handler runs, and then logging.shutdown()
                        # flushes the handler.
                        with self._init_main_thread_is_alive_mock(False):
                            with mock.patch("sys.stderr", new_callable=StringIO):
                                worker._handle_exit()
                            flush_thread.start()
                            # flush() must not wait out the 30s backoff.
                            self.assertTrue(flushed.wait(timeout=2.0))
                    finally:
                        worker._queue.put_nowait(background_thread._WORKER_TERMINATOR)
                        worker_thread.join(timeout=2.0)
                        flush_thread.join(timeout=2.0)

        self.assertFalse(worker_thread.is_alive())
        # Nothing was sent after the main thread stopped.
        self.assertEqual(len(commit_attempts), 1)

    def test_close_unregister_atexit(self):
        worker = self._make_one(_Logger(self.NAME))

        with mock.patch("sys.stderr", new_callable=StringIO) as stderr_mock:
            with self._init_atexit_mock() as atexit_mock:
                self._start_with_thread_patch(worker)
                self.assertIn(worker._handle_exit, atexit_mock.registered_funcs)
                worker.close()
                self.assertNotIn(worker._handle_exit, atexit_mock.registered_funcs)

            self.assertNotRegex(
                stderr_mock.getvalue(),
                re.compile(
                    r"^Failed to send %d pending logs\.$" % worker._queue.qsize(),
                    re.MULTILINE,
                ),
            )

        self.assertFalse(worker.is_alive)

    @staticmethod
    def _enqueue_record(worker, message, levelno=logging.INFO, **kw):
        record = logging.LogRecord("testing", levelno, None, None, message, None, None)
        worker.enqueue(record, message, **kw)

    def test_enqueue_defaults(self):
        import datetime

        from google.cloud.logging_v2._helpers import LogSeverity

        worker = self._make_one(_Logger(self.NAME))
        self.assertTrue(worker._queue.empty())
        message = "TEST SEVERITY"

        self._enqueue_record(worker, message)

        entry = worker._queue.get_nowait()
        self.assertEqual(entry["message"], message)
        self.assertEqual(entry["severity"], LogSeverity.INFO)
        self.assertIsInstance(entry["timestamp"], datetime.datetime)
        self.assertNotIn("resource", entry.keys())
        self.assertNotIn("trace", entry.keys())
        self.assertNotIn("span_id", entry.keys())
        self.assertNotIn("http_request", entry.keys())
        self.assertEqual(entry["labels"], {"python_logger": "testing"})

    def test_enqueue_explicit(self):
        import datetime

        from google.cloud.logging_v2._helpers import LogSeverity

        worker = self._make_one(_Logger(self.NAME))
        self.assertTrue(worker._queue.empty())
        message = "TEST SEVERITY"
        resource = object()
        labels = {"foo": "bar"}
        trace = "TRACE"
        span_id = "SPAN_ID"

        self._enqueue_record(
            worker,
            message,
            levelno=logging.ERROR,
            resource=resource,
            labels=labels,
            trace=trace,
            span_id=span_id,
        )

        entry = worker._queue.get_nowait()

        self.assertEqual(entry["message"], message)
        self.assertEqual(entry["severity"], LogSeverity.ERROR)
        self.assertIs(entry["resource"], resource)
        self.assertEqual(entry["labels"], {**labels, "python_logger": "testing"})
        self.assertIs(entry["trace"], trace)
        self.assertIs(entry["span_id"], span_id)
        self.assertIsInstance(entry["timestamp"], datetime.datetime)

    def test__thread_main(self):
        from google.cloud.logging_v2.handlers.transports import background_thread

        worker = self._make_one(_Logger(self.NAME))

        # Enqueue two records and the termination signal.
        self._enqueue_record(worker, "1")
        self._enqueue_record(worker, "2")
        worker._queue.put_nowait(background_thread._WORKER_TERMINATOR)

        worker._thread_main()

        self.assertTrue(worker._cloud_logger._batch.commit_called)
        self.assertEqual(worker._cloud_logger._batch.commit_count, 2)
        self.assertEqual(worker._queue.qsize(), 0)
        self.assertFalse(worker._failing)

    def test__thread_main_error(self):
        from google.cloud.logging_v2.handlers.transports import background_thread

        worker = self._make_one(_Logger(self.NAME))
        worker._cloud_logger._batch_cls = _RaisingBatch

        # Enqueue one record and the termination signal.
        self._enqueue_record(worker, "1")
        worker._queue.put_nowait(background_thread._WORKER_TERMINATOR)

        worker._thread_main()

        self.assertTrue(worker._cloud_logger._batch.commit_called)
        self.assertEqual(worker._queue.qsize(), 0)
        self.assertTrue(worker._failing)

    def test__thread_main_batches(self):
        from google.cloud.logging_v2.handlers.transports import background_thread

        worker = self._make_one(_Logger(self.NAME), max_batch_size=2)

        # Enqueue three records and the termination signal. This should be
        # enough to perform two separate batches and a third loop with just
        # the exit.
        self._enqueue_record(worker, "1")
        self._enqueue_record(worker, "2")
        self._enqueue_record(worker, "3")
        self._enqueue_record(worker, "4")
        worker._queue.put_nowait(background_thread._WORKER_TERMINATOR)

        worker._thread_main()

        # The last batch should not have been executed because it had no items.
        self.assertFalse(worker._cloud_logger._batch.commit_called)
        self.assertEqual(worker._queue.qsize(), 0)

    def test__thread_main_main_thread_terminated(self):
        from google.cloud.logging_v2.handlers.transports import background_thread

        worker = self._make_one(_Logger(self.NAME))
        self._enqueue_record(worker, "1")
        worker._queue.put_nowait(background_thread._WORKER_TERMINATOR)

        with mock.patch("threading.main_thread") as main_thread_func_mock:
            main_thread_obj_mock = mock.Mock()
            main_thread_func_mock.return_value = main_thread_obj_mock
            main_thread_obj_mock.is_alive = mock.Mock(return_value=False)
            self._enqueue_record(worker, "1")
            self._enqueue_record(worker, "2")
            worker._thread_main()

        self.assertFalse(worker._cloud_logger._batch.commit_called)

    @mock.patch("time.time", autospec=True, return_value=1)
    def test__thread_main_max_latency(self, time):
        # Note: this test is a bit brittle as it assumes the operation of
        # _get_many invokes queue.get() followed by queue._get(). It fails
        # the "change detector" test in that way. However, this is still a
        # useful test to verify the queue timeout is appropriately calculated.
        from google.cloud.logging_v2.handlers.transports import background_thread

        # Use monotonically increasing time.
        time.side_effect = range(1, 6)

        worker = self._make_one(_Logger(self.NAME), max_latency=2, max_batch_size=10)
        worker._queue = mock.create_autospec(queue.Queue, instance=True)

        worker._queue.get.side_effect = [
            {"message": 1},  # Single record.
            queue.Empty(),  # Emulate a queue.get() timeout.
            {"message": "2"},  # Second record.
            background_thread._WORKER_TERMINATOR,  # Stop the thread.
            queue.Empty(),  # Emulate a queue.get() timeout.
        ]

        worker._thread_main()

        self.assertEqual(worker._cloud_logger._num_batches, 2)
        self.assertTrue(worker._cloud_logger._batch.commit_called)
        self.assertEqual(worker._cloud_logger._batch.commit_count, 1)

        # Time should have been called five times.
        #
        #   For the first batch, it should have been called:
        #       * Once to get the start time. (1)
        #       * Once to get the elapsed time while grabbing the second item.
        #         (2)
        #
        #   For the second batch, it should have been called:
        #       * Once to get start time. (3)
        #       * Once to get the elapsed time while grabbing the second item.
        #         (3)
        #       * Once to get the elapsed time while grabbing the final
        #         item. (4)
        #       * Once final time to get the elapsed time while receiving
        #         the empty queue.
        #
        self.assertEqual(time.call_count, 5)

        # Queue.get should've been called 5 times as well, but with different
        # timeouts due to the monotonically increasing time.
        #
        #   For the first batch, it will be called once without a timeout
        #   (for the first item) and then with timeout=1, as start will be
        #   1 and now will be 2.
        #
        #   For the second batch, it will be called once without a timeout
        #   (for the first item) and then with timeout=1, as start will be
        #   3 and now will be 4, and finally with timeout=0 as start will be 3
        #   and now will be 5.
        #
        worker._queue.get.assert_has_calls(
            [
                mock.call(),
                mock.call(timeout=1),
                mock.call(),
                mock.call(timeout=1),
                mock.call(timeout=0),
            ]
        )

    def test_flush(self):
        worker = self._make_one(_Logger(self.NAME))
        worker._queue = mock.Mock(spec=queue.Queue)

        # Queue is empty, should not block.
        worker.flush()
        worker._queue.join.assert_called()

    def test__thread_main_backoff_on_error_and_reset(self):
        from google.api_core.exceptions import ResourceExhausted

        from google.cloud.logging_v2.handlers.transports import background_thread

        logger = _Logger(self.NAME)
        outcomes = [
            ResourceExhausted("quota exceeded"),
            ResourceExhausted("quota exceeded"),
            None,
            ResourceExhausted("quota exceeded"),
            ResourceExhausted("quota exceeded"),
        ]

        class _SequenceBatch(_Batch):
            def commit(self):
                self.commit_called = True
                outcome = outcomes.pop(0)
                if outcome is not None:
                    raise outcome
                del self.entries[:]

        logger._batch_cls = _SequenceBatch
        worker = self._make_one(logger, max_batch_size=2)
        for msg in ("1a", "1b", "2a", "2b", "3a", "3b", "4a", "4b", "5a"):
            self._enqueue_record(worker, msg)
        worker._queue.put_nowait(background_thread._WORKER_TERMINATOR)

        with mock.patch(
            "google.cloud.logging_v2.handlers.transports.background_thread.exponential_sleep_generator",
            side_effect=[iter([0.5, 1.5]), iter([0.25])],
        ) as sleep_gen_mock:
            with mock.patch.object(worker._stop_event, "wait") as wait_mock:
                worker._thread_main()

        # 9 records + terminator with max_batch_size=2 produces 5 batches:
        # fail, fail, succeed (resets backoff), fail, fail with done=True (no wait).
        backoff_args = mock.call(
            background_thread._DEFAULT_INITIAL_BACKOFF,
            background_thread._DEFAULT_MAX_BACKOFF,
        )
        self.assertEqual(sleep_gen_mock.call_args_list, [backoff_args, backoff_args])
        self.assertEqual(
            wait_mock.call_args_list,
            [
                mock.call(timeout=0.5),
                mock.call(timeout=1.5),
                mock.call(timeout=0.25),
            ],
        )
        self.assertEqual(outcomes, [])
        self.assertEqual(worker._queue.qsize(), 0)
        self.assertEqual(worker._queue.unfinished_tasks, 0)

    def test_stop_interrupts_backoff(self):
        import itertools
        import threading

        from google.api_core.exceptions import ResourceExhausted

        entered_backoff = threading.Event()
        logger = _Logger(self.NAME)

        class _FailingBatch(_Batch):
            def commit(self):
                self.commit_called = True
                raise ResourceExhausted("quota exceeded")

        logger._batch_cls = _FailingBatch
        worker = self._make_one(logger, max_batch_size=1)

        orig_wait = worker._stop_event.wait

        def _signaling_wait(timeout=None):
            entered_backoff.set()
            return orig_wait(timeout=timeout)

        with self._init_atexit_mock():
            with mock.patch(
                "google.cloud.logging_v2.handlers.transports.background_thread.exponential_sleep_generator",
                return_value=itertools.repeat(30.0),
            ):
                with mock.patch.object(
                    worker._stop_event, "wait", side_effect=_signaling_wait
                ):
                    worker.start()
                    try:
                        # Enqueue two records so done=False on the first failed batch
                        self._enqueue_record(worker, "1")
                        self._enqueue_record(worker, "2")
                        self.assertTrue(entered_backoff.wait(timeout=2.0))

                        stopped = worker.stop(grace_period=2.0)
                    finally:
                        worker.stop(grace_period=1.0)

        self.assertTrue(stopped)

    def test_enqueue_from_worker_thread_ignored(self):
        import threading

        from google.cloud.logging_v2.handlers.transports import background_thread

        worker = self._make_one(_Logger(self.NAME))
        thread = threading.Thread(
            target=self._enqueue_record,
            args=(worker, "recursive error log"),
            name=background_thread._WORKER_THREAD_NAME,
        )
        thread.start()
        thread.join()

        self.assertTrue(worker._queue.empty())

    def test_enqueue_from_another_worker_thread_ignored(self):
        import threading

        from google.cloud.logging_v2.handlers.transports import background_thread

        worker1 = self._make_one(_Logger(self.NAME))
        worker2 = self._make_one(_Logger(self.NAME))
        enqueued_from_worker1 = threading.Event()

        class _CrossLoggingBatch(_Batch):
            def commit(self):
                record = logging.LogRecord(
                    background_thread.__name__,
                    logging.ERROR,
                    None,
                    None,
                    "Failed to submit logs",
                    None,
                    None,
                )
                worker2.enqueue(record, "Failed to submit logs")
                enqueued_from_worker1.set()
                del self.entries[:]

        worker1._cloud_logger._batch_cls = _CrossLoggingBatch

        with self._init_atexit_mock():
            worker1.start()
            try:
                self._enqueue_record(worker1, "trigger")
                self.assertTrue(enqueued_from_worker1.wait(timeout=2.0))
            finally:
                worker1.stop(grace_period=2.0)

        self.assertTrue(worker2._queue.empty())

    def test_enqueue_from_orphaned_worker_thread_after_stop_timeout_ignored(self):
        import threading

        from google.cloud.logging_v2.handlers.transports import background_thread

        in_commit = threading.Event()
        release_commit = threading.Event()
        logger = _Logger(self.NAME)
        worker = self._make_one(logger, max_batch_size=1)

        class _BlockingThenLoggingBatch(_Batch):
            def commit(self):
                in_commit.set()
                release_commit.wait(timeout=5.0)
                record = logging.LogRecord(
                    background_thread.__name__,
                    logging.ERROR,
                    None,
                    None,
                    "Failed to submit logs",
                    None,
                    None,
                )
                worker.enqueue(record, "Failed to submit logs")
                del self.entries[:]

        logger._batch_cls = _BlockingThenLoggingBatch

        with self._init_atexit_mock():
            worker.start()
            worker_thread = worker._thread
            try:
                self._enqueue_record(worker, "1")
                self.assertTrue(in_commit.wait(timeout=2.0))
                # Stop times out while commit is in flight -> sets worker._thread = None.
                stopped = worker.stop(grace_period=0.05)
                self.assertFalse(stopped)
                self.assertIsNone(worker._thread)

                release_commit.set()
                # Wait for orphaned thread to consume _WORKER_TERMINATOR and exit.
                worker_thread.join(timeout=2.0)
                self.assertFalse(worker_thread.is_alive())
            finally:
                release_commit.set()

        self.assertTrue(worker._queue.empty())

    def test_flush_does_not_block_during_failed_batch_backoff(self):
        import itertools
        import threading

        from google.api_core.exceptions import ResourceExhausted

        entered_backoff = threading.Event()
        logger = _Logger(self.NAME)

        class _FailingBatch(_Batch):
            def commit(self):
                self.commit_called = True
                raise ResourceExhausted("quota exceeded")

        logger._batch_cls = _FailingBatch
        worker = self._make_one(logger, max_batch_size=1)

        orig_wait = worker._stop_event.wait

        def _signaling_wait(timeout=None):
            entered_backoff.set()
            return orig_wait(timeout=timeout)

        flushed = threading.Event()

        def _do_flush():
            worker.flush()
            flushed.set()

        flush_thread = threading.Thread(target=_do_flush, daemon=True)

        with self._init_atexit_mock():
            with mock.patch(
                "google.cloud.logging_v2.handlers.transports.background_thread.exponential_sleep_generator",
                return_value=itertools.repeat(5.0),
            ):
                with mock.patch.object(
                    worker._stop_event, "wait", side_effect=_signaling_wait
                ):
                    worker.start()
                    try:
                        self._enqueue_record(worker, "1")
                        self.assertTrue(entered_backoff.wait(timeout=2.0))

                        flush_thread.start()
                        try:
                            self.assertTrue(flushed.wait(timeout=0.5))
                        finally:
                            worker.stop(grace_period=2.0)
                            flush_thread.join(timeout=2.0)
                    finally:
                        worker.stop(grace_period=2.0)

    def _close_during_backoff(self, fail_after_stop):
        """Closes a worker while it backs off from a failed first commit.

        Ten entries are queued, one per batch. Returns the number of commit
        attempts and what close() printed to stderr.
        """
        import itertools
        import threading

        from google.api_core.exceptions import ResourceExhausted

        entered_backoff = threading.Event()
        commit_attempts = []
        logger = _Logger(self.NAME)

        class _FlakyBatch(_Batch):
            def commit(self):
                commit_attempts.append(len(self.entries))
                if len(commit_attempts) == 1 or fail_after_stop:
                    raise ResourceExhausted("quota exceeded")
                del self.entries[:]

        logger._batch_cls = _FlakyBatch
        worker = self._make_one(logger, max_batch_size=1)

        orig_wait = worker._stop_event.wait

        def _signaling_wait(timeout=None):
            entered_backoff.set()
            return orig_wait(timeout=timeout)

        with self._init_atexit_mock():
            with mock.patch(
                "google.cloud.logging_v2.handlers.transports.background_thread.exponential_sleep_generator",
                return_value=itertools.repeat(30.0),
            ):
                with mock.patch.object(
                    worker._stop_event, "wait", side_effect=_signaling_wait
                ):
                    with mock.patch("sys.stderr", new_callable=StringIO) as stderr_mock:
                        worker.start()
                        try:
                            for i in range(10):
                                self._enqueue_record(worker, str(i))
                            self.assertTrue(entered_backoff.wait(timeout=2.0))
                            worker.close()
                        finally:
                            worker.stop(grace_period=2.0)

        self.assertTrue(worker._queue.empty())
        return len(commit_attempts), stderr_mock.getvalue()

    def test_close_during_backoff_sends_backlog_if_recovered(self):
        attempts, stderr = self._close_during_backoff(fail_after_stop=False)

        self.assertEqual(attempts, 10)
        self.assertIn("Sent all pending logs.", stderr)

    def test_close_during_backoff_drops_backlog_if_still_failing(self):
        attempts, stderr = self._close_during_backoff(fail_after_stop=True)

        # One more batch is attempted after close(); the other 8 entries are
        # discarded rather than sent back-to-back while the API is failing.
        # All 9 entries that were pending at close() are reported as unsent.
        self.assertEqual(attempts, 2)
        self.assertIn("Failed to send 9 pending logs.", stderr)
        self.assertNotIn("Sent all pending logs.", stderr)

    def test_close_during_backoff_reports_failed_final_batch_when_done_true(self):
        import itertools
        import threading

        from google.api_core.exceptions import ResourceExhausted

        entered_backoff = threading.Event()
        logger = _Logger(self.NAME)

        class _FailingBatch(_Batch):
            def commit(self):
                self.commit_called = True
                raise ResourceExhausted("quota exceeded")

        logger._batch_cls = _FailingBatch
        worker = self._make_one(logger, max_batch_size=10)

        orig_wait = worker._stop_event.wait

        def _signaling_wait(timeout=None):
            entered_backoff.set()
            return orig_wait(timeout=timeout)

        with self._init_atexit_mock():
            with mock.patch(
                "google.cloud.logging_v2.handlers.transports.background_thread.exponential_sleep_generator",
                return_value=itertools.repeat(30.0),
            ):
                with mock.patch.object(
                    worker._stop_event, "wait", side_effect=_signaling_wait
                ):
                    with mock.patch("sys.stderr", new_callable=StringIO) as stderr_mock:
                        worker.start()
                        try:
                            self._enqueue_record(worker, "initial")
                            self.assertTrue(entered_backoff.wait(timeout=2.0))
                            for i in range(3):
                                self._enqueue_record(worker, f"pending-{i}")
                            worker.close()
                        finally:
                            worker.stop(grace_period=2.0)

        stderr = stderr_mock.getvalue()
        self.assertIn("Failed to send 3 pending logs.", stderr)
        self.assertNotIn("Sent all pending logs.", stderr)

    def test_close_during_backoff_reports_failed_final_batch_at_exact_batch_size(self):
        import itertools
        import threading

        from google.api_core.exceptions import ResourceExhausted

        entered_backoff = threading.Event()
        logger = _Logger(self.NAME)

        class _FailingBatch(_Batch):
            def commit(self):
                self.commit_called = True
                raise ResourceExhausted("quota exceeded")

        logger._batch_cls = _FailingBatch
        worker = self._make_one(logger, max_batch_size=2)

        orig_wait = worker._stop_event.wait

        def _signaling_wait(timeout=None):
            entered_backoff.set()
            return orig_wait(timeout=timeout)

        with self._init_atexit_mock():
            with mock.patch(
                "google.cloud.logging_v2.handlers.transports.background_thread.exponential_sleep_generator",
                return_value=itertools.repeat(30.0),
            ):
                with mock.patch.object(
                    worker._stop_event, "wait", side_effect=_signaling_wait
                ):
                    with mock.patch("sys.stderr", new_callable=StringIO) as stderr_mock:
                        worker.start()
                        try:
                            self._enqueue_record(worker, "initial")
                            self.assertTrue(entered_backoff.wait(timeout=2.0))
                            for i in range(2):
                                self._enqueue_record(worker, f"pending-{i}")
                            worker.close()
                        finally:
                            worker.stop(grace_period=2.0)

        stderr = stderr_mock.getvalue()
        self.assertIn("Failed to send 2 pending logs.", stderr)
        self.assertNotIn("Sent all pending logs.", stderr)

    def test_stop_during_backoff_does_not_hammer_failing_api_for_backlog(self):
        import itertools
        import threading

        from google.api_core.exceptions import ResourceExhausted

        entered_backoff = threading.Event()
        commit_attempts = 0
        logger = _Logger(self.NAME)

        class _CountingFailingBatch(_Batch):
            def commit(self):
                nonlocal commit_attempts
                commit_attempts += 1
                self.commit_called = True
                raise ResourceExhausted("quota exceeded")

        logger._batch_cls = _CountingFailingBatch
        worker = self._make_one(logger, max_batch_size=1)

        orig_wait = worker._stop_event.wait

        def _signaling_wait(timeout=None):
            entered_backoff.set()
            return orig_wait(timeout=timeout)

        with self._init_atexit_mock():
            with mock.patch(
                "google.cloud.logging_v2.handlers.transports.background_thread.exponential_sleep_generator",
                return_value=itertools.repeat(30.0),
            ):
                with mock.patch.object(
                    worker._stop_event, "wait", side_effect=_signaling_wait
                ):
                    worker.start()
                    try:
                        for i in range(10):
                            self._enqueue_record(worker, f"msg-{i}")
                        self.assertTrue(entered_backoff.wait(timeout=2.0))
                        worker.stop(grace_period=2.0)
                    finally:
                        worker.stop(grace_period=2.0)

        # The batch that failed before stop(), plus one more attempt after it.
        # The other 8 queued batches are discarded, not sent back-to-back.
        self.assertEqual(commit_attempts, 2)

    def test__drop_pending_without_terminator(self):
        worker = self._make_one(_Logger(self.NAME))
        self._enqueue_record(worker, "1")
        self._enqueue_record(worker, "2")

        self.assertEqual(worker._drop_pending(), 2)
        self.assertTrue(worker._queue.empty())
        # Every discarded entry was marked done, so flush() would not block.
        self.assertEqual(worker._queue.unfinished_tasks, 0)

    def test_enqueue_drops_overflow_while_failing(self):
        worker = self._make_one(_Logger(self.NAME), backoff_queue_limit=2)
        worker._failing = True

        for i in range(5):
            self._enqueue_record(worker, str(i))

        self.assertEqual(worker._queue.qsize(), 2)
        self.assertEqual(worker._overflow_dropped, 3)

    def test_enqueue_unbounded_while_healthy(self):
        worker = self._make_one(_Logger(self.NAME), backoff_queue_limit=2)

        for i in range(5):
            self._enqueue_record(worker, str(i))

        self.assertEqual(worker._queue.qsize(), 5)
        self.assertEqual(worker._overflow_dropped, 0)

    def test_enqueue_drops_when_backlog_already_over_limit(self):
        worker = self._make_one(_Logger(self.NAME), backoff_queue_limit=2)
        # A backlog builds up while writes are healthy, then a commit fails.
        for i in range(5):
            self._enqueue_record(worker, str(i))
        worker._failing = True

        for i in range(2):
            self._enqueue_record(worker, "late-%d" % i)

        # Nothing already queued is discarded, and nothing new is admitted.
        self.assertEqual(worker._queue.qsize(), 5)
        self.assertEqual(worker._overflow_dropped, 2)

    def test_enqueue_admits_entries_as_room_reopens_while_failing(self):
        worker = self._make_one(_Logger(self.NAME), backoff_queue_limit=4)
        worker._failing = True
        for i in range(6):
            self._enqueue_record(worker, str(i))
        self.assertEqual(worker._queue.qsize(), 4)

        # The worker takes a batch of 2, which fails, so writes are still failing.
        for _ in range(2):
            worker._queue.get_nowait()

        for i in range(5):
            self._enqueue_record(worker, "late-%d" % i)

        # Exactly 2 more were admitted.
        self.assertEqual(worker._queue.qsize(), 4)
        self.assertEqual(worker._overflow_dropped, 2 + 3)

    def test_enqueue_limit_applies_again_after_success_then_failure(self):
        from google.cloud.logging_v2.handlers.transports import background_thread

        logger = _Logger(self.NAME)
        outcomes = [None, ValueError("commit failed")]

        class _SequenceBatch(_Batch):
            def commit(self):
                outcome = outcomes.pop(0)
                if outcome is not None:
                    raise outcome
                del self.entries[:]

        logger._batch_cls = _SequenceBatch
        worker = self._make_one(logger, max_batch_size=2, backoff_queue_limit=1)
        # Two batches: ["a", "b"] succeeds, then ["c", terminator] fails.
        for message in ("a", "b", "c"):
            self._enqueue_record(worker, message)
        worker._queue.put_nowait(background_thread._WORKER_TERMINATOR)

        worker._thread_main()

        self.assertEqual(outcomes, [])
        self.assertTrue(worker._failing)
        for i in range(3):
            self._enqueue_record(worker, str(i))
        self.assertEqual(worker._queue.qsize(), 1)

    def test__thread_main_reports_entries_dropped_by_enqueue(self):
        from google.cloud.logging_v2.handlers.transports import background_thread

        logger = _Logger(self.NAME)
        worker = self._make_one(logger, max_batch_size=1, backoff_queue_limit=1)
        enqueue_record = self._enqueue_record
        commits = []

        class _SlowSecondBatch(_Batch):
            def commit(self):
                commits.append(len(self.entries))
                if len(commits) == 1:
                    raise ValueError("commit failed")
                # Entries logged while this commit is in flight are dropped:
                # the last commit failed and the queue is at its limit.
                for i in range(3):
                    enqueue_record(worker, "late-%d" % i)
                del self.entries[:]

        logger._batch_cls = _SlowSecondBatch
        # Three batches: ["a"] fails, ["b"] succeeds, then the terminator.
        for message in ("a", "b"):
            self._enqueue_record(worker, message)
        worker._queue.put_nowait(background_thread._WORKER_TERMINATOR)

        with mock.patch.object(worker._stop_event, "wait"):
            with self.assertLogs(background_thread._LOGGER, "ERROR") as logs:
                worker._thread_main()

        self.assertEqual(len(commits), 2)
        self.assertFalse(worker._failing)
        # The drops are reported once, even though the commit then succeeded.
        dropped_messages = [line for line in logs.output if "Dropped" in line]
        self.assertEqual(len(dropped_messages), 1)
        self.assertIn("Dropped 3 new log entries", dropped_messages[0])
        # The count starts again from zero once it has been reported.
        self.assertEqual(worker._overflow_dropped, 0)

    def test_enqueue_accepts_again_after_successful_commit(self):
        from google.cloud.logging_v2.handlers.transports import background_thread

        logger = _Logger(self.NAME)
        outcomes = [ValueError("commit failed"), None]

        class _SequenceBatch(_Batch):
            def commit(self):
                outcome = outcomes.pop(0)
                if outcome is not None:
                    raise outcome
                del self.entries[:]

        logger._batch_cls = _SequenceBatch
        worker = self._make_one(logger, max_batch_size=2, backoff_queue_limit=1)
        # Two batches: ["a", "b"] fails, then ["c", terminator] succeeds.
        for message in ("a", "b", "c"):
            self._enqueue_record(worker, message)
        worker._queue.put_nowait(background_thread._WORKER_TERMINATOR)

        with mock.patch.object(worker._stop_event, "wait"):
            worker._thread_main()

        self.assertEqual(outcomes, [])
        self.assertFalse(worker._failing)
        # The limit no longer applies once a commit has succeeded.
        for i in range(3):
            self._enqueue_record(worker, str(i))
        self.assertEqual(worker._queue.qsize(), 3)

    def test_stop_with_full_queue_while_failing(self):
        import itertools
        import threading

        from google.api_core.exceptions import ResourceExhausted

        entered_backoff = threading.Event()
        commit_attempts = []
        logger = _Logger(self.NAME)

        class _FailingBatch(_Batch):
            def commit(self):
                commit_attempts.append(len(self.entries))
                raise ResourceExhausted("quota exceeded")

        logger._batch_cls = _FailingBatch
        worker = self._make_one(logger, max_batch_size=1, backoff_queue_limit=3)

        orig_wait = worker._stop_event.wait

        def _signaling_wait(timeout=None):
            entered_backoff.set()
            return orig_wait(timeout=timeout)

        with self._init_atexit_mock():
            with mock.patch(
                "google.cloud.logging_v2.handlers.transports.background_thread.exponential_sleep_generator",
                return_value=itertools.repeat(30.0),
            ):
                with mock.patch.object(
                    worker._stop_event, "wait", side_effect=_signaling_wait
                ):
                    worker.start()
                    try:
                        self._enqueue_record(worker, "first")
                        self.assertTrue(entered_backoff.wait(timeout=2.0))

                        # The worker is backing off, so only 3 more entries fit.
                        for i in range(5):
                            self._enqueue_record(worker, str(i))
                        self.assertEqual(worker._queue.qsize(), 3)

                        # stop() must still be able to queue its stop signal.
                        stopped = worker.stop(grace_period=2.0)
                    finally:
                        worker.stop(grace_period=2.0)

        self.assertTrue(stopped)
        self.assertTrue(worker._queue.empty())
        # One more batch was attempted after stop(); the other 2 were discarded.
        # All 3 count as unsent.
        self.assertEqual(len(commit_attempts), 2)
        self.assertEqual(worker._dropped_on_stop, 3)

    def test_enqueue_limit_holds_with_concurrent_producers(self):
        import threading

        limit = 50
        num_threads = 8
        worker = self._make_one(_Logger(self.NAME), backoff_queue_limit=limit)
        worker._failing = True
        barrier = threading.Barrier(num_threads)

        def _produce():
            barrier.wait()
            for i in range(200):
                self._enqueue_record(worker, str(i))

        threads = [threading.Thread(target=_produce) for _ in range(num_threads)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5.0)

        self.assertFalse(any(thread.is_alive() for thread in threads))
        # The size check and the put are not atomic, so each producer can
        # overshoot the limit by at most one entry.
        self.assertGreaterEqual(worker._queue.qsize(), limit)
        self.assertLess(worker._queue.qsize(), limit + num_threads)


class _Thread(object):
    def __init__(self, target, name):
        self._target = target
        self._name = name
        self._timeout = None
        self._terminate_on_join = True
        self.daemon = False

    def is_alive(self):
        return self._is_alive

    def start(self):
        self._is_alive = True

    def stop(self):
        self._is_alive = False

    def join(self, timeout=None):
        self._timeout = timeout
        if self._terminate_on_join:
            self.stop()


class _Batch(object):
    def __init__(self):
        self.entries = []
        self.commit_called = False
        self.commit_count = None

    def log(
        self,
        message,
        severity=logging.INFO,
        resource=None,
        labels=None,
        trace=None,
        span_id=None,
        timestamp=None,
        http_request=None,
    ):
        from google.cloud.logging_v2.logger import _GLOBAL_RESOURCE

        assert resource is None
        resource = _GLOBAL_RESOURCE

        self.log_called_with = (message, severity, resource, labels, trace, span_id)
        self.entries.append(message)

    def commit(self):
        self.commit_called = True
        self.commit_count = len(self.entries)
        del self.entries[:]


class _RaisingBatch(_Batch):
    def commit(self):
        self.commit_called = True
        raise ValueError("This batch raises on commit.")


class _Logger(object):
    def __init__(self, name, resource=None):
        self.name = name
        self._batch_cls = _Batch
        self._batch = None
        self._num_batches = 0
        self.resource = resource

    def batch(self):
        self._batch = self._batch_cls()
        self._num_batches += 1
        return self._batch


class _Client(object):
    def __init__(self, project, _http=None, credentials=None):
        import mock

        self.project = project
        self._http = _http
        self._credentials = credentials
        self._connection = mock.Mock(credentials=credentials, spec=["credentials"])

    def logger(self, name, resource=None):  # pylint: disable=unused-argument
        self._logger = _Logger(name, resource=resource)
        return self._logger


class _AtexitMock(object):
    """_AtexitMock is a simulation of registering/unregistering functions in atexit using a dummy set."""

    def __init__(self):
        self.registered_funcs = set()

    def register(self, func):
        self.registered_funcs.add(func)

    def unregister(self, func):
        self.registered_funcs.remove(func)
