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

"""Pytest plugin for Cloud Build system test runs.

- Removes the placeholder GOOGLE_APPLICATION_CREDENTIALS="CLOUD_BUILD_ADC" value
  so google.auth.default() resolves keyless Cloud Build ADC.
- Overrides `py.test --quiet` to verbose per-test output so Cloud Build logs
  stream progress line-by-line instead of appearing stalled on dot output.
"""

import os

if os.environ.get("GOOGLE_APPLICATION_CREDENTIALS") == "CLOUD_BUILD_ADC":
    os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)


def pytest_configure(config):
    config.option.quiet = 0
    config.option.verbose = max(config.option.verbose, 1)
