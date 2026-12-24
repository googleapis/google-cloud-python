
set -euxo pipefail
echo '--- Extracting source code tarball on VM ---'
sudo apt-get update && sudo apt-get install -y python3-pip python3-venv
tar -xzf google-cloud-storage.tar.gz
cd google-cloud-storage

echo '--- Installing Python and dependencies on VM ---'
python3 -m venv env
source env/bin/activate

echo 'Install testing libraries explicitly, as they are not in setup.py'
pip install --upgrade pip
pip install pytest pytest-timeout pytest-subtests pytest-asyncio
pip install google-cloud-testutils google-cloud-kms google-cloud-storage-control
pip install -e .

echo '--- Setting up environment variables on VM ---'
export RAPID_BUCKET=${_RAPID_BUCKET}
export CROSS_REGION_BUCKET=${CROSS_REGION_BUCKET:-}
export RUN_GRPC_SYSTEM_TESTS=True
export GCE_METADATA_MTLS_MODE=None
CURRENT_ULIMIT=$(ulimit -n)
echo '--- Running Rapid tests on VM with ulimit set to ---' $CURRENT_ULIMIT
# A failure here must not stop the Rapid Cache management tests below.
RAPID_TESTS_EXIT_CODE=0
pytest -vv -s --log-format='%(asctime)s %(levelname)s %(message)s' --log-date-format='%H:%M:%S' tests/system/test_rapid.py || RAPID_TESTS_EXIT_CODE=$?

# The Rapid Cache management tests run as a separate pytest invocation.
# test_rapid.py runs only when exactly one of RUN_GRPC_SYSTEM_TESTS and
# RUN_RCU_SYSTEM_TESTS is enabled. So RUN_RCU_SYSTEM_TESTS, RCU_CACHE_ZONE,
# RCU_CACHE_BUCKET and RCU_NO_CACHE_BUCKET are set for this one command only
# and are never exported, and the exported RUN_GRPC_SYSTEM_TESTS is removed
# from this command's environment.
# CI runs these tests against a pre-provisioned bucket only. Without
# RCU_CACHE_BUCKET the tests would create buckets that cannot be deleted for
# hours, so they run only when both the zone and the bucket were passed.
RAPID_CACHE_TESTS_EXIT_CODE=0
RCU_CACHE_ZONE_FOR_TESTS=${_RCU_CACHE_ZONE:-}
RCU_CACHE_BUCKET_FOR_TESTS=${_RCU_CACHE_BUCKET:-}
RCU_NO_CACHE_BUCKET_FOR_TESTS=${_RCU_NO_CACHE_BUCKET:-}
if [[ -z "${RCU_CACHE_ZONE_FOR_TESTS}" && -z "${RCU_CACHE_BUCKET_FOR_TESTS}" ]]; then
  echo '--- Skipping Rapid Cache management tests on VM: no RCU cache zone and no RCU cache bucket were passed ---'
elif [[ -z "${RCU_CACHE_ZONE_FOR_TESTS}" ]]; then
  echo '--- Skipping Rapid Cache management tests on VM: no RCU cache zone was passed ---'
elif [[ -z "${RCU_CACHE_BUCKET_FOR_TESTS}" ]]; then
  echo '--- Skipping Rapid Cache management tests on VM: no RCU cache bucket was passed ---'
else
  RAPID_CACHE_TESTS_ENV=(
    RUN_RCU_SYSTEM_TESTS=True
    "RCU_CACHE_ZONE=${RCU_CACHE_ZONE_FOR_TESTS}"
    "RCU_CACHE_BUCKET=${RCU_CACHE_BUCKET_FOR_TESTS}"
  )
  # RCU_NO_CACHE_BUCKET is passed only when it has a value.
  if [[ -n "${RCU_NO_CACHE_BUCKET_FOR_TESTS}" ]]; then
    RAPID_CACHE_TESTS_ENV+=("RCU_NO_CACHE_BUCKET=${RCU_NO_CACHE_BUCKET_FOR_TESTS}")
  fi
  echo '--- Running Rapid Cache management tests on VM in zone, with pre-provisioned bucket ---' "${RCU_CACHE_ZONE_FOR_TESTS}" "${RCU_CACHE_BUCKET_FOR_TESTS}"
  # --log-cli-level prints the warnings about buckets left behind, which are
  # logged at session teardown, even when every test passes.
  # The time limit keeps a stuck long-running operation from using up the
  # build timeout, which would end the build before the VM is deleted. SIGINT
  # lets pytest run its teardown.
  env -u RUN_GRPC_SYSTEM_TESTS -u RCU_NO_CACHE_BUCKET "${RAPID_CACHE_TESTS_ENV[@]}" \
    timeout --signal=INT --kill-after=60s 25m \
    pytest -vv -s --log-format='%(asctime)s %(levelname)s %(message)s' --log-date-format='%H:%M:%S' --log-cli-level=WARNING tests/system/test_rapid_cache.py || RAPID_CACHE_TESTS_EXIT_CODE=$?
fi

echo '--- Test exit codes on VM (Rapid, Rapid Cache management) ---' "${RAPID_TESTS_EXIT_CODE}" "${RAPID_CACHE_TESTS_EXIT_CODE}"
if [[ "${RAPID_TESTS_EXIT_CODE}" -ne 0 ]]; then
  exit "${RAPID_TESTS_EXIT_CODE}"
fi
exit "${RAPID_CACHE_TESTS_EXIT_CODE}"
