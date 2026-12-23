"""Turn a verified Learner.poll() snapshot into one proposed comparison.

Callers verify the underlying logs. This pure function checks the supplied
snapshot's consistency and never copies instructions from a different save.
"""

import re

_TECH = {"robotics", "utility_tech", "electric_engine", "lds"}
_ID = re.compile(r"checkpoint-[a-zA-Z0-9_-]{1,60}")


def _nat(x):
    return type(x) is int and x >= 0


def _science(report, target):
    """Only quote a science shortfall for the exact route and observation."""
    c = target["counts"]
    if not isinstance(report, dict) or target["id"] not in (
        report.get("source"),
        report.get("verifiedFromStart"),
    ):
        return None
    packs = report.get("optimisticPacks")
    if not (
        report.get("atTick") == target["tick"]
        and _nat(c.get("cpu_made"))
        and report.get("processors") == c["cpu_made"]
        and report.get("acidAfterProcessorsUpperBound") == c["acid"] - 5 * c["cpu_made"]
        and report.get("batteries") == c["battery"]
        and report.get("batteryResearchPairs") == 150
        and isinstance(packs, dict)
        and all(_nat(packs.get(k)) for k in ("red", "green"))
    ):
        return None
    gaps = {k: max(0, 150 - packs[k]) for k in ("red", "green")}
    if gaps == report.get("minimumAdditionalPacks") and any(gaps.values()):
        return gaps
    return None


def recommend(
    lesson: dict, candidate: dict | None = None, *, battery: dict | None = None
) -> dict | None:
    """Use comparison() format for candidate and an optional battery.assess() report.

    The metric records the goal observed in practice. For guarded experiments
    use success to judge the prerequisite at compareAtTick on the target route.
    """
    if not isinstance(lesson, dict):
        return None
    target = lesson.get("comparison") if candidate is None else candidate
    if not isinstance(target, dict):
        return None
    through = lesson.get("verifiedThroughTick")
    seen = lesson.get("lastObservedTick")
    tick = target.get("tick")
    n = lesson.get("verifiedDecisions")
    first = lesson.get("milestones")
    current = lesson.get("counts")
    c = target.get("counts")
    if not (
        all(
            isinstance(r.get("id"), str) and _ID.fullmatch(r["id"])
            for r in (lesson, target)
        )
        and lesson["id"] != target["id"]
        and (
            lesson.get("status") in ("running", "verifying", "completed")
            or (
                lesson.get("status") == "stopped"
                and lesson.get("requestedStop") is True
                and lesson.get("launch") is None
                and re.fullmatch(r"[0-9a-f]{64}", str(lesson.get("decisionSHA256")))
            )
        )
        and all(isinstance(v, dict) for v in (first, current, c))
        and all(
            _nat(v)
            for v in (
                through,
                seen,
                n,
                tick,
                lesson.get("completedActions"),
                target.get("step"),
            )
        )
        and 751 <= seen <= through == 750 + n
        and tick >= 751
        and not c.get("launched")
    ):
        return None

    def witnessed(key):
        m = first.get(key)
        if not isinstance(m, dict):
            return False
        v = m.get("value")
        return (
            _nat(m.get("tick"))
            and 751 <= m["tick"] <= seen
            and _nat(m.get("step"))
            and m["step"] <= lesson["completedActions"]
            and (
                (v is True and current.get(key) is True)
                if key in _TECH
                else (_nat(v) and _nat(current.get(key)) and current[key] >= v > 0)
            )
        )

    def ready(key, *needs):
        return (
            witnessed(key)
            and _nat(c.get(key))
            and c[key] == 0
            and all(
                witnessed(k)
                and (
                    c.get(k) is True
                    if type(current[k]) is bool
                    else _nat(c.get(k)) and c[k] > 0
                )
                for k in needs
            )
        )

    def idea(key, title, reason, test, success, guard="check_inputs"):
        return dict(
            status="untested",
            metric=key,
            baseline=c[key],
            title=title,
            reason=reason,
            test=test,
            success=success,
            guard=guard,
            sourceId=lesson["id"],
            sourceStep=first[key]["step"],
            sourceTick=first[key]["tick"],
            targetId=target["id"],
            compareAtTick=tick,
        )

    if ready("battery", "acid"):
        chips = c.get("cpu_made")
        keep = f" and make at least {chips} processors" if _nat(chips) and chips else ""
        gaps = _science(battery, target)
        if gaps:
            short = " and ".join(
                f"{n} extra {color} packs" for color, n in gaps.items() if n
            )
            return idea(
                "battery",
                "Supply Battery research first",
                "Battery needs 150 red and green pairs. Even redirecting the final research slot leaves a shortfall.",
                f"After processor research, queue Battery before low-density structures. Deliver at least {short} to the same powered labs.",
                f"Finish Battery research{keep}. Record the change in low-density research progress.",
                "science_shortfall",
            )
        if c.get("battery_tech") is not True:
            return idea(
                "battery",
                "Check Battery research",
                f"This route made {c['acid']} units of acid and no batteries. Battery research is unconfirmed.",
                "Check the unlock first. If needed, queue Battery and supply 150 red and green pairs to powered labs.",
                f"Confirm Battery research{keep} before testing the plant.",
                "verify_research",
            )
        return idea(
            "battery",
            "Test one battery",
            "Battery research is complete. Acid production alone cannot confirm pipe contents.",
            "Check for 20 acid at a powered plant, then supply one iron and one copper plate.",
            f"Make one battery{keep}.",
        )

    for key, needs, title, inputs, goal in (
        (
            "yellow",
            ("frames", "structures", "cpu_made", "utility_tech"),
            "Test one yellow science batch",
            "one frame, three low-density structures and two processors",
            "Make three yellow packs.",
        ),
        (
            "frames",
            ("battery", "electric_units", "robotics"),
            "Test one robot frame",
            "two batteries, one electric engine, one steel and three green circuits",
            "Make one flying robot frame.",
        ),
        (
            "electric_units",
            ("lubricant", "electric_engine"),
            "Test one electric engine",
            "15 lubricant, one engine and two green circuits",
            "Make one electric engine.",
        ),
        (
            "structures",
            ("lds",),
            "Test one low-density structure",
            "20 copper plates, two steel plates and five plastic bars",
            "Make one low-density structure.",
        ),
    ):
        if ready(key, *needs):
            return idea(
                key,
                title,
                "Practice reached this step. This route has the research but no recorded output.",
                f"Check available stock and stage {inputs} together.",
                goal,
            )

    used, made = c.get("blue_used"), c.get("blue")
    if (
        witnessed("blue_used")
        and witnessed("blue")
        and _nat(used)
        and _nat(made)
        and 0 <= used <= made
        and made
    ):
        test = (
            "Start the next batch earlier with two engines, three red circuits and one sulfur."
            if used == made
            else "Check stock, then feed blue packs and matching research colors to one powered lab."
        )
        return idea(
            "blue_used",
            "Sustain blue research",
            f"This route used {used} of {made} blue packs.",
            test,
            f"Use more than {used} blue packs by the same game tick.",
            "same_tick",
        )
    return None


def proposals(lesson, battery):
    """One suggestion for the latest comparison and one for the audited late route."""
    latest = recommend(lesson, battery=battery)
    items = [latest] if latest else []
    if not isinstance(battery, dict):
        return items
    target = dict(
        id=battery.get("source"),
        step=battery.get("step"),
        tick=battery.get("atTick"),
        counts=dict(
            acid=battery.get("acidMade"),
            battery=battery.get("batteries"),
            cpu_made=battery.get("processors"),
        ),
    )
    late = recommend(lesson, target, battery=battery)
    if (
        late
        and late["guard"] == "science_shortfall"
        and (
            not latest
            or latest["targetId"]
            not in (late["targetId"], battery.get("verifiedFromStart"))
        )
    ):
        items.append(late)
    return items


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("lesson", type=Path, help="Verified launch-lessons.json snapshot")
    cli.add_argument(
        "--battery", type=Path, default=Path(__file__).with_name("battery-check.json")
    )
    args = cli.parse_args()
    print(
        json.dumps(
            proposals(
                json.loads(args.lesson.read_bytes()),
                json.loads(args.battery.read_bytes()),
            ),
            indent=2,
        )
    )
