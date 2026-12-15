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
"""Validate a package's Requires-Python against nox_core.ALL_PYTHON.

Exit codes:
    0: Run unit tests for the requested PY_VERSION.
    10: Skip unit tests because PY_VERSION is nox_core.LOWEST_PYTHON and the
        package already excludes it via Requires-Python (e.g. >=3.11).
    1: Error — a non-EOL Python version in nox_core.ALL_PYTHON[1:] is excluded
       by Requires-Python, or Requires-Python could not be parsed.
"""

import ast
import configparser
import importlib.util
import pathlib
import re
import sys

from packaging.specifiers import InvalidSpecifier, SpecifierSet

SKIP_EXIT_CODE = 10


def _load_nox_core():
    nox_core_path = pathlib.Path(__file__).resolve().parent.parent / "nox_core.py"
    spec = importlib.util.spec_from_file_location("nox_core", str(nox_core_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load nox_core.py from {nox_core_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _extract_requires_python(pkg_dir: pathlib.Path) -> str | None:
    pyproject = pkg_dir / "pyproject.toml"
    if pyproject.is_file():
        text = pyproject.read_text(encoding="utf-8")
        try:
            import tomllib  # Python 3.11+

            data = tomllib.loads(text)
            req = data.get("project", {}).get("requires-python")
            if isinstance(req, str):
                return req
        except ImportError:
            match = re.search(
                r'^\s*requires-python\s*=\s*["\']([^"\']+)["\']',
                text,
                re.MULTILINE,
            )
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
            pass
        match = re.search(
            r'python_requires\s*=\s*["\']([^"\']+)["\']',
            text,
        )
        if match:
            return match.group(1)

    setup_cfg = pkg_dir / "setup.cfg"
    if setup_cfg.is_file():
        parser = configparser.ConfigParser()
        parser.read(setup_cfg, encoding="utf-8")
        if parser.has_option("options", "python_requires"):
            return parser.get("options", "python_requires").strip()

    return None


def check_package(pkg_dir: pathlib.Path, py_version: str) -> int:
    """Return 0 to run tests, SKIP_EXIT_CODE to skip LOWEST_PYTHON, or 1 on error."""
    req = _extract_requires_python(pkg_dir)
    if not req:
        return 0

    try:
        spec = SpecifierSet(req)
    except InvalidSpecifier as exc:
        print(
            f"ERROR: Invalid Requires-Python {req!r} in {pkg_dir}: {exc}",
            file=sys.stderr,
        )
        return 1

    nox_core = _load_nox_core()
    missing_non_eol = [v for v in nox_core.ALL_PYTHON[1:] if v not in spec]
    if missing_non_eol:
        print(
            f"ERROR: {pkg_dir.name} declares python_requires={req!r}, which excludes "
            f"supported Python version(s) {missing_non_eol} in nox_core.ALL_PYTHON[1:].",
            file=sys.stderr,
        )
        return 1

    if py_version == nox_core.LOWEST_PYTHON and py_version not in spec:
        print(
            f"::warning::Skipping unit-{py_version} for {pkg_dir.name}: "
            f"package declares python_requires={req!r} (excludes LOWEST_PYTHON={py_version})."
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
