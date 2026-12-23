"""One original-map rehearsal with the verified wire6 ending, outside the sprint clock."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

START = "e0226f6a26cfce41daeb373fc10d72c6f82eeee2a80e3c52dc226384a8e5cf19"
ROUTE = "ca156391c082e1edec6b90dee104df0ac1c02b43bff25e5f40a4b226972167e0"
CONTROL = "6384c2a5a970fcf678606598dc413af32e3ba94919ef97feedb084f63df7f19d"
ACTOR = "5d995571e6c9e8c82b6ba141a56abd935eca54cf04fe84c1e59954ab096a4e54"
MOD = "mods/one-engineer_1.0.0"
NAME = "launch-practice"
LAST = 115468
LIMIT = 18311400
PREFIX_BYTES = 1007778196
BASE = "checkpoint-j71f3l8j"
ENDING = "checkpoint-_s7hplc0"
# SHA-256 of BASE[:PREFIX_BYTES] + ENDING, 18,268,030 + 23,613 decisions.
TRACE_SHA = "5a6544117ad2fc7993596e3c6a1025c2941229819f088b30ec40a68c12ccfce8"


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_bytes())


def put(path, doc):
    tmp = path.with_suffix(".pending")
    tmp.write_text(json.dumps(doc, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 19), b""):
            h.update(block)
    return h.hexdigest()


def last(path, *, final=False):
    if not path.is_file():
        return {}
    with path.open("rb") as f:
        f.seek(max(0, f.seek(0, 2) - 131072))
        raw = f.read()
    if final:
        # A partial append is normal during playback, never after engine exit.
        require(raw.endswith(b"\n"), "Unfinished final " + path.name)
        return json.loads(raw.splitlines()[-1])
    for line in reversed(raw.split(b"\n")[:-1] or [raw]):
        try:
            return json.loads(line)
        except ValueError:
            continue
    return {}


def stage(controls, sprint):
    src = sprint / "experiments" / BASE
    final = sprint / "experiments" / ENDING
    require(
        sha(src / "start.zip") == START and sha(final / MOD / "route.lua") == ROUTE,
        "Wrong input",
    )
    require(
        sha(src / MOD / "curriculum.lua") == ACTOR
        and sha(src / MOD / "control.lua") == CONTROL,
        "Unexpected controller",
    )
    require(
        "RESTORE" not in (src / MOD / "control.lua").read_text(),
        "Restoring a checkpoint prohibited",
    )
    require(
        shutil.disk_usage(controls).free > 5 * 1024**3,
        "Not enough disk for continuous logs",
    )
    folder = Path(tempfile.mkdtemp(dir=controls / "experiments", prefix="checkpoint-"))
    (folder / "profile/script-output").mkdir(parents=True)
    shutil.copyfile(src / "start.zip", folder / "start.zip")
    shutil.copytree(src / "mods", folder / "mods")
    shutil.copyfile(final / MOD / "route.lua", folder / MOD / "route.lua")
    cfg = (src / "config.ini").read_text()
    require(str(src / "profile") in cfg, "Different template")
    (folder / "config.ini").write_text(
        cfg.replace(str(src / "profile"), str(folder / "profile"))
    )
    data = (
        (folder / MOD / "route.lua")
        .read_bytes()
        .split(b'{"moves":[', 1)[1]
        .rsplit(b'],"limit":18310000,"last":115468}', 1)
    )
    require(len(data) == 2, "Unexpected plan shape")
    # Stream the installed rows without retaining a second decoded action list.
    raw = data[0].decode()
    decoder = json.JSONDecoder()
    start = index = 0
    with (folder / "plan.jsonl").open("wb") as out:
        while True:
            row, end = decoder.raw_decode(raw, start)
            require(
                row["step"] == index
                and (row["action"] == "launch-rocket") == (index == LAST),
                "Unexpected action",
            )
            out.write(raw[start:end].encode() + b"\n")
            if end == len(raw):
                break
            require(raw[end] == ",", "Bad separator")
            index += 1
            start = end + 1
    require(index == LAST and row["accepted"] is True, "Missing final order")
    put(
        folder / "metadata.json",
        dict(
            save=START,
            name=NAME,
            mode="continuous practice",
            last=LAST,
            route_source=sha(folder / "plan.jsonl"),
            probe=False,
            sparse=False,
        ),
    )
    return folder


class Audit:
    """Use the original continuous prefix and a separately repeated ending."""

    def __init__(self, folder, sprint):
        self.out = folder / "profile/script-output/decision.txt"
        self.before = (
            sprint / "experiments" / BASE / "profile/script-output/decision.txt"
        )
        self.after = (
            sprint / "experiments" / ENDING / "profile/script-output/decision.txt"
        )
        self.size = 0
        self.ticks = 0
        self.matched = 0
        self.same = True
        self.hash = hashlib.sha256()
        self.identity = None

    def poll(self):
        if not self.out.exists():
            if self.size:
                self.same = False
            return
        with self.out.open("rb") as stream:
            info = os.fstat(stream.fileno())
            identity = (info.st_dev, info.st_ino)
            if self.identity not in (None, identity) or info.st_size < self.size:
                self.same = False
                return
            self.identity = identity
            stream.seek(self.size)
            while True:
                prefix = self.size < PREFIX_BYTES
                raw = stream.read(
                    min(524288, PREFIX_BYTES - self.size) if prefix else 524288
                )
                if not raw:
                    return
                if self.same:
                    with (self.before if prefix else self.after).open(
                        "rb"
                    ) as reference:
                        reference.seek(
                            self.size if prefix else self.size - PREFIX_BYTES
                        )
                        self.same = reference.read(len(raw)) == raw
                    if self.same:
                        self.matched += raw.count(b"\n")
                self.size += len(raw)
                self.ticks += raw.count(b"\n")
                self.hash.update(raw)


def acquire(q, folder, stack):
    # The continuous runner takes the launch gate at startup like launch_from_start.
    # The seat remains leased throughout. It never writes to a shared save.
    token = str(time.time_ns())
    todo = [(NAME, None)]
    with (
        q._shared_batch(token, (LIMIT + 3599) // 3600, 1, None, todo, {}) as publish,
        q._first_turn(token) as claim,
    ):
        while True:
            publish()
            if q._game_capacity() > 0:
                ticket = claim(True)
                gate = q._trylock(q._PENDING / "dispatch.lock")
                if gate is not None:
                    with gate:
                        seat = q._seat(ticket)
                        if seat is not None:
                            stack.callback(seat.close)
                            claim(False)
                            log = stack.enter_context(
                                (folder / "console.log").open("xb")
                            )
                            args = [
                                str(q.B),
                                "--config",
                                str(folder / "config.ini"),
                                "--mod-directory",
                                str(folder / "mods"),
                                "--test-ticks",
                                str(LIMIT),
                                "--test-save",
                                str(folder / "start.zip"),
                                "--disable-audio",
                            ]
                            return subprocess.Popen(
                                args,
                                cwd=folder,
                                env=dict(
                                    os.environ,
                                    SteamAppId="427520",
                                    SteamGameId="427520",
                                ),
                                stdout=log,
                                stderr=subprocess.STDOUT,
                            )
            time.sleep(0.45)


def judge(folder, process, audit):
    require(process.returncode == 0, "Engine did not finish")
    return check_evidence(folder, audit)


def check_evidence(folder, audit):
    """Check sealed game output, including bytes seen before the last poll."""
    out = folder / "profile/script-output"
    row = last(out / "route.jsonl", final=True)
    flow = last(out / "flows.jsonl", final=True)
    require(
        row.get("event") == flow.get("event") == "done",
        row.get("why") or "Engine did not finish",
    )
    event = read(out / "ascent.jsonl")
    fired = row["launch"]
    require(
        row["action"] == "launch-rocket"
        and row["step"] == flow["step"] == event["step"] == LAST,
        "Wrong launch",
    )
    require(
        flow["silo"] is True
        and flow["rocket_parts"] == 100
        and flow["launched"] == fired["rockets"] == 1,
        "Invalid part or rocket count",
    )
    require(
        event["finished"] is True
        and fired["finished"] is True
        and (fired["finished_now"] is True or fired["continuing"] is True)
        and event["player"] == 1,
        "No native victory",
    )
    require(
        event["order_tick"]
        == fired["order_tick"]
        < event["launch_tick"]
        == fired["launch_tick"]
        < row["raw_tick"]
        == flow["raw_tick"]
        and event["silo"] == fired["silo"],
        "Different event",
    )
    require(
        audit.ticks == row["raw_tick"] - 750
        and audit.same
        and audit.matched == audit.ticks
        and audit.size == PREFIX_BYTES + audit.after.stat().st_size
        and audit.hash.hexdigest() == TRACE_SHA == sha(out / "decision.txt"),
        "Different decisions",
    )
    require(
        sha(folder / "start.zip") == START
        and sha(folder / MOD / "route.lua") == ROUTE
        and sha(folder / MOD / "control.lua") == CONTROL
        and sha(folder / MOD / "curriculum.lua") == ACTOR,
        "Changed inputs",
    )
    found = False
    with (folder / "console.log").open("rb") as f:
        for line in f:
            require(b"RESTORE" not in line, "Not continuous")
            if b"Test passed at tick" in line:
                found = True
    require(found, "Unsuccessful engine exit")
    return event["launch_tick"]


def verify_completed(controls, sprint):
    """Read-only recheck. The original runner recorded successful exit as 'completed'."""
    status = read(controls / "continuous.json")
    require(status.get("state") == "completed", "No completed continuous run")
    ident = status["id"]
    require(re.fullmatch(r"checkpoint-[a-zA-Z0-9_-]{1,60}", ident), "Bad trial ID")
    folder = controls / "experiments" / ident
    meta = read(folder / "metadata.json")
    result = read(folder / "supply-result.json")
    proof = read(folder / "decision-audit.json")
    require(
        status == read(folder / "from-start.json")
        and status["mode"] == meta["mode"] == "continuous practice"
        and status["start_sha"] == meta["save"] == START
        and not any(
            meta.get(k)
            for k in ("checkpoint", "parent", "after_tick", "after_step", "probe")
        )
        and result["id"] == ident
        and result["start"] == status["start"]
        and result["continuous"] is True
        and result["checkpoint"] is None
        and result["state"] == "passed",
        "Unconfirmed continuous start or completion",
    )
    audit = Audit(folder, sprint)
    audit.poll()
    tick = check_evidence(folder, audit)
    counter = audit.ticks + 750
    require(
        status["matched"] is True
        and proof["state"] == "identical"
        and result["decision"] == proof["decision_sha256"] == audit.hash.hexdigest()
        and status["decisions"]
        == status["verified_prefix_ticks"]
        == proof["ticks"]
        == proof["matched"]
        == audit.ticks
        and status["action"] == status["last"] == meta["last"] == result["step"] == LAST
        and status["launch_tick"] == tick
        and status["launches"] == 1
        and status["parts"] == 100
        and status["raw_tick"] == result["last_tick"] == counter
        and result["measured"] == dict(tick=counter, rocket_parts=100, launched=1),
        "Final receipts disagree",
    )
    return dict(
        id=ident, launch_tick=tick, counter_tick=counter, decision_sha256=TRACE_SHA
    )


def main(args):
    import fcntl  # Only staging and execution need the local launch lock.

    sprint = args.sprint.resolve()
    root = args.controls.resolve()
    sys.path.insert(0, str(sprint))
    import supply_run as q

    q.HERE = root
    with ExitStack() as stack:
        guard = stack.enter_context((root / "continuous.lock").open("a+b"))
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        pointer = root / "continuous.json"
        require(not pointer.exists(), "This run has already been requested")
        d = stage(root, sprint)
        print("STAGED", d.name, flush=True)
        if not args.run:
            return
        put(pointer, dict(id=d.name, state="queued"))
        child = acquire(q, d, stack)
        status = dict(
            id=d.name,
            name=NAME,
            mode="continuous practice",
            pid=child.pid,
            start=time.time(),
            state="running",
            start_sha=START,
            last=LAST,
            reason="",
            launches=0,
        )
        print("STARTED", d.name, child.pid, flush=True)
        q.log(
            NAME,
            dict(
                id=d.name,
                start=status["start"],
                pid=child.pid,
                state="started",
                minutes=(LIMIT + 3599) // 3600,
                cap=1,
            ),
        )
        out = d / "profile/script-output"
        audit = Audit(d, sprint)
        learner = None
        last_update = 0

        def publish():
            nonlocal learner, last_update
            audit.poll()
            row = last(out / "route.jsonl")
            flow = last(out / "flows.jsonl")
            status.update(
                updated=time.time(),
                action=row.get("step", -1),
                raw_tick=row.get("raw_tick", 0),
                verified_prefix_ticks=audit.matched,
                decisions=audit.ticks,
                parts=flow.get("rocket_parts", 0),
                matched=audit.same,
            )
            put(d / "from-start.json", status)
            put(pointer, status)
            if time.time() - last_update > 5 or status["state"] != "running":
                last_update = time.time()
                try:
                    if (
                        learner is None
                        and Path(__file__).with_name("learning.py").exists()
                    ):
                        from learning import Learner

                        learner = Learner(d, args.search.resolve())
                    if learner is not None:
                        result = learner.poll()
                        put(d / "lessons.json", result)
                        put(root / "shared-search" / "launch-lessons.json", result)
                except Exception as exc:
                    if not (d / "learning-error.log").exists():
                        (d / "learning-error.log").write_text(repr(exc))

        try:
            while child.poll() is None:
                try:
                    publish()
                except Exception as exc:
                    print("Observer:", repr(exc), flush=True)
                try:
                    child.wait(timeout=2.0)
                except subprocess.TimeoutExpired:
                    pass
            audit.poll()
            try:
                tick = judge(d, child, audit)
                status.update(state="completed", launches=1, launch_tick=tick)
            except Exception as exc:
                status.update(state="stopped", reason=str(exc)[:200])
            put(
                d / "decision-audit.json",
                dict(
                    state="identical" if audit.same else "different",
                    decision_sha256=audit.hash.hexdigest(),
                    matched=audit.matched,
                    ticks=audit.ticks,
                ),
            )
            publish()
            record = dict(
                id=d.name,
                checkpoint=None,
                start=status["start"],
                seconds=round(time.time() - status["start"], 3),
                state="passed" if status["launches"] else "cut",
                reason=status["reason"],
                minute=(LIMIT + 3599) // 3600,
                step=status["action"],
                last_tick=status["raw_tick"],
                measured=dict(
                    tick=status["raw_tick"],
                    rocket_parts=status["parts"],
                    launched=status["launches"],
                ),
                decision=audit.hash.hexdigest(),
                continuous=True,
            )
            put(d / "supply-result.json", record)
            q.log(NAME, record)
            print("FINISH", status, flush=True)
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("sprint", "controls"):
        cli.add_argument(key, type=Path)
    cli.add_argument("search", type=Path, nargs="?")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--run", action="store_true")
    mode.add_argument(
        "--verify", action="store_true", help="Read completed evidence only"
    )
    args = cli.parse_args()
    if args.verify:
        try:
            print(json.dumps(verify_completed(args.controls, args.sprint)))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            cli.error(str(exc))
    elif args.search is None:
        cli.error("search is required for staging and running")
    else:
        main(args)
