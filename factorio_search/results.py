"""Compare game observations at the same deadline, without predicting unseen outcomes."""

from statistics import mean

from .experiment import BATCH_SIZE, Replay


def summarize(rows: list[dict]) -> dict:
    """Report completion separately so a stopped game cannot silently disappear."""
    finished = [r for r in rows if r["state"] == "passed"]
    best = max(finished, key=lambda r: r["research_pct"], default=None)
    return {
        "completed": len(finished),
        "total": len(rows),
        "best_trial": best["name"] if best else None,
        "best_research_pct": best["research_pct"] if best else None,
        **{
            f"mean_{key}": mean(r[key] for r in finished) if finished else None
            for key in ("research_pct", "green_used", "iron")
        },
    }


def compare(result: Replay, trials: list[dict], controls: list[dict]) -> dict:
    """Join each proposed route to exactly one game log by its full ordered plan."""
    rows = [r for r in trials if r["group"] == "tree"][BATCH_SIZE:] + controls
    observed = {tuple(r["route"]): r for r in rows}
    if len(observed) != len(rows):
        raise ValueError("Duplicate measurement of a second-batch route")

    batches = {
        "recorded": result.second,
        "no_updates": result.no_updates,
        "equal_scores": result.equal_scores,
        "research": result.research_routes,
    }
    expected = {route for batch in batches.values() for route in batch}
    if expected != observed.keys():
        raise ValueError("Measured routes and proposed comparison routes differ")

    comparison = {}
    for name, batch in batches.items():
        if len(batch) != BATCH_SIZE or len(set(batch)) != BATCH_SIZE:
            raise ValueError(f"Invalid batch for {name}")
        selected = [observed[route] for route in batch]
        comparison[name] = {
            "changed": len(set(batch) - set(result.second)),
            "trial_ids": [r["name"] for r in selected],
            **summarize(selected),
        }
    return comparison
