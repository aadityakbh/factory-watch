"""Read only the dedicated game board, never a chat history or activity log."""

from functools import lru_cache
import json
import os
from pathlib import Path
import re
import stat

_AUTHORS = {
    "Player",
    "Ideas",
    "Swarms",
    "Watch",
    "Factory Watch Infra",
    "Factory Watch",
    "Watch Infra",
}
_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}")
# Plain text only. Keep count ratios such as 9/300, never filesystem paths.
_TEXT = re.compile(r"(?:[\w .,:;!?%+#=()'’“”·→–—×±°−-]|(?<=\d)/(?=\d)){1,800}")
_LIMIT = 64 * 1024


def _row(line):
    try:
        row = json.loads(line.decode("utf-8"))
    except (ValueError, RecursionError):
        return None
    if not isinstance(row, dict):
        return None
    author, ident, at = row.get("author"), row.get("id"), row.get("at")
    if (
        not isinstance(author, str)
        or author not in _AUTHORS
        or not isinstance(ident, str)
        or not _ID.fullmatch(ident)
        or type(at) not in (float, int)
        or not 0 < at < 10**11
    ):
        return None
    item = dict(id=ident, at=at, author=author)
    for key in ("text", "case", "kind"):
        value = row.get(key)
        if key != "text" and value in (None, ""):
            continue
        if (
            not isinstance(value, str)
            or not value.strip()
            or not _TEXT.fullmatch(value)
            or (key != "text" and len(value) > 128)
        ):
            return None
        item[key] = value.strip()
    return item


def _stamp(info):
    return info.st_dev, info.st_ino, info.st_mtime_ns, info.st_ctime_ns, info.st_size


@lru_cache(maxsize=4)
def _read(path, stamp):
    with path.open("rb") as source:
        if _stamp(os.fstat(source.fileno())) != stamp:
            return ()
        offset = max(0, stamp[-1] - _LIMIT)
        source.seek(offset)
        data = source.read(_LIMIT)
    # Drop both an uncertain leading fragment and an unfinished final write.
    lines = data.split(b"\n")[int(offset > 0) : -1]
    latest = {}
    for line in lines:
        item = _row(line)
        if item and (item["id"] not in latest or latest[item["id"]]["at"] <= item["at"]):
            latest[item["id"]] = item
    return tuple(sorted(latest.values(), key=lambda item: item["at"])[-60:])


def board(path):
    """Return up to 60 recent game notes, ordered oldest first."""
    try:
        path = Path(path).absolute()
        if path.name != "board.jsonl" or path.resolve(strict=True) != path:
            return []
        info = path.stat()
        if not stat.S_ISREG(info.st_mode):
            return []
        return [dict(item) for item in _read(path, _stamp(info))]
    except (OSError, RuntimeError, ValueError):
        return []
