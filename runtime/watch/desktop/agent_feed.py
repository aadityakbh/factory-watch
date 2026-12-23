"""Read the local team's published measurements without scanning any game logs."""

import json
from pathlib import Path

MAX_BYTES = 96 * 1024
MAX_AGE = 45


def agent_view(path: Path, now: float):
    try:
        with path.open("rb") as stream:
            body = stream.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            return None
        view = json.loads(body)
        if not isinstance(view, dict):
            return None
        stamp = view.get("updatedAt")
        if type(stamp) not in (int, float) or not -2 <= now - stamp <= MAX_AGE:
            return None
        rows = view.get("agents")
        if not isinstance(rows, list) or not 1 <= len(rows) <= 16:
            return None
        for row in rows:
            if not isinstance(row, dict):
                return None
            if not all(isinstance(row.get(k), str) and row[k].strip() for k in ("role", "lane")):
                return None
            for key in ("queued", "running", "games"):
                if not isinstance(row.get(key, []), list):
                    return None
        # Invalid non-finite numbers would otherwise break the whole live response.
        json.dumps(view, allow_nan=False)
        return view
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        return None
