"""Keep each attempt intact before making its seat available. No live operation."""

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent


def require(v):
    if not v:
        raise RuntimeError("Attempt, shutdown or archive check failed")


def archive(key, rid):
    require(
        key in [f"test{i}" for i in range(101, 107)]
        and re.fullmatch(r"[A-Za-z0-9_-]+", rid)
    )
    lane = root / "lanes" / key
    path = lane / "runs" / rid
    spec = root / "runner" / "benchmarks" / ("rocket-" + key + ".json")
    dest = root / "history" / rid
    require(
        lane.resolve() == lane
        and path.resolve() == path
        and list((lane / "runs").iterdir()) == [path]
    )
    require(
        not (lane / "factorio.pid").exists() and not (lane / "manager.pid").exists()
    )
    run = json.loads((path / "run.json").read_bytes())
    require(
        run["state"] in ["failed", "completed", "stopped", "timed_out"]
        and run["id"] == rid
        and run["benchmark"]["id"] == "rocket-" + key
    )
    fp = run["checkpoint"]["sha256"]
    for f in [path / "final.zip", path / run["checkpoint"]["file"]]:
        require(hashlib.sha256(f.read_bytes()).hexdigest() == fp)
        with zipfile.ZipFile(f) as z:
            require(z.testzip() is None and z.namelist())
    require(
        hashlib.sha256(spec.read_bytes()).hexdigest()
        == json.loads((lane / "practice.json").read_bytes())["benchmark_sha256"]
    )
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    lane.rename(dest / key)
    try:
        spec.rename(dest / spec.name)
    except Exception:
        (dest / key).rename(lane)
        raise
    print("Archived", key, rid, fp)


if __name__ == "__main__":
    archive(*sys.argv[1:])
