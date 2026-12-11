import unittest

from search_lib import BFS, DFS, DLS, GraphSearch
from search_lib.problems import (
    Direction,
    Grid,
    GridPathfinding,
    GridState,
    HanoiMove,
    HanoiProblem,
    HanoiState,
    NQueensProblem,
    NQueensState,
    PlaceQueenAction,
    RobotAction,
    RobotActionKind,
    RobotGridProblem,
    RobotState,
)


class HanoiTests(unittest.TestCase):
    def test_state_is_immutable_and_hashable(self):
        state = HanoiState(((2, 1), (), ()))
        self.assertEqual(state, HanoiState(((2, 1), (), ())))
        self.assertIsInstance(hash(state), int)
        with self.assertRaises(AttributeError):
            state.pegs = ()

    def test_invalid_moves_are_rejected(self):
        state = HanoiState(((2,), (1,), ()))
        self.assertIsNone(HanoiMove(0, 1).apply(state))
        self.assertIsNone(HanoiMove(2, 0).apply(state))
        self.assertEqual(HanoiMove(1, 0).apply(state), (HanoiState(((2, 1), (), ())), 1.0))

    def test_known_optimal_lengths(self):
        for disks in (1, 2, 3):
            with self.subTest(disks=disks):
                problem = HanoiProblem(disks)
                node = GraphSearch(problem).search(problem.initial_state).solution_node
                self.assertEqual(node.depth, 2**disks - 1)
                self.assertEqual(node.cost, 2**disks - 1)


class RobotGridTests(unittest.TestCase):
    def make_problem(self, **overrides):
        arguments = dict(map_size=(3, 3), initial_state=RobotState(0, 0, Direction.EAST), goal_position=(2, 0))
        return RobotGridProblem(**arguments | overrides)

    def test_forward_respects_bounds_and_obstacles(self):
        action = RobotAction(RobotActionKind.FORWARD, Grid(3, 3, frozenset({(1, 0)})))
        self.assertIsNone(action.apply(RobotState(0, 0, Direction.EAST)))
        self.assertIsNone(action.apply(RobotState(0, 0, Direction.NORTH)))

    def test_turn_changes_only_direction(self):
        action = RobotAction(RobotActionKind.TURN_RIGHT, Grid(3, 3))
        self.assertEqual(action.apply(RobotState(1, 1, Direction.NORTH)), (RobotState(1, 1, Direction.EAST), 1.0))

    def test_configurable_actions_and_optional_goal_direction(self):
        problem = self.make_problem(allowed_actions=("F",), goal_position=(1, 0), goal_direction=Direction.EAST)
        self.assertEqual([action.kind for action in problem.actions(problem.initial_state)], [RobotActionKind.FORWARD])
        self.assertEqual(GraphSearch(problem).search(problem.initial_state).solution_node.depth, 1)

        impossible = self.make_problem(allowed_actions=[RobotActionKind.FORWARD], goal_position=(0, 1))
        self.assertIsNone(GraphSearch(impossible).search(impossible.initial_state).solution_node)

    def test_graph_search_handles_reversible_actions(self):
        problem = self.make_problem(goal_position=(1, 1))
        result = GraphSearch(problem).search(problem.initial_state)
        self.assertEqual(result.solution_node.depth, 3)
        self.assertLessEqual(result.metrics.nodes_generated, 3 * 3 * 4)

    def test_bfs_finds_minimum_path(self):
        problem = self.make_problem()
        self.assertEqual(BFS(problem).search(problem.initial_state).solution_node.depth, 2)


class GridPathfindingTests(unittest.TestCase):
    def test_moves_respect_bounds_and_obstacles(self):
        problem = GridPathfinding(Grid(2, 2, frozenset({(1, 0)})), GridState(0, 0), GridState(1, 1))
        outcomes = {repr(move): move.apply(problem.initial_state) for move in problem.actions(problem.initial_state)}
        self.assertEqual(outcomes, {"U": None, "D": (GridState(0, 1), 1.0), "L": None, "R": None})

    def test_bfs_and_dls_find_shortest_path_on_open_grid(self):
        problem = GridPathfinding.open_square(4)
        for strategy in (BFS(problem), DLS(problem, depth_limit=6), GraphSearch(problem)):
            with self.subTest(strategy=type(strategy).__name__):
                self.assertEqual(strategy.search(problem.initial_state).solution_node.depth, 6)


class NQueensTests(unittest.TestCase):
    def assert_valid_solution(self, state, size):
        self.assertIsInstance(state, NQueensState)
        self.assertEqual(len(state.positions), size)
        for row_a, col_a in enumerate(state.positions):
            for row_b, col_b in enumerate(state.positions[row_a + 1 :], start=row_a + 1):
                self.assertNotEqual(col_a, col_b)
                self.assertNotEqual(row_b - row_a, abs(col_a - col_b))

    def test_attacks_are_rejected(self):
        state = NQueensState((0,))
        self.assertIsNone(PlaceQueenAction(0).apply(state))
        self.assertIsNone(PlaceQueenAction(1).apply(state))
        self.assertIsNotNone(PlaceQueenAction(2).apply(state))

    def test_bfs_finds_valid_four_queens_solution(self):
        problem = NQueensProblem(4)
        self.assert_valid_solution(BFS(problem).search(problem.initial_state).solution_node.state, 4)

    def test_dfs_and_dls_find_eight_queens_solution(self):
        problem = NQueensProblem(8)
        for strategy in (DFS(problem), DLS(problem, depth_limit=8)):
            with self.subTest(strategy=type(strategy).__name__):
                self.assert_valid_solution(strategy.search(problem.initial_state).solution_node.state, 8)

    def test_depth_limit_and_unsolvable_instances(self):
        problem = NQueensProblem(4)
        self.assertIsNone(DLS(problem, depth_limit=3).search(problem.initial_state).solution_node)
        for size in (2, 3):
            with self.subTest(size=size):
                problem = NQueensProblem(size)
                self.assertIsNone(GraphSearch(problem).search(problem.initial_state).solution_node)


if __name__ == "__main__":
    unittest.main()
