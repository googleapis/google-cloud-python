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
#
"""Centralized nox Python runtime constants for google-cloud-python."""

BASE_PYTHON: tuple[str, ...] = (
    "3.10",
    "3.11",
    "3.12",
    "3.13",
    "3.14",
    "3.15",
)

DEFAULT_PYTHON_VERSION: str = "3.14"

PREVIEW_PYTHON_VERSION: str = "3.15"

ALL_PYTHON: tuple[str, ...] = BASE_PYTHON

SYSTEM_TEST_PYTHON_VERSIONS: tuple[str, ...] = ALL_PYTHON


def get_constraints_path(
    testing_dir: pathlib.Path,
    python_version: str,
    lowest_python_version: str = ALL_PYTHON[0],
) -> pathlib.Path | None:
    """Return the highest-priority constraints file that exists."""
    version_file = testing_dir / f"constraints-{python_version}.txt"
    if version_file.exists():
        return version_file

    if python_version == lowest_python_version:
        lowest_file = testing_dir / "constraints-lowest.txt"
        if lowest_file.exists():
            return lowest_file

    default_file = testing_dir / "constraints-default.txt"
    if default_file.exists():
        return default_file

    return None
