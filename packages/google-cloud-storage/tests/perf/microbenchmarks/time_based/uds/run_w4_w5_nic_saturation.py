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
"""NIC-Saturating Workload 4 (BidiRead) & Workload 5 (BidiWrite) Runner.

Extends the existing W4/W5 benchmark suite WITHOUT modifying ``test_w4_bidi_read.py``
or ``test_w5_bidi_write.py``:
  - Workload 4: 48 parallel workers x C concurrent coroutines reading 16 MiB chunks
    of 200 MB objects via ``AsyncMultiRangeDownloader`` (BidiReadObject) for 5 mins.
  - Workload 5: 48 parallel workers x C concurrent coroutines writing 200 MB objects
    via ``AsyncAppendableObjectWriter`` (BidiWriteObject) for 5 mins.
  - Captures kernel ``/proc/net/dev`` (``ens4``) wire-level RX/TX Gbps & MB/s over
    the exact ``[warmup_end, end]`` measurement window alongside application goodput,
    p50/p90/p99 latency, CPU-s/GiB (and ns/By), and peak PSS/RSS.
  - Verifies zero-copy SHM region attachment in ``uds-shm`` mode.
  - Never touches ``fio-go_storage_fio.0.*``; cleans up 100% of ``uds-bench-*`` objects.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import random
import sys
import time
import traceback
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
import test_w5_bidi_write as w5_mod  # noqa: E402

_MiB = 1024 * 1024


def detect_primary_nic() -> str:
    for cand in ("ens3", "ens4", "ens5", "eth0"):
        if os.path.exists(f"/sys/class/net/{cand}"):
            return cand
    try:
        for name in sorted(os.listdir("/sys/class/net")):
            if name != "lo":
                return name
    except OSError:
        pass
    return ""


def read_nic_bytes(iface: Optional[str] = None) -> Tuple[float, int, int]:
    if iface is None:
        iface = detect_primary_nic()
    t = time.monotonic()
    rx_total = tx_total = 0
    try:
        with open("/proc/net/dev", "r") as f:
            for line in f:
                if ":" not in line:
                    continue
                name, rest = line.split(":", 1)
                name = name.strip()
                if iface and name != iface:
                    continue
                if not iface and name == "lo":
                    continue
                fields = rest.split()
                if len(fields) >= 9:
                    rx_total += int(fields[0])
                    tx_total += int(fields[8])
    except OSError:
        pass
    return t, rx_total, tx_total


def _read_proc_stat_totals() -> Tuple[int, int]:
    try:
        with open("/proc/stat", "r") as f:
            for line in f:
                if line.startswith("cpu "):
                    parts = [int(x) for x in line.split()[1:]]
                    total = sum(parts)
                    idle = parts[3] + (parts[4] if len(parts) > 4 else 0)
                    return total - idle, total
    except OSError:
        pass
    return 0, 1


def _read_vm_mem_pct() -> float:
    mem_total_kb = 0
    mem_avail_kb = 0
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    mem_total_kb = int(line.split()[1])
                elif line.startswith("MemAvailable:"):
                    mem_avail_kb = int(line.split()[1])
                if mem_total_kb and mem_avail_kb:
                    break
    except OSError:
        pass
    if mem_total_kb <= 0:
        return 0.0
    return max(0.0, (mem_total_kb - mem_avail_kb) / mem_total_kb * 100.0)


async def sample_nic_window(
    warmup_end: float, end: float, iface: Optional[str] = None
) -> Dict[str, Any]:
    if iface is None:
        iface = detect_primary_nic()
    now = time.monotonic()
    if warmup_end > now:
        await asyncio.sleep(warmup_end - now)
    t0, rx0, tx0 = read_nic_bytes(iface)
    busy0, tot0 = _read_proc_stat_totals()
    peak_mem_pct = _read_vm_mem_pct()
    while True:
        now = time.monotonic()
        rem = end - now
        if rem <= 0:
            break
        await asyncio.sleep(min(1.0, rem))
        m = _read_vm_mem_pct()
        if m > peak_mem_pct:
            peak_mem_pct = m
    t1, rx1, tx1 = read_nic_bytes(iface)
    busy1, tot1 = _read_proc_stat_totals()
    dt = max(1e-6, t1 - t0)
    drx = max(0, rx1 - rx0)
    dtx = max(0, tx1 - tx0)
    vm_cpu_pct = max(0.0, busy1 - busy0) / max(1, tot1 - tot0) * 100.0
    return {
        "iface": iface,
        "window_s": dt,
        "rx_bytes": drx,
        "tx_bytes": dtx,
        "rx_MBps": drx / 1e6 / dt,
        "tx_MBps": dtx / 1e6 / dt,
        "rx_Gbps": drx * 8.0 / 1e9 / dt,
        "tx_Gbps": dtx * 8.0 / 1e9 / dt,
        "vm_cpu_pct": vm_cpu_pct,
        "vm_peak_mem_pct": peak_mem_pct,
    }


# --------------------------------------------------------------------------
# W4 NIC-saturation worker (adds exact /proc/net/dev sampling + SHM check)
# --------------------------------------------------------------------------


async def _w4_nic_worker_async(
    idx: int,
    cfg: harness.BenchConfig,
    mode: str,
    object_name: str,
    chan: Any,
    start_evt: Any,
    window: Any,
) -> Dict[str, Any]:
    from google.cloud.storage.asyncio.async_multi_range_downloader import (
        AsyncMultiRangeDownloader,
    )

    # Open one independent BidiReadObject stream (mrd) per coroutine inside each of
    # the 48 worker processes so multi-coroutine concurrency bypasses single-stream
    # HTTP/2 flow-control BDP limits on cross-region CloudPath.
    # In uds-* modes, UdsRuntime.get() automatically shares a single UdsRuntime and
    # single process-wide SHM read_region across all clients in the worker process.
    mrds: List[Any] = []
    shm_attached = False
    try:
        for c in range(cfg.concurrency):
            client = harness.make_grpc_client()
            mrd = await AsyncMultiRangeDownloader.create_mrd(
                client, cfg.bucket, object_name
            )
            mrds.append(mrd)
            if mode == "uds-shm":
                uds_sess = getattr(mrd, "_uds", None)
                ok = bool(
                    uds_sess is not None
                    and getattr(uds_sess, "_region", None) is not None
                )
                if not ok:
                    raise AssertionError(
                        f"worker {idx} coro {c}: uds-shm mode did not attach SHM read region"
                    )
                shm_attached = True

        chan.put(("ready", idx, os.getpid()))
        await harness.wait_for_start(start_evt, 2 * cfg.setup_timeout_s)
        warmup_end, end = window[0], window[1]
        nic_task = (
            asyncio.create_task(sample_nic_window(warmup_end, end))
            if idx == 0
            else None
        )
        seed = (os.getpid() << 16) ^ idx ^ time.time_ns()
        parts = await asyncio.gather(
            *(
                harness._w4_reader(
                    mrds[c], cfg, warmup_end, end, random.Random(seed + c)
                )
                for c in range(cfg.concurrency)
            )
        )
        nic_info = await nic_task if nic_task is not None else None
    finally:
        for mrd in mrds:
            try:
                await mrd.close()
            except Exception:
                pass
    payload: Dict[str, Any] = {
        "worker": idx,
        "pid": os.getpid(),
        "object": object_name,
        "streams_per_worker": len(mrds),
        "shm_attached": shm_attached,
        "latencies_s": [v for p in parts for v in p[0]],
        "bytes": sum(p[1] for p in parts),
        "ops": sum(p[2] for p in parts),
        "unmeasured_ops": sum(p[3] for p in parts),
    }
    if nic_info is not None:
        payload["nic"] = nic_info
    return payload


def _w4_nic_worker(
    idx: int,
    cfg_dict: Dict[str, Any],
    mode: str,
    topology: str,
    chan: Any,
    start_evt: Any,
    window: Any,
    object_name: str,
) -> None:
    harness.apply_mode_env(mode, topology)
    harness.apply_cpu_affinity()
    try:
        cfg = harness.BenchConfig(**cfg_dict)
        payload = asyncio.run(
            _w4_nic_worker_async(idx, cfg, mode, object_name, chan, start_evt, window)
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


# --------------------------------------------------------------------------
# W5 NIC-saturation worker (adds multi-coroutine concurrency + /proc/net/dev)
# --------------------------------------------------------------------------


async def _w5_writer_coro(
    idx: int,
    coro_idx: int,
    cfg: harness.BenchConfig,
    mode: str,
    client: Any,
    chunk: bytes,
    tail: bytes,
    flush_interval: int,
    name_prefix: str,
    warmup_end: float,
    end: float,
    created: List[str],
) -> Dict[str, Any]:
    from google.api_core import exceptions as api_exceptions
    from google.api_core.retry_async import AsyncRetry

    from google.cloud.storage.asyncio._uds.errors import CoreSdkUnavailableError
    from google.cloud.storage.asyncio.async_appendable_object_writer import (
        AsyncAppendableObjectWriter,
    )

    open_retry = AsyncRetry(
        predicate=lambda exc: isinstance(
            exc,
            (
                api_exceptions.ServiceUnavailable,
                api_exceptions.InternalServerError,
                api_exceptions.DeadlineExceeded,
                api_exceptions.TooManyRequests,
            ),
        )
        and not isinstance(exc, CoreSdkUnavailableError)
    )

    op_lat: List[float] = []
    open_lat: List[float] = []
    append_lat: List[float] = []
    finalize_lat: List[float] = []
    nbytes = ops = unmeasured = shm_ops = 0
    ring_slots = int(os.environ.get("UDS_BENCH_W5_RING_SLOTS", "1"))
    seen_names = set()
    seq = 0
    while True:
        t0 = time.monotonic()
        if t0 >= end:
            break
        if ring_slots > 0:
            slot_id = seq % ring_slots
            name = f"{name_prefix}w{idx:03d}-c{coro_idx:02d}-s{slot_id:02d}"
        else:
            name = f"{name_prefix}w{idx:03d}-c{coro_idx:02d}-{seq:06d}"
        seq += 1
        if name not in seen_names:
            seen_names.add(name)
            created.append(name)
        writer = AsyncAppendableObjectWriter(
            client,
            cfg.bucket,
            name,
            writer_options={"FLUSH_INTERVAL_BYTES": flush_interval},
        )
        await writer.open(retry_policy=open_retry)
        if mode == "uds-shm":
            uds_sess = getattr(writer, "_uds", None)
            if uds_sess is None or getattr(uds_sess, "region", None) is None:
                await writer.close(finalize_on_close=True)
                raise AssertionError(
                    f"worker {idx} coro {coro_idx}: uds-shm writer did not lease SHM WriteRegion"
                )
            shm_ops += 1
        t_open = time.monotonic()
        appends: List[float] = []
        remaining = cfg.object_size
        while remaining > 0:
            data = chunk if remaining >= len(chunk) else tail
            ta = time.monotonic()
            await writer.append(data)
            appends.append(time.monotonic() - ta)
            remaining -= len(data)
        t_fin = time.monotonic()
        obj = await writer.close(finalize_on_close=True)
        t1 = time.monotonic()
        size = getattr(obj, "size", None)
        if size is not None and size != cfg.object_size:
            raise AssertionError(f"{name}: finalized size {size} != {cfg.object_size}")
        if t0 >= warmup_end and t1 <= end:
            op_lat.append(t1 - t0)
            open_lat.append(t_open - t0)
            append_lat.extend(appends)
            finalize_lat.append(t1 - t_fin)
            nbytes += cfg.object_size
            ops += 1
        else:
            unmeasured += 1
    return {
        "op_lat": op_lat,
        "open_lat": open_lat,
        "append_lat": append_lat,
        "finalize_lat": finalize_lat,
        "bytes": nbytes,
        "ops": ops,
        "unmeasured": unmeasured,
        "shm_ops": shm_ops,
    }


async def _w5_nic_worker_async(
    idx: int,
    cfg: harness.BenchConfig,
    mode: str,
    flush_interval: int,
    name_prefix: str,
    chan: Any,
    start_evt: Any,
    window: Any,
    state: Dict[str, List[str]],
) -> Dict[str, Any]:
    # Ensure UdsRuntime exists and has enough regions if concurrency > 14.
    if cfg.concurrency + 2 > 16:
        os.environ["GOOGLE_CLOUD_STORAGE_UDS_MAX_REGIONS"] = str(cfg.concurrency + 4)

    client = harness.make_grpc_client()
    # Warm up UDS runtime connection before signaling ready so daemon startup is
    # excluded from warmup/measurement and concurrent coroutines share one runtime.
    if mode != "gapic":
        from google.cloud.storage.asyncio._uds import runtime as uds_runtime

        await uds_runtime.get_runtime(client)

    chunk = os.urandom(min(cfg.append_size, cfg.object_size))
    tail_len = cfg.object_size % len(chunk)
    tail = chunk[:tail_len] if tail_len else b""
    created = state["created"]

    try:
        chan.put(("ready", idx, os.getpid()))
        await harness.wait_for_start(start_evt, 2 * cfg.setup_timeout_s)
        warmup_end, end = window[0], window[1]
        nic_task = (
            asyncio.create_task(sample_nic_window(warmup_end, end))
            if idx == 0
            else None
        )
        parts = await asyncio.gather(
            *(
                _w5_writer_coro(
                    idx,
                    c,
                    cfg,
                    mode,
                    client,
                    chunk,
                    tail,
                    flush_interval,
                    name_prefix,
                    warmup_end,
                    end,
                    created,
                )
                for c in range(cfg.concurrency)
            )
        )
        nic_info = await nic_task if nic_task is not None else None
    finally:
        state["leftover"] = list(created)
        if created:
            state["leftover"] = await harness.delete_names_async(
                client, cfg.bucket, created, parallelism=64
            )

    payload: Dict[str, Any] = {
        "worker": idx,
        "pid": os.getpid(),
        "latencies_s": [v for p in parts for v in p["op_lat"]],
        "open_latencies_s": [v for p in parts for v in p["open_lat"]],
        "append_latencies_s": [v for p in parts for v in p["append_lat"]],
        "finalize_latencies_s": [v for p in parts for v in p["finalize_lat"]],
        "bytes": sum(p["bytes"] for p in parts),
        "ops": sum(p["ops"] for p in parts),
        "unmeasured_ops": sum(p["unmeasured"] for p in parts),
        "shm_ops": sum(p["shm_ops"] for p in parts),
        "objects_created": len(created),
        "leftover_objects": state["leftover"],
    }
    if nic_info is not None:
        payload["nic"] = nic_info
    return payload


def _w5_nic_worker(
    idx: int,
    cfg_dict: Dict[str, Any],
    mode: str,
    topology: str,
    chan: Any,
    start_evt: Any,
    window: Any,
    flush_interval: int,
    name_prefix: str,
) -> None:
    harness.apply_mode_env(mode, topology)
    harness.apply_cpu_affinity()
    state: Dict[str, List[str]] = {"created": [], "leftover": []}
    try:
        cfg = harness.BenchConfig(**cfg_dict)
        payload = asyncio.run(
            _w5_nic_worker_async(
                idx,
                cfg,
                mode,
                flush_interval,
                name_prefix,
                chan,
                start_evt,
                window,
                state,
            )
        )
        chan.put(("result", idx, payload))
    except BaseException:
        leftover = state["leftover"] or state["created"]
        chan.put(
            (
                "error",
                idx,
                {"traceback": traceback.format_exc(), "leftover_objects": leftover},
            )
        )


def _attach_nic_and_print(run: Dict[str, Any], outcome: harness.RunOutcome) -> None:
    for p in outcome.payloads:
        if "nic" in p:
            run["nic"] = p["nic"]
            break
    nbytes = run["bytes"]
    py_cpu = run.get("python_cpu_s") or 0.0
    dm_cpu = run.get("daemon_cpu_s") or 0.0
    run["total_cpu_ns_per_byte"] = (
        (py_cpu + dm_cpu) * 1e9 / nbytes if nbytes > 0 else None
    )
    nic = run.get("nic")
    if nic:
        print(
            f"    [NIC {nic['iface']}] wire RX = {nic['rx_Gbps']:.2f} Gbps ({nic['rx_MBps']:.1f} MB/s), "
            f"wire TX = {nic['tx_Gbps']:.2f} Gbps ({nic['tx_MBps']:.1f} MB/s) | "
            f"payload = {run['throughput_MBps'] * 8 / 1e3:.2f} Gbps ({run['throughput_MBps']:.1f} MB/s)",
            flush=True,
        )


def run_w4_nic(cfg: harness.BenchConfig) -> int:
    run_id = harness.new_run_id("w4-nic")
    report = harness.Report(cfg, "w4_nic", run_id)
    names = harness.w4_object_names(cfg, run_id)
    print(harness.describe_config(cfg, "w4_nic"), flush=True)
    print(f"Results: {report.path}", flush=True)
    try:
        harness.create_objects(cfg, names, cfg.object_size)
        for mode, topology in harness.mode_topology_matrix(cfg):
            for round_idx in range(cfg.rounds):
                try:
                    outcome = harness.run_workers(
                        cfg,
                        mode,
                        topology,
                        _w4_nic_worker,
                        lambda i: (names[i % len(names)],),
                    )
                except harness.BenchmarkError as e:
                    report.add_error(
                        f"{harness.matrix_id(mode, topology)} round {round_idx}", e
                    )
                    raise
                run = harness.summarize_run(
                    "w4_nic", cfg, mode, topology, round_idx, outcome
                )
                run["range_size"] = cfg.range_size
                run["ranges_per_op"] = cfg.ranges_per_op
                run["object_size"] = cfg.object_size
                run["read_buffer"] = cfg.read_buffer
                _attach_nic_and_print(run, outcome)
                report.add(run)
                harness._w4_check(cfg, [run])
    finally:
        report.add_cleanup(
            harness.delete_objects(
                cfg, names, sweep_prefix=f"{harness.OBJECT_PREFIX}{run_id}-"
            )
        )
        report.print_summary()
    return 0


def run_w5_nic(cfg: harness.BenchConfig) -> int:
    matrix = w5_mod.w5_matrix(cfg)
    run_id = harness.new_run_id("w5-nic")
    report = harness.Report(cfg, "w5_nic", run_id)
    print(harness.describe_config(cfg, "w5_nic"), flush=True)
    print(f"Results: {report.path}", flush=True)
    try:
        for mode, topology, flush_interval in matrix:
            for round_idx in range(cfg.rounds):
                prefix = w5_mod.w5_prefix(
                    run_id, mode, topology, flush_interval, round_idx
                )
                leftovers: List[str] = []
                try:
                    outcome = harness.run_workers(
                        cfg,
                        mode,
                        topology,
                        _w5_nic_worker,
                        lambda i, _fi=flush_interval, _p=prefix: (_fi, _p),
                    )
                    leftovers = outcome.leftover_objects
                except harness.BenchmarkError as e:
                    leftovers = e.leftover_objects
                    report.add_error(
                        f"{w5_mod.w5_id(mode, topology, flush_interval)} round {round_idx}",
                        e,
                    )
                    raise
                finally:
                    report.add_cleanup(
                        harness.delete_objects(cfg, leftovers, sweep_prefix=prefix)
                    )
                run = harness.summarize_run(
                    "w5_nic",
                    cfg,
                    mode,
                    topology,
                    round_idx,
                    outcome,
                    variant={"flush_interval": harness.format_size(flush_interval)},
                )
                run["flush_interval_bytes"] = flush_interval
                run["append_size"] = cfg.append_size
                run["object_size"] = cfg.object_size
                run["objects_created"] = sum(
                    p["objects_created"] for p in outcome.payloads
                )
                run["shm_ops"] = sum(p.get("shm_ops", 0) for p in outcome.payloads)
                _attach_nic_and_print(run, outcome)
                report.add(run)
                w5_mod._w5_check(cfg, [run])
    finally:
        report.add_cleanup(
            harness.delete_objects(
                cfg, [], sweep_prefix=f"{harness.OBJECT_PREFIX}{run_id}-"
            )
        )
        report.print_summary()
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument(
        "--workload",
        choices=("w4", "w5", "both"),
        default="both",
        help="Which NIC-saturation workload to execute.",
    )
    ns, _ = p.parse_known_args(raw)
    filtered: List[str] = []
    skip_next = False
    for tok in raw:
        if skip_next:
            skip_next = False
            continue
        if tok == "--workload":
            skip_next = True
            continue
        if tok.startswith("--workload="):
            continue
        filtered.append(tok)

    cfg = harness.load_config(
        filtered,
        ns.workload,
        "NIC-saturating 48-worker W4 (BidiRead) & W5 (BidiWrite) benchmarks.",
    )
    if ns.workload in ("w4", "both"):
        run_w4_nic(cfg)
    if ns.workload in ("w5", "both"):
        run_w5_nic(cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
