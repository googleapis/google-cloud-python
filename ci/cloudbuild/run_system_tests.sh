#!/usr/bin/env bash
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

# Entrypoint script for Cloud Build system test shards (invoked by ci/cloudbuild/system-test.yaml).

set -eo pipefail

CLOUDBUILD_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# Cancel any older QUEUED/WORKING builds for this PR and shard so newer pushes
# immediately take precedence instead of piling up in the Cloud Build queue.
python3 ci/cancel_superseded_builds.py --cancel-older || true

# Derive PY_VERSION (e.g. "3.12" from "system-3.12") required by ci/run_single_test.sh.
export PY_VERSION="${NOX_SESSION#system-}"

# Deepen both the checked-out PR commit and target branch history so git diff in
# ci/get_package_shards.py finds the merge base in Cloud Build's shallow checkout,
# and populate local refs/heads/${TARGET_BRANCH} so ci/run_conditional_tests.sh's
# local insteadOf fetch succeeds silently.
git fetch --no-tags --quiet origin \
  "$(git rev-parse HEAD)" \
  "+refs/heads/${TARGET_BRANCH}:refs/remotes/origin/${TARGET_BRANCH}" \
  "+refs/heads/${TARGET_BRANCH}:refs/heads/${TARGET_BRANCH}" \
  --depth=200 || true
# If the PR branch is >200 commits behind TARGET_BRANCH, deepen incrementally
# until git merge-base resolves (bounded so we never unshallow unnecessarily).
for _ in 1 2 3 4; do
  if git merge-base HEAD "origin/${TARGET_BRANCH}" >/dev/null 2>&1; then
    break
  fi
  git fetch --no-tags --quiet origin --deepen=200 || break
done

# Select packages for this shard directly via ci/get_package_shards.py.
export PACKAGE_DIRS="packages"
export SYSTEM_TESTS_ONLY="true"
if [[ "${NOX_SESSION}" == compliance* ]]; then
  export PACKAGE_PREFIX="sqlalchemy-"
fi
PACKAGE_LIST=$(python3 ci/get_package_shards.py --shard-index "${SHARD_INDEX}")

# Report immediate green (< 10s) if no packages in this PR map to this shard index.
if [[ -z "${PACKAGE_LIST}" ]]; then
  echo "No packages assigned to shard ${SHARD_INDEX}. Exiting 0."
  exit 0
fi

# Set placeholder credentials for noxfile.py if not already set.
# ci/cloudbuild/shims/sitecustomize.py removes this placeholder for non-nox
# Python subprocesses so google.auth.default() uses Cloud Build's keyless ADC.
if [[ -z "${GOOGLE_APPLICATION_CREDENTIALS:-}" ]]; then
  export GOOGLE_APPLICATION_CREDENTIALS="CLOUD_BUILD_ADC"
fi

# Prepend tracked Cloud Build shims to PATH and PYTHONPATH so our nox wrapper,
# sitecustomize.py, and pytest plugin are picked up automatically.
export PATH="${CLOUDBUILD_DIR}/wrappers:${PATH}"
export PYTHONPATH="${CLOUDBUILD_DIR}/shims${PYTHONPATH:+:${PYTHONPATH}}"
export PYTEST_ADDOPTS="-p cloudbuild_pytest_plugin ${PYTEST_ADDOPTS:-}"

# Open file descriptor 3 pointing to the container's live stdout so child workers
# spawned by xargs in ci/run_conditional_tests.sh can stream real-time logs.
exec 3>&1

# Export PACKAGE_LIST and delegate execution to the existing monorepo test runner script.
rm -f /tmp/cloudbuild_weight_adjustments.txt
CANCEL_WATCHDOG_PID=""
cleanup_on_exit() {
  # Stop the background cancellation watchdog so it never keeps the build container open.
  if [[ -n "${CANCEL_WATCHDOG_PID}" ]]; then
    kill "${CANCEL_WATCHDOG_PID}" 2>/dev/null || true
  fi
  echo ""
  echo "============================================================"
  if [[ -s /tmp/cloudbuild_weight_adjustments.txt ]]; then
    echo "⚠️  WEIGHT ADJUSTMENTS NEEDED (drifted >= 3m from configured weight):"
    sort -u /tmp/cloudbuild_weight_adjustments.txt
  else
    echo "✅ WEIGHT SUMMARY: No weight adjustments needed (all packages within 2m of configured weight)."
  fi
  echo "============================================================"
}
trap cleanup_on_exit EXIT

# Run a background watchdog that self-cancels this build if a newer commit is pushed
# to the same PR while all Cloud Build worker slots are occupied.
python3 ci/cancel_superseded_builds.py --watch &
CANCEL_WATCHDOG_PID=$!

export PACKAGE_LIST
echo "=== System Shard ${SHARD_INDEX}/${MAX_SHARDS} running ${NOX_SESSION} for: ${PACKAGE_LIST} ==="
./ci/run_conditional_tests.sh
