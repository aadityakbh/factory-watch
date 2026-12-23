"""Factory Watch trial ledger for an explicitly configured scheduler root."""

import re
import time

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
        if 0 <= now - path.stat().st_mtime <= 15 and (frames := read_frames(path)):
            return frames[-1][0]
    except OSError:
        pass


def snapshot(root):
    now = time.time()
    history = root / "supply-history.jsonl"
    if not regular(history):
        raise ValueError("invalid history")
    started, final = {}, {}
    with history.open("rb") as source:
        for line in source:
            row = decode(line)
            key = identifier(row.get("id"))
            if key and row.get("state") == "started":
                started[key] = row
            elif key and row.get("state") in ("passed", "cut", "pruned"):
                final[key] = row

    trials, parents = [], {}
    unconfirmed = 0
    for key, row in {**started, **final}.items():
        status = row["state"]
        start = row.get("start") or row.get("time")
        if not number(start):
            continue
        cp = identifier(row.get("checkpoint"))
        last = row.get("last_tick")
        if status == "started":
            folder = root / "experiments" / key
            last = fresh_tick(folder, now)
            if not last:
                unconfirmed += 1
                continue
            cp = (
                identifier(decode(tail(folder / "metadata.json", 16384)).get("parent"))
                or cp
            )
        if cp and cp not in parents and (parent := origin(root, cp)):
            parents[cp] = parent

        # Original compact wire format. No local paths, process IDs or raw records.
        minute = row.get("minute") or row.get("minutes")
        step, seconds = row.get("step"), row.get("seconds")
        trials.append(
            [
                key,
                clean(row.get("name"), 90),
                status,
                round(start, 3),
                cp,
                minute if number(minute) else None,
                step if type(step) is int else None,
                tick(last) or None,
                seconds if number(seconds) else None,
                clean(row.get("reason"), 135),
                bool(row.get("infrastructure")),
                None,
            ]
        )
    trials.sort(key=lambda r: r[3])
    return dict(
        mode="scheduler",
        now=now,
        trials=trials,
        sources=parents,
        unconfirmed=unconfirmed,
        unreadable=0,
        search={"routes": {}},
        alignment={},
        scaling=dict(valid=False, rows=[]),
        report={},
    )
