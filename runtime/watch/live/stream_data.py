"""Read bounded samples from one-engineer logs and label recorded moves."""

import json
import math
import os
import re
import stat


_LABEL = {
    "automation-science-pack": "red science",
    "logistic-science-pack": "green science",
    "chemical-science-pack": "blue science",
    "electronic-circuit": "green circuits",
    "advanced-circuit": "red circuits",
    "iron-gear-wheel": "gears",
    "assembling-machine-1": "assembler 1",
    "assembling-machine-2": "assembler 2",
}


def number(v):
    return type(v) in (int, float) and -1e15 < v < 1e15 and math.isfinite(v)


def tick(v):
    return v if type(v) is int and 0 <= v < 10**10 else 0


def clean(value, size=70):
    if not isinstance(value, str) or re.search(r"(^|[^0-9])/|/(?![0-9])|\\", value):
        return ""
    return re.sub(r"[^a-zA-Z0-9_ .+\-:/]", "", value)[:size]


def label(value):
    name = clean(value)
    return _LABEL.get(name, name.replace("-", " ").replace("_", " "))


def decode(raw):
    try:
        value = json.loads(raw)
        return value if isinstance(value, dict) else {}
    except (ValueError, RecursionError):
        return {}


def regular(path):
    # Only fixed observer filenames in the configured roots. Reject symlinks
    # anywhere in the chain, including a redirected script-output directory.
    return path.resolve(strict=True) == path and stat.S_ISREG(path.stat().st_mode)


def tail(path, size):
    try:
        if regular(path):
            with path.open("rb") as f:
                start = max(0, os.fstat(f.fileno()).st_size - size)
                f.seek(start)
                data = f.read(size)
                return data.partition(b"\n")[2] if start else data
    except (OSError, RuntimeError):
        pass
    return b""


def rows(path, size=4096):
    return [r for line in tail(path, size).splitlines() if (r := decode(line))]


def read_plan(folder, first, last):
    """Read only a small window around the observed steps of a numbered plan."""
    result = {}
    path = folder / "plan.jsonl"
    try:
        if not regular(path):
            return result
        with path.open("rb") as f:
            lo, hi = 0, os.fstat(f.fileno()).st_size
            for _ in range(20):
                if hi - lo <= 8192:
                    break
                mid = (lo + hi) // 2
                f.seek(mid)
                f.readline(4096)
                step = decode(f.readline(4096)).get("step")
                if type(step) is int and step < first:
                    lo = mid
                else:
                    hi = mid
            f.seek(lo)
            for line in f.read(32768).splitlines():
                item = decode(line)
                step = item.get("step")
                if type(step) is int and first <= step <= last:
                    result[step] = item
                    if step == last:
                        break
    except (OSError, RuntimeError):
        pass
    return result


def move(plan, receipt):
    action = clean(receipt.get("action") or plan.get("action"))
    q = plan.get("request") if action == plan.get("action") else {}
    if not isinstance(q, dict) or not q:
        return label(action).capitalize() or "Starting"
    what = label(
        q.get("item") or q.get("name") or q.get("recipe") or q.get("technology")
    )
    loc = q.get("entity") or q.get("anchor") or q
    where = ""
    if isinstance(loc, dict) and number(loc.get("x")) and number(loc.get("y")):
        where = f" at ({loc['x']}, {loc['y']})"
    verb = {
        "extract": "Collect",
        "insert": "Deliver",
        "craft": "Queue",
        "build": "Place",
        "set-recipe": "Set recipe to",
        "research": "Queue research on",
        "mine": "Mine",
        "move": "Walk",
    }.get(action, label(action).capitalize())
    count = receipt.get("moved") if receipt.get("event") == "done" else None
    if not count:
        count = q.get("count")
    amount = f"{count} × " if number(count) and count > 1 else ""
    return (verb + " " + amount + what).strip() + where


def read_frames(path, size=98304):
    frames = []
    lines = tail(path, size).splitlines()
    stride = max(1, len(lines) // 140)
    for line in lines[:-1:stride] + lines[-1:]:
        try:
            t, step, op, _, x, y, _ = line.split()
            frames.append(
                (
                    tick(int(t) + 751),
                    int(step),
                    clean(op.decode("ascii")),
                    [round(int(x) / 256, 1), round(int(y) / 256, 1)],
                )
            )
        except (ValueError, OverflowError):
            continue
    return frames
