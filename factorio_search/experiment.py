"""Replay the recorded experiment and vary the feedback on the first batch.

The selector accepts only checkpoint geometry and six optional scores. Route
labels and second-batch outcomes are reserved for checking the replay.
"""

from dataclasses import dataclass
from math import isclose
from statistics import mean

from .planner import Route, choices, select_batch, travel_estimator
from .tree_search import Search, solve

SEED = 22
FIRST_VISITS = 36_000
FOLLOW_UP_VISITS = 12_000
BATCH_SIZE = 6
EXTRA_WEIGHT = 40
SCORE_CAP = 0.999


@dataclass(frozen=True)
class Replay:
    first: tuple[Route, ...]
    scores: tuple[float, ...]
    second: tuple[Route, ...]
    no_updates: tuple[Route, ...]
    equal_scores: tuple[Route, ...]
    research_scores: tuple[float, ...]
    research_routes: tuple[Route, ...]
    visits: int
    distinct_routes: int


def reward(row: dict) -> float:
    """Recreate the recorded utility. Research progress is reported separately."""
    if row["state"] == "cut":
        return 0.0
    if row["state"] != "passed":
        raise ValueError(f"Unknown trial state {row['state']!r}")
    if row["sulfur"] < 4 or row["engines"] < 28 or row["sulfur_held"] < 4:
        return 0.0
    green = (row["green_used"] - 780) / 50
    iron = (row["iron"] - 29_500) / 1_100
    time_saved = (239_064 - row["last_tick"]) / 12_000
    value = 0.35 + 0.30 * green + 0.17 * iron + 0.18 * time_saved
    return max(0.01, min(SCORE_CAP, value))


def _start(estimate) -> tuple[Search, tuple[Route, ...]]:
    tree = solve((), choices, estimate, FIRST_VISITS, SEED, exploration=1.8)
    return tree, select_batch(tree, BATCH_SIZE)


def _advance(tree: Search, batch: tuple[Route, ...], scores: tuple[float, ...] | None):
    if scores is not None:
        for route, score in zip(batch, scores, strict=True):
            visits, _ = tree.stats(route)
            tree.update(route, score, weight=visits + EXTRA_WEIGHT)
    tree.run(FOLLOW_UP_VISITS)


def _next_batch(
    tree: Search, first: tuple[Route, ...], scores: tuple[float, ...] | None
) -> tuple[Route, ...]:
    _advance(tree, first, scores)
    return select_batch(tree, BATCH_SIZE, exclude=first)


def propose(positions: dict, scores: tuple[float, ...] | None) -> tuple[Route, ...]:
    """Select batch two with six scores in batch-one order, or omit the updates."""
    if scores is not None:
        if len(scores) != BATCH_SIZE:
            raise ValueError(f"Expected {BATCH_SIZE} feedback scores")
        if any(not 0 <= score <= 1 for score in scores):
            raise ValueError("Feedback scores must be finite numbers between 0 and 1")
    tree, first = _start(travel_estimator(positions))
    return _next_batch(tree, first, scores)


def _validate_batch(batch, rows, estimate) -> tuple[float, ...]:
    """Compare selections to the archive only after the planner has chosen them."""
    scores = []
    for route, row in zip(batch, rows, strict=True):
        if route != tuple(row["route"]):
            raise ValueError(f"Selected route differs from {row['name']}")
        score = reward(row)
        for key, value in (("model", estimate(route)), ("score", score)):
            if not isclose(value, row[key], rel_tol=0, abs_tol=1e-12):
                raise ValueError(f"{row['name']} has inconsistent {key}")
        scores.append(score)
    return tuple(scores)


def replay(positions: dict, trials: list[dict]) -> Replay:
    """Recreate both batches, then test alternative feedback on the same initial batch."""
    rows = [r for r in trials if r["group"] == "tree"]
    if len(rows) != 2 * BATCH_SIZE:
        raise ValueError("Expected two equal search batches")
    estimate = travel_estimator(positions)
    tree, first = _start(estimate)
    scores = _validate_batch(first, rows[:BATCH_SIZE], estimate)
    # The sensitivity check uses the fixed-deadline research fraction. Keep
    # the historical signal intact, including the cap on successful routes.
    research_scores = tuple(
        row["research_pct"] / 100 if row["state"] == "passed" else 0.0
        for row in rows[:BATCH_SIZE]
    )
    # Each control starts just before feedback. Keep only its selected routes
    # so at most one copy of the initial tree is live alongside the original.
    no_updates = _next_batch(tree.fork(), first, None)
    equal_scores = _next_batch(tree.fork(), first, (mean(scores),) * BATCH_SIZE)
    research_routes = _next_batch(tree.fork(), first, research_scores)
    second = _next_batch(tree, first, scores)
    final_scores = _validate_batch(second, rows[BATCH_SIZE:], estimate)
    # These final visits reproduce the archived search state. No third batch ran.
    _advance(tree, second, final_scores)
    return Replay(
        first=first,
        scores=scores,
        second=second,
        no_updates=no_updates,
        equal_scores=equal_scores,
        research_scores=research_scores,
        research_routes=research_routes,
        visits=tree.visits,
        distinct_routes=tree.distinct_routes,
    )
