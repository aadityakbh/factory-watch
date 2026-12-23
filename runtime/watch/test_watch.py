"""Run with python3 -B -m unittest discover -s watch."""

import http.client
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import serve


class WatchTest(unittest.TestCase):
    def test_example(self):
        data = json.loads((serve.ROOT / "opening.json").read_bytes())
        self.assertTrue(data["example"])
        self.assertEqual((len(data["samples"]), len(data["jobs"])), (180, 107))
        end = data["samples"][-1]
        self.assertEqual(end["made"]["iron-plate"], 246)
        self.assertEqual(end["science"][0], [10, 3])
        self.assertFalse(any(t["launched"] for t in data["samples"]))
        self.assertTrue(all(0 < j["t"] <= end["t"] for j in data["jobs"]))
        self.assertNotRegex(
            json.dumps(data), r"(job_id|token|/Users/|localhost|\b[0-9a-f]{8}-)"
        )

    def test_launch(self):
        row = dict(
            tick=300, rockets=1, finished=True, launch_tick=280, wall_seconds=120
        )
        self.assertTrue(serve.sample(row)["launched"])
        for changes in [
            dict(rockets=0),
            dict(finished=False),
            dict(launch_tick=None),
            dict(launch_tick=302),
            dict(launch_tick=True),
        ]:
            self.assertFalse(serve.sample(dict(row, **changes))["launched"])
        self.assertFalse(serve.sample(row, {"rockets": 1})["launched"])
        self.assertFalse(serve.sample(row, {"tick": 281})["launched"])

    def test_clocks(self):
        row = dict(game_ticks=180, wall_seconds=4.8, practice_wall_seconds=20)
        self.assertEqual(serve.sample(row)["game"], 3)
        self.assertEqual(serve.sample(row)["elapsed"], 20)
        del row["practice_wall_seconds"]
        self.assertFalse(serve.sample(row)["setup"])
        row["draw_wall_seconds"] = 12
        self.assertEqual(serve.sample(row)["elapsed"], 12)

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            at = "2026-01-01T00:00:00Z"
            run = {"state": "running", "started_at": at, "api": "private-value"}
            (folder / "run.json").write_text(json.dumps(run))
            self.assertFalse(serve.snapshot(folder)["samples"])
            row = dict(observed_at=at, wall_seconds=1, secret="private-value")
            (folder / "telemetry.jsonl").write_text(
                (json.dumps(row) + "\n") * 95 + '{"part":'
            )
            action = dict(
                job_id="private-value",
                at=at,
                action="build",
                phase="finished",
                results=[dict(name="lab", ok=False, token="private-value")],
                status="completed",
            )
            (folder / "jobs.jsonl").write_text((json.dumps(action) + "\n") * 80)
            result = serve.snapshot(folder)
            self.assertNotIn("private-value", json.dumps(result))
            self.assertEqual((len(result["samples"]), len(result["jobs"])), (60, 40))
            self.assertFalse(result["jobs"][0]["ok"])

    def test_large_file_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "telemetry.jsonl").write_text("a" * 360000 + '\n{"tick":12}\n')
            self.assertEqual(
                serve.read_file(folder, "telemetry.jsonl", tail=True), [{"tick": 12}]
            )

    def test_loopback(self):
        proc = subprocess.Popen(
            [sys.executable, "-B", str(serve.ROOT / "serve.py"), "--port", "0"],
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            url = proc.stdout.readline().strip().split()[-1]
            self.assertTrue(url.startswith("http://127.0.0.1:"))
            conn = http.client.HTTPConnection(
                "127.0.0.1", int(url.rsplit(":", 1)[1]), timeout=3
            )
            try:
                for path in [
                    "/",
                    "/watch.js",
                    "/watch.css",
                    "/data",
                    "/run.json",
                    "/../serve.py",
                ]:
                    conn.request("GET", path)
                    response = conn.getresponse()
                    self.assertEqual(
                        response.status,
                        404 if path in ("/run.json", "/../serve.py") else 200,
                    )
                    if path == "/data":
                        self.assertTrue(json.loads(response.read())["example"])
                    else:
                        response.read()
                conn.request("GET", "/", headers={"Host": "external.example"})
                self.assertEqual(conn.getresponse().status, 403)
            finally:
                conn.close()
        finally:
            proc.terminate()
            proc.wait(timeout=3)
            proc.stdout.close()


if __name__ == "__main__":
    unittest.main()
