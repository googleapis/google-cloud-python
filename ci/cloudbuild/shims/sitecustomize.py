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

"""Clear placeholder ADC credentials for non-nox Python subprocesses.

Many package noxfile.py files skip system tests when GOOGLE_APPLICATION_CREDENTIALS
is unset. Cloud Build exports GOOGLE_APPLICATION_CREDENTIALS="CLOUD_BUILD_ADC" so
nox enters the system session, and this startup hook removes the placeholder for
child Python processes (such as pytest and test-setup helpers) so
google.auth.default() uses the Cloud Build worker VM's keyless ADC.
"""

import os
import sys

if (
    os.environ.get("GOOGLE_APPLICATION_CREDENTIALS") == "CLOUD_BUILD_ADC"
    and os.path.basename(sys.argv[0]) != "nox"
):
    os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
