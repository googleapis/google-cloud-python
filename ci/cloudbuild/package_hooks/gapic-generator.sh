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

# Sourced by ci/cloudbuild/wrappers/nox before running gapic-generator live system tests.
# Loads Google Ads test credentials from Secret Manager env vars and generates a
# deterministic >= 2.5 MiB MP4 test payload for resumable upload tests.

ADS_ENV_FILE=$(mktemp)
ADS_SA_FILE=$(mktemp --suffix=.json)
CLEANUP_PATHS+=("${ADS_ENV_FILE}" "${ADS_SA_FILE}")

printf '%s\n' "${GAPIC_GENERATOR_ADS_ENV}" > "${ADS_ENV_FILE}"
printf '%s' "${GAPIC_GENERATOR_SERVICE_ACCOUNT_JSON}" > "${ADS_SA_FILE}"
set -a
# shellcheck source=/dev/null
source "${ADS_ENV_FILE}"
set +a
rm -f "${ADS_ENV_FILE}"

export GOOGLE_APPLICATION_CREDENTIALS="${ADS_SA_FILE}"
export GOOGLE_ADS_VIDEO_PATH="/tmp/gapic_generator_test_video.mp4"

if [[ ! -f "${GOOGLE_ADS_VIDEO_PATH}" ]]; then
  if command -v ffmpeg >/dev/null 2>&1; then
    ffmpeg -y -loglevel error -f lavfi -i testsrc=duration=8:size=1280x720:rate=30 \
      -c:v libx264 -b:v 1M -pix_fmt yuv420p "${GOOGLE_ADS_VIDEO_PATH}"
  fi
  # Ensure the MP4 is at least 2.5 MiB (> 512 KiB chunk size) so resumable
  # upload pause/resume tests reliably observe ProgressState.UPLOADING mid-stream.
  python3 -c '
import os, struct
path = os.environ["GOOGLE_ADS_VIDEO_PATH"]
min_size = 2560 * 1024
if os.path.exists(path):
    with open(path, "rb") as f:
        data = f.read()
else:
    data = struct.pack(">I4s4sI4s", 20, b"ftyp", b"isom", 512, b"isom")
if len(data) < min_size:
    pad_len = max(0, min_size - len(data) - 8)
    data += struct.pack(">I4s", 8 + pad_len, b"free") + (b"\x00" * pad_len)
    with open(path, "wb") as f:
        f.write(data)
'
fi
