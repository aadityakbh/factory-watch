"""Run offline with python3 -B -m unittest tests.test_tree_search."""

import unittest
from collections import Counter
from math import inf, nan

from factorio_search.tree_search import solve


def choices(path):
    return [(0, 1), (1, 1)] if len(path) < 3 else []


class TreeTest(unittest.TestCase):
    def test_later_measurements_change_choice(self):
        def children(p):
            return [("a", 1), ("b", 1)] if len(p) == 1 else []

        tree = solve(
            ("start",), children, lambda p: 0.8 if p[-1] == "a" else 0.6, 40, 5
        )
        a, b = ("start", "a"), ("start", "b")
        self.assertEqual(tree.best_action(), "a")
        self.assertEqual(tree.top(1)[0][0], a)
        old_b, _ = tree.stats(b)
        tree.update(a, 0, weight=50).update(b, 1, weight=50)
        self.assertEqual(tree.top(1)[0][0], b)
        self.assertEqual(tree.stats()[0], 140)
        tree.run(120)
        self.assertEqual(tree.best_action(), "b")
        self.assertGreater(tree.stats(b)[0] - old_b - 50, 60)
        self.assertEqual(tree.visits, 160)
        self.assertEqual(tree.stats()[0], 260)

    def test_unvisited_path_and_weighted_backups(self):
        tree = solve(["start"], choices, self.fail, 0, 11)
        self.assertEqual(tree.top(5), [])
        self.assertIsNone(tree.best_action())
        tree.update(("start", 1, 0), 0.75, weight=2)
        tree.update(("start", 1, 0), 0.25, weight=1)
        tree.update(("start", 1, 1), 1, weight=0.5)
        tree.update(("start", 0, 1), 0, weight=0.5)
        self.assertEqual(tree.visits, 0)
        self.assertEqual(tree.stats(("start", 1, 0)), (3, 1.75 / 3))
        self.assertEqual(tree.stats(("start", 1)), (3.5, 2.25 / 3.5))
        self.assertEqual(tree.stats(), (4, 2.25 / 4))
        self.assertEqual(tree.best_action(("start", 1)), 0)
        self.assertIsNone(tree.best_action(("start", 1, 0)))
        self.assertEqual(
            tree.top(2), [(("start", 1, 1), 1), (("start", 1, 0), 1.75 / 3)]
        )

    def test_ordered_callbacks_and_incremental_replay(self):
        def play(seed, split):
            trace: list[tuple] = []
            expanded: Counter[tuple] = Counter()

            def children(path):
                expanded[path] += 1
                return choices(path)

            def reward(path):
                self.assertEqual(len(path), 3)
                trace.append(path)
                return 0.25

            tree = solve((), children, reward, split, seed)
            tree.top(3)
            tree.best_action()
            tree.run(160 - split)
            self.assertEqual(len(trace), 160)
            self.assertEqual(len(set(trace)), 8)
            self.assertEqual(len(tree.top(100)), 8)
            self.assertEqual(len(tree.top(0)), 0)
            self.assertTrue(all(x == 1 for x in expanded.values()))
            return trace

        self.assertEqual(play(12, 160), play(12, 47))
        self.assertNotEqual(play(12, 160), play(13, 160))

    def test_fork_preserves_discovery_order_and_random_ties(self):
        trace = []

        def evaluate(path):
            trace.append(path)
            return 0.25

        tree = solve(("start",), choices, evaluate, 12, 4, exploration=0.4)
        fork = tree.fork()
        self.assertEqual(len(trace), 12)
        self.assertEqual(fork.top(4), tree.top(4))
        self.assertEqual(fork.visits, tree.visits)
        fork.run(31)
        self.assertEqual(tree.visits, 12)
        tree.run(31)
        self.assertEqual(trace[12:43], trace[43:])
        self.assertEqual(fork.top(4), tree.top(4))
        self.assertEqual(fork.stats(), tree.stats())

    def test_fork_isolates_expansion_and_measurements(self):
        tree = solve(("start",), choices, self.fail, 0, 8)
        left, right = ("start", 0, 1), ("start", 1, 0)
        tree.update(left, 0.5, weight=2)
        fork = tree.fork()
        fork.update(left, 1, weight=2).update(right, 1)
        self.assertEqual(tree.stats(), (2, 0.5))
        self.assertEqual(tree.top(4), [(left, 0.5)])
        with self.assertRaises(KeyError):
            tree.stats(right)
        tree.update(right, 0)
        self.assertEqual(fork.stats(left), (4, 0.75))
        self.assertEqual(fork.top(4), [(right, 1), (left, 0.75)])
        self.assertEqual(tree.stats(right), (1, 0))

    def test_priors_and_zero_weight_fallback(self):
        def run(w):
            return solve(
                (), lambda p: [] if p else [(0, w), (1, w / 4)], lambda p: 0, 100, 8
            )

        self.assertEqual(run(1e308).stats((0,)), run(4).stats((0,)))
        self.assertGreater(run(4).stats((0,))[0], 70)
        self.assertEqual(run(0).stats((0,))[0], 50)

    def test_mixed_hashables_no_order_comparison(self):
        tree = solve(
            (),
            lambda p: [] if p else [("x", 1), (("y", 9), 1), (2, 1)],
            lambda p: 0.5,
            30,
            1,
        )
        self.assertEqual({p for p, _ in tree.top(10)}, {("x",), (("y", 9),), (2,)})
        self.assertEqual(tree.stats(), (30, 0.5))

    def test_root_already_terminal(self):
        tree = solve(("end",), lambda p: [], lambda p: 1, 2, 17)
        tree.update(("end",), 0, 2)
        self.assertEqual(tree.top(2), [(("end",), 0.5)])
        self.assertIsNone(tree.best_action())

    def test_invalid_evidence_never_changes_statistics(self):
        tree = solve(("p",), choices, lambda p: 0.5, 5, 3)
        before = tree.stats(), tree.top(10)
        for path in [("q", 1, 1), ("p",), ("p", 0), ("p", 2, 0), ("p", 0, 0, 0)]:
            with self.assertRaises(ValueError):
                tree.update(path, 1)
        for value in [-1, 1.01, nan, inf]:
            with self.assertRaises(ValueError):
                tree.update(("p", 1, 1), value)
        for weight in [0, -1, nan, inf]:
            with self.assertRaises(ValueError):
                tree.update(("p", 1, 1), 0.5, weight)
        self.assertEqual((tree.stats(), tree.top(10)), before)

    def test_invalid_search_inputs(self):
        for invalid in [[(1, 1), (1, 2)], [(0, -1)], [(0, inf)], [(0, nan)]]:
            with self.assertRaises(ValueError):
                solve((), lambda p: invalid, self.fail, 1, 0)
        for n in [-1, 0.5, True]:
            with self.assertRaises(ValueError):
                solve((), choices, self.fail, n, 0)
        with self.assertRaises(ValueError):
            solve((), choices, lambda p: 4, 1, 0)
        with self.assertRaises(ValueError):
            solve((), choices, self.fail, 1, 0, exploration=-1)


if __name__ == "__main__":
    unittest.main()
