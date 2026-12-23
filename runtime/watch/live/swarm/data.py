"""Factory Watch trial ledger for an explicitly configured scheduler root."""

import re
import time
from functools import lru_cache

from stream_data import clean, decode, number, read_frames, regular, tail, tick

ID = re.compile(r"checkpoint-[0-9a-zA-Z_-]{1,80}")


def identifier(value):
    return value if isinstance(value, str) and ID.fullmatch(value) else None


def origin(root, checkpoint):
    meta = decode(tail(root / "experiments" / checkpoint / "checkpoint.json", 16384))
    parent = identifier(meta.get("parent"))
    at = tick(meta.get("raw_tick"))
    if parent and at and type(meta.get("after_step")) is int:
        return dict(parent=parent, at=at, move=meta["after_step"] + 1)


def fresh_tick(folder, now):
    """Require a fresh decision log. No process discovery or PID access."""
    path = folder / "profile/script-output/decision.txt"
    try:
        if (folder / "supply-result.json").exists() or not regular(path):
            return None
        if 0 <= now - path.stat().st_mtime <= 15 and (
            frames := read_frames(path, size=1024)
        ):
            return frames[-1][0]
    except OSError:
        pass


@lru_cache(maxsize=8192)
def trial(line):
    """Cache immutable fields by exact bytes, independent of file offsets or names."""
    row = decode(line)
    key = identifier(row.get("id"))
    status = row.get("state")
    if not key or status not in ("started", "passed", "cut", "pruned"):
        return None
    start = row.get("start") or row.get("time")
    minute = row.get("minute") or row.get("minutes")
    step, seconds = row.get("step"), row.get("seconds")
    return (
        key,
        clean(row.get("name"), 90),
        status,
        round(start, 3) if number(start) else None,
        identifier(row.get("checkpoint")),
        minute if number(minute) else None,
        step if type(step) is int else None,
        tick(row.get("last_tick")) or None,
        seconds if number(seconds) else None,
        clean(row.get("reason"), 135),
        bool(row.get("infrastructure")),
        None,
    )


def snapshot(root):
    history = root / "supply-history.jsonl"
    if not regular(history):
        raise ValueError("invalid history")
    # Scan the current file every time. A partial line can become a new record
    # on the next poll, while rotation or truncation naturally removes old IDs.
    started, final = {}, {}
    with history.open("rb") as source:
        for line in source:
            row = trial(line)
            if row is not None:
                dest = started if row[2] == "started" else final
                dest[row[0]] = row

    now = time.time()
    trials, parents = [], {}
    unconfirmed = 0
    for key, row in {**started, **final}.items():
        if row[3] is None:
            continue
        fields = list(row)
        cp = fields[4]
        if fields[2] == "started":
            folder = root / "experiments" / key
            fields[7] = fresh_tick(folder, now)
            if not fields[7]:
                unconfirmed += 1
                continue
            cp = (
                identifier(decode(tail(folder / "metadata.json", 16384)).get("parent"))
                or cp
            )
            fields[4] = cp
        if cp and cp not in parents:
            parents[cp] = origin(root, cp)
        trials.append(fields)
    trials.sort(key=lambda r: r[3])
    return dict(
        mode="scheduler",
        now=now,
        trials=trials,
        sources={cp: parent for cp, parent in parents.items() if parent},
        unconfirmed=unconfirmed,
        unreadable=0,
        search={"routes": {}},
        alignment={},
        scaling=dict(valid=False, rows=[]),
        report={},
    )
