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
"""Centralized nox Python runtime constants and helpers for google-cloud-python."""

import pathlib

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

LOWEST_PYTHON: str = ALL_PYTHON[0]

SYSTEM_TEST_PYTHON_VERSIONS: tuple[str, ...] = ALL_PYTHON


def get_constraints_path(
    testing_dir: pathlib.Path,
    python_version: str,
    lowest_python_version: str = LOWEST_PYTHON,
    latest_python_versions: tuple[str, ...] = (
        DEFAULT_PYTHON_VERSION,
        PREVIEW_PYTHON_VERSION,
    ),
    *,
    include_default: bool = True,
) -> pathlib.Path | None:
    """Return the highest-priority constraints file that exists.

    Args:
        testing_dir: Directory containing package testing constraint files;
            injected so callers and tests stay decoupled from repo layout.
        python_version: Active nox session Python version (e.g. ``"3.12"``) used
            to match per-version overrides or role-based files.
        lowest_python_version: Python version eligible for
            ``constraints-lowest.txt`` lower-bound pins. Defaults to
            ``LOWEST_PYTHON``.
        latest_python_versions: Python versions eligible for
            ``constraints-latest.txt`` latest-major-version floors. Defaults to
            ``(DEFAULT_PYTHON_VERSION, PREVIEW_PYTHON_VERSION)``.
        include_default: Whether to fall back to ``constraints-default.txt``.
            Callers resolving lower-bound pin files should pass ``False`` so a
            missing ``constraints-lowest.txt`` fails loudly instead of silently
            resolving to unpinned defaults.

    Returns:
        Path to the highest-priority regular constraints file, or ``None`` if
        no matching constraints file exists.
    """
    # Honor explicit per-version overrides (and legacy constraints-3.xx.txt files) first.
    version_file = testing_dir / f"constraints-{python_version}.txt"
    if version_file.is_file():
        return version_file

    # Restrict lower-bound == pins to the lowest supported Python version.
    if python_version == lowest_python_version:
        lowest_file = testing_dir / "constraints-lowest.txt"
        if lowest_file.is_file():
            return lowest_file

    # Enforce latest-major-version >= floors on recent/preview runtimes.
    if python_version in latest_python_versions:
        latest_file = testing_dir / "constraints-latest.txt"
        if latest_file.is_file():
            return latest_file

    # Fall back to shared unpinned defaults unless disabled by lower-bound callers.
    if include_default:
        default_file = testing_dir / "constraints-default.txt"
        if default_file.is_file():
            return default_file

    return None
