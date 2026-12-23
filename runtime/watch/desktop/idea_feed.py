"""Read the public strategy feed. Never read chat histories or write game orders."""

import json
import re
from functools import lru_cache

_KEY = re.compile(r"[A-Za-z0-9_.-]{1,96}")
_RECEIPT = re.compile(r"checkpoint-[A-Za-z0-9_-]{1,64}")


def document(path, limit):
    try:
        if path.resolve(strict=True) != path or not path.is_file():
            return {}
        with path.open("rb") as stream:
            data = stream.read(limit + 1)
        raw = json.loads(data) if len(data) <= limit else None
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError, RuntimeError):
        return {}


def text(value, limit):
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > limit
        or not value.isprintable()
        or re.search(r"[<>\\]|(?<!\d)/|/(?!\d)", value)
    ):
        raise ValueError("Bad feed field")
    return value.strip()


def public_row(row, experiments, updated):
    if row["role"] != "Ideas" or not _RECEIPT.fullmatch(row["source"]):
        return
    if not _KEY.fullmatch(row["id"]) or not _KEY.fullmatch(row["run"]):
        return
    if type(row["at"]) is not int or not 0 < row["at"] <= updated + 1:
        return
    entry = dict(
        id=row["id"],
        at=row["at"],
        role="Ideas",
        run=row["run"],
        source=row["source"],
        kind=text(row["kind"], 48),
        title=text(row["title"], 128),
        body=text(row["body"], 700),
    )
    d = experiments / entry["source"]
    result = document(d / "supply-result.json", 16384)
    if (
        result.get("id") != d.name
        or result.get("state") not in ("passed", "cut")
        or document(d / "metadata.json", 8192).get("name") != entry["run"]
    ):
        return
    entry["result"] = "interrupted" if result.get("infrastructure") else result["state"]
    if "step" in row:
        step = row["step"]
        if type(step) is not int or not 0 <= step <= result["step"]:
            return
        entry["step"] = step
    return entry


@lru_cache(maxsize=2)
def _load(path, experiments, version):
    feed = document(path, 32768)
    updated = feed.get("updatedAt")
    rows = feed.get("messages")
    if (
        feed.get("version") != 1
        or type(updated) is not int
        or not isinstance(rows, list)
    ):
        return []
    public = {}
    for row in rows[:24]:
        try:
            item = public_row(row, experiments, updated)
            if item:
                public.setdefault(item["id"], item)
        except (TypeError, KeyError, ValueError):
            continue
    return sorted(public.values(), key=lambda item: item["at"], reverse=True)


def messages(path, experiments):
    """New atomic publication invalidates the cache, including on same-size edits."""
    try:
        st = path.lstat()
        return _load(path, experiments, (st.st_ino, st.st_mtime_ns, st.st_size))
    except OSError:
        return []
