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
"""Validate a package's Requires-Python against ALL_PYTHON.

Exit codes:
    0: Run unit tests for the requested PY_VERSION.
    10: Skip unit tests because PY_VERSION is LOWEST_PYTHON and the
        package already excludes it via Requires-Python (e.g. >=3.11).
    1: Error — PY_VERSION is unsupported, a non-EOL Python version in
       ALL_PYTHON[1:] is excluded by Requires-Python, or Requires-Python
       could not be parsed.
"""

import ast
import configparser
import pathlib
import re
import sys

try:
    import tomllib  # Python 3.11+
except ImportError:
    tomllib = None

from packaging.specifiers import InvalidSpecifier, SpecifierSet

_CI_DIR = str(pathlib.Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

from python_versions import ALL_PYTHON, LOWEST_PYTHON

SKIP_EXIT_CODE = 10

_PYPROJECT_REQUIRES_PYTHON_RE = re.compile(
    r'^\s*requires-python\s*=\s*["\']([^"\']+)["\']',
    re.MULTILINE,
)
_SETUP_PY_REQUIRES_PYTHON_RE = re.compile(
    r'^\s*python_requires\s*=\s*["\']([^"\']+)["\']',
    re.MULTILINE,
)


def _extract_requires_python(pkg_dir: pathlib.Path) -> str | None:
    """Extracts Requires-Python from package metadata, or None if undeclared."""
    pyproject = pkg_dir / "pyproject.toml"
    if pyproject.is_file():
        text = pyproject.read_text(encoding="utf-8")
        if tomllib is not None:
            pyproject_data = tomllib.loads(text)
            project = pyproject_data.get("project")
            requires_python = (
                project.get("requires-python") if isinstance(project, dict) else None
            )
            if isinstance(requires_python, str):
                return requires_python
        else:
            match = _PYPROJECT_REQUIRES_PYTHON_RE.search(text)
            if match:
                return match.group(1)

    setup_py = pkg_dir / "setup.py"
    if setup_py.is_file():
        text = setup_py.read_text(encoding="utf-8")
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    for kw in node.keywords:
                        if (
                            kw.arg == "python_requires"
                            and isinstance(kw.value, ast.Constant)
                            and isinstance(kw.value.value, str)
                        ):
                            return kw.value.value
        except SyntaxError:
            # Fall back to anchored regex only when setup.py cannot be parsed as AST.
            match = _SETUP_PY_REQUIRES_PYTHON_RE.search(text)
            if match:
                return match.group(1)

    setup_cfg = pkg_dir / "setup.cfg"
    if setup_cfg.is_file():
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(setup_cfg, encoding="utf-8")
        requires_python = parser.get("options", "python_requires", fallback=None)
        if requires_python is not None:
            return requires_python.strip()

    return None


def check_package(pkg_dir: pathlib.Path, py_version: str) -> int:
    """Validates a package's Requires-Python against the requested runtime.

    Args:
        pkg_dir: Path to the package root directory.
        py_version: Target Python minor version (e.g., "3.10").

    Returns:
        0 to run tests, SKIP_EXIT_CODE to skip LOWEST_PYTHON, or 1 on error.
    """
    if py_version not in ALL_PYTHON:
        print(f"ERROR: Unsupported PY_VERSION {py_version!r}.", file=sys.stderr)
        return 1

    try:
        requires_python = _extract_requires_python(pkg_dir)
    except (ValueError, configparser.Error) as exc:
        print(
            f"ERROR: Failed to parse package metadata in {pkg_dir}: {exc}",
            file=sys.stderr,
        )
        return 1

    if not requires_python:
        return 0

    try:
        spec = SpecifierSet(requires_python)
    except InvalidSpecifier as exc:
        print(
            f"ERROR: Invalid Requires-Python {requires_python!r} in {pkg_dir}: {exc}",
            file=sys.stderr,
        )
        return 1

    missing_non_eol = [version for version in ALL_PYTHON[1:] if version not in spec]
    if missing_non_eol:
        print(
            f"ERROR: {pkg_dir.name} declares python_requires={requires_python!r}, which excludes "
            f"supported Python version(s) {missing_non_eol}.",
            file=sys.stderr,
        )
        return 1

    if py_version == LOWEST_PYTHON and py_version not in spec:
        print(
            f"::warning::Skipping unit-{py_version} for {pkg_dir.name}: "
            f"package declares python_requires={requires_python!r} (excludes LOWEST_PYTHON={py_version})."
        )
        return SKIP_EXIT_CODE

    return 0


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: check_python_requires.py <py_version>", file=sys.stderr)
        return 1
    return check_package(pathlib.Path.cwd(), sys.argv[1])


if __name__ == "__main__":
    sys.exit(main())
