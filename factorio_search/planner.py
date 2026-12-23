"""The checkpoint-specific action space, time estimates and batch selection.

A route is (inputs per assembler, number of furnaces, *visit_order).
Estimates use only the geometry and fixed assumptions below. They have no
access to trial results. Keep the iteration order stable for seeded ties.
"""

from functools import cache
from math import ceil, dist

from .tree_search import Search

Prefix = tuple[int | str, ...]
Route = tuple[int, int, str, str, str, str, str, str, str]
STOPS = ("steam", "plates", "green", "red", "engines", "plastic", "sulfur")
FURNACE_COUNTS = (12, 14, 15, 16, 18, 20, 24)
START = (13.5, -60.44)
TILES_PER_SECOND = 8.3
PLATES_REQUIRED = 780
MAX_WAIT_SECONDS = 53
TIME_BUDGET_SECONDS = 505


def _prior(stop: str, visited: Prefix) -> float:
    """Delay engine and sulfur pickups, and favor adjacent science deliveries."""
    if stop == "sulfur":
        return 0.1 if len(visited) < 3 else 1.0
    if stop == "engines":
        return 0.08 if len(visited) < 2 else 0.83
    if stop in ("red", "green") and ("red" in visited or "green" in visited):
        return 2.0
    return {"plastic": 0.9, "plates": 1.0}.get(stop, 1.3)


def choices(prefix: Prefix) -> list[tuple[int | str, float]]:
    """Return ordered legal actions with their unnormalized prior weights."""
    if not prefix:
        return [(n, 1.0 if n >= 16 else 0.4) for n in range(14, 20)]
    if len(prefix) == 1:
        return [(n, 1.0 if 14 <= n <= 20 else 0.65) for n in FURNACE_COUNTS]
    visited = prefix[2:]
    return [(s, _prior(s, visited)) for s in STOPS if s not in visited]


def travel_estimator(positions: dict):
    """Build a cached route estimator for one map, without reading files."""

    @cache
    def segment(furnaces: int, stop: str):
        points = positions[stop]
        if stop == "plates":
            points = points[: 2 * furnaces]  # Fuel and collect at each furnace.
        distance = sum(dist(a, b) for a, b in zip(points, points[1:]))
        # Even repeated positions cost one game tick per operation.
        return points[0], points[-1], distance / TILES_PER_SECOND + len(points) / 60

    @cache
    def estimate(route: Route) -> float:
        inputs, furnaces, *visits = route
        ready = {"engines": 194, "sulfur": 130, "red": 5 * inputs, "green": 3 * inputs}
        location = START
        elapsed = idle = 0.0
        finish = {}
        for stop in visits:
            start, end, duration = segment(furnaces, stop)
            elapsed += dist(location, start) / TILES_PER_SECOND
            wait = max(0, ready.get(stop, 0) - elapsed)
            if wait > MAX_WAIT_SECONDS:
                return 0.0
            idle += wait
            elapsed += wait + duration
            if stop == "plates":
                # Assume 53 plates ready per furnace and 3.2 seconds per extra plate.
                delay = max(0, ceil(PLATES_REQUIRED / furnaces) - 53) * 3.2
                elapsed += delay
                idle += delay
            finish[stop] = elapsed
            location = end
        if elapsed > TIME_BUDGET_SECONDS:
            return 0.0
        # Preserve the original scoring order and constants for the recorded replay.
        score = (
            0.65
            + 0.14 * (inputs - 14) / 5
            + 0.1 * min(furnaces / 20, 1)
            - 0.15 * elapsed / 360
            - 0.12 * idle / 120
        )
        score -= 0.10 * max(0, finish["steam"] - 150) / 120
        score -= 0.10 * max(0, max(finish["green"], finish["red"]) - 190) / 150
        return max(0.02, min(0.95, score))

    return estimate


def select_batch(
    tree: Search, size: int, exclude: tuple[Route, ...] = ()
) -> tuple[Route, ...]:
    """Pick distinct quantity pairs and distinct opening pairs within a batch."""
    selected = []
    quantities, openings = set(), set()
    for route, _ in tree.top(tree.distinct_routes):
        if route in exclude or route[:2] in quantities or route[2:4] in openings:
            continue
        selected.append(route)
        quantities.add(route[:2])
        openings.add(route[2:4])
        if len(selected) == size:
            return tuple(selected)
    raise ValueError(
        f"Found only {len(selected)} eligible routes for a batch of {size}"
    )
