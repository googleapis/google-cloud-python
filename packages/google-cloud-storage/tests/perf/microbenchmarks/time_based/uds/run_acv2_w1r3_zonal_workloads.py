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
"""ACv2 Continuous Benchmark Workloads (Open, Read50x2x4 Serial & Concurrent, Random8K)
on Zonal Bucket over gRPC CloudPath — Native Python vs UDS (N:1 shared & 1:1 child).

Reference implementations:
  - ~/storage-shared-benchmarking-prelaunch/w1r3/python/{open_workload.py, read50x2x4.py, random8k.py}
  - Design Doc: GCS SDK: Continuous Benchmarks for the ACv2 SDKs (go/gcs-sdk:continuous-benchmarks-for-acv2)
  - Worklog Doc: GCS SDK Consolidation & Core Architecture Worklog (tab: gRPC over UDS Approach)

Workloads:
  1. open:
     Start a BidiRead streaming request (AsyncMultiRangeDownloader.open() + close()) on a
     pre-staged 200 MiB appendable object in the Zonal bucket.
  2. read50x2x4_serial:
     From a 200 MiB object, open AsyncMultiRangeDownloader and read 50 ranges of 2 MiB each
     with a 4 MiB stride SERIALLY (50 sequential download_ranges calls into BytesIO buffers,
     enable_checksum=True), then close(). Total payload = 100 MiB (104.8576 MB) / op.
  3. read50x2x4_concurrent:
     From a 200 MiB object, open AsyncMultiRangeDownloader and read 50 ranges of 2 MiB each
     with a 4 MiB stride CONCURRENTLY (1 download_ranges call with all 50 BytesIO ranges,
     enable_checksum=True), then close(). Total payload = 100 MiB (104.8576 MB) / op.
  4. random8k:
     Keep an AsyncMultiRangeDownloader open on a 100 MiB object and issue sequential random
     8 KiB (8,192 B) download_ranges calls into BytesIO (enable_checksum=True), measuring per-read
     latency, throughput (MB/s & ops/s), CPU utilization, and peak memory.

Safety:
  - Never touches pre-existing bucket objects (such as fio-go_storage_fio.0.*).
  - Uses temporary objects prefixed with ``uds-bench-acv2-`` and deletes 100% on exit.
  - Enforces gRPC CloudPath (``AsyncGrpcClient(attempt_direct_path=False)``) across all modes
    and ``GOOGLE_CLOUD_STORAGE_FORCE_USE_CORE_SDK=1`` on UDS modes (zero silent GAPIC fallback).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import subprocess
import sys
import threading
import time
import traceback
from io import BytesIO
from typing import Any, Dict, List, Optional, Sequence, Tuple

for _cand in (
    os.path.dirname(os.path.abspath(__file__)),
    os.getcwd(),
    os.path.join(
        os.getcwd(), "google-cloud-python", "packages", "google-cloud-storage"
    ),
    os.path.abspath(
        os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..",
            "google-cloud-python",
            "packages",
            "google-cloud-storage",
        )
    ),
):
    _uds_dir = (
        _cand
        if os.path.isfile(os.path.join(_cand, "test_w4_bidi_read.py"))
        else os.path.join(
            _cand, "tests", "perf", "microbenchmarks", "time_based", "uds"
        )
    )
    if os.path.isdir(_uds_dir):
        for _p in (_cand, _uds_dir):
            if _p not in sys.path:
                sys.path.insert(0, _p)
        break

import test_w4_bidi_read as harness  # noqa: E402

_KiB = 1024
_MiB = 1024 * 1024
_GiB = 1024 * 1024 * 1024

_OBJ_200_MIB = 200 * _MiB
_OBJ_100_MIB = 100 * _MiB
_NUM_RANGES_50 = 50
_RANGE_2_MIB = 2 * _MiB
_STRIDE_4_MIB = 4 * _MiB
_READ50_PAYLOAD_BYTES = _NUM_RANGES_50 * _RANGE_2_MIB  # 104,857,600 B (100 MiB)
_8K_BYTES = 8 * _KiB  # 8,192 B

ALL_WORKLOADS: Tuple[str, ...] = (
    "open",
    "read50x2x4_serial",
    "read50x2x4_concurrent",
    "random8k",
)

CONFIG_SPECS: Tuple[Tuple[str, str, str], ...] = (
    ("native_py", "gapic", "shared"),
    ("uds_n_to_1", "uds-shm", "shared"),
    ("uds_1_to_1", "uds-shm", "child"),
)


def _read_proc_stat_totals() -> Tuple[int, int]:
    """Returns (busy_jiffies, total_jiffies) across all CPUs from /proc/stat."""
    with open("/proc/stat", "r") as f:
        for line in f:
            if line.startswith("cpu "):
                parts = [int(x) for x in line.split()[1:]]
                # user, nice, system, idle, iowait, irq, softirq, steal, ...
                total = sum(parts)
                idle = parts[3] + (parts[4] if len(parts) > 4 else 0)
                busy = total - idle
                return busy, total
    return 0, 1


def _read_vm_mem_percent() -> Tuple[float, int, int]:
    """Returns (percent_used, used_bytes, total_bytes) matching agent memory/percent_used."""
    mem_total_kb = 0
    mem_avail_kb = 0
    with open("/proc/meminfo", "r") as f:
        for line in f:
            if line.startswith("MemTotal:"):
                mem_total_kb = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                mem_avail_kb = int(line.split()[1])
            if mem_total_kb and mem_avail_kb:
                break
    if mem_total_kb <= 0:
        return 0.0, 0, 0
    used_kb = max(0, mem_total_kb - mem_avail_kb)
    pct = (used_kb / mem_total_kb) * 100.0
    return pct, used_kb * 1024, mem_total_kb * 1024


class HostWindowMonitor:
    """Samples VM-level CPU utilization (%) and VM Peak Memory (% used) over [warmup_end, end]."""

    def __init__(self, interval_s: float = 0.2) -> None:
        self._interval_s = interval_s
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._busy0 = 0
        self._tot0 = 0
        self._busy1 = 0
        self._tot1 = 0
        self.peak_vm_mem_pct = 0.0
        self.peak_vm_mem_used_bytes = 0
        self.vm_mem_total_bytes = 0
        self.baseline_vm_mem_pct = 0.0
        self.samples = 0

    def start_at(self, warmup_end: float, end: float) -> None:
        self.baseline_vm_mem_pct, _, self.vm_mem_total_bytes = _read_vm_mem_percent()

        def _run() -> None:
            now = time.monotonic()
            if warmup_end > now:
                self._stop.wait(warmup_end - now)
            if self._stop.is_set():
                return
            self._busy0, self._tot0 = _read_proc_stat_totals()
            while not self._stop.is_set() and time.monotonic() < end:
                pct, used_b, tot_b = _read_vm_mem_percent()
                if pct > self.peak_vm_mem_pct:
                    self.peak_vm_mem_pct = pct
                    self.peak_vm_mem_used_bytes = used_b
                    self.vm_mem_total_bytes = tot_b
                self.samples += 1
                remaining = end - time.monotonic()
                if remaining <= 0:
                    break
                self._stop.wait(min(self._interval_s, remaining))
            self._busy1, self._tot1 = _read_proc_stat_totals()

        self._thread = threading.Thread(
            target=_run, name="host-window-monitor", daemon=True
        )
        self._thread.start()

    def stop_and_collect(self) -> Dict[str, Any]:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5.0)
        db = max(0, self._busy1 - self._busy0)
        dt = max(1, self._tot1 - self._tot0)
        vm_cpu_pct = (db / dt) * 100.0
        return {
            "vm_cpu_utilization_pct": vm_cpu_pct,
            "baseline_vm_mem_pct": self.baseline_vm_mem_pct,
            "peak_vm_mem_pct": self.peak_vm_mem_pct,
            "peak_vm_mem_used_bytes": self.peak_vm_mem_used_bytes,
            "vm_mem_total_bytes": self.vm_mem_total_bytes,
            "samples": self.samples,
        }


async def _stage_appendable_object(
    bucket: str, name: str, size_bytes: int
) -> Tuple[str, int]:
    """Creates a finalized appendable object of ``size_bytes`` over GAPIC CloudPath."""
    from google.cloud.storage.asyncio.async_appendable_object_writer import (
        AsyncAppendableObjectWriter,
    )

    client = harness.make_grpc_client()
    chunk_len = min(16 * _MiB, size_bytes)
    chunk = os.urandom(chunk_len)
    writer = AsyncAppendableObjectWriter(
        client,
        bucket,
        name,
        writer_options={
            "FLUSH_INTERVAL_BYTES": min(100 * _MiB, max(2 * _MiB, size_bytes))
        },
    )
    await writer.open()
    remaining = size_bytes
    while remaining > 0:
        n = min(len(chunk), remaining)
        await writer.append(chunk if n == len(chunk) else chunk[:n])
        remaining -= n
    obj = await writer.close(finalize_on_close=True)
    assert obj.size == size_bytes, f"staged {name}: size {obj.size} != {size_bytes}"
    return name, int(obj.generation)


async def _acv2_worker_async(
    idx: int,
    cfg: harness.BenchConfig,
    mode: str,
    workload: str,
    obj_200_name: str,
    obj_200_gen: int,
    obj_100_name: str,
    obj_100_gen: int,
    enable_crc32c: bool,
    chan: Any,
    start_evt: Any,
    window: Any,
) -> Dict[str, Any]:
    from google.cloud.storage.asyncio.async_multi_range_downloader import (
        AsyncMultiRangeDownloader,
    )

    # CloudPath gRPC client (attempt_direct_path=False) for apples-to-apples comparison.
    client = harness.make_grpc_client()
    if mode != "gapic":
        from google.cloud.storage.asyncio._uds import runtime as uds_runtime

        await uds_runtime.get_runtime(client)

    prng = random.Random(42 + idx)
    latencies_s: List[float] = []
    open_rpc_only_s: List[float] = []
    ops = 0
    unmeasured_ops = 0
    bytes_transferred = 0
    uds_verified = 0

    host_mon: Optional[HostWindowMonitor] = None
    mrd_persistent: Optional[AsyncMultiRangeDownloader] = None
    try:
        if workload == "random8k":
            mrd_persistent = AsyncMultiRangeDownloader(
                client, cfg.bucket, obj_100_name, obj_100_gen
            )
            await mrd_persistent.open()
            if mode != "gapic":
                assert getattr(mrd_persistent, "_uds", None) is not None, (
                    "random8k MRD did not bind to UDS session!"
                )
                uds_verified += 1

        chan.put(("ready", idx, os.getpid()))
        await harness.wait_for_start(start_evt, 2 * cfg.setup_timeout_s)
        warmup_end, end = window[0], window[1]
        host_mon = HostWindowMonitor(interval_s=0.2)
        host_mon.start_at(warmup_end, end)

        while True:
            t0_mono = time.monotonic()
            if t0_mono >= end:
                break

            t0_ns = time.monotonic_ns()
            if workload == "open":
                mrd = AsyncMultiRangeDownloader(
                    client, cfg.bucket, obj_200_name, obj_200_gen
                )
                t_open0 = time.monotonic_ns()
                await mrd.open()
                t_open1 = time.monotonic_ns()
                if mode != "gapic":
                    assert getattr(mrd, "_uds", None) is not None, (
                        "open MRD did not bind to UDS session!"
                    )
                    uds_verified += 1
                await mrd.close()
                t1_ns = time.monotonic_ns()
                op_bytes = 0
                rpc_only = (t_open1 - t_open0) / 1e9

            elif workload == "read50x2x4_serial":
                mrd = AsyncMultiRangeDownloader(
                    client, cfg.bucket, obj_200_name, obj_200_gen
                )
                await mrd.open()
                if mode != "gapic":
                    assert getattr(mrd, "_uds", None) is not None, (
                        "read50x2x4_serial MRD did not bind to UDS session!"
                    )
                    uds_verified += 1
                buffers: List[BytesIO] = []
                for r in range(_NUM_RANGES_50):
                    buf = BytesIO()
                    await mrd.download_ranges(
                        [(r * _STRIDE_4_MIB, _RANGE_2_MIB, buf)],
                        enable_checksum=enable_crc32c,
                    )
                    buffers.append(buf)
                await mrd.close()
                t1_ns = time.monotonic_ns()
                tot_b = sum(b.getbuffer().nbytes for b in buffers)
                assert tot_b == _READ50_PAYLOAD_BYTES, (
                    f"serial read bytes {tot_b} != {_READ50_PAYLOAD_BYTES}"
                )
                op_bytes = tot_b
                rpc_only = 0.0

            elif workload == "read50x2x4_concurrent":
                mrd = AsyncMultiRangeDownloader(
                    client, cfg.bucket, obj_200_name, obj_200_gen
                )
                await mrd.open()
                if mode != "gapic":
                    assert getattr(mrd, "_uds", None) is not None, (
                        "read50x2x4_concurrent MRD did not bind to UDS session!"
                    )
                    uds_verified += 1
                ssb_ranges = []
                buffers = []
                for r in range(_NUM_RANGES_50):
                    buf = BytesIO()
                    ssb_ranges.append((r * _STRIDE_4_MIB, _RANGE_2_MIB, buf))
                    buffers.append(buf)
                await mrd.download_ranges(ssb_ranges, enable_checksum=enable_crc32c)
                await mrd.close()
                t1_ns = time.monotonic_ns()
                tot_b = sum(b.getbuffer().nbytes for b in buffers)
                assert tot_b == _READ50_PAYLOAD_BYTES, (
                    f"concurrent read bytes {tot_b} != {_READ50_PAYLOAD_BYTES}"
                )
                op_bytes = tot_b
                rpc_only = 0.0

            elif workload == "random8k":
                assert mrd_persistent is not None
                start_offset = prng.randint(0, _OBJ_100_MIB - _8K_BYTES)
                buf = BytesIO()
                await mrd_persistent.download_ranges(
                    [(start_offset, _8K_BYTES, buf)],
                    enable_checksum=enable_crc32c,
                )
                t1_ns = time.monotonic_ns()
                got = buf.getbuffer().nbytes
                assert got == _8K_BYTES, f"random8k bytes {got} != {_8K_BYTES}"
                op_bytes = got
                rpc_only = 0.0

            else:
                raise ValueError(f"Unknown workload: {workload}")

            t1_mono = time.monotonic()
            if t0_mono >= warmup_end and t1_mono <= end:
                latencies_s.append((t1_ns - t0_ns) / 1e9)
                if workload == "open":
                    open_rpc_only_s.append(rpc_only)
                ops += 1
                bytes_transferred += op_bytes
            else:
                unmeasured_ops += 1
    finally:
        host_stats = host_mon.stop_and_collect() if host_mon is not None else {}
        if mrd_persistent is not None:
            try:
                await mrd_persistent.close()
            except Exception:
                pass

    return {
        "worker": idx,
        "pid": os.getpid(),
        "latencies_s": latencies_s,
        "open_rpc_only_s": open_rpc_only_s,
        "bytes": bytes_transferred,
        "ops": ops,
        "unmeasured_ops": unmeasured_ops,
        "uds_verified": uds_verified,
        "host_metrics": host_stats,
        "leftover_objects": [],
    }


def _acv2_worker(
    idx: int,
    cfg_dict: Dict[str, Any],
    mode: str,
    topology: str,
    chan: Any,
    start_evt: Any,
    window: Any,
    workload: str,
    obj_200_name: str,
    obj_200_gen: int,
    obj_100_name: str,
    obj_100_gen: int,
    enable_crc32c: bool,
) -> None:
    os.environ.pop("GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS", None)
    harness.apply_mode_env(mode, topology)
    if mode != "gapic":
        os.environ["GOOGLE_CLOUD_STORAGE_FORCE_USE_CORE_SDK"] = "1"
    else:
        os.environ.pop("GOOGLE_CLOUD_STORAGE_FORCE_USE_CORE_SDK", None)
    try:
        cfg = harness.BenchConfig(**cfg_dict)
        payload = asyncio.run(
            _acv2_worker_async(
                idx,
                cfg,
                mode,
                workload,
                obj_200_name,
                obj_200_gen,
                obj_100_name,
                obj_100_gen,
                enable_crc32c,
                chan,
                start_evt,
                window,
            )
        )
        chan.put(("result", idx, payload))
    except BaseException:
        chan.put(
            (
                "error",
                idx,
                {"traceback": traceback.format_exc(), "leftover_objects": []},
            )
        )


def _kill_gcs_core_daemons() -> None:
    subprocess.run(["pkill", "-x", "gcs-core-server"], check=False)
    time.sleep(1.0)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="ACv2 Zonal Workloads Runner")
    ap.add_argument("--bucket", default="chandrasiri-gcsfs-zb")
    ap.add_argument("--project", default="vaibhavpratap-sdk-test")
    ap.add_argument("--bucket-zone", default="us-west4-a")
    ap.add_argument("--runner-vm", default="chandrasiri-benchmarks-us-west4-a")
    ap.add_argument("--runner-zone", default="us-west4-a")
    ap.add_argument("--duration", type=float, default=60.0)
    ap.add_argument("--warmup", type=float, default=10.0)
    ap.add_argument("--workloads", default="all")
    ap.add_argument(
        "--enable-crc32c", action=argparse.BooleanOptionalAction, default=True
    )
    ap.add_argument("--output-dir", default="./results/acv2_zonal_w1r3")
    args = ap.parse_args(argv)

    os.environ.pop("GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS", None)
    workloads = (
        list(ALL_WORKLOADS)
        if args.workloads.strip().lower() == "all"
        else [w.strip() for w in args.workloads.split(",") if w.strip()]
    )
    for w in workloads:
        if w not in ALL_WORKLOADS:
            raise SystemExit(f"Unknown workload {w!r}; choices: {ALL_WORKLOADS}")

    os.makedirs(args.output_dir, exist_ok=True)
    cfg = harness.load_config(
        [
            "--bucket",
            args.bucket,
            "--project",
            args.project,
            "--bucket-zone",
            args.bucket_zone,
            "--runner-vm",
            args.runner_vm,
            "--runner-zone",
            args.runner_zone,
            "--workers",
            "1",
            "--concurrency",
            "1",
            "--duration",
            str(args.duration),
            "--warmup",
            str(args.warmup),
            "--rounds",
            "1",
            "--modes",
            "gapic,uds-shm",
            "--topologies",
            "shared,child",
            "--output-dir",
            args.output_dir,
        ],
        "acv2_zonal_w1r3",
    )

    run_id = harness.new_run_id("acv2-zonal")
    prefix = f"{harness.OBJECT_PREFIX}{run_id}-"
    obj_200_name = f"{prefix}obj-200mib"
    obj_100_name = f"{prefix}obj-100mib"
    staged_names: List[str] = []
    cpu_count = os.cpu_count() or 192

    out_path = os.path.join(args.output_dir, f"{run_id}.json")
    all_runs: List[Dict[str, Any]] = []
    cleanup_info: List[Dict[str, Any]] = []

    print(
        f"Staging objects in gs://{args.bucket} (CloudPath): 200MiB & 100MiB ...",
        flush=True,
    )
    try:
        t_stage = time.monotonic()
        _, obj_200_gen = asyncio.run(
            _stage_appendable_object(args.bucket, obj_200_name, _OBJ_200_MIB)
        )
        staged_names.append(obj_200_name)
        _, obj_100_gen = asyncio.run(
            _stage_appendable_object(args.bucket, obj_100_name, _OBJ_100_MIB)
        )
        staged_names.append(obj_100_name)
        print(
            f"Staged {obj_200_name} (gen={obj_200_gen}) and {obj_100_name} (gen={obj_100_gen}) "
            f"in {time.monotonic() - t_stage:.1f}s",
            flush=True,
        )

        for workload in workloads:
            print(
                f"\n==================== WORKLOAD: {workload} ====================",
                flush=True,
            )
            for col_name, mode, topology in CONFIG_SPECS:
                _kill_gcs_core_daemons()
                outcome = harness.run_workers(
                    cfg,
                    mode,
                    topology,
                    _acv2_worker,
                    lambda i, _w=workload: (
                        _w,
                        obj_200_name,
                        obj_200_gen,
                        obj_100_name,
                        obj_100_gen,
                        args.enable_crc32c,
                    ),
                )
                host_stats = outcome.payloads[0].get("host_metrics", {})
                _kill_gcs_core_daemons()

                run = harness.summarize_run(
                    workload,
                    cfg,
                    mode,
                    topology,
                    0,
                    outcome,
                    variant={"column": col_name, "workload": workload},
                )
                py_cpu_s = run.get("python_cpu_s") or 0.0
                dm_cpu_s = run.get("daemon_cpu_s") or 0.0
                tot_cpu_s = py_cpu_s + dm_cpu_s
                dur_s = outcome.window_s or cfg.duration_s
                nbytes = run["bytes"]
                ops = run["ops"]

                open_only_all = [
                    v for p in outcome.payloads for v in p.get("open_rpc_only_s", [])
                ]
                open_rpc_only_lat = (
                    harness.latency_summary_ms(open_only_all) if open_only_all else None
                )

                pss_py_mib = (
                    run["resources"]["peak_pss_bytes"].get("python") or 0
                ) / _MiB
                pss_dm_mib = (
                    run["resources"]["peak_pss_bytes"].get("daemon") or 0
                ) / _MiB
                pss_tot_mib = (
                    run["resources"]["peak_pss_bytes"].get("total") or 0
                ) / _MiB
                rss_tot_mib = (
                    run["resources"]["peak_rss_bytes"].get("total") or 0
                ) / _MiB

                proc_cpu_pct_of_vm = (tot_cpu_s / (dur_s * cpu_count)) * 100.0
                py_cpu_pct_of_vm = (py_cpu_s / (dur_s * cpu_count)) * 100.0
                dm_cpu_pct_of_vm = (dm_cpu_s / (dur_s * cpu_count)) * 100.0

                active_s = sum(
                    v for p in outcome.payloads for v in p.get("latencies_s", [])
                )
                run["column"] = col_name
                run["open_rpc_only_latency_ms"] = open_rpc_only_lat
                run["host_metrics"] = host_stats
                run["derived"] = {
                    "ops_per_s": run["ops_per_s"],
                    "active_ops_per_s": (ops / active_s)
                    if active_s > 0
                    else run["ops_per_s"],
                    "throughput_MBps": run["throughput_MBps"],
                    "active_throughput_MBps": (nbytes / 1e6 / active_s)
                    if active_s > 0
                    else run["throughput_MBps"],
                    "throughput_MiBps": run["throughput_MiBps"],
                    "active_throughput_MiBps": (nbytes / _MiB / active_s)
                    if active_s > 0
                    else run["throughput_MiBps"],
                    "vm_cpu_pct": host_stats["vm_cpu_utilization_pct"],
                    "proc_total_cpu_pct_of_vm": proc_cpu_pct_of_vm,
                    "python_cpu_pct_of_vm": py_cpu_pct_of_vm,
                    "daemon_cpu_pct_of_vm": dm_cpu_pct_of_vm,
                    "python_cpu_ms_per_op": (py_cpu_s * 1000.0 / ops)
                    if ops > 0
                    else None,
                    "daemon_cpu_ms_per_op": (dm_cpu_s * 1000.0 / ops)
                    if (ops > 0 and mode != "gapic")
                    else None,
                    "total_cpu_ms_per_op": (tot_cpu_s * 1000.0 / ops)
                    if ops > 0
                    else None,
                    "total_cpu_ns_per_byte": (tot_cpu_s * 1e9 / nbytes)
                    if nbytes > 0
                    else None,
                    "vm_peak_mem_pct": host_stats["peak_vm_mem_pct"],
                    "peak_pss_python_MiB": pss_py_mib,
                    "peak_pss_daemon_MiB": pss_dm_mib if mode != "gapic" else None,
                    "peak_pss_total_MiB": pss_tot_mib,
                    "peak_rss_total_MiB": rss_tot_mib,
                }
                assert ops > 0, f"{workload}/{col_name}: 0 ops completed!"
                all_runs.append(run)

                lat = run["latency_ms"]
                der = run["derived"]
                print(
                    f"  [{workload} | {col_name}] ops={ops} ({der['ops_per_s']:.2f} ops/s), "
                    f"MB/s={der['throughput_MBps']:.2f}, "
                    f"p50/p90/p99={lat['p50']:.2f}/{lat['p90']:.2f}/{lat['p99']:.2f} ms, "
                    f"VM_CPU={der['vm_cpu_pct']:.2f}% (proc={der['proc_total_cpu_pct_of_vm']:.2f}%: "
                    f"py={der['python_cpu_pct_of_vm']:.2f}%, dm={der['daemon_cpu_pct_of_vm']:.2f}%), "
                    f"VM_PeakMem={der['vm_peak_mem_pct']:.2f}% (PSS={der['peak_pss_total_MiB']:.1f} MiB)",
                    flush=True,
                )

                # Persist incrementally after every single mode!
                with open(out_path, "w") as f:
                    json.dump(
                        {
                            "run_id": run_id,
                            "host": args.runner_vm,
                            "cpu_count": cpu_count,
                            "bucket": args.bucket,
                            "bucket_zone": args.bucket_zone,
                            "transport": "gRPC CloudPath (attempt_direct_path=False)",
                            "duration_s": args.duration,
                            "warmup_s": args.warmup,
                            "enable_crc32c": args.enable_crc32c,
                            "runs": all_runs,
                            "cleanup": cleanup_info,
                        },
                        f,
                        indent=2,
                    )
    finally:
        _kill_gcs_core_daemons()
        if staged_names:
            cinfo = harness.delete_objects(cfg, staged_names, sweep_prefix=prefix)
            cleanup_info.append(cinfo)
            print(f"Cleanup: {cinfo}", flush=True)
        with open(out_path, "w") as f:
            json.dump(
                {
                    "run_id": run_id,
                    "host": args.runner_vm,
                    "cpu_count": cpu_count,
                    "bucket": args.bucket,
                    "bucket_zone": args.bucket_zone,
                    "transport": "gRPC CloudPath (attempt_direct_path=False)",
                    "duration_s": args.duration,
                    "warmup_s": args.warmup,
                    "enable_crc32c": args.enable_crc32c,
                    "runs": all_runs,
                    "cleanup": cleanup_info,
                },
                f,
                indent=2,
            )
        print(f"\nSaved complete JSON report to: {out_path}", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
