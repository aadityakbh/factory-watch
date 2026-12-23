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
import threading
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
        self._guard = threading.RLock()
        self._last = 1

    def reset(self):
        with self._guard:
            self.previous = self.since = None
            self._last = 1

    def read(self):
        # Two concurrent families can reach the one-second poll boundary
        # together. Do not turn a few milliseconds of I/O into a rate spike.
        with self._guard:
            if self.previous and 0 <= time.monotonic() - self.previous.at < 0.75:
                return self._last
            try:
                self._last = self.observe(sample())
            except (KeyError, OSError, subprocess.SubprocessError, ValueError):
                self.reset()
            return self._last

    def recovery_limit(self, age):
        """Recover one seat at a time after the shared emergency cooldown."""
        with self._guard:
            if age < 8:
                return 0
            x = self.previous
            # Recover earlier only when a full set of quiet samples, at
            # least 3 GiB of file-backed memory and ample disk all agree.
            if (
                x
                and self.since is not None
                and x.at - self.since >= 9
                and 0 <= time.monotonic() - x.at < 2
                and x.disk >= 14336
                and x.idle >= 320
                and x.file_backed >= 3072
            ):
                return min(4, 1 + int((age - 8) // 3))
            return 1 if age < 20 else 2 if age < 30 else 4

    def observe(self, now):
        prev = self.previous
        self.previous = now
        dt = now.at - prev.at if prev else 0
        # Existing swap usage can remain high for hours after recovery.
        # A current burst of writes is a reason to defer even a first seat.
        if 0 < dt <= 3 and (now.swap_out - prev.swap_out) / dt >= 32:
            self.since = None
            return 0
        # Free + speculative and file-backed pages overlap. Treat them as
        # separate minimum checks. Never sum them as physical headroom.
        if now.disk < 12288 or now.idle < 192 or now.file_backed < 2304:
            self.since = None
            return 1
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
