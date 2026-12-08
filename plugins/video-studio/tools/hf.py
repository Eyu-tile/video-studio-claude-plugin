#!/usr/bin/env python3
"""Render HyperFrames compositions with the right number of Chrome workers, and retry instead of failing.

  vs hf render [hyperframes render args...]     e.g. vs hf render -c compositions/lt.html --format mov -o lt.mov
  vs hf workers                                 how many workers this machine gets, and why

HyperFrames' own `--workers auto` falls back to ONE capture worker on machines and containers with 8 GB or less,
which makes overlay renders several times slower than they need to be. `vs hf render` sizes workers from the CPUs
and memory this process may really use (cgroup limits included): one per core, at most (memory - 1 GB) / 1.25 GB,
at most 6. It adds `--gpu` (hardware encoding) when `vs encoders` found a working one, and
`--no-low-memory-mode` when the installed CLI has it. If a render fails, it is retried with half the workers
(Chrome running out of shared memory or buffer space is the usual cause), down to one.
Any `--workers` you pass yourself wins. VS_HF_CMD overrides the command (default: npx hyperframes).
"""
import os
import platform
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die  # noqa: E402

PER_WORKER_MB, RESERVE_MB, MAX_WORKERS = 1280, 1024, 6


def _read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def cpus():
    n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 1)
    quota = _read("/sys/fs/cgroup/cpu.max").split()           # cgroup v2: "<quota> <period>" or "max <period>"
    if len(quota) == 2 and quota[0] != "max":
        n = min(n, max(1, int(int(quota[0]) / int(quota[1]))))
    return max(1, n)


def memory_mb():
    lim = _read("/sys/fs/cgroup/memory.max")
    cg = int(lim) // 2 ** 20 if lim.isdigit() else None
    total = None
    if platform.system() == "Darwin":
        try:
            total = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout) // 2 ** 20
        except (OSError, ValueError):
            pass
    else:
        for ln in _read("/proc/meminfo").splitlines():
            if ln.startswith("MemTotal:"):
                total = int(ln.split()[1]) // 1024
    vals = [v for v in (cg, total) if v]
    return min(vals) if vals else 4096


def workers():
    c, m = cpus(), memory_mb()
    by_mem = max(1, (m - RESERVE_MB) // PER_WORKER_MB)
    return max(1, min(c, by_mem, MAX_WORKERS)), c, m


def base_cmd():
    return shlex.split(os.environ.get("VS_HF_CMD", "npx --yes hyperframes"))


def supports(flag):
    try:
        p = subprocess.run(base_cmd() + ["render", "--help"], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return flag in (p.stdout + p.stderr)


def render(args):
    user_workers = any(a == "--workers" or a.startswith("--workers=") for a in args)
    n, c, m = workers()
    extra = []
    if not user_workers:
        extra += ["--workers", str(n)]
    if "--gpu" not in args and "--docker" not in args:
        try:
            import encoders
            if encoders.pick("h264"):
                extra.append("--gpu")
        except Exception:   # probing is best-effort
            pass
    low_mem = (not user_workers and n > 1 and "--no-low-memory-mode" not in args and supports("--no-low-memory-mode"))
    while True:
        cmd = base_cmd() + ["render", *args, *extra, *(["--no-low-memory-mode"] if low_mem else [])]
        print(f"vs hf: {' '.join(cmd)}  ({c} CPU, {m} MB)", file=sys.stderr)
        p = subprocess.run(cmd)
        if p.returncode == 0 or user_workers or n <= 1:
            return p.returncode
        n = max(1, n // 2)
        extra[extra.index("--workers") + 1] = str(n)
        low_mem = low_mem and n > 1
        print(f"vs hf: render failed ({p.returncode}); retrying with {n} worker(s)", file=sys.stderr)


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    if sys.argv[1] == "workers":
        n, c, m = workers()
        print(f"{n} worker(s): {c} CPU, {m} MB memory -> one per CPU, at most ({m} - {RESERVE_MB}) / "
              f"{PER_WORKER_MB} = {max(1, (m - RESERVE_MB) // PER_WORKER_MB)}, at most {MAX_WORKERS}")
        return 0
    if sys.argv[1] != "render":
        die("usage: vs hf render [hyperframes render args] | vs hf workers")
    return render(sys.argv[2:])


if __name__ == "__main__":
    sys.exit(main())
