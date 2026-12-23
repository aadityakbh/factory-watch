"""Local read-only Factory Watch. No game client or Python packages required."""

import argparse
import datetime as dt
import json
import math
import re
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PACKS = ("automation", "logistic", "chemical", "production", "utility")
METRICS = (
    "iron-plate",
    "copper-plate",
    "steel-plate",
    "burner-mining-drill",
    "electric-mining-drill",
    "stone-furnace",
    "lab",
    "assembling-machine-1",
    "rocket-silo",
    "rocket-part",
)
NAMES = re.compile(r"[a-z][a-z0-9-]{0,55}")


def number(v):
    return v if type(v) in (float, int) and 0 <= v < 1e12 and math.isfinite(v) else 0


def label(v):
    return v.replace("-", " ") if isinstance(v, str) and NAMES.fullmatch(v) else ""


def timestamp(v):
    return dt.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()


def read_file(directory, name, tail=False):
    """Bound reads even when logs grow to hundreds of MB."""
    path = directory / name
    if path.is_symlink():
        raise ValueError("Refusing a linked file")
    if not path.is_file():
        if tail:
            return []
        raise ValueError("Missing metadata")
    size = 256 * 1024 if tail else 2 * 1024 * 1024
    with path.open("rb") as f:
        if not tail:
            return json.loads(f.read(size))
        cut = max(0, f.seek(0, 2) - size)
        f.seek(cut)
        data = f.read(size).splitlines()[int(bool(cut)) :]
    rows = []
    for line in data:
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                rows.append(item)
        except (ValueError, UnicodeError):
            pass  # A writer can be in the middle of a line.
    return rows


def sample(t, baseline=None):
    baseline = baseline or {}
    made, used = t.get("production", {}), t.get("consumption", {})
    keys = [k + "-science-pack" for k in PACKS]
    clock = next(
        k
        for k in ("practice_wall_seconds", "draw_wall_seconds", "wall_seconds")
        if isinstance(t.get(k), (float, int))
    )
    return dict(
        t=round(number(t.get("wall_seconds")), 3),
        elapsed=round(number(t[clock]), 3),
        setup=clock != "wall_seconds",
        game=round(number(t.get("game_ticks")) / 60, 3),
        made={k: number(made.get(k)) for k in METRICS},
        science=[[number(made.get(k)), number(used.get(k))] for k in keys],
        launched=t.get("finished") is True
        and number(t.get("rockets")) > number(baseline.get("rockets"))
        and type(t.get("launch_tick")) is int
        and number(baseline.get("tick")) < t["launch_tick"] <= number(t.get("tick")),
    )


def describe(action, result, payload):
    item = label(payload.get("item")) or "items"
    if result.get("ok") is False:
        return "Action rejected"
    if action == "mine":
        return ", ".join(
            f"{number(n)} {label(k)}"
            for k, n in result.get("items", {}).items()
            if label(k)
        ) or label(result.get("name"))
    if action == "move":
        return f"{number(result.get('movement', {}).get('distance')):.1f} tiles"
    if action in ("insert", "extract"):
        word = "to" if action == "insert" else "from"
        return f"{number(result.get('inserted'))} {item} {word} {label(result.get('entity')) or 'machine'}"
    if action == "craft":
        return f"{number(result.get('queued'))} {label(result.get('recipe'))} queued"
    if action == "research":
        return label(result.get("technology")) + " requested"
    return label(result.get("name")) or label(result.get("entity")) or "Step reported"


def receipts(rows, start):
    pending, jobs = {}, []
    for row in rows:
        key = row.get("job_id")
        if row.get("phase") == "submitted":
            pending[key] = row.get("payload") or {}
        if row.get("phase") != "finished" or not row.get("at"):
            continue
        payload = pending.pop(key, {})
        results = [r for r in row.get("results", []) if isinstance(r, dict)]
        ok = (
            row.get("status") == "completed"
            and bool(results)
            and all(r.get("ok") is True for r in results)
        )
        jobs.append(
            dict(
                t=round(timestamp(row["at"]) - start, 3),
                action=label(row.get("action")) or "other",
                ok=ok,
                steps=[describe(row.get("action"), r, payload) for r in results[:24]],
                count=len(results),
            )
        )
    return jobs


def snapshot(directory):
    run = read_file(directory, "run.json")
    state = label(run.get("state")) or "waiting"
    telemetry = read_file(directory, "telemetry.jsonl", tail=True)
    if not telemetry or not run.get("started_at"):
        return dict(state=state, samples=[], jobs=[])
    jobs = receipts(
        read_file(directory, "jobs.jsonl", tail=True), timestamp(run["started_at"])
    )
    baseline = run.get("baseline") or {}
    return dict(
        state=state,
        samples=[sample(t, baseline) for t in telemetry[-60:]],
        jobs=jobs[-40:],
        sampled=timestamp(telemetry[-1]["observed_at"]),
    )


def serve(directory, port):
    assets = {
        "/": ("text/html", "index.html"),
        "/watch.css": ("text/css", "watch.css"),
        "/watch.js": ("text/javascript", "watch.js"),
    }
    cache = {}

    class Handler(BaseHTTPRequestHandler):
        timeout = 3

        def do_GET(self):
            if self.headers.get("Host") not in (
                f"localhost:{self.server.server_port}",
                f"127.0.0.1:{self.server.server_port}",
            ):
                return self.send_error(403)
            if self.path == "/data":
                mime = "application/json"
                if not directory:
                    body = (ROOT / "opening.json").read_bytes()
                else:
                    if time.monotonic() >= cache.get("until", 0):
                        try:
                            obj = snapshot(directory)
                        except (
                            ValueError,
                            KeyError,
                            TypeError,
                            AttributeError,
                            OSError,
                        ):
                            obj = {"error": True}
                        cache.update(
                            data=json.dumps(obj).encode(), until=time.monotonic() + 1
                        )
                    body = cache["data"]
            elif self.path in assets:
                mime, name = assets[self.path]
                body = (ROOT / name).read_bytes()
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header(
                "Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'"
            )
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Factory Watch   http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-dir", type=Path, help="Folder containing run.json and JSONL logs"
    )
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if args.run_dir and not (args.run_dir / "run.json").is_file():
        parser.error("--run-dir must point directly to a run containing run.json")
    serve(args.run_dir, args.port)
