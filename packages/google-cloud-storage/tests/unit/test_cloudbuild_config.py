# Copyright 2026 Google LLC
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
import re
import stat
import subprocess
import textwrap
from pathlib import Path
from types import MappingProxyType

import pytest

CLOUDBUILD_DIR = Path(__file__).resolve().parents[2] / "cloudbuild"
ZB_CLOUDBUILD_YAML = CLOUDBUILD_DIR / "zb-system-tests-cloudbuild.yaml"
RUN_RAPID_TESTS_SH = CLOUDBUILD_DIR / "run_rapid_tests.sh"

VALID_STEP_ENV = MappingProxyType(
    {
        "VM_NAME": "py-sdk-sys-test-12345678",
        "ZONE": "us-central1-a",
        "ULIMIT": "10000",
        "COMMIT_SHA": "0123456789abcdef0123456789abcdef01234567",
        "ZONAL_BUCKET": "example-zonal-bucket",
        "CROSS_REGION_BUCKET": "example-cross-region-bucket",
    }
)

DELETE_VM_CALL = (
    "compute",
    "instances",
    "delete",
    "py-sdk-sys-test-12345678",
    "--zone=us-central1-a",
    "--quiet",
)


def _extract_step_block(yaml_text, step_id):
    match = re.search(
        rf'^[ \t]*id:[ \t]*"{re.escape(step_id)}"[ \t]*\n(.*?)(?=^[ \t]*-[ \t]+name:|\Z)',
        yaml_text,
        flags=re.MULTILINE | re.DOTALL,
    )
    assert match is not None
    return match.group(1)


def _extract_step_env(step_block):
    match = re.search(
        r"^([ \t]*)env:[ \t]*\n((?:\1[ \t]+-[ \t]+.*\n?)*)",
        step_block,
        flags=re.MULTILINE,
    )
    assert match is not None
    return re.findall(
        r'^[ \t]*-[ \t]+["\']?([^"\'\n]+)["\']?[ \t]*$',
        match.group(2),
        flags=re.MULTILINE,
    )


def _extract_step_bash_script(step_block):
    match = re.search(
        r'^([ \t]*)args:[ \t]*\n\1[ \t]+-[ \t]+"-c"[ \t]*\n'
        r"(\1[ \t]+)-[ \t]+\|[ \t]*\n"
        r"((?:(?:\2[ \t]+.*|[ \t]*)\n?)*)",
        step_block,
        flags=re.MULTILINE,
    )
    assert match is not None
    return textwrap.dedent(match.group(3))


def _create_gcloud_stub(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log_file = tmp_path / "gcloud_calls.log"
    gcloud_stub = bin_dir / "gcloud"
    gcloud_stub.write_text(
        "#!/usr/bin/env bash\n"
        f'printf "%s\\037" "$@" >> "{log_file}"\n'
        f'printf "\\n" >> "{log_file}"\n'
        "exit 0\n",
        encoding="utf-8",
    )
    gcloud_stub.chmod(gcloud_stub.stat().st_mode | stat.S_IEXEC)
    return bin_dir, log_file


def _read_gcloud_calls(log_file):
    if not log_file.exists():
        return []
    return [
        tuple(line.removesuffix("\x1f").split("\x1f"))
        for line in log_file.read_text(encoding="utf-8").splitlines()
    ]


def _run_step_script(tmp_path, step_env):
    step_block = _extract_step_block(
        ZB_CLOUDBUILD_YAML.read_text(encoding="utf-8"),
        "run-tests-and-delete-vm",
    )
    script = _extract_step_bash_script(step_block).replace("$$", "$")
    bin_dir, log_file = _create_gcloud_stub(tmp_path)
    env = {
        "PATH": f"{bin_dir}:{os.environ.get('PATH', '/usr/bin:/bin')}",
        **step_env,
    }
    result = subprocess.run(
        ["bash", "-c", script],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    return result, _read_gcloud_calls(log_file)


def test_zb_system_tests_step_binds_substitutions_via_env():
    step_block = _extract_step_block(
        ZB_CLOUDBUILD_YAML.read_text(encoding="utf-8"),
        "run-tests-and-delete-vm",
    )
    env_entries = set(_extract_step_env(step_block))
    expected_bindings = {
        "VM_NAME=${_VM_NAME}",
        "ZONE=${_ZONE}",
        "ULIMIT=${_ULIMIT}",
        "COMMIT_SHA=${COMMIT_SHA}",
        "ZONAL_BUCKET=${_ZONAL_BUCKET}",
        "CROSS_REGION_BUCKET=${_CROSS_REGION_BUCKET}",
    }
    assert expected_bindings.issubset(env_entries)

    script = _extract_step_bash_script(step_block)
    assert "$" not in script.replace("$$", "")
    assert re.findall(r"\$\{?_[A-Z0-9_]+\b", script) == []


@pytest.mark.parametrize(
    ("env_var", "invalid_value", "expected_calls"),
    [
        ("VM_NAME", "invalid_vm_name", []),
        ("ZONE", "us-central1-a extra", []),
        ("ULIMIT", "not-a-number", [DELETE_VM_CALL]),
        ("COMMIT_SHA", "not-a-hex-sha", [DELETE_VM_CALL]),
        ("ZONAL_BUCKET", "INVALID_BUCKET", [DELETE_VM_CALL]),
        ("CROSS_REGION_BUCKET", "bucket with spaces", [DELETE_VM_CALL]),
    ],
)
def test_zb_system_tests_step_rejects_invalid_parameters(
    tmp_path, env_var, invalid_value, expected_calls
):
    step_env = {**VALID_STEP_ENV, env_var: invalid_value}
    result, calls = _run_step_script(tmp_path, step_env)

    assert result.returncode != 0
    assert f"Invalid {env_var}" in result.stderr
    assert calls == expected_calls


@pytest.mark.parametrize(
    ("overrides", "expected_command"),
    [
        (
            {},
            "ulimit -n 10000; "
            "COMMIT_SHA=0123456789abcdef0123456789abcdef01234567 "
            "_RAPID_BUCKET=example-zonal-bucket "
            "CROSS_REGION_BUCKET=example-cross-region-bucket "
            "bash run_rapid_tests.sh",
        ),
        (
            {"COMMIT_SHA": "", "ZONAL_BUCKET": "", "CROSS_REGION_BUCKET": ""},
            "ulimit -n 10000; "
            "COMMIT_SHA='' _RAPID_BUCKET='' CROSS_REGION_BUCKET='' "
            "bash run_rapid_tests.sh",
        ),
    ],
)
def test_zb_system_tests_step_runs_with_valid_parameters(
    tmp_path, overrides, expected_command
):
    step_env = {**VALID_STEP_ENV, **overrides}
    result, calls = _run_step_script(tmp_path, step_env)

    assert result.returncode == 0, result.stderr
    assert calls == [
        (
            "compute",
            "ssh",
            "py-sdk-sys-test-12345678",
            "--zone=us-central1-a",
            "--internal-ip",
            "--ssh-key-file=/workspace/.ssh/google_compute_engine",
            "--command=echo VM is ready",
        ),
        (
            "compute",
            "scp",
            "packages/google-cloud-storage/cloudbuild/run_rapid_tests.sh",
            "/workspace/google-cloud-storage.tar.gz",
            "py-sdk-sys-test-12345678:~",
            "--zone=us-central1-a",
            "--internal-ip",
            "--ssh-key-file=/workspace/.ssh/google_compute_engine",
        ),
        (
            "compute",
            "ssh",
            "py-sdk-sys-test-12345678",
            "--zone=us-central1-a",
            "--internal-ip",
            "--ssh-key-file=/workspace/.ssh/google_compute_engine",
            f"--command={expected_command}",
        ),
        DELETE_VM_CALL,
    ]


def test_run_rapid_tests_quotes_exported_variables():
    script_text = RUN_RAPID_TESTS_SH.read_text(encoding="utf-8")
    assert 'export RAPID_BUCKET="${_RAPID_BUCKET:-}"' in script_text
    assert 'export CROSS_REGION_BUCKET="${CROSS_REGION_BUCKET:-}"' in script_text
    assert '"${CURRENT_ULIMIT}"' in script_text

    result = subprocess.run(
        ["bash", "-n", str(RUN_RAPID_TESTS_SH)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
