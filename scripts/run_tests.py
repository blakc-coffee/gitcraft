"""Run the Python tests faster on a laptop: one process per test class, several at once.

Most tests build real Git repositories, so they wait on disk and git processes rather than
on Python; running classes side by side uses the idle time. test_performance measures timing,
so it runs on its own afterwards. CI keeps the plain `unittest discover` run.

Run from the repository root:  python -S scripts/run_tests.py [--workers N]
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import os
import subprocess
import sys
import time
import unittest

sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]

ROOT = Path(__file__).resolve().parent.parent
SERIAL = ("test_performance",)


def test_classes():
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    names = set()
    def walk(item):
        if isinstance(item, unittest.TestSuite):
            for child in item:
                walk(child)
        else:
            names.add(f"{type(item).__module__}.{type(item).__qualname__}")
    walk(suite)
    return sorted(names)


def run(name):
    start = time.monotonic()
    # Same import paths as `unittest discover -s tests` run from the repository root.
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(ROOT), str(ROOT / "tests")])}
    result = subprocess.run([sys.executable, "-S", "-m", "unittest", name], cwd=ROOT, env=env,
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    return name, result.returncode, result.stderr, time.monotonic() - start


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workers", type=int, default=max(2, min(6, (os.cpu_count() or 2) - 1)))
    workers = parser.parse_args().workers
    names = test_classes()
    parallel = [name for name in names if not name.startswith(SERIAL)]
    serial = [name for name in names if name.startswith(SERIAL)]
    start, failed = time.monotonic(), []
    with ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(run, parallel))
    results += [run(name) for name in serial]
    for name, code, stderr, seconds in sorted(results, key=lambda item: -item[3]):
        summary = next((line for line in reversed(stderr.splitlines()) if line.startswith(("OK", "FAILED"))), "no result")
        print(f"{seconds:7.1f}s  {summary:<24} {name}")
        if code:
            failed.append((name, stderr))
    for name, stderr in failed:
        print(f"\n===== {name} =====\n{stderr}")
    print(f"\n{len(names)} test classes, {len(failed)} failed, {time.monotonic() - start:.0f}s with {workers} workers")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
