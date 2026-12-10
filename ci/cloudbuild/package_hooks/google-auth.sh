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

# Sourced by ci/cloudbuild/wrappers/nox before running google-auth system tests.
# Materializes test credential files from Secret Manager env vars and delegates
# to google-auth's dedicated system_tests/noxfile.py.

mkdir -p system_tests/data
CLEANUP_PATHS+=(
  "${PWD}/system_tests/data/service_account.json"
  "${PWD}/system_tests/data/authorized_user.json"
)
printf '%s' "${GOOGLE_AUTH_SERVICE_ACCOUNT_JSON}" > system_tests/data/service_account.json
printf '%s' "${GOOGLE_AUTH_AUTHORIZED_USER_JSON}" > system_tests/data/authorized_user.json
export GOOGLE_APPLICATION_CREDENTIALS="${PWD}/system_tests/data/service_account.json"

# Unset Cloud Build's host project overrides so google-auth system tests
# resolve the project associated with service_account.json.
unset GOOGLE_CLOUD_PROJECT GCLOUD_PROJECT

NOX_ARGS=(--stop-on-first-error -f system_tests/noxfile.py)
