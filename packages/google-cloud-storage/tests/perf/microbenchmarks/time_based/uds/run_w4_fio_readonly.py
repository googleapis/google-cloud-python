#!/usr/bin/env python3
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
"""Read-only Workload 4 (BidiRead) runner for pre-existing fio objects.

Reads ONLY the 96 pre-existing 10 GiB objects ``fio-go_storage_fio.0.0`` ..
``fio-go_storage_fio.0.95`` in ``gs://chandrasiri-gcsfs-zb``. Never creates,
modifies, or deletes any GCS object.
"""

from __future__ import annotations

import sys
from typing import Optional, Sequence

from tests.perf.microbenchmarks.time_based.uds.test_w4_bidi_read import (
    W4_DESCRIPTION,
    Report,
    _w4_check,
    describe_config,
    load_config,
    mode_topology_matrix,
    new_run_id,
    run_w4_entry,
)

FIO_OBJECT_NAMES = [f"fio-go_storage_fio.0.{i}" for i in range(96)]


def main(argv: Optional[Sequence[str]] = None) -> int:
    cfg = load_config(sys.argv[1:] if argv is None else argv, "w4", W4_DESCRIPTION)
    run_id = new_run_id("w4-fio-readonly")
    report = Report(cfg, "w4", run_id)
    report.doc["readonly_existing_objects"] = {
        "pattern": "fio-go_storage_fio.0.{0..95}",
        "count": len(FIO_OBJECT_NAMES),
        "mutations": "none",
    }
    report.write()
    print(describe_config(cfg, "w4-fio-readonly"), flush=True)
    print(
        f"Read-only objects: {FIO_OBJECT_NAMES[0]} .. {FIO_OBJECT_NAMES[-1]} "
        f"({len(FIO_OBJECT_NAMES)} objects, zero setup/cleanup mutations)",
        flush=True,
    )
    print(f"Results: {report.path}", flush=True)
    try:
        for mode, topology in mode_topology_matrix(cfg):
            _w4_check(cfg, run_w4_entry(cfg, mode, topology, FIO_OBJECT_NAMES, report))
    finally:
        report.print_summary()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
