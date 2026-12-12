"""Generate fixtures in a parent process and sample RSS inside the fresh pipeline process."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Event, Thread
import time

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from main import settings
from tabulafuse.pipeline import run
from make_demo import generate


def worker(folder, count):
    cfg = settings()
    cfg.INPUT_DIR, cfg.OUTPUT_DIR, cfg.TEMP_DIR = (folder / n for n in ("input", "output", "temp"))
    cfg.LOG_ENABLED = False
    process = psutil.Process()
    stop = Event()
    samples = [process.memory_info().rss]
    def monitor():
        while not stop.wait(0.05):
            samples[0] = max(samples[0], process.memory_info().rss)
    thread = Thread(target=monitor)
    thread.start()
    start = time.perf_counter()
    try:
        result = run(cfg)
    finally:
        stop.set()
        thread.join()
    if result.status != "RECONCILED":
        raise RuntimeError(result.status)
    info = process.memory_info()
    peak = max(samples[0], info.rss, getattr(info, "peak_wset", 0), getattr(info, "peak_rss", 0))
    print(json.dumps({"records": count * 4, "seconds": round(time.perf_counter() - start, 2),
                      "peak_rss_mib": round(peak / 2**20, 2), "sample_ms": 50}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-sheet", type=int, default=25000)
    parser.add_argument("--worker", type=Path)
    args = parser.parse_args()
    if args.worker:
        worker(args.worker, args.per_sheet)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            generate(Path(tmp) / "input", args.per_sheet)
            subprocess.run([sys.executable, __file__, "--worker", tmp, "--per-sheet", str(args.per_sheet)], check=True)
