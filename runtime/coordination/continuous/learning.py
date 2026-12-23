"""Stream matched practice observations. Never send orders or edit a run."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re

SAVE = "e0226f6a26cfce41daeb373fc10d72c6f82eeee2a80e3c52dc226384a8e5cf19"
ID = re.compile(r"checkpoint-[a-zA-Z0-9_-]{1,60}")
START = 751
FLOW_START = 1900  # log_flow begins at action 1900 in the continuous controller.
TECH = {
    "advanced_oil",
    "lubricant_tech",
    "electric_engine",
    "robotics",
    "processing_unit",
    "lds",
    "production_tech",
    "utility_tech",
    "silo",
}
COUNTS = {
    "blue",
    "blue_used",
    "acid",
    "battery",
    "lubricant",
    "electric_units",
    "frames",
    "cpu_made",
    "structures",
    "purple",
    "purple_used",
    "yellow",
    "yellow_used",
    "solid",
    "fuel",
    "rocket_parts",
    "launched",
}
MILESTONES = {k: (k, 1) for k in sorted(TECH | COUNTS)}
MILESTONES.update(
    {f"parts_{i}": ("rocket_parts", i) for i in (*range(10, 100, 10), 99, 100)}
)


def require(ok):
    if not ok:
        raise ValueError("Inconsistent practice evidence")


def document(path):
    require(not path.is_symlink() and path.stat().st_size <= 65536)
    return json.loads(path.read_bytes())


def tail(path):
    """Return complete JSON lines from a bounded tail, skipping any split first row."""
    require(not path.is_symlink())
    with path.open("rb") as f:
        if path.stat().st_size > 131072:
            f.seek(-131072, 2)
            f.readline()
        return [line for line in f if line.endswith(b"\n")]


def counts(flow):
    values = {}
    for key in TECH | COUNTS:
        if key not in flow:
            continue
        n = flow[key]
        require(type(n) is bool if key in TECH else type(n) is int and n >= 0)
        values[key] = n
    return values


def matching(route, flow):
    require(all(route[k] == flow[k] for k in ("event", "step", "raw_tick")))


def comparison(search):
    """Use the latest passed branch with a matching action/flow receipt. No inferred end-of-idle counts."""
    for line in reversed(tail(search / "supply-history.jsonl")):
        row = json.loads(line)
        if row.get("state") != "passed" or not ID.fullmatch(str(row.get("id", ""))):
            continue
        d = search / "experiments" / row["id"]
        out = d / "profile/script-output"
        if not (out / "flows.jsonl").is_file():
            continue
        try:
            require(d.resolve() == d and out.resolve() == out)
            receipt = document(d / "supply-result.json")
            meta = document(d / "metadata.json")
            require(
                meta["save"] == SAVE
                and receipt == {k: v for k, v in row.items() if k != "name"}
            )
            event = json.loads(tail(out / "route.jsonl")[-1])
            flow = json.loads(tail(out / "flows.jsonl")[-1])
            matching(event, flow)
            require(
                event["event"] == "done"
                and event["step"] == row["step"] == meta["last"]
                and 0 < event["raw_tick"] == row["last_tick"] <= 3600 * row["minute"]
            )
            h = hashlib.sha256()
            with (out / "decision.txt").open("rb") as f:
                for chunk in iter(lambda: f.read(524288), b""):
                    h.update(chunk)
            require(h.hexdigest() == row["decision"])
            return dict(
                id=row["id"],
                scope="checkpoint" if meta.get("checkpoint") else "from_start",
                tick=flow["raw_tick"],
                step=flow["step"],
                counts=counts(flow),
            )
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            continue
    return None


# These are hypotheses, never proof of causality or executable transfers.
TESTS = (
    (
        "blue_used",
        ("blue",),
        "Supply a second blue batch before the labs exhaust the first. Compare packs used.",
    ),
    (
        "battery",
        ("acid",),
        "Give one battery plant acid, iron and copper while chip production continues. Compare batteries and chips made.",
    ),
    (
        "electric_units",
        ("lubricant", "electric_engine"),
        "Supply engines and circuits alongside lubricant. Measure electric engines made.",
    ),
    (
        "frames",
        ("battery", "electric_units", "robotics"),
        "Stage batteries and electric engines together for the first robot frame.",
    ),
    (
        "structures",
        ("lds",),
        "Reserve copper, plastic and steel for a first low-density structure.",
    ),
    (
        "yellow",
        ("frames", "structures", "cpu_made", "utility_tech"),
        "Deliver frames, structures and chips together for a batch of yellow science.",
    ),
    (
        "purple_used",
        ("purple",),
        "Supply a powered lab with all required colors and select research that consumes purple.",
    ),
    (
        "yellow_used",
        ("yellow",),
        "Keep the other required colors stocked during a yellow-consuming technology.",
    ),
    (
        "rocket_parts",
        ("silo", "cpu_made", "structures", "fuel"),
        "Compare delivery of all three silo inputs together against separate trips.",
    ),
)


def suggestions(first, branch):
    if not branch:
        return []
    out = []
    values = branch["counts"]
    for metric, needs, test in TESTS:
        if (
            metric not in first
            or metric not in values
            or not all(k in first and k in values for k in needs)
        ):
            continue
        if metric == "blue_used":
            if not values["blue"] or values["blue_used"] < values["blue"]:
                continue
        elif values[metric]:
            continue
        missing = [k for k in needs if not values[k]]
        out.append(
            dict(
                status="untested",
                test=test,
                metric=metric,
                baseline=values[metric],
                compareAtTick=branch["tick"],
                sourceStep=first[metric]["step"],
                sourceTick=first[metric]["tick"],
                dependencies=list(needs),
                unseenOnBranch=missing,
            )
        )
    return sorted(out, key=lambda x: (len(x["unseenOnBranch"]), x["sourceTick"]))[:5]


class Learner:
    """Keep two cursors. Commit a late observation only after both writers and the verifier agree."""

    def __init__(self, run_dir, search_dir=None):
        self.run = Path(run_dir).resolve()
        self.out = self.run / "profile/script-output"
        self.search = Path(search_dir).resolve() if search_dir else None
        self.offsets = {}
        self.first = {}
        self.pending = dict(MILESTONES)
        self.tick = START - 1
        self.step = 0
        self.verified = 0
        self.current = {}
        self.final = None
        self.branch = self.branch_stamp = None
        self.origin = None

    def _open(self, stack, name):
        p = self.out / (name + ".jsonl")
        if not p.exists():
            require(name not in self.offsets)
            return None
        require(p.resolve() == p)
        s = p.stat()
        inode, pos = self.offsets.setdefault(name, (s.st_ino, 0))
        require(inode == s.st_ino and pos <= s.st_size)
        f = stack.enter_context(p.open("rb"))
        f.seek(pos)
        return f

    def _consume(self, through):
        with ExitStack() as stack:
            route = self._open(stack, "route")
            flows = self._open(stack, "flows")
            if route is None:
                return
            while True:
                line = route.readline(262144)
                if not line.endswith(b"\n"):
                    require(len(line) < 262144)
                    return
                r = json.loads(line)
                t = r["raw_tick"]
                if t > through:
                    return
                require(
                    type(t) is int
                    and self.tick <= t
                    and r["tick"] == t - START
                    and r["step"] == self.step
                    and r["event"] in ("wait", "done", "resize", "blocked")
                )
                if self.step >= FLOW_START:
                    raw = flows.readline(262144) if flows else b""
                    if not raw.endswith(b"\n"):
                        require(len(raw) < 262144)
                        return
                    flow = json.loads(raw)
                    matching(r, flow)
                    values = counts(flow)
                    for key, (field, minimum) in list(self.pending.items()):
                        if values.get(field, 0) >= minimum:
                            self.first[key] = dict(
                                tick=t, step=self.step, value=values[field]
                            )
                            del self.pending[key]
                    self.current = values
                    self.offsets["flows"] = (self.offsets["flows"][0], flows.tell())
                if r["event"] == "done":
                    if r["action"] == "launch-rocket":
                        self.final = r
                    self.step += 1
                self.tick = t
                self.offsets["route"] = (self.offsets["route"][0], route.tell())

    def _launch(self, status):
        if status["state"] != "completed":
            return None
        last = self.final
        require(last is not None)
        a = document(self.out / "ascent.jsonl")
        launch = last["launch"]
        require(
            a["finished"] is True
            and launch["finished"] is True
            and a["step"]
            == last["step"]
            == status["last"]
            == status["action"]
            == self.step - 1
            and a["silo"] == launch["silo"]
            and a["order_tick"] == launch["order_tick"]
            and a["order_tick"] < a["launch_tick"] == launch["launch_tick"] < self.tick
            and self.tick
            == last["raw_tick"]
            == status["raw_tick"]
            == self.verified + START - 1
            and status["parts"] == self.current["rocket_parts"] == 100
            and status["launches"] == self.current["launched"] == launch["rockets"] == 1
        )
        return dict(
            orderTick=a["order_tick"],
            victoryTick=a["launch_tick"],
            counterTick=self.tick,
            step=last["step"],
            parts=100,
            launches=1,
        )

    def poll(self):
        status = document(self.run / "from-start.json")
        meta = document(self.run / "metadata.json")
        require(
            ID.fullmatch(self.run.name)
            and status["id"] == self.run.name
            and status["mode"] == "continuous practice"
            and status["start_sha"] == meta["save"] == SAVE
            and not any(
                meta.get(k)
                for k in ("parent", "checkpoint", "after_step", "after_tick")
            )
            and status["last"] == meta["last"]
            and status["state"]
            in ("running", "verifying", "completed", "stopped", "starting", "failed")
        )
        origin = (
            status["id"],
            status["last"],
            status["start_sha"],
            status.get("start"),
            meta.get("route_source"),
        )
        if self.origin is None:
            self.origin = origin
        require(origin == self.origin)
        n = status["verified_prefix_ticks"]
        require(type(n) is int and n >= self.verified)
        self.verified = n
        self._consume(n + START - 1)
        launch = self._launch(status)
        if self.search:
            try:
                stat = (self.search / "supply-history.jsonl").stat()
                stamp = (stat.st_ino, stat.st_size, stat.st_mtime_ns)
                if stamp != self.branch_stamp:
                    self.branch = comparison(self.search)
                    self.branch_stamp = stamp
            except (OSError, ValueError, KeyError, TypeError):
                self.branch = None
        return dict(
            id=self.run.name,
            status=status["state"],
            verifiedDecisions=n,
            verifiedThroughTick=n + START - 1,
            lastObservedTick=self.tick,
            completedActions=self.step,
            milestones=dict(self.first),
            counts=self.current,
            launch=launch,
            comparison=self.branch,
            suggestions=suggestions(self.first, self.branch),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir")
    parser.add_argument("--search")
    args = parser.parse_args()
    print(
        json.dumps(
            Learner(args.run_dir, args.search).poll(),
            separators=(",", ":"),
            allow_nan=False,
        )
    )
