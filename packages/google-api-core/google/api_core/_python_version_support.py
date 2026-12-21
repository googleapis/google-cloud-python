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

"""Temporary no-op shim for legacy GAPIC Python version checks."""

# TODO(b/593183278): Delete this module once generated GAPIC client libraries
# stop calling api_core.check_python_version(...) at import time.

from typing import Any


# TODO(b/593183278): Remove this temporary no-op stub once
# gapic-generator-python and generated client libraries no longer call
# api_core.check_python_version(...).
def check_python_version(*args: Any, **kwargs: Any) -> None:
    """No-op retained for backwards compatibility with generated GAPIC clients."""
    del args, kwargs
    return None
