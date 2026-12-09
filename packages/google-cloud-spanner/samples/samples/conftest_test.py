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

import os
import subprocess
import sys
import textwrap

import pytest

import conftest

_TEST_PROJECT = "sample-test-project"
_TEST_PROJECT_NAME = f"projects/{_TEST_PROJECT}"
_SUBPROCESS_TIMEOUT_SECONDS = 30
_EXPECTED_NAM3_KMS_KEYS = ",".join(
    f"projects/{_TEST_PROJECT}/locations/{region}"
    "/keyRings/spanner-test-keyring/cryptoKeys/spanner-test-cmek"
    for region in ("us-east1", "us-east4", "us-central1")
)


def _run_conftest_pytest(tmp_path, sample_region_env=None, kms_key_region_env=None):
    """Run an isolated child pytest session loading this directory's conftest."""
    samples_dir = os.path.dirname(os.path.abspath(__file__))
    child_env = dict(os.environ)
    # Scrub inherited CI vars so default-region tests stay hermetic and child
    # runs cannot inherit --junitxml options that overwrite parent reports.
    child_env.pop(conftest.SAMPLE_REGION_ENV_VAR, None)
    child_env.pop(conftest.SAMPLE_KMS_KEY_REGION_ENV_VAR, None)
    child_env.pop("PYTEST_ADDOPTS", None)

    # Child pytest runs with cwd=tmp_path, so make relative entries absolute.
    inherited_paths = [
        os.path.abspath(path)
        for path in child_env.get("PYTHONPATH", "").split(os.pathsep)
        if path
    ]
    child_env["PYTHONPATH"] = os.pathsep.join([samples_dir, *inherited_paths])
    if sample_region_env is not None:
        child_env[conftest.SAMPLE_REGION_ENV_VAR] = sample_region_env
    if kms_key_region_env is not None:
        child_env[conftest.SAMPLE_KMS_KEY_REGION_ENV_VAR] = kms_key_region_env

    return subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-s",
            "--tb=short",
            "-p",
            "conftest",
            "-p",
            "no:cacheprovider",
            "--rootdir",
            str(tmp_path),
            str(tmp_path),
        ],
        cwd=str(tmp_path),
        env=child_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=_SUBPROCESS_TIMEOUT_SECONDS,
    )


def _parse_kv_output(output):
    """Extract deterministic KEY=VALUE lines emitted by child pytest probes."""
    values = {}
    for line in output.splitlines():
        if "=" in line:
            # pytest -q -s prints the prior test's "." progress marker on the
            # same line as the next module's first print.
            key, value = line.lstrip(".").split("=", 1)
            if key.isupper():
                values[key] = value
    return values


def _write_wiring_probe_module(tmp_path, filename="test_wiring.py"):
    """Write a minimal test module that stubs spanner_client at session scope."""
    module_code = textwrap.dedent(
        f"""\
        from types import SimpleNamespace
        import pytest

        @pytest.fixture(scope="session")
        def spanner_client():
            return SimpleNamespace(
                project="{_TEST_PROJECT}",
                project_name="{_TEST_PROJECT_NAME}",
            )

        def test_resolved_fixtures(
            sample_region,
            sample_kms_key_region,
            instance_config,
            kms_key_name,
            multi_region_instance_config,
            kms_key_names,
        ):
            print(f"SAMPLE_REGION={{sample_region}}")
            print(f"SAMPLE_KMS_KEY_REGION={{sample_kms_key_region}}")
            print(f"INSTANCE_CONFIG={{instance_config}}")
            print(f"KMS_KEY_NAME={{kms_key_name}}")
            print(f"MULTI_REGION_CONFIG={{multi_region_instance_config}}")
            print(f"KMS_KEY_NAMES={{','.join(kms_key_names)}}")
        """
    )
    (tmp_path / filename).write_text(module_code, encoding="utf-8")


@pytest.mark.parametrize(
    (
        "sample_region_env",
        "kms_key_region_env",
        "expected_region",
        "expected_kms_region",
    ),
    [
        (None, None, "regional-us-central1", "us-central1"),
        ("", "", "regional-us-central1", "us-central1"),
        ("regional-us-east1", "us-east1", "regional-us-east1", "us-east1"),
        ("regional-us-east1", None, "regional-us-east1", "us-central1"),
        (None, "us-east1", "regional-us-central1", "us-east1"),
    ],
)
def test_fixtures_region_wiring(
    tmp_path,
    sample_region_env,
    kms_key_region_env,
    expected_region,
    expected_kms_region,
):
    _write_wiring_probe_module(tmp_path)
    result = _run_conftest_pytest(
        tmp_path,
        sample_region_env=sample_region_env,
        kms_key_region_env=kms_key_region_env,
    )

    assert result.returncode == 0, result.stdout
    values = _parse_kv_output(result.stdout)
    assert values["SAMPLE_REGION"] == expected_region
    assert values["SAMPLE_KMS_KEY_REGION"] == expected_kms_region
    assert (
        values["INSTANCE_CONFIG"]
        == f"{_TEST_PROJECT_NAME}/instanceConfigs/{expected_region}"
    )
    assert values["KMS_KEY_NAME"] == (
        f"projects/{_TEST_PROJECT}/locations/{expected_kms_region}"
        "/keyRings/spanner-test-keyring/cryptoKeys/spanner-test-cmek"
    )
    assert values["MULTI_REGION_CONFIG"] == f"{_TEST_PROJECT_NAME}/instanceConfigs/nam3"
    assert values["KMS_KEY_NAMES"] == _EXPECTED_NAM3_KMS_KEYS


def test_fixtures_session_region_immutability(tmp_path):
    mod1_code = textwrap.dedent(
        f"""\
        import os
        from types import SimpleNamespace
        import pytest

        @pytest.fixture(scope="session")
        def spanner_client():
            return SimpleNamespace(
                project="{_TEST_PROJECT}",
                project_name="{_TEST_PROJECT_NAME}",
            )

        def test_mutate_env_after_session_init(instance_config, kms_key_name):
            print(f"MOD1_INSTANCE_CONFIG={{instance_config}}")
            print(f"MOD1_KMS_KEY_NAME={{kms_key_name}}")
            os.environ["{conftest.SAMPLE_REGION_ENV_VAR}"] = "regional-europe-west1"
            os.environ["{conftest.SAMPLE_KMS_KEY_REGION_ENV_VAR}"] = "europe-west1"
        """
    )
    mod2_code = textwrap.dedent(
        f"""\
        from types import SimpleNamespace
        import pytest

        @pytest.fixture(scope="session")
        def spanner_client():
            return SimpleNamespace(
                project="{_TEST_PROJECT}",
                project_name="{_TEST_PROJECT_NAME}",
            )

        def test_fixtures_keep_session_regions(instance_config, kms_key_name):
            print(f"MOD2_INSTANCE_CONFIG={{instance_config}}")
            print(f"MOD2_KMS_KEY_NAME={{kms_key_name}}")
        """
    )
    (tmp_path / "test_01_mutate.py").write_text(mod1_code, encoding="utf-8")
    (tmp_path / "test_02_verify.py").write_text(mod2_code, encoding="utf-8")

    result = _run_conftest_pytest(
        tmp_path,
        sample_region_env="regional-us-east1",
        kms_key_region_env="us-east1",
    )
    assert result.returncode == 0, result.stdout
    values = _parse_kv_output(result.stdout)
    assert (
        values["MOD1_INSTANCE_CONFIG"]
        == f"{_TEST_PROJECT_NAME}/instanceConfigs/regional-us-east1"
    )
    assert (
        values["MOD2_INSTANCE_CONFIG"]
        == f"{_TEST_PROJECT_NAME}/instanceConfigs/regional-us-east1"
    )
    expected_kms = (
        f"projects/{_TEST_PROJECT}/locations/us-east1"
        "/keyRings/spanner-test-keyring/cryptoKeys/spanner-test-cmek"
    )
    assert values["MOD1_KMS_KEY_NAME"] == expected_kms
    assert values["MOD2_KMS_KEY_NAME"] == expected_kms


def test_fixtures_default_region_ignores_outer_env(tmp_path, monkeypatch):
    monkeypatch.setenv(conftest.SAMPLE_REGION_ENV_VAR, "regional-us-east1")
    monkeypatch.setenv(conftest.SAMPLE_KMS_KEY_REGION_ENV_VAR, "us-east1")
    _write_wiring_probe_module(tmp_path)

    result = _run_conftest_pytest(
        tmp_path, sample_region_env=None, kms_key_region_env=None
    )
    assert result.returncode == 0, result.stdout
    values = _parse_kv_output(result.stdout)
    assert values["SAMPLE_REGION"] == "regional-us-central1"
    assert values["SAMPLE_KMS_KEY_REGION"] == "us-central1"
    assert (
        values["INSTANCE_CONFIG"]
        == f"{_TEST_PROJECT_NAME}/instanceConfigs/regional-us-central1"
    )
    assert values["KMS_KEY_NAME"] == (
        f"projects/{_TEST_PROJECT}/locations/us-central1"
        "/keyRings/spanner-test-keyring/cryptoKeys/spanner-test-cmek"
    )
