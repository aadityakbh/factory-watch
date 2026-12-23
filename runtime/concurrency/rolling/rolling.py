"""Keep measured experiments queued. Every actual start goes through supply_run.group."""

import argparse
import collections
import fcntl
import hashlib
import importlib.util
import json
import os
import runpy
from pathlib import Path
import shutil
import sys
import threading
import time
import traceback

if __package__:
    from . import stopped
else:
    import stopped

HERE = Path(__file__).resolve().parent
MUTEX = threading.Lock()
DISK_FLOOR = 12.5 * 1024**3


def read(p):
    return json.loads(p.read_bytes())


def put(p, data):
    tmp = p.with_suffix(".part")
    tmp.write_text(json.dumps(data, allow_nan=False, indent=2) + "\n")
    tmp.replace(p)


def note(root, mapping):
    with MUTEX:
        path = root / "strategy-notes.json"
        data = read(path) if path.exists() else {}
        data.update(mapping)
        keys = [k for k in data if k.startswith("loop-")]
        for label in keys[:-80]:
            del data[label]
        put(path, data)


def load(track):
    # Generators can be updated between batches. No edits to a running game.
    path = HERE / (track + ".py")
    spec = importlib.util.spec_from_file_location(track, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return vars(module)


def rows(path):
    with path.open("rb") as stream:
        for line in stream:
            if line.endswith(b"\n"):
                yield json.loads(line)


def event(path, row):
    with path.open("a") as stream:
        stream.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")


def improvement(track, before, after, minute):
    labels = (
        (
            "green packs used",
            "circuits",
            "steel",
            "iron",
            "copper",
            "powered drills",
            "mining drills",
            "gears",
        )
        if track == "early"
        else ("processors", "blue packs used", "blue packs made")
    )
    if track == "fuel":
        labels = (
            "science baseline kept",
            "solid fuel collected",
            "rocket fuel made",
            "purple packs used",
            "blue packs used",
            "processors",
            "yellow packs made",
        )
    if track == "buffer":
        labels = (
            "science baseline kept",
            "solid fuel collected",
            "red and green pairs delivered",
            "solid fuel from chest",
        )
    if track == "interval":
        labels = (
            "production baseline kept",
            "blue packs used",
            "blue packs made",
            "blue used at 65 min",
            "blue used at 63 min",
            "green packs used",
            "circuits",
            "steel",
            "iron",
            "copper",
        )
    changes = [
        f"{a} → {b} {label}" for label, a, b in zip(labels, before, after) if a != b
    ]
    if track in ("fuel", "buffer") and not changes and after[-1] > before[-1]:
        return f"Finished the same fuel orders {(after[-1] - before[-1]) / 60:.1f} seconds sooner."
    return (
        f"At minute {minute}, " + ", ".join(changes[:3]) + "."
        if changes
        else "Improved a secondary production measure."
    )


def late_resume(search, verifier):
    """Validate the optional late save once, before either search starts."""
    folder = search / "experiments"
    cut = folder / "checkpoint-iny85lk0"
    replay = folder / "checkpoint-xscyd0e7"
    evidence = (
        cut / "start.zip",
        cut / "checkpoint.json",
        replay / "supply-result.json",
    )

    def stamp():
        return tuple(
            (s.st_ino, s.st_size, s.st_mtime_ns) for s in map(Path.stat, evidence)
        )

    try:
        before = stamp()
        adapt = runpy.run_path(str(verifier))["verified_adapter"](cut, replay)
        if not callable(adapt) or stamp() != before:
            raise ValueError("changed evidence or invalid adapter")
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        StopIteration,
        ImportError,
        SyntaxError,
    ) as exc:
        print("Using original late save:", exc, flush=True)
        return None

    def choose(item):
        # Only the starting save may change. The full plan and its digest
        # still go to the scheduler, which checks the save and plan prefix.
        try:
            if stamp() == before and adapt(item)["cp"] == cut:
                return dict(item, cp=cut)
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            pass
        return item

    return choose


def serve(track, source, root, state, q, *, search=None, resume=None):
    cuts = {}
    omitted = set()
    record = state / (track + ".jsonl")
    status = state / (track + ".json")
    retry = set()
    seen = set()
    attempts = collections.Counter()
    leaders = {}
    recent = collections.deque()
    if record.exists():
        for r in rows(record):
            attempts[r["name"]] += 1
            if r["result"] != "infrastructure" or attempts[r["name"]] >= 2:
                seen.add(r["key"])
            else:
                retry.add(r["name"])
            if r.get("promoted", r.get("won", False)):
                leaders[r["family"]] = r
            elif r["id"] != "checkpoint-d4h8xx3m":
                folder = root / "experiments" / r["id"]
                if folder.exists() and not (folder / "storage.json").exists():
                    recent.append(
                        (
                            r["id"],
                            r["label"],
                            (search if track in ("extra", "labs", "buffer") else source)
                            / "experiments"
                            / r["checkpoint"],
                        )
                    )
    failures = 0
    last_issue = ""
    exhausted = None

    def report(phase, **info):
        put(
            status,
            dict(
                state=phase,
                updated=time.time(),
                pid=os.getpid(),
                attempts=sum(attempts.values()),
                **info,
            ),
        )

    stop = state / "STOP"
    while not stop.exists():
        try:
            pause = state / ("PAUSE-" + track)
            if pause.exists():
                report("paused", reason=pause.read_text().strip()[:240])
                time.sleep(4)
                continue
            if not (HERE / (track + ".py")).is_file():
                report("waiting for generator")
                time.sleep(4)
                continue
            # Exhausted tracks only check for a new generator. Rebuilding
            # every numbered plan in a polling loop wastes CPU and memory.
            source_stat = (HERE / (track + ".py")).stat()
            version = source_stat.st_ino, source_stat.st_mtime_ns
            if exhausted and exhausted[0] == version:
                report("frontier exhausted", leader=exhausted[1], score=exhausted[2])
                time.sleep(15)
                continue
            if shutil.disk_usage(root).free < DISK_FLOOR:
                report("low disk")
                time.sleep(12)
                continue
            mod = load(track)
            base = mod["control"](source)
            if not (base / "supply-result.json").is_file():
                report("waiting for production control")
                time.sleep(15)
                continue
            meta = read(base / "metadata.json")
            proof = read(base / "supply-result.json")
            minute = proof["minute"]
            family = f"{base.name}/{minute}"
            leader = leaders.get(family)
            best = tuple(leader["score"]) if leader else mod["score"](base)
            parent = root / "experiments" / leader["id"] if leader else base
            label = leader["label"] if leader else meta["name"]
            plan = list(rows(parent / "plan.jsonl")) if leader else None
            if leader and (
                read(parent / "supply-result.json")["state"] != "passed"
                or hashlib.sha256(q.encode(plan)).hexdigest()
                != leader["key"].split("/", 1)[1]
                or mod["score"](parent) != best
            ):
                raise ValueError("parent receipt mismatch")
            proposals = {}
            batch_cp = None
            keys = set()
            kw = {"search": search} if track in ("extra", "buffer") else {}
            if track == "labs":
                kw = {"search": search, "resume": resume}
            # Keep samples small enough to yield to exclusive save writers.
            # All families still compete for the same physical six seats.
            batch_size = 4 if track == "early" else 3
            for item in mod["candidates"](source, parent=plan, **kw):
                name = item["name"]
                if item["minutes"] != minute:
                    raise ValueError("control clock differs")
                if attempts[name] >= 2:
                    continue
                if attempts[name] == 1 and name not in retry:
                    continue
                digest = hashlib.sha256(q.encode(item["plan"])).hexdigest()
                key = f"{minute}/{digest}"
                if key in seen or key in keys:
                    continue
                if resume is not None and track in ("blue", "extra") and minute == 178:
                    item = resume(item)
                cp = item["cp"].resolve()
                if batch_cp is not None and cp != batch_cp:
                    continue
                pair = None
                if track == "extra" and resume is not None and not attempts[name]:
                    pair = stopped.identity(item, q.B)
                    if pair is not None:
                        # Resolve at most one of each short/long pair at once.
                        if any(p["identity"] == pair for p in proposals.values()):
                            continue
                        evidence = cuts.get(pair)
                        if stopped.duplicate(item["plan"], evidence, q.encode):
                            if (pair, key) not in omitted:
                                print(
                                    "Omitted unsubmitted suffix",
                                    name,
                                    "cut at",
                                    evidence[0],
                                    "in",
                                    evidence[2],
                                    flush=True,
                                )
                                omitted.add((pair, key))
                            continue
                keys.add(key)
                batch_cp = cp
                public = "loop-" + name + ("-again" if attempts[name] else "")
                proposals[public] = dict(item, key=key, digest=digest, identity=pair)
                if len(proposals) >= batch_size:
                    break
            if not proposals:
                exhausted = (version, label, best)
                report("frontier exhausted", leader=label, score=best)
                time.sleep(15)
                continue
            notes = {
                n: dict(
                    title={
                        "early": "Green science supply",
                        "fuel": "Solid fuel from light oil",
                        "buffer": "Store fuel during lab deliveries",
                        "interval": "Feed labs during the plastic wait",
                    }.get(track, "Processors and late science"),
                    why=p["why"],
                    baseline=label,
                )
                for n, p in proposals.items()
            }
            note(root, notes)
            report(
                "submitted",
                leader=label,
                score=best,
                checkpoint=batch_cp.name,
                plans=list(proposals),
            )
            print(track, "parent", label, best, "batch", list(proposals), flush=True)
            results = q.group(
                {n: p["plan"] for n, p in proposals.items()},
                minutes=minute,
                cap=batch_size,
                cp=batch_cp,
                prune=False,
            )
            scores = {}
            for n, r in results.items():
                if r["state"] != "passed" or r.get("infrastructure"):
                    continue
                folder = root / "experiments" / r["id"]
                info = read(folder / "metadata.json")
                if (
                    r["checkpoint"] != batch_cp.name
                    or info["route_source"] != proposals[n]["digest"]
                    or r["minute"] != minute
                    or read(folder / "supply-result.json") != r
                ):
                    raise ValueError("unmatched receipt")
                scores[n] = tuple(mod["score"](folder))
            winner = max(scores, key=scores.get) if scores else None
            if winner and scores[winner] <= best:
                winner = None
            for n, r in results.items():
                p = proposals[n]
                reason = r.get("reason", "")
                outcome = "infrastructure" if r.get("infrastructure") else r["state"]
                if p["identity"] is not None and outcome == "cut":
                    marker = stopped.cut(p, r, root / "experiments" / r["id"], q)
                    if marker:
                        cuts[p["identity"]] = marker
                attempts[p["name"]] += 1
                if outcome == "infrastructure" and attempts[p["name"]] < 2:
                    retry.add(p["name"])
                else:
                    seen.add(p["key"])
                rec = dict(
                    family=family,
                    key=p["key"],
                    label=n,
                    name=p["name"],
                    id=r["id"],
                    parent=label,
                    checkpoint=batch_cp.name,
                    start=r.get("start"),
                    seconds=r.get("seconds"),
                    score=scores.get(n),
                    previous=best,
                    result=outcome,
                    reason=reason,
                    promoted=n == winner,
                )
                event(record, rec)
                if n == winner:
                    leaders[family] = rec
                    print(track, "promote", n, rec["score"], flush=True)
                elif r["id"] != "checkpoint-d4h8xx3m":
                    recent.append((r["id"], n, batch_cp))
                notes[n]["next"] = (
                    "Build the next batch from this route. "
                    + improvement(track, best, scores[n], minute)
                    if n == winner
                    else "Keep the previous route. "
                    + (reason or "No improvement over the best result in this batch.")
                )
            note(root, notes)
            report("scored", winner=winner, score=scores.get(winner, best))
            if len(recent) > 12 and (HERE / "storage.py").exists():
                from storage import compact

                while len(recent) > 12:
                    ident, n, cp = recent.popleft()
                    try:
                        compact(root / "experiments" / ident, n, cp)
                    except (ValueError, OSError) as exc:
                        print("Retaining original inputs for", n, str(exc), flush=True)
            if all(r.get("infrastructure") for r in results.values()):
                time.sleep(20)
            failures = 0
        except Exception as exc:
            failures += 1
            if str(exc) != last_issue or failures % 10 == 0:
                traceback.print_exc()
            last_issue = str(exc)
            report("retry", reason=last_issue[:200])
            time.sleep(min(60, 2 * failures))
    report("stopped")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sprint", "search", "controls"):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    parser.add_argument(
        "--resume-178",
        type=Path,
        metavar="VERIFIER",
        help="Trusted local common178.py for the validated late-game checkpoint.",
    )
    args = parser.parse_args()
    root = args.controls
    if root.name != "control-checks" or not (root / "experiments").is_dir():
        raise ValueError("Expected the control-checks practice directory")
    import storage

    storage.ROOT = root / "experiments"
    state = root / "rolling"
    state.mkdir(exist_ok=True)
    lock = (state / "owner.lock").open("a+")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if (state / "STOP").exists():
        raise SystemExit("Paused by STOP")
    sys.path.insert(0, str(args.sprint))
    import supply_run as q
    import save_probe
    import team_frontier
    import resume_blue

    if resume_blue.HERE != args.sprint:
        raise ValueError("unexpected controller source")

    q.HERE = save_probe.HERE = root
    # Use the shared planning service. Each proposal still requires its own outcome.
    print("Supervisor", os.getpid(), q.__file__, team_frontier.POOL, flush=True)
    resume = late_resume(args.search, args.resume_178) if args.resume_178 else None
    threads = []
    for track, src in (
        ("early", args.sprint),
        ("blue", args.search),
        ("extra", args.controls),
        ("labs", args.controls),
        ("fuel", args.search),
        ("buffer", args.controls),
        ("interval", args.sprint),
    ):
        t = threading.Thread(
            target=serve,
            args=(track, src, root, state, q),
            kwargs={"search": args.search, "resume": resume},
            name=track,
        )
        t.start()
        threads.append(t)
    for t in threads:
        t.join()


if __name__ == "__main__":
    main()
