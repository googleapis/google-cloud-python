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

import pytest

_REPO_ROOT = str(pathlib.Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import nox_core  # noqa: E402


def test_python_version_constants_invariants():
    assert isinstance(nox_core.BASE_PYTHON, tuple)
    assert isinstance(nox_core.ALL_PYTHON, tuple)
    assert nox_core.ALL_PYTHON == nox_core.BASE_PYTHON
    assert nox_core.LOWEST_PYTHON == nox_core.ALL_PYTHON[0]
    assert nox_core.DEFAULT_PYTHON_VERSION in nox_core.ALL_PYTHON
    assert nox_core.PREVIEW_PYTHON_VERSION in nox_core.ALL_PYTHON
    assert nox_core.SYSTEM_TEST_PYTHON_VERSIONS == nox_core.ALL_PYTHON


@pytest.mark.parametrize(
    ("existing_files", "python_version", "include_default", "expected"),
    [
        # Per-version override beats lowest, latest, and default.
        (
            [
                "constraints-3.10.txt",
                "constraints-lowest.txt",
                "constraints-default.txt",
            ],
            "3.10",
            True,
            "constraints-3.10.txt",
        ),
        # Lowest version resolves to constraints-lowest.txt when no override exists.
        (
            ["constraints-lowest.txt", "constraints-default.txt"],
            "3.10",
            True,
            "constraints-lowest.txt",
        ),
        # Non-lowest version skips constraints-lowest.txt and falls back to default.
        (
            ["constraints-lowest.txt", "constraints-default.txt"],
            "3.12",
            True,
            "constraints-default.txt",
        ),
        # Latest stable/preview versions prefer constraints-latest.txt over default.
        (
            ["constraints-latest.txt", "constraints-default.txt"],
            "3.14",
            True,
            "constraints-latest.txt",
        ),
        (
            ["constraints-latest.txt", "constraints-default.txt"],
            "3.15",
            True,
            "constraints-latest.txt",
        ),
        # Non-latest version skips constraints-latest.txt and falls back to default.
        (
            ["constraints-latest.txt", "constraints-default.txt"],
            "3.12",
            True,
            "constraints-default.txt",
        ),
        # Lower-bound callers pass include_default=False so missing lowest fails loudly.
        (
            ["constraints-default.txt"],
            "3.10",
            False,
            None,
        ),
        # Empty directory returns None.
        ([], "3.12", True, None),
    ],
)
def test_get_constraints_path(
    tmp_path: pathlib.Path,
    existing_files: list[str],
    python_version: str,
    include_default: bool,
    expected: str | None,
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
    expected_path = tmp_path / expected if expected is not None else None
    assert result == expected_path


def test_get_constraints_path_ignores_directories(tmp_path: pathlib.Path):
    (tmp_path / "constraints-3.12.txt").mkdir()
    (tmp_path / "constraints-default.txt").write_text("", encoding="utf-8")

    result = nox_core.get_constraints_path(tmp_path, "3.12")
    assert result == tmp_path / "constraints-default.txt"
