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
"""Rapid Workloads 1, 2, and 3 (ACv2) for all Reads and Writes over gRPC CloudPath.

Implements the three Rapid Workloads defined in:
  "GCS SDK: Continuous Benchmarks for the ACv2 SDKs" (go/gcs-sdk:continuous-benchmarks-for-acv2)
extended symmetrically across BOTH Reads (AsyncMultiRangeDownloader / BidiReadObject)
and Writes (AsyncAppendableObjectWriter / BidiWriteObject), across:
  - gapic
  - uds-inline (shared, child)
  - uds-shm    (shared, child)

Sub-workloads:
  1. Open (Stream Initialization + Metadata/Generation Handshake):
     - w1_open_read            : create_mrd() on a 200 MiB object (+ close)
     - w1_open_write           : writer.open() on a new appendable object (+ finalize)
  2. 50x2x4 / 50x2MiB (100 MiB Transfer in 50 x 2 MiB Chunks):
     - w2a_read50x2x4_concurrent : 50 x 2 MiB ranges (4 MiB stride on 200 MiB obj) in 1 concurrent call
     - w2b_read50x2x4_serialized : 50 x 2 MiB ranges (4 MiB stride on 200 MiB obj) in 50 sequential calls
     - w2a_write50x2m_pipelined  : 50 x 2 MiB appends (100 MiB obj, FLUSH_INTERVAL_BYTES=100MiB) + finalize
     - w2b_write50x2m_flushed    : 50 x 2 MiB appends (100 MiB obj, FLUSH_INTERVAL_BYTES=2MiB) + finalize
  3. Random8K / Write8K (8 KiB Small-Chunk Bidi I/O):
     - w3_random8k_read        : Random 8 KiB download_ranges on an open 100 MiB object
     - w3a_write8k_flushed     : 8 KiB append() + flush() round-trips on an open appendable object
     - w3b_write8k_coalesced   : 8 KiB append() streaming calls coalesced at FLUSH_INTERVAL_BYTES=2MiB

Safety:
  - Never touches pre-existing bucket objects (such as fio-go_storage_fio.0.*).
  - All temporary objects use ``uds-bench-<run_id>-*`` and are deleted after each run
    plus swept via GAPIC on exit.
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

# Ensure both ``packages/google-cloud-storage`` and its ``uds`` benchmark dir are on sys.path.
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

ALL_SUBWORKLOADS: Tuple[str, ...] = (
    "w1_open_read",
    "w1_open_write",
    "w2a_read50x2x4_concurrent",
    "w2b_read50x2x4_serialized",
    "w2a_write50x2m_pipelined",
    "w2b_write50x2m_flushed",
    "w3_random8k_read",
    "w3a_write8k_flushed",
    "w3b_write8k_coalesced",
)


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
    """Returns (monotonic_s, rx_bytes, tx_bytes) from /proc/net/dev."""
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


async def sample_nic_window(
    warmup_end: float, end: float, iface: Optional[str] = None
) -> Dict[str, Any]:
    if iface is None:
        iface = detect_primary_nic()
    now = time.monotonic()
    if warmup_end > now:
        await asyncio.sleep(warmup_end - now)
    t0, rx0, tx0 = read_nic_bytes(iface)
    now = time.monotonic()
    if end > now:
        await asyncio.sleep(end - now)
    t1, rx1, tx1 = read_nic_bytes(iface)
    dt = max(1e-6, t1 - t0)
    drx = max(0, rx1 - rx0)
    dtx = max(0, tx1 - tx0)
    return {
        "iface": iface,
        "window_s": dt,
        "rx_bytes": drx,
        "tx_bytes": dtx,
        "rx_MBps": drx / 1e6 / dt,
        "tx_MBps": dtx / 1e6 / dt,
        "rx_Gbps": drx * 8.0 / 1e9 / dt,
        "tx_Gbps": dtx * 8.0 / 1e9 / dt,
    }


async def _run_subworkload_async(
    idx: int,
    cfg: harness.BenchConfig,
    subworkload: str,
    obj_200mib: str,
    obj_100mib: str,
    write_prefix: str,
    chan: Any,
    start_evt: Any,
    window: Any,
    state: Dict[str, List[str]],
) -> Dict[str, Any]:
    from google.cloud.storage.asyncio.async_appendable_object_writer import (
        AsyncAppendableObjectWriter,
    )
    from google.cloud.storage.asyncio.async_multi_range_downloader import (
        AsyncMultiRangeDownloader,
    )

    client = harness.make_grpc_client()
    created = state["created"]
    mrd = None
    persistent_writer = None

    # Pre-open persistent streams before signaling ready where the workload
    # specifies reading/writing against an already-open object stream.
    try:
        if subworkload in ("w2a_read50x2x4_concurrent", "w2b_read50x2x4_serialized"):
            mrd = await AsyncMultiRangeDownloader.create_mrd(
                client, cfg.bucket, obj_200mib
            )
        elif subworkload == "w3_random8k_read":
            mrd = await AsyncMultiRangeDownloader.create_mrd(
                client, cfg.bucket, obj_100mib
            )
        elif subworkload in ("w3a_write8k_flushed", "w3b_write8k_coalesced"):
            wname = f"{write_prefix}w{idx:03d}-stream"
            created.append(wname)
            persistent_writer = AsyncAppendableObjectWriter(
                client,
                cfg.bucket,
                wname,
                writer_options={"FLUSH_INTERVAL_BYTES": 2 * _MiB},
            )
            await persistent_writer.open()

        chan.put(("ready", idx, os.getpid()))
        await harness.wait_for_start(start_evt, 2 * cfg.setup_timeout_s)
        warmup_end, end = window[0], window[1]
        nic_task = (
            asyncio.create_task(sample_nic_window(warmup_end, end))
            if idx == 0
            else None
        )

        latencies_s: List[float] = []
        extra_latencies: Dict[str, List[float]] = {}
        nbytes = 0
        ops = 0
        unmeasured = 0
        seq = 0

        if subworkload == "w1_open_read":
            full_lat: List[float] = []
            extra_latencies["open_close_latencies_s"] = full_lat
            while True:
                t0 = time.monotonic()
                if t0 >= end:
                    break
                tmp_mrd = await AsyncMultiRangeDownloader.create_mrd(
                    client, cfg.bucket, obj_200mib
                )
                t_open = time.monotonic()
                await tmp_mrd.close()
                t1 = time.monotonic()
                if t0 >= warmup_end and t_open <= end:
                    latencies_s.append(t_open - t0)
                    full_lat.append(t1 - t0)
                    ops += 1
                else:
                    unmeasured += 1

        elif subworkload == "w1_open_write":
            full_lat = []
            extra_latencies["open_finalize_latencies_s"] = full_lat
            while True:
                t0 = time.monotonic()
                if t0 >= end:
                    break
                name = f"{write_prefix}w{idx:03d}-{seq:06d}"
                seq += 1
                created.append(name)
                writer = AsyncAppendableObjectWriter(client, cfg.bucket, name)
                await writer.open()
                t_open = time.monotonic()
                await writer.close(finalize_on_close=True)
                t1 = time.monotonic()
                if t0 >= warmup_end and t_open <= end:
                    latencies_s.append(t_open - t0)
                    full_lat.append(t1 - t0)
                    ops += 1
                else:
                    unmeasured += 1

        elif subworkload == "w2a_read50x2x4_concurrent":
            chunk_sz = 2 * _MiB
            stride = 4 * _MiB
            count = 50
            expected = count * chunk_sz
            offsets = [i * stride for i in range(count)]
            bufs = [harness._PreallocBuffer(chunk_sz) for _ in range(count)]
            while True:
                t0 = time.monotonic()
                if t0 >= end:
                    break
                ranges = [(off, chunk_sz, b.reset()) for off, b in zip(offsets, bufs)]
                await mrd.download_ranges(ranges)
                t1 = time.monotonic()
                got = sum(b.size for b in bufs)
                if got != expected:
                    raise AssertionError(f"got {got} bytes, expected {expected}")
                if t0 >= warmup_end and t1 <= end:
                    latencies_s.append(t1 - t0)
                    nbytes += got
                    ops += 1
                else:
                    unmeasured += 1

        elif subworkload == "w2b_read50x2x4_serialized":
            chunk_sz = 2 * _MiB
            stride = 4 * _MiB
            count = 50
            expected = count * chunk_sz
            offsets = [i * stride for i in range(count)]
            buf = harness._PreallocBuffer(chunk_sz)
            range_lat: List[float] = []
            extra_latencies["single_range_latencies_s"] = range_lat
            while True:
                t0 = time.monotonic()
                if t0 >= end:
                    break
                cur_ranges: List[float] = []
                got = 0
                for off in offsets:
                    tr0 = time.monotonic()
                    await mrd.download_ranges([(off, chunk_sz, buf.reset())])
                    tr1 = time.monotonic()
                    if buf.size != chunk_sz:
                        raise AssertionError(
                            f"got {buf.size} bytes, expected {chunk_sz}"
                        )
                    got += buf.size
                    cur_ranges.append(tr1 - tr0)
                t1 = time.monotonic()
                if got != expected:
                    raise AssertionError(f"got {got} bytes, expected {expected}")
                if t0 >= warmup_end and t1 <= end:
                    latencies_s.append(t1 - t0)
                    range_lat.extend(cur_ranges)
                    nbytes += got
                    ops += 1
                else:
                    unmeasured += 1

        elif subworkload in ("w2a_write50x2m_pipelined", "w2b_write50x2m_flushed"):
            chunk_sz = 2 * _MiB
            count = 50
            obj_sz = count * chunk_sz  # 100 MiB
            flush_iv = (
                100 * _MiB if subworkload == "w2a_write50x2m_pipelined" else 2 * _MiB
            )
            chunk = os.urandom(chunk_sz)
            open_lat: List[float] = []
            fin_lat: List[float] = []
            step_lat: List[float] = []
            extra_latencies["open_latencies_s"] = open_lat
            extra_latencies["finalize_latencies_s"] = fin_lat
            extra_latencies["append_latencies_s"] = step_lat
            ring_slots = int(os.environ.get("UDS_BENCH_W2_RING_SLOTS", "0"))
            seen_names = set()
            while True:
                t0 = time.monotonic()
                if t0 >= end:
                    break
                if ring_slots > 0:
                    name = f"{write_prefix}w{idx:03d}-s{seq % ring_slots:02d}"
                else:
                    name = f"{write_prefix}w{idx:03d}-{seq:06d}"
                seq += 1
                if name not in seen_names:
                    seen_names.add(name)
                    created.append(name)
                writer = AsyncAppendableObjectWriter(
                    client,
                    cfg.bucket,
                    name,
                    writer_options={"FLUSH_INTERVAL_BYTES": flush_iv},
                )
                await writer.open()
                t_open = time.monotonic()
                cur_steps: List[float] = []
                for _ in range(count):
                    ta = time.monotonic()
                    await writer.append(chunk)
                    cur_steps.append(time.monotonic() - ta)
                t_fin = time.monotonic()
                obj = await writer.close(finalize_on_close=True)
                t1 = time.monotonic()
                size = getattr(obj, "size", None)
                if size is not None and size != obj_sz:
                    raise AssertionError(f"{name}: size {size} != {obj_sz}")
                if t0 >= warmup_end and t1 <= end:
                    latencies_s.append(t1 - t0)
                    open_lat.append(t_open - t0)
                    fin_lat.append(t1 - t_fin)
                    step_lat.extend(cur_steps)
                    nbytes += obj_sz
                    ops += 1
                else:
                    unmeasured += 1

        elif subworkload == "w3_random8k_read":
            chunk_sz = 8 * _KiB
            max_off = 100 * _MiB - chunk_sz
            buf = harness._PreallocBuffer(chunk_sz)
            rng = random.Random((os.getpid() << 16) ^ idx ^ time.time_ns())
            while True:
                t0 = time.monotonic()
                if t0 >= end:
                    break
                off = rng.randint(0, max_off)
                await mrd.download_ranges([(off, chunk_sz, buf.reset())])
                t1 = time.monotonic()
                if buf.size != chunk_sz:
                    raise AssertionError(f"got {buf.size}, expected {chunk_sz}")
                if t0 >= warmup_end and t1 <= end:
                    latencies_s.append(t1 - t0)
                    nbytes += chunk_sz
                    ops += 1
                else:
                    unmeasured += 1

        elif subworkload == "w3a_write8k_flushed":
            chunk_sz = 8 * _KiB
            chunk = os.urandom(chunk_sz)
            while True:
                t0 = time.monotonic()
                if t0 >= end:
                    break
                await persistent_writer.append(chunk)
                await persistent_writer.flush()
                t1 = time.monotonic()
                if t0 >= warmup_end and t1 <= end:
                    latencies_s.append(t1 - t0)
                    nbytes += chunk_sz
                    ops += 1
                else:
                    unmeasured += 1

        elif subworkload == "w3b_write8k_coalesced":
            chunk_sz = 8 * _KiB
            chunk = os.urandom(chunk_sz)
            while True:
                t0 = time.monotonic()
                if t0 >= end:
                    break
                await persistent_writer.append(chunk)
                t1 = time.monotonic()
                if t0 >= warmup_end and t1 <= end:
                    latencies_s.append(t1 - t0)
                    nbytes += chunk_sz
                    ops += 1
                else:
                    unmeasured += 1
        else:
            raise ValueError(f"unknown subworkload {subworkload!r}")

        nic_info = await nic_task if nic_task is not None else None
    finally:
        if mrd is not None:
            try:
                await mrd.close()
            except Exception:
                pass
        if persistent_writer is not None:
            try:
                await persistent_writer.close(finalize_on_close=True)
            except Exception:
                pass
        state["leftover"] = list(created)
        if created:
            state["leftover"] = await harness.delete_names_async(
                client, cfg.bucket, created
            )

    payload: Dict[str, Any] = {
        "worker": idx,
        "pid": os.getpid(),
        "subworkload": subworkload,
        "latencies_s": latencies_s,
        "bytes": nbytes,
        "ops": ops,
        "unmeasured_ops": unmeasured,
        "objects_created": len(created),
        "leftover_objects": state["leftover"],
    }
    if nic_info is not None:
        payload["nic"] = nic_info
    payload.update(extra_latencies)
    return payload


def _rapid_worker(
    idx: int,
    cfg_dict: Dict[str, Any],
    mode: str,
    topology: str,
    chan: Any,
    start_evt: Any,
    window: Any,
    subworkload: str,
    obj_200mib: str,
    obj_100mib: str,
    write_prefix: str,
) -> None:
    harness.apply_mode_env(mode, topology)
    harness.apply_cpu_affinity()
    state: Dict[str, List[str]] = {"created": [], "leftover": []}
    try:
        cfg = harness.BenchConfig(**cfg_dict)
        payload = asyncio.run(
            _run_subworkload_async(
                idx,
                cfg,
                subworkload,
                obj_200mib,
                obj_100mib,
                write_prefix,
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


def _ns_per_byte(cpu_s: Optional[float], nbytes: int) -> Optional[float]:
    if cpu_s is None or nbytes <= 0:
        return None
    return cpu_s * 1e9 / nbytes


def _ms_per_op(cpu_s: Optional[float], ops: int) -> Optional[float]:
    if cpu_s is None or ops <= 0:
        return None
    return cpu_s * 1e3 / ops


def build_parser() -> argparse.ArgumentParser:
    p = harness.build_arg_parser(
        "rapid_w1_w2_w3",
        "ACv2 Rapid Workloads 1 (Open), 2 (50x2x4), and 3 (8K) for all Reads and Writes.",
    )
    p.add_argument(
        "--subworkloads",
        default="all",
        help=(
            "Comma-separated subset of subworkloads or 'all'. Choices: "
            + ",".join(ALL_SUBWORKLOADS)
        ),
    )
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    # Extract --subworkloads before delegating standard flags to harness.load_config.
    parser = build_parser()
    ns, _ = parser.parse_known_args(raw)
    filtered_argv: List[str] = []
    skip_next = False
    for i, tok in enumerate(raw):
        if skip_next:
            skip_next = False
            continue
        if tok == "--subworkloads":
            skip_next = True
            continue
        if tok.startswith("--subworkloads="):
            continue
        filtered_argv.append(tok)

    # Default single-stream ACv2 settings unless explicitly overridden via CLI/env.
    def has_flag(flag: str, env: str) -> bool:
        return any(
            a == flag or a.startswith(flag + "=") for a in filtered_argv
        ) or bool(os.environ.get(env, "").strip())

    if not has_flag("--workers", "UDS_BENCH_WORKERS"):
        filtered_argv.extend(["--workers", "1"])
    if not has_flag("--concurrency", "UDS_BENCH_CONCURRENCY"):
        filtered_argv.extend(["--concurrency", "1"])
    if not has_flag("--duration", "UDS_BENCH_DURATION_S"):
        filtered_argv.extend(["--duration", "30"])
    if not has_flag("--warmup", "UDS_BENCH_WARMUP_S"):
        filtered_argv.extend(["--warmup", "5"])
    if not has_flag("--rounds", "UDS_BENCH_ROUNDS"):
        filtered_argv.extend(["--rounds", "1"])

    cfg = harness.load_config(filtered_argv, "rapid_w1_w2_w3")
    if ns.subworkloads.strip().lower() == "all":
        subworkloads = list(ALL_SUBWORKLOADS)
    else:
        subworkloads = [s.strip() for s in ns.subworkloads.split(",") if s.strip()]
        bad = [s for s in subworkloads if s not in ALL_SUBWORKLOADS]
        if bad:
            raise ValueError(f"unknown subworkloads {bad}; valid: {ALL_SUBWORKLOADS}")

    run_id = harness.new_run_id("rapid-w123")
    report = harness.Report(cfg, "rapid_w1_w2_w3", run_id)
    report.doc["subworkloads"] = subworkloads
    report.write()

    obj_200mib = f"{harness.OBJECT_PREFIX}{run_id}-setup-200mib"
    obj_100mib = f"{harness.OBJECT_PREFIX}{run_id}-setup-100mib"
    setup_names: List[str] = []
    need_200 = any(
        s in subworkloads
        for s in (
            "w1_open_read",
            "w2a_read50x2x4_concurrent",
            "w2b_read50x2x4_serialized",
        )
    )
    need_100 = "w3_random8k_read" in subworkloads

    print(harness.describe_config(cfg, "rapid_w1_w2_w3"), flush=True)
    print(f"Subworkloads: {subworkloads}", flush=True)
    print(f"Results: {report.path}", flush=True)

    try:
        if need_200:
            setup_names.append(obj_200mib)
            harness.create_objects(cfg, [obj_200mib], 200 * _MiB)
        if need_100:
            setup_names.append(obj_100mib)
            harness.create_objects(cfg, [obj_100mib], 100 * _MiB)

        matrix = harness.mode_topology_matrix(cfg)
        for sub in subworkloads:
            print(f"\n=== Subworkload: {sub} ===", flush=True)
            for mode, topology in matrix:
                for round_idx in range(cfg.rounds):
                    wprefix = (
                        f"{harness.OBJECT_PREFIX}{run_id}-{sub}-"
                        f"{harness.matrix_id(mode, topology)}-r{round_idx}-"
                    )
                    leftovers: List[str] = []
                    is_write = "write" in sub
                    try:
                        outcome = harness.run_workers(
                            cfg,
                            mode,
                            topology,
                            _rapid_worker,
                            lambda i, _s=sub, _p=wprefix: (
                                _s,
                                obj_200mib,
                                obj_100mib,
                                _p,
                            ),
                        )
                        leftovers = outcome.leftover_objects
                    except harness.BenchmarkError as e:
                        leftovers = e.leftover_objects
                        report.add_error(
                            f"{sub}/{harness.matrix_id(mode, topology)} r{round_idx}",
                            e,
                        )
                        raise
                    finally:
                        if is_write or leftovers:
                            report.add_cleanup(
                                harness.delete_objects(
                                    cfg, leftovers, sweep_prefix=wprefix
                                )
                            )

                    run = harness.summarize_run(
                        sub,
                        cfg,
                        mode,
                        topology,
                        round_idx,
                        outcome,
                        variant={"sub": sub},
                    )
                    py_cpu = run.get("python_cpu_s") or 0.0
                    dm_cpu = run.get("daemon_cpu_s") or 0.0
                    tot_cpu = py_cpu + dm_cpu
                    nbytes = run["bytes"]
                    ops = run["ops"]
                    run["acv2_metrics"] = {
                        "python_cpu_ns_per_byte": _ns_per_byte(
                            run.get("python_cpu_s"), nbytes
                        ),
                        "daemon_cpu_ns_per_byte": _ns_per_byte(
                            run.get("daemon_cpu_s"), nbytes
                        ),
                        "total_cpu_ns_per_byte": _ns_per_byte(tot_cpu, nbytes),
                        "python_cpu_ms_per_op": _ms_per_op(
                            run.get("python_cpu_s"), ops
                        ),
                        "daemon_cpu_ms_per_op": _ms_per_op(
                            run.get("daemon_cpu_s"), ops
                        ),
                        "total_cpu_ms_per_op": _ms_per_op(tot_cpu, ops),
                        "peak_pss_total_MiB": (
                            (
                                run["resources"].get("peak_pss_bytes", {}).get("total")
                                or 0
                            )
                            / _MiB
                        ),
                        "peak_rss_total_MiB": (
                            (
                                run["resources"].get("peak_rss_bytes", {}).get("total")
                                or 0
                            )
                            / _MiB
                        ),
                    }
                    for p in outcome.payloads:
                        if "nic" in p:
                            run["nic"] = p["nic"]
                            break
                    assert run["ops"] > 0, f"{sub} {mode}-{topology}: 0 ops completed!"
                    report.add(run)
                    acv2 = run["acv2_metrics"]
                    print(
                        f"    -> ops/s={run['ops_per_s']:.2f}, "
                        f"cpu={harness._fmt(acv2['total_cpu_ns_per_byte'])} ns/By "
                        f"({harness._fmt(acv2['total_cpu_ms_per_op'])} ms/op), "
                        f"peakPSS={acv2['peak_pss_total_MiB']:.1f} MiB",
                        flush=True,
                    )
    finally:
        report.add_cleanup(
            harness.delete_objects(
                cfg, setup_names, sweep_prefix=f"{harness.OBJECT_PREFIX}{run_id}-"
            )
        )
        report.print_summary()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
