"""Keep only the counters used by Watch while a cast file stays unchanged."""
from functools import lru_cache
import json


@lru_cache(maxsize=1)
def _read(path, identity):
    strategy = json.loads(path.read_bytes())["strategy"]
    practice = strategy["practiceScore"]
    receipt = practice.get("finish", {})
    route = practice.get("fromStart", {})
    queue = route.get("queue", {})
    fields = ("tests", "median", "passed", "stopped", "pruned", "replacements", "gap")
    matches = {k: queue[k] for k in fields if k in queue}
    result = {"runs": matches}
    if (route.get("state") == "completed" and receipt.get("launches", 0) >= 1
            and receipt.get("parts") == 100):
        result["finishTick"] = receipt["gameTick"]
    reference = strategy.get("playback") or {}
    if reference.get("verified") and reference.get("name") == "Zaspar":
        result["benchmarkTick"] = reference["tick"]
    return result


def cast_summary(path):
    """Re-read replacements and edits, and never carry results across a missing file."""
    try:
        info = path.stat()
        data = _read(path, (info.st_ino, info.st_mtime_ns, info.st_size))
        return {**data, "runs": data["runs"].copy()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return {}
