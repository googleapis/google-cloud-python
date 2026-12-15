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

# GA Python versions in ascending order (oldest -> newest).
BASE_PYTHON: tuple[str, ...] = (
    "3.10",
    "3.11",
    "3.12",
    "3.13",
    "3.14",
    "3.15",
)

# Default runtime for lint/format/docs: newest GA version.
DEFAULT_PYTHON_VERSION: str = BASE_PYTHON[-1]

# Active preview/RC runtime (~9 months before GA), or BASE_PYTHON[-1] between cycles.
PREVIEW_PYTHON_VERSION: str = "3.15"

# All runtimes run by nox: GA versions plus preview when a new RC is active.
ALL_PYTHON: tuple[str, ...] = (
    BASE_PYTHON
    if PREVIEW_PYTHON_VERSION in BASE_PYTHON
    else (*BASE_PYTHON, PREVIEW_PYTHON_VERSION)
)

LOWEST_PYTHON: str = ALL_PYTHON[0]

# System tests run on GA versions only (exclude active preview/RC runtimes).
SYSTEM_TEST_PYTHON_VERSIONS: tuple[str, ...] = BASE_PYTHON
