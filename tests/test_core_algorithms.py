import random
import unittest
from dataclasses import dataclass

from search_lib import Action, BFS, DFS, DLS, GraphSearch, Problem, State


@dataclass(frozen=True)
class Counter(State):
    value: int


@dataclass(frozen=True)
class Step(Action):
    delta: int
    limit: int = 2

    def apply(self, state):
        value = state.value + self.delta
        return (Counter(value), 1.0) if 0 <= value <= self.limit else None


class CyclicLine(Problem):
    def __init__(self, limit: int = 2):
        self.limit = limit
        self._steps = [Step(-1, limit), Step(1, limit)]

    def actions(self, state):
        return [step for step in self._steps if step.apply(state) is not None]

    def is_goal(self, state):
        return state == Counter(self.limit)


class AcyclicLine(Problem):
    def __init__(self, limit: int = 3):
        self.limit = limit

    def actions(self, state):
        return [Step(1, self.limit)] if state.value < self.limit else []

    def is_goal(self, state):
        return state == Counter(self.limit)


class CoreAlgorithmTests(unittest.TestCase):
    def test_bfs_finds_shortest_path_and_records_metrics(self):
        result = BFS(CyclicLine()).search(Counter(0))
        self.assertEqual(result.solution_node.get_path(), [Step(1), Step(1)])
        self.assertEqual(result.solution_node.cost, 2.0)
        self.assertGreaterEqual(result.metrics.nodes_generated, result.metrics.nodes_expanded)
        self.assertGreaterEqual(result.metrics.max_frontier_size, 1)
        self.assertGreaterEqual(result.metrics.execution_time, 0.0)

    def test_dfs_and_dls_tree_search(self):
        problem = AcyclicLine(3)
        self.assertEqual(DFS(problem).search(Counter(0)).solution_node.depth, 3)
        self.assertEqual(DLS(problem, depth_limit=3).search(Counter(0)).solution_node.depth, 3)
        self.assertIsNone(DLS(problem, depth_limit=2).search(Counter(0)).solution_node)

    def test_graph_search_does_not_generate_repeated_states(self):
        for mode in ("bfs", "dfs"):
            with self.subTest(mode=mode):
                result = GraphSearch(CyclicLine(), mode=mode).search(Counter(0))
                self.assertEqual(result.solution_node.get_path(), [Step(1), Step(1)])
                self.assertEqual(result.metrics.nodes_generated, 3)
                self.assertEqual(result.metrics.nodes_expanded, 3)

    def test_random_walk_supports_avoid_repeats(self):
        problem = CyclicLine(limit=4)
        state = problem.random_walk(Counter(0), steps=4, avoid_repeats=True, rng=random.Random(0))
        self.assertEqual(state, Counter(4))
        end = problem.random_walk(Counter(0), steps=3, avoid_repeats=False, rng=random.Random(0))
        self.assertIsInstance(end, Counter)
        self.assertTrue(0 <= end.value <= 4)


if __name__ == "__main__":
    unittest.main()
