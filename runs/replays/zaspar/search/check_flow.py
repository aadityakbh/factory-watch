"""Check the compact practice report or supply the optional raw packet path."""

import csv
import hashlib
import json
import sys
import zipfile
from pathlib import Path

here = Path(__file__).resolve().parent


def check(condition, why):
    if not condition:
        raise ValueError(why)


def main(filename=None):
    manifest = (here / "flow-proof.json").read_bytes()
    if filename:
        with zipfile.ZipFile(filename) as z:
            other = here / "first-flow-proof.json"
            if other.exists() and z.read("manifest.json") == other.read_bytes():
                manifest = other.read_bytes()
    proof = json.loads(manifest)
    meta = proof["result"]
    check(meta["state"] == "passed" and meta["checkpoint"] is None, "start or cutoff")
    files = proof["matches"]
    check(
        set(files)
        == {
            "route.jsonl",
            "supply.jsonl",
            "machines.jsonl",
            "gates.jsonl",
            "decision.txt",
        },
        "missing receipt files",
    )
    check(files["decision.txt"]["sha256"] == meta["decision"], "decision digest")
    check(
        files["decision.txt"]["lines"] == 3600 * meta["minute"] - 751,
        "decision coverage",
    )
    with (here / "flow.csv").open() as f:
        entries = list(csv.DictReader(f))
    rows = [r for r in entries if r["run"] == meta["id"]]
    check(
        [int(r["minute"]) for r in rows] == list(range(34, meta["minute"] + 1)),
        "samples",
    )
    check(all(r["verifiedFromStart"] == "1" for r in rows), "scope")
    when = min(int(r["minute"]) for r in rows if r["advancedOil"] == "1")
    check(when == proof["advancedOilBy"] and int(rows[-1]["blue"]) >= 76, "technology")
    check(int(rows[-1]["iron"]) == meta["measured"]["iron"], "iron")
    check(
        all(r["advancedOil"] == "0" for r in rows if 65 <= int(r["minute"]) < when),
        "unlock bracket",
    )
    print("From-start practice.", proof["name"], "reached Advanced Oil by minute", when)
    if filename is None:
        print("Compact report only. Pass the raw log ZIP to verify file contents.")
        return
    with zipfile.ZipFile(filename) as z:
        check(z.read("manifest.json") == manifest, "manifest mismatch")
        for key, item in files.items():
            s = z.read(key)
            check(hashlib.sha256(s).hexdigest() == item["sha256"], key)
            check(s.count(b"\n") == item["lines"], key + " line count")
        plan = z.read("plan.jsonl")
        check(hashlib.sha256(plan).hexdigest() == proof["plan_sha256"], "plan")
        n = meta["step"] + 1
        check(
            [json.loads(s)["step"] for s in plan.splitlines()] == list(range(n)),
            "plan order",
        )
        acts = [
            v for v in map(json.loads, z.open("route.jsonl")) if v["event"] == "done"
        ]
        check([v["step"] for v in acts] == list(range(n)), "action order")
        check(acts[-1]["raw_tick"] == meta["last_tick"], "terminal action tick")
        for i, line in enumerate(z.open("decision.txt")):
            check(int(line.split(None, 1)[0]) == i, "tick discontinuity at " + str(i))
        for name, cols in [
            ("supply", ("iron", "copper", "mining", "powered", "installed")),
            ("gates", ("blue", "blueUsed", "redCircuits", "engines", "advancedOil")),
        ]:
            samples = {a["tick"]: a for a in map(json.loads, z.open(name + ".jsonl"))}
            for r in rows:
                sample = samples[int(r["minute"]) * 3600]
                for k in cols:
                    check(
                        (k not in sample and not r[k])
                        or (k in sample and int(sample[k]) == int(r[k])),
                        "measurement " + k,
                    )
        print("Matched the plan and five logs. This check does not execute Factorio.")


if __name__ == "__main__":
    main(*sys.argv[1:])
