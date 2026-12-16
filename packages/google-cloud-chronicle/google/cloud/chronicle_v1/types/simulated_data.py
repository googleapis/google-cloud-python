# -*- coding: utf-8 -*-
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
#
from __future__ import annotations

from typing import MutableMapping, MutableSequence

import proto  # type: ignore

__protobuf__ = proto.module(
    package="google.cloud.chronicle.v1",
    manifest={
        "SimulatedDataVisibility",
    },
)


class SimulatedDataVisibility(proto.Enum):
    r"""Specifies visibility of simulated data to include. This enum
    is used in multiple protos to filter out simulated data from the
    data returned by the API (like events, detections, and alerts,
    etc.).

    Values:
        SIMULATED_DATA_VISIBILITY_UNSPECIFIED (0):
            If unspecified, simulated data will be
            excluded.
        SIMULATED_DATA_INCLUDED (1):
            If specified, simulated data will be
            included.
        SIMULATED_DATA_EXCLUDED (2):
            If specified, simulated data will be
            excluded.
    """

    SIMULATED_DATA_VISIBILITY_UNSPECIFIED = 0
    SIMULATED_DATA_INCLUDED = 1
    SIMULATED_DATA_EXCLUDED = 2


__all__ = tuple(sorted(__protobuf__.manifest))
