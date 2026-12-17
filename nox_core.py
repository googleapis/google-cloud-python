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
"""Centralized nox configuration and shared helpers for google-cloud-python."""

import pathlib
from typing import Any

import nox

CONSTRAINTS_FILE = pathlib.Path(__file__).resolve().parent / "nox-constraints.txt"

ALL_PYTHON = (
    "3.10",
    "3.11",
    "3.12",
    "3.13",
    "3.14",
    "3.15",
)

DEFAULT_PYTHON_VERSION = "3.14"

PREVIEW_PYTHON_VERSION = "3.15"


def _lint_setup_py(session: nox.Session) -> None:
    """Verify that setup.py is valid (including RST check)."""
    session.log("Running shared nox_core.lint_setup_py")
    session.install(
        "-c",
        str(CONSTRAINTS_FILE),
        "setuptools",
        "docutils",
        "pygments",
    )
    session.run("python", "setup.py", "check", "--restructuredtext", "--strict")


_SHARED_SESSIONS: dict[str, tuple[Any, dict[str, Any]]] = {
    "lint_setup_py": (_lint_setup_py, {"python": DEFAULT_PYTHON_VERSION}),
}


def register_sessions(
    namespace: dict[str, Any],
    skip: set[str] | None = None,
) -> None:
    """Register shared nox sessions into a package noxfile's module globals."""
    excluded = skip or set()
    for name, (func, kwargs) in _SHARED_SESSIONS.items():
        if name not in excluded:
            namespace[name] = nox.session(name=name, **kwargs)(func)
