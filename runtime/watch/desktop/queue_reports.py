"""Read the scheduler's short-lived reports once per Watch update."""

import json
import os
import stat

MAX_BYTES = 256_000


def is_recent(age):
    # The writer replaces its heartbeat while waiting. Allow for a poll
    # whose start time is just before a new report arrives.
    return -2 <= age < 12


def _reports(folder, now, recent):
    """Return (file stem, age, report) triples from recent writers with a live PID.

    Reports are replaced atomically. Use the timestamp and bytes from the
    same file descriptor. A reused PID alone cannot keep an old batch alive.
    """
    reports = []
    for path in folder.glob("*.json"):
        try:
            if path.resolve(strict=True) != path or not path.is_file():
                continue
            with path.open("rb") as stream:
                info = os.fstat(stream.fileno())
                age = now - info.st_mtime
                if not recent(age) or not stat.S_ISREG(info.st_mode):
                    continue
                if info.st_size > MAX_BYTES:
                    continue
                payload = stream.read(MAX_BYTES + 1)
            if len(payload) > MAX_BYTES:
                continue
            obj = json.loads(payload)
            pid = obj.get("pid") if isinstance(obj, dict) else None
            if type(pid) is not int or not 1 < pid < 2**30:
                continue
            os.kill(pid, 0)
        except (OSError, ValueError, RuntimeError):
            continue
        reports.append((path.stem, age, obj))
    return reports


def fresh_reports(root, now):
    return [(age, row) for _, age, row in _reports(root / "pending", now, is_recent)]


def save_activity(root, now):
    """A save has a separate process and writes only on state transitions."""
    messages = {
        "saving": "Saving game progress",
        "checking": "Checking a saved game",
        "hold": "Save waiting for memory",
        "waiting": "Save waiting for a slot",
    }
    # Unlike the queue heartbeat, the writer removes its PID file on exit.
    # Match the half-hour expiry used by Swarm for a long save or slot wait.
    writers = root / "pending" / "writers"
    states = set()
    for key, _, row in _reports(writers, now, lambda age: -2 <= age < 1800):
        stamp = row.get("updated")
        if (key == str(row["pid"]) and isinstance(row.get("state"), str)
                and type(stamp) in (int, float) and -2 <= now - stamp < 1800):
            states.add(row["state"])
    return next((text for state, text in messages.items() if state in states), None)


def pending(reports):
    """Count waiting games once per batch and expose up to three public names."""
    count = 0
    names = []
    seen = set()
    for _, report in reports:
        batch = report.get("batch")
        waiting, running = report.get("queued"), report.get("running", {})
        if not isinstance(batch, str) or not batch or batch in seen:
            continue
        if not isinstance(waiting, list) or not isinstance(running, dict):
            continue
        seen.add(batch)
        for name in waiting:
            if not isinstance(name, str) or not name or name in running:
                continue
            count += 1
            if (len(names) < 3 and len(name) <= 96 and name.isascii()
                    and all(c.isalnum() or c in "._-" for c in name)):
                names.append(name)
    return count, names
