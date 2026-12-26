"""Measure local verification with one synthetic, known-correct input. No external data."""
import argparse
import json
import os
import platform
import ssl
import subprocess
import sys
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
from math import ceil
from secrets import token_bytes
from statistics import median
from time import perf_counter_ns, process_time_ns

from argon2 import PasswordHasher, Type

from passwords import PROFILES, ph, save_scrypt, verify_scrypt

CASES = (
    "salt-only", "sha256-once", "argon2id-64m", "scrypt-v1",
    "argon2id-19m", "scrypt-64m",
)
INPUT = b"synthetic-input-32-bytes-for-run"
WARMUPS = 2
SMALL = PasswordHasher(type=Type.ID, memory_cost=19456, time_cost=2,
                       parallelism=1, salt_len=16, hash_len=32)


def peak_mib():
    """Process high-water mark, including Python, setup and all native allocations."""
    if sys.platform == "win32":
        import ctypes as c
        from ctypes import wintypes as w

        class Counters(c.Structure):
            _fields_ = [("cb", w.DWORD), ("faults", w.DWORD),
                        ("peak", c.c_size_t), ("working", c.c_size_t),
                        ("quota", c.c_size_t * 6)]
        current = c.windll.kernel32.GetCurrentProcess
        current.restype = w.HANDLE
        info = Counters()
        info.cb = c.sizeof(info)
        get_memory = c.windll.psapi.GetProcessMemoryInfo
        get_memory.argtypes = [w.HANDLE, c.POINTER(Counters), w.DWORD]
        if not get_memory(current(), c.byref(info), info.cb):
            raise c.WinError()
        return info.peak / 2**20
    import resource
    high = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return high / (2**20 if sys.platform == "darwin" else 1024)


def prepare(case):
    # The first two operations have no stored-record verification path.
    if case == "salt-only":
        return lambda: token_bytes(16), 20000
    if case == "sha256-once":
        salt = token_bytes(16)
        return lambda: sha256(salt + INPUT).digest(), 20000
    if case in ("argon2id-64m", "argon2id-19m"):
        hasher = ph if case == "argon2id-64m" else SMALL
        record = hasher.hash(INPUT)
        return lambda: hasher.verify(record, INPUT), 1
    saved = save_scrypt(INPUT, profile=case)
    return lambda: verify_scrypt(saved, INPUT), 1


def worker(case, count):
    operation, batch = prepare(case)
    for _ in range(WARMUPS):
        if not operation():
            raise RuntimeError("Warm-up failed")
    elapsed = []
    start_cpu = process_time_ns()
    for _ in range(count):
        start = perf_counter_ns()
        for _ in range(batch):
            result = operation()
        elapsed.append(perf_counter_ns() - start)
        if not result:
            raise RuntimeError("Unexpected verification failure")
    cpu = process_time_ns() - start_cpu
    return dict(case=case, batch=batch, elapsed_ns=elapsed, cpu_ns=cpu,
                peak_mib=round(peak_mib(), 2))


def summarize(rows):
    values = sorted(n / row["batch"] / 1e6 for row in rows for n in row["elapsed_ns"])
    operations = sum(row["batch"] * len(row["elapsed_ns"]) for row in rows)
    return dict(median_ms=round(median(values), 7),
                p95_ms=round(values[ceil(0.95 * len(values)) - 1], 7),
                mean_cpu_ms=round(sum(r["cpu_ns"] for r in rows) / operations / 1e6, 7),
                peak_process_mib=max(row["peak_mib"] for row in rows))


def collect(samples, rounds):
    results = {key: [] for key in CASES}
    for i in range(rounds):
        # Rotate the order across rounds. Each case starts in a clean process.
        order = CASES[i % len(CASES):] + CASES[:i % len(CASES)]
        for case in order:
            cmd = [sys.executable, "-B", os.path.abspath(__file__), "--worker", case,
                   "--samples", str(samples)]
            results[case].append(json.loads(subprocess.check_output(cmd, text=True)))
    return dict(
        recorded_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        platform=platform.system(), machine=platform.machine(), logical_cpus=os.cpu_count(),
        python=platform.python_version(), openssl=ssl.OPENSSL_VERSION,
        argon2_cffi=version("argon2-cffi"), bindings=version("argon2-cffi-bindings"),
        samples_per_round=samples, rounds=rounds, warmups_per_process=WARMUPS,
        input_bytes=len(INPUT), salt_bytes=16, output_bytes=32,
        profiles={
            "argon2id-64m": dict(m_kib=ph.memory_cost, t=ph.time_cost, p=ph.parallelism),
            "argon2id-19m": dict(m_kib=SMALL.memory_cost, t=SMALL.time_cost, p=SMALL.parallelism),
            **{name: vars(config) for name, config in PROFILES.items()},
        },
        summary={key: summarize(rows) for key, rows in results.items()}, raw=results,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=10, metavar="N",
                        help="timed samples per case per round, 3 to 50 (default 10)")
    parser.add_argument("--rounds", type=int, default=3, metavar="N",
                        help="fresh processes per case, 1 to 5 (default 3)")
    parser.add_argument("--json", action="store_true", help="print raw data and summary")
    parser.add_argument("--worker", choices=CASES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 3 <= args.samples <= 50 or not 1 <= args.rounds <= 5:
        parser.error("Use 3 to 50 samples and 1 to 5 rounds")
    if args.worker:
        print(json.dumps(worker(args.worker, args.samples)))
        return
    data = collect(args.samples, args.rounds)
    if args.json:
        print(json.dumps(data, indent=2))
        return
    print("Single process per case and round. Peak includes Python and setup.")
    print("Salt generation and a single digest are controls, never password verifiers.")
    print(f"{'Case':<17} {'Median ms':>12} {'P95 ms':>12} {'CPU ms/op':>12} {'Peak MiB':>11}")
    for key, row in data["summary"].items():
        print(f"{key:<17} {row['median_ms']:>12.6f} {row['p95_ms']:>12.6f} "
              f"{row['mean_cpu_ms']:>12.6f} {row['peak_process_mib']:>11.2f}")


if __name__ == "__main__":
    main()
