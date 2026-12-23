"""macOS admission budget for short isolated checkpoint rehearsals.

Use only at OS warning level. Critical pressure remains a hard stop outside
this module. A worker budget is a ceiling, never a reservation. The global
seat lock and the live process count still arbitrate concurrent batches.
"""

import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

MIB = 1024 * 1024


@dataclass(frozen=True)
class Sample:
    at: float
    idle: float
    file_backed: float
    swap_in: float
    swap_out: float
    page_out: float
    disk: float


def sample():
    raw = subprocess.check_output(["/usr/bin/vm_stat"], text=True, timeout=0.4)
    scale = os.sysconf("SC_PAGE_SIZE") / MIB
    counters = {
        k: int(v) * scale for k, v in re.findall(r"^([^:\n]+):\s+(\d+)\.", raw, re.M)
    }
    return Sample(
        time.monotonic(),
        counters["Pages free"] + counters["Pages speculative"],
        counters["File-backed pages"],
        counters["Swapins"],
        counters["Swapouts"],
        counters["Pageouts"],
        shutil.disk_usage(Path(__file__).resolve().parent).free / MIB,
    )


class Admission:
    """Allow one extra slot per three quiet seconds, up to four at warning."""

    def __init__(self):
        self.previous = None
        self.since = None

    def reset(self):
        self.previous = self.since = None

    def read(self):
        try:
            return self.observe(sample())
        except (KeyError, OSError, subprocess.SubprocessError, ValueError):
            self.reset()
            return 1

    def observe(self, now):
        prev = self.previous
        self.previous = now
        # Free + speculative and file-backed pages overlap. Treat them as
        # separate minimum checks. Never sum them as physical headroom.
        if now.disk < 12288 or now.idle < 192 or now.file_backed < 2304:
            self.since = None
            return 1
        dt = now.at - prev.at if prev else 0
        if not 0 < dt <= 3:
            self.since = now.at
            return 1
        for field, ceiling in (("swap_out", 4), ("swap_in", 24), ("page_out", 8)):
            rate = (getattr(now, field) - getattr(prev, field)) / dt
            if rate < 0 or rate >= ceiling:
                self.since = None
                return 1
        if self.since is None:
            self.since = now.at
        return min(4, 1 + int((now.at - self.since) // 3))
