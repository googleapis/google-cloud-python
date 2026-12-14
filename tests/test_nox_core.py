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

import pathlib
import sys
from collections.abc import Sequence

import pytest

_REPO_ROOT = str(pathlib.Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import nox_core  # noqa: E402


def test_python_version_constants_invariants():
    assert isinstance(nox_core.BASE_PYTHON, tuple)
    assert isinstance(nox_core.ALL_PYTHON, tuple)
    assert len(nox_core.ALL_PYTHON) > 0
    assert len(nox_core.ALL_PYTHON) == len(set(nox_core.ALL_PYTHON))
    assert nox_core.ALL_PYTHON == nox_core.BASE_PYTHON
    assert nox_core.LOWEST_PYTHON == nox_core.ALL_PYTHON[0]
    assert nox_core.DEFAULT_PYTHON_VERSION in nox_core.ALL_PYTHON
    assert nox_core.PREVIEW_PYTHON_VERSION in nox_core.ALL_PYTHON
    assert nox_core.DEFAULT_PYTHON_VERSION != nox_core.PREVIEW_PYTHON_VERSION
    assert nox_core.SYSTEM_TEST_PYTHON_VERSIONS == nox_core.ALL_PYTHON


@pytest.mark.parametrize(
    ("existing_files", "python_version", "include_default", "expected_filename"),
    [
        pytest.param(
            [
                "constraints-3.10.txt",
                "constraints-lowest.txt",
                "constraints-default.txt",
            ],
            "3.10",
            True,
            "constraints-3.10.txt",
            id="per_version_override_beats_lowest_and_default",
        ),
        pytest.param(
            [
                "constraints-3.14.txt",
                "constraints-latest.txt",
                "constraints-default.txt",
            ],
            "3.14",
            True,
            "constraints-3.14.txt",
            id="per_version_override_beats_latest_and_default",
        ),
        pytest.param(
            ["constraints-lowest.txt", "constraints-default.txt"],
            "3.10",
            True,
            "constraints-lowest.txt",
            id="lowest_version_uses_constraints_lowest",
        ),
        pytest.param(
            ["constraints-lowest.txt", "constraints-default.txt"],
            "3.10",
            False,
            "constraints-lowest.txt",
            id="include_default_false_still_resolves_lowest",
        ),
        pytest.param(
            ["constraints-lowest.txt", "constraints-default.txt"],
            "3.12",
            True,
            "constraints-default.txt",
            id="non_lowest_skips_lowest_and_uses_default",
        ),
        pytest.param(
            ["constraints-latest.txt", "constraints-default.txt"],
            "3.14",
            True,
            "constraints-latest.txt",
            id="latest_stable_uses_constraints_latest",
        ),
        pytest.param(
            ["constraints-latest.txt", "constraints-default.txt"],
            "3.15",
            True,
            "constraints-latest.txt",
            id="preview_version_uses_constraints_latest",
        ),
        pytest.param(
            ["constraints-latest.txt", "constraints-default.txt"],
            "3.12",
            True,
            "constraints-default.txt",
            id="non_latest_skips_latest_and_uses_default",
        ),
    ],
)
def test_get_constraints_path_resolves_priority(
    tmp_path: pathlib.Path,
    existing_files: Sequence[str],
    python_version: str,
    include_default: bool,
    expected_filename: str,
):
    for filename in existing_files:
        (tmp_path / filename).write_text("", encoding="utf-8")

    result = nox_core.get_constraints_path(
        tmp_path,
        python_version,
        lowest_python_version="3.10",
        latest_python_versions=("3.14", "3.15"),
        include_default=include_default,
    )

    assert result == tmp_path / expected_filename


@pytest.mark.parametrize(
    ("existing_files", "python_version", "include_default"),
    [
        pytest.param(
            ["constraints-default.txt"],
            "3.10",
            False,
            id="include_default_false_skips_default",
        ),
        pytest.param(
            [],
            "3.12",
            True,
            id="empty_directory_returns_none",
        ),
    ],
)
def test_get_constraints_path_returns_none(
    tmp_path: pathlib.Path,
    existing_files: Sequence[str],
    python_version: str,
    include_default: bool,
):
    for filename in existing_files:
        (tmp_path / filename).write_text("", encoding="utf-8")

    result = nox_core.get_constraints_path(
        tmp_path,
        python_version,
        lowest_python_version="3.10",
        latest_python_versions=("3.14", "3.15"),
        include_default=include_default,
    )

    assert result is None


@pytest.mark.parametrize(
    ("existing_files", "python_version", "expected_filename"),
    [
        pytest.param(
            ["constraints-lowest.txt"],
            nox_core.LOWEST_PYTHON,
            "constraints-lowest.txt",
            id="default_lowest_python",
        ),
        pytest.param(
            ["constraints-latest.txt"],
            nox_core.DEFAULT_PYTHON_VERSION,
            "constraints-latest.txt",
            id="default_stable_python",
        ),
        pytest.param(
            ["constraints-latest.txt"],
            nox_core.PREVIEW_PYTHON_VERSION,
            "constraints-latest.txt",
            id="default_preview_python",
        ),
    ],
)
def test_get_constraints_path_uses_module_defaults(
    tmp_path: pathlib.Path,
    existing_files: Sequence[str],
    python_version: str,
    expected_filename: str,
):
    for filename in existing_files:
        (tmp_path / filename).write_text("", encoding="utf-8")

    result = nox_core.get_constraints_path(tmp_path, python_version)

    assert result == tmp_path / expected_filename


def test_get_constraints_path_missing_testing_dir_returns_none(tmp_path: pathlib.Path):
    result = nox_core.get_constraints_path(tmp_path / "missing", "3.12")

    assert result is None


@pytest.mark.parametrize(
    ("dir_name", "fallback_file", "python_version", "expected_filename"),
    [
        pytest.param(
            "constraints-3.12.txt",
            "constraints-default.txt",
            "3.12",
            "constraints-default.txt",
            id="ignores_version_directory",
        ),
        pytest.param(
            "constraints-lowest.txt",
            "constraints-default.txt",
            nox_core.LOWEST_PYTHON,
            "constraints-default.txt",
            id="ignores_lowest_directory",
        ),
        pytest.param(
            "constraints-latest.txt",
            "constraints-default.txt",
            nox_core.DEFAULT_PYTHON_VERSION,
            "constraints-default.txt",
            id="ignores_latest_directory",
        ),
        pytest.param(
            "constraints-default.txt",
            None,
            "3.12",
            None,
            id="ignores_default_directory",
        ),
    ],
)
def test_get_constraints_path_ignores_directories(
    tmp_path: pathlib.Path,
    dir_name: str,
    fallback_file: str | None,
    python_version: str,
    expected_filename: str | None,
):
    (tmp_path / dir_name).mkdir()
    if fallback_file is not None:
        (tmp_path / fallback_file).write_text("", encoding="utf-8")

    result = nox_core.get_constraints_path(tmp_path, python_version)

    expected_path = (
        tmp_path / expected_filename if expected_filename is not None else None
    )
    assert result == expected_path
