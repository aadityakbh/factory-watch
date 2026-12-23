"""Recheck a deliberately stopped replay and retain only its matched observations."""

import argparse
import json
import re
from pathlib import Path

if __package__:
    from .continuous import Audit, START, sha, read, require
    from .learning import Learner
else:
    from continuous import Audit, START, sha, read, require
    from learning import Learner


def preserve(controls, sprint):
    status = read(controls / "continuous.json")
    ident = status["id"]
    require(re.fullmatch(r"checkpoint-[a-zA-Z0-9_-]{1,60}", ident), "Invalid trial ID")
    d = controls / "experiments" / ident
    stop = read(d / "requested-stop.json")
    result = read(d / "supply-result.json")
    proof = read(d / "decision-audit.json")
    require(
        status["state"] == "stopped"
        and status["matched"] is True
        and status["start_sha"] == sha(d / "start.zip") == START
        and result["state"] == "cut"
        and result["id"] == stop["id"] == ident
        and result["start"] == status["start"] <= stop["time"] <= status["updated"]
        and stop["pid"] == status["pid"]
        and stop["tick"] <= status["raw_tick"] == result["last_tick"]
        and result["continuous"] is True
        and result["checkpoint"] is None
        and result["measured"]["launched"] == status["launches"] == 0,
        "Unconfirmed stop",
    )
    audit = Audit(d, sprint)
    audit.poll()
    require(
        status == read(d / "from-start.json")
        and audit.same
        and proof["state"] == "identical"
        and audit.ticks
        == proof["ticks"]
        == proof["matched"]
        == status["verified_prefix_ticks"]
        and audit.hash.hexdigest() == proof["decision_sha256"] == result["decision"],
        "Unverified decision prefix",
    )
    archived = read(d / "lessons.json")
    observed = Learner(d).poll()
    for key in observed.keys() - {"comparison", "suggestions"}:
        require(observed[key] == archived[key], f"Observation mismatch in {key}")
    require(archived["launch"] is None, "Unexpected launch")
    return dict(archived, requestedStop=True, decisionSHA256=audit.hash.hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("controls", type=Path)
    parser.add_argument("sprint", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(preserve(args.controls.resolve(), args.sprint.resolve()), indent=2)
    )
