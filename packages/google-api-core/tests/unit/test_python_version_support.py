# Copyright 2025 Google LLC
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

# TODO(b/593183278): Remove this test file when _python_version_support.py is deleted.

import datetime
import importlib
import importlib.metadata
import warnings
from unittest import mock

import pytest

import google.api_core
from google.api_core import _python_package_support, _python_version_support

_SAMPLE_GAPIC_PACKAGE = "google.cloud.foo_v1"
_SAMPLE_FUTURE_DATE = datetime.date(2030, 1, 1)


@pytest.mark.parametrize(
    "args, kwargs",
    [
        pytest.param((), {}, id="no_args"),
        pytest.param((_SAMPLE_GAPIC_PACKAGE,), {}, id="positional_package"),
        pytest.param(
            (),
            {"package": _SAMPLE_GAPIC_PACKAGE, "today": _SAMPLE_FUTURE_DATE},
            id="keyword_package_and_today",
        ),
        pytest.param(("a", "b"), {"unexpected": True}, id="arbitrary_args_kwargs"),
    ],
)
def test_check_python_version_is_noop(args, kwargs):
    """Verify check_python_version is a silent no-op for legacy GAPIC callers."""
    assert (
        google.api_core.check_python_version
        is _python_version_support.check_python_version
    )
    with warnings.catch_warnings(record=True) as recorded_warnings:
        warnings.simplefilter("always")
        result = google.api_core.check_python_version(*args, **kwargs)

    assert result is None
    assert recorded_warnings == []


def test_import_google_api_core_does_not_scan_distributions_or_warn():
    """Verify importing google.api_core never scans distributions or runs EOL checks."""
    try:
        with (
            mock.patch.object(
                importlib.metadata, "packages_distributions", autospec=True
            ) as mock_pkg_dists,
            mock.patch.object(
                _python_version_support, "check_python_version", autospec=True
            ) as mock_check_py,
            mock.patch.object(
                _python_package_support, "check_dependency_versions", autospec=True
            ) as mock_check_deps,
            warnings.catch_warnings(record=True) as recorded_warnings,
        ):
            warnings.simplefilter("always")
            importlib.reload(google.api_core)
    finally:
        # Restore unmocked google.api_core bindings without leaking ambient warnings.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            importlib.reload(google.api_core)

    assert recorded_warnings == []
    mock_check_py.assert_not_called()
    mock_check_deps.assert_called_once_with("google.api_core")
    mock_pkg_dists.assert_not_called()
