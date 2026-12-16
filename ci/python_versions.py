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
"""Centralized Python runtime constants for CI scripts and workflows."""

# Supported GA Python versions in ascending order (oldest -> newest).
ALL_PYTHON: tuple[str, ...] = (
    "3.10",
    "3.11",
    "3.12",
    "3.13",
    "3.14",
    "3.15",
)

LOWEST_PYTHON: str = ALL_PYTHON[0]

# Default runtime for lint/format/docs/uv builds (explicit for CI tooling stability,
# independent of ALL_PYTHON[-1] so adding a new GA version doesn't auto-bump tooling).
DEFAULT_PYTHON_VERSION: str = "3.15"

# Active preview/RC runtime (e.g., "3.16" once RC starts).
PREVIEW_PYTHON_VERSION: str = "3.15"
