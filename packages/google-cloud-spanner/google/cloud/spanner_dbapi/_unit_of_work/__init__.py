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

"""Internal unit-of-work and transaction primitives for the Spanner DB-API driver.

This subpackage is private to ``google.cloud.spanner_dbapi`` and is not part of
the public API. External callers should not instantiate or depend on types in
this package directly; everything in this package may change without notice.
"""

from google.cloud.spanner_dbapi._unit_of_work.value_checksum import ValueChecksumHasher

__all__ = ["ValueChecksumHasher"]
