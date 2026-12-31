"""Bound the entire trial process tree, including the dedicated test browser."""
import os
import threading
import time
from pathlib import Path

import psutil

MIB = 1024**2
RESERVE = 1024 * MIB
PLANNED = 1024 * MIB
MAX_APP = 3072 * MIB


def preflight(available, projected=PLANNED):
    if not 0 < projected <= min(MAX_APP, available - RESERVE):
        raise MemoryError("Insufficient memory for trial and system reserve")
    return min(MAX_APP, available - RESERVE)


def within_limit(rss, available, budget, declared=PLANNED):
    # S8: compare RSS to the preflight budget and check the live reserve.
    # Available memory already excludes in-use pages, including this process.
    return rss <= min(budget, declared) and available >= RESERVE


def stop_tree(process):
    """Terminate only descendants of this dedicated verification process."""
    children = process.children(recursive=True)
    for child in children:
        try:
            child.kill()
        except psutil.NoSuchProcess:
            continue
    psutil.wait_procs(children, timeout=2)


class Watch:
    def __init__(self, log):
        self.allowance = preflight(psutil.virtual_memory().available)
        self.budget = min(self.allowance, PLANNED)
        self.process = psutil.Process()
        self.log = Path(log)
        self.log.parent.mkdir(exist_ok=True)
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def sample(self):
        processes = [self.process, *self.process.children(recursive=True)]
        rss = 0
        for proc in processes:
            try:
                rss += proc.memory_info().rss
            except psutil.NoSuchProcess:
                continue
        available = psutil.virtual_memory().available
        with self.log.open("a", encoding="ascii") as f:
            f.write(f"{time.time():.3f},{len(processes)},{rss},{available},{self.budget},{self.allowance}\n")
        if not within_limit(rss, available, self.budget):
            raise MemoryError("Trial memory budget breached")

    def _run(self):
        while not self.stop.wait(0.1):
            try:
                self.sample()
            except Exception as exc:
                print(f"STOP: {exc}", flush=True)
                try:
                    stop_tree(self.process)
                finally:
                    os._exit(70)

    def __enter__(self):
        self.log.write_text("timestamp,processes,rss,available,budget,allowance\n", encoding="ascii")
        self.sample()
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.thread.join()
        self.sample()
