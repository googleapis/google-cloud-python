#!/usr/bin/env python3

# Copyright 2020 Google LLC.
#
# Use of this source code is governed by a BSD-style
# license that can be found in the LICENSE file or at
# https://developers.google.com/open-source/licenses/bsd

"""Shard and run Django backend test apps against a temporary Spanner instance.

Invoked by the external nightly CI job rather than workflows in this repository.
"""

import math
import os
import random
import subprocess
import time

from google.cloud.spanner_v1 import Client

REGION = "regional-us-central1"


class TestInstance:
    """Context manager that provisions and deletes a temporary Spanner instance."""

    def __init__(self, worker_index=0):
        """Initialize the test instance manager for a worker shard.

        :type worker_index: int
        :param worker_index: Zero-based worker index included in the instance name.
        """
        self.worker_index = worker_index
        self._instance = None

    def __enter__(self):
        project = os.getenv(
            "GOOGLE_CLOUD_PROJECT",
            os.getenv("PROJECT_ID", "emulator-test-project"),
        )

        client = Client(project=project)
        config = f"{client.project_name}/instanceConfigs/{REGION}"
        name = f"sp-dj-test-{self.worker_index}-{int(time.time())}"

        self._instance = client.instance(name, config)
        created_op = self._instance.create()
        created_op.result(120)  # block until completion
        return name

    def __exit__(self, exc, exc_value, traceback):
        self._instance.delete()


def load_test_apps(path="django_test_apps.txt"):
    """Load non-empty, whitespace-trimmed Django test app names from ``path``."""
    with open(path, "r", encoding="utf-8") as file:
        return [line.strip() for line in file if line.strip()]


def select_worker_apps(all_apps, worker_index, worker_count):
    """Return the ceil-sized shard of ``all_apps`` assigned to ``worker_index``.

    :raises: :class:`ValueError` if ``worker_count <= 0`` or ``worker_index`` is
             outside ``[0, worker_count)``.
    """
    if worker_count <= 0:
        raise ValueError(f"worker_count must be positive, got {worker_count}")
    if worker_index < 0 or worker_index >= worker_count:
        raise ValueError(
            f"worker_index ({worker_index}) must be in [0, {worker_count})"
        )
    if not all_apps:
        return []

    apps_per_worker = math.ceil(len(all_apps) / worker_count)
    start_index = min(worker_index * apps_per_worker, len(all_apps))
    end_index = min(start_index + apps_per_worker, len(all_apps))
    return all_apps[start_index:end_index]


def build_suite_env(test_apps, instance_name, base_env=None):
    """Build the subprocess environment for running a Django test suite script."""
    env = dict(os.environ if base_env is None else base_env)
    env["DJANGO_TEST_APPS"] = " ".join(test_apps)
    env["SPANNER_TEST_INSTANCE"] = instance_name
    return env


def run_suite(suite, env):
    """Execute ``suite`` with ``bash`` and return its process exit code."""
    result = subprocess.run(["bash", suite], env=env, check=False)
    return result.returncode


def main(env=None, apps_file="django_test_apps.txt"):
    """Select this worker's app shard, run the test suite, and return its exit code."""
    effective_env = os.environ if env is None else env
    worker_index = int(effective_env.get("DJANGO_WORKER_INDEX", 0))
    worker_count = int(effective_env.get("DJANGO_WORKER_COUNT", 1))

    all_apps = load_test_apps(apps_file)
    if not all_apps:
        print(f"No test apps found in {apps_file}")
        return 1

    try:
        test_apps = select_worker_apps(all_apps, worker_index, worker_count)
    except ValueError as exc:
        print(exc)
        return 1

    print("test apps: ", test_apps)
    if not test_apps:
        return 0

    delay = random.randint(10, 60)
    print(f"creating instance with delay: {delay} seconds")
    time.sleep(delay)

    suite = effective_env.get("DJANGO_TEST_SUITE", "./django_test_suite_6.0.sh")
    with TestInstance(worker_index=worker_index) as instance_name:
        suite_env = build_suite_env(test_apps, instance_name, base_env=effective_env)
        return run_suite(suite, suite_env)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
