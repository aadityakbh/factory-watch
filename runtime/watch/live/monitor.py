"""Read-only Factory Watch. Explicit files only, served on loopback."""

import argparse
import json
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

import watch_now
from swarm import data as swarm

HERE = Path(__file__).resolve().parent
_recording_lock = Lock()


def encode(payload):
    return json.dumps(payload, allow_nan=False, separators=(",", ":")).encode()


@lru_cache(maxsize=1)
def _recording(stamp):
    body = encode(watch_now.recorded())
    if stamp != watch_now.recording_stamp():
        raise OSError("recording changed during load")
    return body


def recording_body():
    # Concurrent cold requests should build one immutable response between them.
    with _recording_lock:
        return _recording(watch_now.recording_stamp())


def handler(folders=(), scheduler=None):
    files = {
        "/current.js": (HERE / "current.js", "text/javascript"),
        "/current.css": (HERE / "current.css", "text/css"),
        "/swarm": (watch_now.ROOT / "analysis/swarm/index.html", "text/html"),
    }
    wall = (HERE / "wall.html").read_bytes()
    if scheduler:
        for suffix, kind in [("js", "text/javascript"), ("css", "text/css")]:
            files[f"/swarm.{suffix}"] = (HERE / "swarm" / f"swarm.{suffix}", kind)
        wall = wall.replace(
            b"</head>",
            b'<link rel="stylesheet" href="/swarm.css"><script defer src="/swarm.js"></script></head>',
        )

    def response(path):
        if path in ("/", "/wall"):
            return wall, "text/html"
        if path in files:
            file, kind = files[path]
            return file.read_bytes(), kind
        if path == "/api/live-only":
            if not folders and not scheduler:
                return recording_body(), "application/json"
            result = watch_now.snapshot(folders)
        elif path == "/api/swarm" and scheduler:
            result = swarm.snapshot(scheduler)
        else:
            return None
        return encode(result), "application/json"

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            port = self.server.server_port
            if self.headers.get("Host") not in (
                f"127.0.0.1:{port}",
                f"localhost:{port}",
            ):
                return self.send_error(403)
            try:
                data = response(self.path.partition("?")[0])
            except (OSError, ValueError, KeyError, TypeError):
                return self.send_error(503)
            if data is None:
                return self.send_error(404)
            body, kind = data
            self.send_response(200)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            if self.command == "GET":
                self.wfile.write(body)

        do_HEAD = do_GET

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument(
        "--run-dir",
        action="append",
        type=Path,
        default=[],
        help="Experiment directory containing profile/script-output. Repeat up to six times.",
    )
    parser.add_argument(
        "--scheduler", type=Path, help="Scheduler root containing supply-history.jsonl"
    )
    args = parser.parse_args()
    folders = [p.resolve() for p in args.run_dir]
    if len(folders) > 6 or any(
        not (p / "profile/script-output").is_dir() for p in folders
    ):
        parser.error("Expected up to six experiment folders with profile/script-output")
    scheduler = args.scheduler.resolve() if args.scheduler else None
    if scheduler and not (scheduler / "supply-history.jsonl").is_file():
        parser.error("Expected a scheduler folder with supply-history.jsonl")
    with ThreadingHTTPServer(
        ("127.0.0.1", args.port), handler(folders, scheduler)
    ) as server:
        print(f"Factory Watch at http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
