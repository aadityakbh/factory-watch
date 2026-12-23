"""Serve the local strategy tab without running a second history scan per viewer."""
import importlib.util
import json
import threading
import time

from queue_reports import is_recent

FILES = {
    "/swarm.js": ("swarm.js", "text/javascript; charset=utf-8"),
    "/swarm.css": ("swarm.css", "text/css; charset=utf-8"),
    "/api/swarm": ("data.py", "application/json; charset=utf-8"),
}

_lock = threading.Lock()
_cached = None
_last = None


def _current_queue(result):
    """Use the same waiting list for both Swarm counters and the game list."""
    pulse = result.get("pulse")
    if not isinstance(pulse, dict) or not isinstance(pulse.get("queue"), list):
        return result
    observed = pulse.get("observed")
    if not isinstance(observed, (int, float)):
        return result
    queue = []
    running = {(g["batch"], g["name"]) for g in pulse.get("games", [])
               if isinstance(g, dict) and "batch" in g and "name" in g}
    for batch in pulse["queue"]:
        stamp = batch.get("updated")
        if not isinstance(stamp, (int, float)) or not is_recent(observed - stamp):
            continue
        names = [name for name in batch["queued"] if (batch["batch"], name) not in running]
        if names:
            queue.append(dict(batch, queued=names))
    count = sum(len(row["queued"]) for row in queue)
    return dict(result, queued=count, pulse=dict(pulse, queue=queue, queued=count))


def _snapshot(file):
    global _cached, _last
    # Use arrival time for grouping. Waiting behind a slow first read does
    # not turn two simultaneous requests into separate history scans.
    arrived = time.monotonic()
    with _lock:
        stat = file.stat()
        identity = (file, stat.st_ino, stat.st_mtime_ns, stat.st_size)
        if not _cached or _cached[0] != identity:
            spec = importlib.util.spec_from_file_location("swarm_watch_data", file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            _cached = (identity, module)
            _last = None

        # Share only the encoded bytes within a burst. A slow scan must not
        # extend the freshness of an old game or queue reading.
        if _last and arrived - _last[0] < 0.45:
            return _last[1]
        value = _cached[1].snapshot()
        if not isinstance(value, dict):
            return None
        data = json.dumps(_current_queue(value), allow_nan=False, separators=(",", ":")).encode()
        _last = arrived, data
        return data


def serve(request, key, root):
    name, kind = FILES[key]
    file = root / name
    if not file.is_file() or file.resolve() != file:
        return request.send_data(code=404)
    data = _snapshot(file) if key == "/api/swarm" else file.read_bytes()
    if data is None:
        return request.send_data(code=503)
    return request.send_data(data, kind)
