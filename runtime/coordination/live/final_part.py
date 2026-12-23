"""One isolated last-part comparison. The default invocation only checks evidence."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

if __package__:
    from . import endings
else:
    import endings

MOD = "mods/one-engineer_1.0.0"
PINNED = {
    "route.lua": "6fe830b81602250acf7149e408367f8c7f5885bdd99fe836ae139102fba9cd70",
    "control.lua": "6cb31429d1bb15389a53a168f312d9f8c4b97007b33fe6e829d9e0cc257b1f30",
    "curriculum.lua": "5d995571e6c9e8c82b6ba141a56abd935eca54cf04fe84c1e59954ab096a4e54",
    "info.json": "ea79449cfd421bf31d37f2c86af2ac92fd159a6d8c1d9acd74f470cdd8ba45f4",
}
NAME = "ending-6-8-6"
LIMIT = 18311400


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(524288), b""):
            h.update(block)
    return h.hexdigest()


def encode(rows):
    return b",".join(json.dumps(r, separators=(",", ":")).encode() for r in rows)


def signature(rows):
    return [(r["action"], r["request"]) for r in rows]


def variant(triple):
    """Swap the quantities, not the locations or order of the first two cells."""
    groups = {}
    for row in triple:
        q = row["request"]
        if row["action"] == "extract" and q.get("item") == "advanced-circuit":
            groups.setdefault(tuple(q["entity"][k] for k in ("x", "y")), [])
    for i, row in enumerate(triple):
        q = row["request"]
        if "entity" in q:
            site = tuple(q["entity"][k] for k in ("x", "y"))
            if site in groups:
                groups[site].append(i)
    a, b, c = groups.values()
    result = deepcopy(triple)
    for indices, expected in (
        (a, [16, 16, 32, 4, 4]),
        (b, [12, 12, 24, 3, 3]),
        (c, [12, 12, 24, 3, 3]),
    ):
        check(
            [triple[i]["request"]["count"] for i in indices] == expected, "unexpected circuit split"
        )
    for i, j in zip(a, b):
        x, y = result[i]["request"], result[j]["request"]
        check(
            x["item"] == y["item"] and result[i]["action"] == result[j]["action"],
            "different orders",
        )
        x["count"], y["count"] = y["count"], x["count"]
    return result


def comparison(repo, sprint):
    evidence = endings.propose(repo)
    check(evidence["status"] == "ready", "full final-part evidence required")
    idea = evidence["nextExperiment"]
    base = repo / endings.BASE
    with ZipFile(base / endings.PACKET) as z:

        def actions(case):
            return list(map(json.loads, z.read(case + "/actions.jsonl").splitlines()))

        proposed = actions(idea["baseCase"])
        donor = actions(idea["donorCase"])
        offset = idea["afterStep"] + 1
        for block in reversed(idea["inclusiveStepRanges"]):
            a, b = block["replaceSteps"]
            c, d = block["withSteps"]
            proposed[a - offset : b - offset + 1] = donor[c - offset : d - offset + 1]
        for step, row in enumerate(proposed, offset):
            row["step"] = step
        triple = actions("triple")
        check(proposed == triple, "the proposed baseline changed")
        rows = variant(triple)
        tested = 0
        for name in z.namelist():
            if name.endswith("/actions.jsonl"):
                check(signature(rows) != signature(actions(name.split("/")[0])), "duplicate trial")
                tested += 1
        controls = {
            name: json.loads(z.read(name + "/ascent.jsonl"))["launch_tick"]
            for name in ("original", "triple", "plastic6")
        }

    with ZipFile(base / "archives/Six endings.zip") as z:
        for i in range(1, 7):
            old = list(map(json.loads, z.read(f"panel-{i}/actions.jsonl").splitlines()))
            check(signature(rows) != signature(old), "duplicate panel")
            tested += 1
    archived = next(
        r
        for r in json.loads((sprint / "finish-parallel.json").read_bytes())
        if r["name"] == "triple"
    )
    template = sprint / "experiments" / archived["folder"]
    meta = json.loads((template / "metadata.json").read_bytes())
    cp = sprint / "experiments" / meta["parent"]
    check(
        meta["parent"] == "checkpoint-rxt47gek"
        and meta["after_step"] == idea["afterStep"]
        and meta["after_tick"] == evidence["lateSave"]["startTick"]
        and digest(cp / "start.zip") == meta["checkpoint"] == idea["checkpointSha256"]
        and controls["triple"] == archived["launch_tick"],
        "invalid control",
    )
    for name, sha in PINNED.items():
        check(digest(template / MOD / name) == sha, "changed controller or plan")
    check(
        digest(template / "mods/mod-list.json")
        == "89f27e04f778eb40c39617fc546dc517e1b99d4c1a74cb7ba0d09e36f747f697",
        "changed mods",
    )
    size = (template / MOD / "route.lua").stat().st_size
    tail = encode(triple) + b'],"limit":18310000,"last":115468}]=])\n'
    with (template / MOD / "route.lua").open("rb") as f:
        f.seek(size - len(tail))
        check(f.read() == tail, "control suffix mismatch")
    summary = dict(
        scope="99_part_checkpoint_only",
        case=NAME,
        matchedProposal="triple",
        controlVictoryTicks=controls,
        otherTrialsChecked=tested,
        afterStep=meta["after_step"],
        afterTick=meta["after_tick"],
        checkpoint=meta["checkpoint"],
        split=[6, 8, 6],
        changedSteps=[r["step"] for r, t in zip(rows, triple) if r != t],
    )
    return summary, template, cp, rows, size - len(tail)


def stage(output, template, cp, rows, prefix):
    output.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="final-part-", dir=output))
    (folder / "profile/saves").mkdir(parents=True)
    (folder / MOD).mkdir(parents=True)
    config = (template / "config.ini").read_text()
    old = f"write-data={template}/profile"
    check(
        [line for line in config.splitlines() if line.startswith("write-data=")] == [old],
        "unexpected profile",
    )
    (folder / "config.ini").write_text(config.replace(old, f"write-data={folder}/profile"))
    shutil.copyfile(cp / "start.zip", folder / "start.zip")
    shutil.copyfile(template / "mods/mod-list.json", folder / "mods/mod-list.json")
    for name in PINNED:
        file = folder / MOD / name
        shutil.copyfile(template / MOD / name, file)
        check(digest(file) == PINNED[name], "copy mismatch")
    # The prefix is copied byte-for-byte, never parsed into 115k Python objects.
    with (folder / MOD / "route.lua").open("r+b") as f:
        f.seek(prefix)
        f.write(encode(rows) + b'],"limit":18310000,"last":115468}]=])\n')
        f.truncate()
    (folder / "actions.jsonl").write_bytes(b"".join(encode([r]) + b"\n" for r in rows))
    return folder


def scheduled(q, cp, folder, timeout):
    """Use the normal shared lock, FIFO ticket, dispatch gate and pressure-aware seat."""
    token = str(time.time_ns())
    todo, jobs = [(NAME, None)], {}
    deadline = time.monotonic() + timeout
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
    with (
        q._shared_batch(token, (LIMIT + 3599) // 3600, 1, cp, todo, jobs) as publish,
        q._first_turn(token) as claim,
        ExitStack() as locks,
    ):
        child = None
        try:
            while time.monotonic() < deadline:
                publish()
                if q._game_capacity() > 0:
                    ticket = claim(True)
                    gate = q._trylock(q._PENDING / "dispatch.lock")
                    if gate is not None:
                        with gate:
                            seat = q._seat(ticket)
                            if seat is not None:
                                locks.callback(seat.close)
                                claim(False)
                                log = locks.enter_context((folder / "console.log").open("x"))
                                started = time.monotonic()
                                child = subprocess.Popen(
                                    args,
                                    cwd=folder,
                                    env=dict(os.environ, SteamAppId="427520", SteamGameId="427520"),
                                    stdout=log,
                                    stderr=subprocess.STDOUT,
                                )
                                break
                time.sleep(0.3)
            else:
                raise TimeoutError("No seat admitted before timeout")
            todo.clear()
            jobs[NAME] = {"p": child}
            while True:
                publish()
                left = 55 - (time.monotonic() - started)
                if left <= 0:
                    raise TimeoutError("Ending exceeded 55 wall seconds")
                try:
                    rc = child.wait(timeout=min(2, left))
                    return rc, round(time.monotonic() - started, 3)
                except subprocess.TimeoutExpired:
                    pass
        finally:
            if child is not None and child.poll() is None:
                child.kill()
                child.wait()


def measure(folder, summary, rc):
    out = folder / "profile/script-output"

    def rows(name):
        return list(map(json.loads, (out / (name + ".jsonl")).read_bytes().splitlines()))

    route = rows("route")
    last = route[-1]
    losses = rows("losses") if (out / "losses.jsonl").exists() else []
    summary.update(
        passed=False, last=last["step"], rawTick=last["raw_tick"], entitiesLost=len(losses)
    )
    if (
        rc
        or "Test passed at tick" not in (folder / "console.log").read_text()
        or last["event"] != "done"
    ):
        summary["reason"] = last.get("why") or "engine failed"
        return
    (ascent,) = rows("ascent")
    flow = rows("flows")[-1]
    decisions = (out / "decision.txt").read_bytes()
    victory = ascent["launch_tick"]
    check(
        last["action"] == "launch-rocket"
        and last["step"] == ascent["step"] == 115468
        and flow["rocket_parts"] == 100
        and flow["launched"] == last["launch"]["rockets"] == 1
        and flow["silo"]
        and ascent["finished"]
        and ascent["silo"] == last["launch"]["silo"]
        and ascent["order_tick"] < victory == last["launch"]["launch_tick"] < last["raw_tick"]
        and decisions.count(b"\n") == last["raw_tick"] - summary["afterTick"],
        "invalid launch",
    )
    summary.update(
        passed=True,
        parts=100,
        launches=1,
        orderTick=ascent["order_tick"],
        victoryTick=victory,
        counterTick=last["raw_tick"],
        savedTicks={k: t - victory for k, t in summary["controlVictoryTicks"].items()},
        circuitWaitTicks=sum(
            b" short:advanced-circuit:" in s or b" source_empty:advanced-circuit " in s
            for s in decisions.splitlines()
        ),
        decisionSha256=hashlib.sha256(decisions).hexdigest(),
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("sprint", "repo", "output"):
        cli.add_argument(name, type=lambda x: Path(x).resolve())
    cli.add_argument("--run", action="store_true")
    cli.add_argument("--wait", type=float, default=180)
    args = cli.parse_args()
    summary, template, cp, rows, prefix = comparison(args.repo, args.sprint)
    if args.run:
        check(__debug__, "assertions disabled")
        sys.path.insert(0, str(args.sprint))
        import supply_run as q

        check(Path(q.__file__).resolve().parent == args.sprint, "unexpected scheduler")
        folder = stage(args.output, template, cp, rows, prefix)
        check(digest(folder / "start.zip") == summary["checkpoint"], "save mismatch")
        summary["folder"] = folder.name
        print("Prepared", folder.name, file=sys.stderr, flush=True)
        rc, summary["seconds"] = scheduled(q, cp, folder, args.wait)
        measure(folder, summary, rc)
        (folder / "result.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
