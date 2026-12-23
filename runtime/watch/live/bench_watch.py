"""Compare repeated local requests with no game or pre-existing server."""

import http.client
import json
import statistics
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

import monitor


def sample_scheduler(root):
    # 1,000 paired start + terminal records and six fresh decision logs.
    history = root / "supply-history.jsonl"
    now = time.time()
    with history.open("w") as f:
        for i in range(1006):
            row = dict(
                id=f"checkpoint-{i}",
                name=f"trial-{i}",
                minutes=68,
                start=now - 1006 + i,
                state="started",
            )
            print(json.dumps(row), file=f)
            if i < 1000:
                row.update(state="passed", seconds=1, last_tick=244800, step=3766)
                print(json.dumps(row), file=f)
            else:
                logs = root / "experiments" / row["id"] / "profile/script-output"
                logs.mkdir(parents=True)
                (logs / "decision.txt").write_text("100 7 done -1 512 -768 0\n")


def measure(route, scheduler=None, n=21):
    class Quiet(monitor.handler(scheduler=scheduler)):
        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Quiet) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            timings = []
            for _ in range(n + 1):
                start = time.perf_counter()
                client = http.client.HTTPConnection(*server.server_address, timeout=10)
                try:
                    client.request("GET", route)
                    response = client.getresponse()
                    payload = response.read()
                finally:
                    client.close()
                timings.append((time.perf_counter() - start) * 1000)
                if response.status != 200:
                    raise RuntimeError(response.status)
                parsed = json.loads(payload)
                if scheduler:
                    assert len(parsed["trials"]) == 1006
                else:
                    assert sum(map(len, parsed["batches"].values())) == 29
        finally:
            server.shutdown()
            thread.join()
    print(
        f"{route} first={timings[0]:.2f} ms, median of next {n}={statistics.median(timings[1:]):.2f} ms"
    )


if __name__ == "__main__":
    measure("/api/live-only")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        sample_scheduler(root)
        measure("/api/swarm", root)
