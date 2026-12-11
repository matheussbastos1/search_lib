import unittest
from dataclasses import dataclass

from search_lib import Action, GraphSearch, Problem, State


@dataclass(frozen=True)
class Counter(State):
    value: int


@dataclass(frozen=True)
class Step(Action):
    delta: int

    def apply(self, state):
        value = state.value + self.delta
        return (Counter(value), 1.0) if 0 <= value <= 2 else None


class CountToTwo(Problem):
    def actions(self, state):
        return [Step(-1), Step(1)]

    def is_goal(self, state):
        return state == Counter(2)


class GraphSearchTests(unittest.TestCase):
    def setUp(self):
        self.result = GraphSearch(CountToTwo()).search(Counter(0))

    def test_reconstructs_path_and_accumulates_cost(self):
        node = self.result.solution_node
        self.assertEqual(node.get_path(), [Step(1), Step(1)])
        self.assertEqual(node.depth, 2)
        self.assertEqual(node.cost, 2.0)

    def test_does_not_generate_repeated_states(self):
        self.assertEqual(self.result.metrics.nodes_generated, 3)
        self.assertEqual(self.result.metrics.nodes_expanded, 3)


if __name__ == "__main__":
    unittest.main()
