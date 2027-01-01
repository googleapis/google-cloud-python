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

"""Internal transaction and batch helpers for the Spanner DB-API driver.

Private to ``google.cloud.spanner_dbapi``; not part of the public API.
"""

from google.cloud.spanner_dbapi._unit_of_work.base import (
    ExecutionResult,
    UnitOfWork,
    UnitOfWorkState,
    UnitOfWorkType,
)

__all__ = [
    "ExecutionResult",
    "UnitOfWork",
    "UnitOfWorkState",
    "UnitOfWorkType",
]
