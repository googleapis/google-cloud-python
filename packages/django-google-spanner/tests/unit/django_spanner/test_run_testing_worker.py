# Copyright 2026 Google LLC
#
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file or at
# https://developers.google.com/open-source/licenses/bsd

import os
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

import run_testing_worker

PACKAGE_DIR = pathlib.Path(__file__).resolve().parents[3]


class TestRunTestingWorker(unittest.TestCase):
    def test_load_test_apps_strips_blank_lines(self):
        apps_text = (
            "admin_filters\n"
            "  admin_utils  \n"
            "\n"
            "custom_lookups\n"
            "expressions_case\n"
            "extra_regress\n"
            "model_regress\n"
            "modeladmin\n"
            "proxy_models\n"
            "   \n"
            "serializers\n"
            "\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            apps_path = pathlib.Path(tmpdir) / "django_test_apps.txt"
            apps_path.write_text(apps_text, encoding="utf-8")
            result = run_testing_worker.load_test_apps(str(apps_path))

        self.assertEqual(
            result,
            [
                "admin_filters",
                "admin_utils",
                "custom_lookups",
                "expressions_case",
                "extra_regress",
                "model_regress",
                "modeladmin",
                "proxy_models",
                "serializers",
            ],
        )

    def test_select_worker_apps_and_bounds(self):
        nine_apps = [f"app_{i}" for i in range(9)]
        three_apps = ["a", "b", "c"]

        valid_cases = [
            ("single_worker", nine_apps, 0, 1, nine_apps),
            ("first_of_four", nine_apps, 0, 4, ["app_0", "app_1", "app_2"]),
            ("third_of_four", nine_apps, 2, 4, ["app_6", "app_7", "app_8"]),
            ("trailing_empty_9_4_3", nine_apps, 3, 4, []),
            ("trailing_empty_3_5_4", three_apps, 4, 5, []),
            ("empty_apps_list", [], 0, 1, []),
        ]
        for name, apps, worker_index, worker_count, expected in valid_cases:
            with self.subTest(case=name):
                self.assertEqual(
                    run_testing_worker.select_worker_apps(
                        apps, worker_index, worker_count
                    ),
                    expected,
                )

        invalid_cases = [
            ("zero_worker_count", nine_apps, 0, 0),
            ("negative_worker_count", nine_apps, 0, -2),
            ("negative_worker_index", nine_apps, -1, 2),
            ("worker_index_eq_count", nine_apps, 2, 2),
            ("worker_index_gt_count", nine_apps, 5, 2),
        ]
        for name, apps, worker_index, worker_count in invalid_cases:
            with self.subTest(case=name):
                with self.assertRaisesRegex(ValueError, "worker"):
                    run_testing_worker.select_worker_apps(
                        apps, worker_index, worker_count
                    )

    def test_build_suite_env_preserves_caller_env(self):
        cases = [
            ("unset", {"PATH": "/usr/bin"}),
            ("empty", {"PATH": "/usr/bin", "RUNNING_SPANNER_BACKEND_TESTS": ""}),
            ("zero", {"PATH": "/usr/bin", "RUNNING_SPANNER_BACKEND_TESTS": "0"}),
            ("one", {"PATH": "/usr/bin", "RUNNING_SPANNER_BACKEND_TESTS": "1"}),
        ]
        for name, base_env in cases:
            with self.subTest(case=name):
                original = dict(base_env)
                result = run_testing_worker.build_suite_env(
                    ["admin_utils", "modeladmin"],
                    "sp-dj-test-0-123",
                    base_env=base_env,
                )
                self.assertEqual(base_env, original)
                self.assertEqual(result["DJANGO_TEST_APPS"], "admin_utils modeladmin")
                self.assertEqual(result["SPANNER_TEST_INSTANCE"], "sp-dj-test-0-123")
                self.assertEqual(
                    result.get("RUNNING_SPANNER_BACKEND_TESTS"),
                    original.get("RUNNING_SPANNER_BACKEND_TESTS"),
                )

        with mock.patch.dict(os.environ, {"CUSTOM_MARKER": "keep"}, clear=False):
            result = run_testing_worker.build_suite_env(["basic"], "sp-dj-test-0-456")
            self.assertEqual(result["CUSTOM_MARKER"], "keep")
            self.assertEqual(result["DJANGO_TEST_APPS"], "basic")
            self.assertEqual(result["SPANNER_TEST_INSTANCE"], "sp-dj-test-0-456")

    def test_run_suite_returns_subprocess_exit_code(self):
        for returncode in (0, 2):
            with self.subTest(returncode=returncode):
                completed = subprocess.CompletedProcess(
                    args=["bash", "./django_test_suite_6.0.sh"],
                    returncode=returncode,
                )
                env = {"DJANGO_TEST_APPS": "admin_utils"}
                with mock.patch.object(
                    subprocess, "run", return_value=completed
                ) as mock_run:
                    actual = run_testing_worker.run_suite(
                        "./django_test_suite_6.0.sh", env
                    )

                self.assertEqual(actual, returncode)
                mock_run.assert_called_once_with(
                    ["bash", "./django_test_suite_6.0.sh"],
                    env=env,
                    check=False,
                )

    def test_main_propagates_nonzero_exit_after_cleanup(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            apps_path = pathlib.Path(tmpdir) / "django_test_apps.txt"
            apps_path.write_text("admin_utils\nmodeladmin\n", encoding="utf-8")

            mock_instance = mock.MagicMock()
            mock_client = mock.MagicMock()
            mock_client.project_name = "projects/test-proj"
            mock_client.instance.return_value = mock_instance

            with (
                mock.patch.dict(
                    os.environ,
                    {
                        "GOOGLE_CLOUD_PROJECT": "test-proj",
                        "DJANGO_WORKER_INDEX": "1",
                        "DJANGO_WORKER_COUNT": "2",
                        "DJANGO_TEST_SUITE": "./django_test_suite_5.2.sh",
                    },
                    clear=False,
                ),
                mock.patch.object(
                    run_testing_worker, "Client", return_value=mock_client
                ),
                mock.patch.object(run_testing_worker.time, "time", return_value=1700),
                mock.patch.object(run_testing_worker.time, "sleep") as mock_sleep,
                mock.patch.object(
                    run_testing_worker.random, "randint", return_value=15
                ),
                mock.patch.object(
                    subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess(
                        args=["bash", "./django_test_suite_5.2.sh"], returncode=1
                    ),
                ) as mock_run,
            ):
                rc = run_testing_worker.main(apps_file=str(apps_path))

            self.assertEqual(rc, 1)
            mock_sleep.assert_called_once_with(15)
            mock_client.instance.assert_called_once_with(
                "sp-dj-test-1-1700",
                f"projects/test-proj/instanceConfigs/{run_testing_worker.REGION}",
            )
            mock_instance.create.return_value.result.assert_called_once_with(120)
            mock_instance.delete.assert_called_once_with()
            call_env = mock_run.call_args.kwargs["env"]
            self.assertEqual(call_env["DJANGO_TEST_APPS"], "modeladmin")
            self.assertEqual(call_env["SPANNER_TEST_INSTANCE"], "sp-dj-test-1-1700")

    def test_main_misconfiguration_and_empty_shard(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            apps_path = pathlib.Path(tmpdir) / "django_test_apps.txt"
            empty_path = pathlib.Path(tmpdir) / "empty_apps.txt"
            apps_path.write_text("app_a\napp_b\napp_c\n", encoding="utf-8")
            empty_path.write_text("\n   \n", encoding="utf-8")

            with mock.patch.object(run_testing_worker, "TestInstance") as mock_inst:
                with self.subTest(case="invalid_bounds"):
                    rc = run_testing_worker.main(
                        env={"DJANGO_WORKER_INDEX": "3", "DJANGO_WORKER_COUNT": "2"},
                        apps_file=str(apps_path),
                    )
                    self.assertEqual(rc, 1)

                with self.subTest(case="empty_apps_file"):
                    rc = run_testing_worker.main(
                        env={"DJANGO_WORKER_INDEX": "0", "DJANGO_WORKER_COUNT": "1"},
                        apps_file=str(empty_path),
                    )
                    self.assertEqual(rc, 1)

                with self.subTest(case="non_int_env"):
                    with self.assertRaisesRegex(ValueError, "invalid literal"):
                        run_testing_worker.main(
                            env={
                                "DJANGO_WORKER_INDEX": "abc",
                                "DJANGO_WORKER_COUNT": "1",
                            },
                            apps_file=str(apps_path),
                        )

                with self.subTest(case="valid_empty_shard"):
                    rc = run_testing_worker.main(
                        env={"DJANGO_WORKER_INDEX": "4", "DJANGO_WORKER_COUNT": "5"},
                        apps_file=str(apps_path),
                    )
                    self.assertEqual(rc, 0)

                mock_inst.assert_not_called()


class TestSuiteShellScripts(unittest.TestCase):
    def test_suite_scripts_normalize_backend_tests_env(self):
        for script_name in ("django_test_suite_5.2.sh", "django_test_suite_6.0.sh"):
            script_path = PACKAGE_DIR / script_name
            lines = script_path.read_text(encoding="utf-8").splitlines()

            env_lines = [
                (idx, line)
                for idx, line in enumerate(lines)
                if "RUNNING_SPANNER_BACKEND_TESTS" in line
            ]
            runtests_idx = None
            for idx, line in enumerate(lines):
                if "runtests.py" in line and runtests_idx is None:
                    runtests_idx = idx

            with self.subTest(script=script_name, check="ordering"):
                self.assertEqual(
                    len(env_lines),
                    1,
                    f"{script_name} must set RUNNING_SPANNER_BACKEND_TESTS exactly once",
                )
                self.assertIsNotNone(runtests_idx)
                self.assertLess(env_lines[0][0], runtests_idx)

            export_line = env_lines[0][1]
            for label, env_val, expected in (
                ("unset", None, "1"),
                ("empty", "", "1"),
                ("zero", "0", "0"),
                ("one", "1", "1"),
            ):
                with self.subTest(script=script_name, env=label):
                    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
                    if env_val is not None:
                        env["RUNNING_SPANNER_BACKEND_TESTS"] = env_val
                    proc = subprocess.run(
                        [
                            "sh",
                            "-c",
                            f'{export_line}; sh -c \'printf "%s" "$RUNNING_SPANNER_BACKEND_TESTS"\'',
                        ],
                        env=env,
                        capture_output=True,
                        text=True,
                        check=True,
                    )
                    self.assertEqual(proc.stdout, expected)
