"""Choose one cheaper mix24 follow-up from observations at map tick 108000."""

from collections.abc import Mapping

# The six electric drills need fuel only in their furnaces. The nineteen
# burner pairs each need two deposits, one in the drill and one in the furnace.
DEPOSITS = {"copper": 6, "iron": 38}
COUNTERS = ("iron", "copper", "greenUsed")


def propose(results):
    """Test one less coal per deposit on the line with the smaller plate gain.

    Compare the combined route with each single line when both controls
    exist. Otherwise the two gains over power alone describe the whole
    change and cannot isolate the contribution of either line.
    """
    evidence = {"tick": 108000}

    def insufficient(reason):
        return dict(status="insufficient", reason=reason, evidence=evidence)

    if not isinstance(results, Mapping) or not {"power", "both"} <= results.keys():
        return insufficient("Need both the power-only and combined runs at minute 30.")
    rows = {}
    for name in ("power", "copper", "iron", "both"):
        if name not in results:
            continue
        row = results[name]
        if not isinstance(row, Mapping) or any(
            type(row.get(k)) is not int or row[k] < 0 for k in COUNTERS
        ):
            return insufficient(f"Missing or invalid minute-30 counts for {name}.")
        rows[name] = row

    both = rows["both"]
    minimum = max(row["greenUsed"] for row in rows.values())
    delta = {k: both[k] - rows["power"][k] for k in COUNTERS}
    evidence.update(vsPower=delta, minimumGreenUsed=minimum)
    if both["greenUsed"] < minimum:
        return insufficient("The combined run used fewer green packs than a control.")
    if min(delta["copper"], delta["iron"]) <= 0:
        return insufficient(
            "The combined run needs gains in both metals over power alone."
        )

    matched = "iron" in rows and "copper" in rows
    gains = {
        metal: both[metal] - rows[other if matched else "power"][metal]
        for metal, other in (("copper", "iron"), ("iron", "copper"))
    }
    evidence.update(plateGains=gains, matchedControls=matched)
    if min(gains.values()) <= 0:
        return insufficient(
            "A single-line control matched or beat the combined run on the added metal."
        )

    # Absolute plate counts are a trial-ordering heuristic, not a price for
    # either metal. On ties change the fewest deposits.
    trim = min(DEPOSITS, key=lambda metal: (gains[metal], DEPOSITS[metal]))
    plan = dict(copper=True, iron=True, copperFuel=8, ironFuel=8)
    plan[trim + "Fuel"] = 7
    evidence.update(trim=trim, coalSavedIfCompleted=DEPOSITS[trim])
    basis = (
        "the opposite single-line controls"
        if matched
        else "power alone (joint gains only)"
    )
    reason = (
        f"Against {basis}, gains were {gains['iron']} iron and {gains['copper']} copper. "
        f"Test 7 coal per {trim} deposit. Check both metal totals against the combined "
        f"run and require at least {minimum} green packs used by minute 30."
    )
    return dict(status="ready", reason=reason, evidence=evidence, plan=plan)
