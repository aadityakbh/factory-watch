"""Single-player PUCT over finite, offline strategy choices.

Paths always include the fixed initial prefix. Return an ordered sequence of
(action, prior_weight) pairs from choices(path), or [] at a terminal. The
evaluator supplies a reward in [0, 1] only at terminals. Priors and rewards
are supplied by the caller. No model is trained and no engine is launched.

    tree = solve(prefix, choices, evaluate, 512, seed=7)
    candidates = tree.top(6)  # [(path, estimated reward), ...]
    tree.update(candidates[0][0], measured_reward, weight=32)
    tree.run(512)

Each visit contributes unit weight. A measurement adds the indicated weight
to its terminal and all ancestors through the root. Thus a weight of 32 is
the numerical weight of 32 visits. It is still one measurement. Calling
run() again keeps the tree in memory. A new solve() starts a fresh tree.
"""

from dataclasses import dataclass
from math import isfinite, sqrt
from random import Random


@dataclass(slots=True)
class _Node:
    path: tuple
    prior: float
    weight: float = 0.0
    total: float = 0.0
    children: dict | None = None

    @property
    def mean(self):
        return self.total / self.weight if self.weight else 0.0


def _number(x, name, upper=float("inf")):
    x = float(x)
    if not isfinite(x) or not 0 <= x <= upper:
        raise ValueError(f"invalid {name} {x!r}")
    return x


def _count(n):
    if type(n) is not int or n < 0:
        raise ValueError("expected a nonnegative integer")
    return n


class Search:
    """A finite tree with weighted leaf evaluations and seeded tie-breaking."""

    @property
    def distinct_routes(self) -> int:
        """Number of distinct terminal paths that have received a score."""
        return len(self._terminals)

    def __init__(self, prefix, choices, evaluate, seed, *, exploration=1.5):
        self.prefix = tuple(prefix)
        self.visits = 0
        self._choices = choices
        self._evaluate = evaluate
        self._rng = Random(seed)
        self._exploration = _number(exploration, "exploration")
        self._root = _Node(self.prefix, 1.0)
        self._nodes = {self.prefix: self._root}
        self._terminals = {}

    def fork(self) -> "Search":
        """Continue independently from this visit and tie-breaking state.

        Paths and actions are shared, as are the deterministic callbacks.
        Keep them immutable or free of side effects across branches.
        """
        branch = Search(
            self.prefix,
            self._choices,
            self._evaluate,
            seed=0,
            exploration=self._exploration,
        )
        branch.visits = self.visits
        branch._rng.setstate(self._rng.getstate())
        nodes = {
            path: _Node(path, node.prior, node.weight, node.total)
            for path, node in self._nodes.items()
        }
        for path, node in self._nodes.items():
            if node.children is not None:
                nodes[path].children = {
                    action: nodes[child.path] for action, child in node.children.items()
                }
        branch._root = nodes[self.prefix]
        branch._nodes = nodes
        # Terminal discovery order breaks ranking ties and can differ from node order.
        branch._terminals = {path: nodes[path] for path in self._terminals}
        return branch

    def _expand(self, node):
        if node.children is not None:
            return node.children
        weights = {}
        for action, raw in self._choices(node.path):
            if action in weights:
                raise ValueError(f"duplicate action {action!r} at {node.path!r}")
            weights[action] = _number(raw, "prior")
        # Scale before summing to keep large, finite weights representable.
        high = max(weights.values(), default=0.0)
        scaled = {a: w / high if high else 1.0 for a, w in weights.items()}
        norm = sum(scaled.values())
        children = {}
        for action, w in scaled.items():
            child = _Node(node.path + (action,), w / norm)
            children[action] = child
            self._nodes[child.path] = child
        node.children = children
        return children

    def _select(self, node, children):
        """Use prior-weighted exploration, breaking exact ties with the seeded RNG."""
        scale = self._exploration * sqrt(max(1.0, node.weight))
        high = -1.0
        tied = []
        for child in children.values():
            score = child.mean + scale * child.prior / (1.0 + child.weight)
            if score > high:
                high, tied = score, [child]
            elif score == high:
                tied.append(child)
        return tied[0] if len(tied) == 1 else self._rng.choice(tied)

    def _backup(self, branch, value, weight):
        # One engineer optimizes the same reward at every step.
        value = _number(value, "reward", 1.0)
        if not isfinite(self._root.weight + weight):
            raise ValueError("total visit weight overflow")
        for node in branch:
            node.weight += weight
            node.total += value * weight
        leaf = branch[-1]
        self._terminals[leaf.path] = leaf

    def run(self, visits):
        """Perform additional terminal evaluations and return this search."""
        for _ in range(_count(visits)):
            node = self._root
            branch = [node]
            while children := self._expand(node):
                node = self._select(node, children)
                branch.append(node)
            self._backup(branch, self._evaluate(node.path), 1.0)
            self.visits += 1
        return self

    def update(self, path, value, weight=1):
        """Back up a measured terminal reward, including for an unvisited path."""
        weight = _number(weight, "measurement weight")
        if not weight:
            raise ValueError("measurement weight must be positive")
        path = tuple(path)
        k = len(self.prefix)
        if path[:k] != self.prefix:
            raise ValueError("path outside the search prefix")
        node = self._root
        branch = [node]
        for action in path[k:]:
            children = self._expand(node)
            if action not in children:
                raise ValueError(f"unknown action {action!r} at {node.path!r}")
            node = children[action]
            branch.append(node)
        if self._expand(node):
            raise ValueError("measurement requires a full terminal path")
        self._backup(branch, value, weight)
        return self

    def stats(self, path=None):
        """Return (visit weight, mean) at a known node. Default is the root."""
        node = self._root if path is None else self._nodes[tuple(path)]
        return node.weight, node.mean

    def top(self, k):
        """Rank unique scored terminals by mean, then weight, then discovery."""
        ranked = sorted(
            self._terminals.values(), key=lambda n: (n.mean, n.weight), reverse=True
        )
        return [(node.path, node.mean) for node in ranked[: _count(k)]]

    def best_action(self, prefix=None):
        """Choose the most visited action, breaking ties by mean and prior."""
        node = self._root if prefix is None else self._nodes[tuple(prefix)]
        children = node.children
        if not children or not node.weight:
            return None
        return max(
            children,
            key=lambda a: (children[a].weight, children[a].mean, children[a].prior),
        )


def solve(prefix, choices, evaluate, visits, seed, *, exploration=1.5):
    """Return a reproducible search for deterministic, ordered callbacks."""
    return Search(prefix, choices, evaluate, seed, exploration=exploration).run(visits)
