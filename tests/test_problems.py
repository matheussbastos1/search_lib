import math
import random
import tempfile
import unittest
from pathlib import Path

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

    def test_actions_and_invalid_moves(self):
        state = HanoiState(((2,), (1,), ()))
        self.assertIsNone(HanoiMove(0, 1).apply(state))
        self.assertIsNone(HanoiMove(2, 0).apply(state))
        self.assertEqual(HanoiMove(1, 0).apply(state), (HanoiState(((2, 1), (), ())), 1.0))
        self.assertEqual(set(HanoiProblem(2).actions(state)), {HanoiMove(0, 2), HanoiMove(1, 0), HanoiMove(1, 2)})

    def test_known_optimal_lengths_and_random_walk(self):
        for disks in (1, 2, 3):
            with self.subTest(disks=disks):
                problem = HanoiProblem(disks)
                node = GraphSearch(problem).search(HanoiState.initial(disks)).solution_node
                self.assertEqual(node.depth, 2**disks - 1)
                self.assertEqual(node.cost, 2**disks - 1)
        walked = HanoiProblem(3).random_walk(HanoiState.initial(3), steps=5, avoid_repeats=True, rng=random.Random(1))
        self.assertIsInstance(walked, HanoiState)


class RobotGridTests(unittest.TestCase):
    def make_problem(self, **overrides):
        arguments = dict(map_size=(3, 3), goal_position=(2, 0))
        return RobotGridProblem(**arguments | overrides)

    def test_forward_respects_bounds_and_obstacles(self):
        action = RobotAction(RobotActionKind.FORWARD, Grid(3, 3, frozenset({(1, 0)})))
        self.assertIsNone(action.apply(RobotState(0, 0, Direction.EAST)))
        self.assertIsNone(action.apply(RobotState(0, 0, Direction.NORTH)))

    def test_turn_changes_only_direction(self):
        turn_right = RobotAction(RobotActionKind.TURN_RIGHT, Grid(3, 3))
        turn_left = RobotAction(RobotActionKind.TURN_LEFT, Grid(3, 3))
        self.assertEqual(turn_right.apply(RobotState(1, 1, Direction.NORTH)), (RobotState(1, 1, Direction.EAST), 1.0))
        self.assertEqual(turn_left.apply(RobotState(1, 1, Direction.NORTH)), (RobotState(1, 1, Direction.WEST), 1.0))

    def test_configurable_actions_and_optional_goal_direction(self):
        start = RobotState(0, 0, Direction.EAST)
        problem = self.make_problem(allowed_actions=("F",), goal_position=(1, 0), goal_direction=Direction.EAST)
        self.assertEqual([action.kind for action in problem.actions(start)], [RobotActionKind.FORWARD])
        self.assertEqual(GraphSearch(problem).search(start).solution_node.depth, 1)

        mismatch = self.make_problem(goal_position=(1, 0), goal_direction=Direction.SOUTH)
        self.assertFalse(mismatch.is_goal(RobotState(1, 0, Direction.EAST)))
        mismatch_solution = GraphSearch(mismatch).search(start).solution_node
        self.assertEqual([repr(action) for action in mismatch_solution.get_path()], ["F", "R"])

        impossible = self.make_problem(allowed_actions=[RobotActionKind.FORWARD], goal_position=(0, 1))
        self.assertIsNone(GraphSearch(impossible).search(start).solution_node)
        impossible_turn = self.make_problem(
            allowed_actions=[RobotActionKind.FORWARD], goal_position=(1, 0), goal_direction=Direction.SOUTH
        )
        self.assertIsNone(GraphSearch(impossible_turn).search(start).solution_node)

    def test_graph_search_handles_reversible_actions(self):
        problem = self.make_problem(goal_position=(1, 1))
        result = GraphSearch(problem).search(RobotState(0, 0, Direction.EAST))
        self.assertEqual(result.solution_node.depth, 3)
        self.assertLessEqual(result.metrics.nodes_generated, 3 * 3 * 4)

    def test_bfs_finds_minimum_path(self):
        problem = self.make_problem()
        self.assertEqual(BFS(problem).search(RobotState(0, 0, Direction.EAST)).solution_node.depth, 2)

    def test_obstacles_heuristic_open_square_and_invalid_size(self):
        square_problem, square_start = RobotGridProblem.open_square(3)
        self.assertEqual(square_start, RobotState(0, 0, Direction.EAST))
        self.assertEqual(GraphSearch(square_problem).search(square_start).solution_node.depth, 5)

        detour_problem = self.make_problem(obstacles={(1, 0)})
        detour_start = RobotState(0, 0, Direction.EAST)
        self.assertEqual(detour_problem.heuristic(detour_start), 2.0)
        self.assertEqual(GraphSearch(detour_problem).search(detour_start).solution_node.depth, 7)

        for invalid in ((0, 3), (3, 0)):
            with self.subTest(map_size=invalid):
                with self.assertRaises(ValueError):
                    RobotGridProblem(invalid, (0, 0))
        with self.assertRaises(ValueError):
            RobotGridProblem.open_square(0)

    def test_from_file_loads_map_and_validates_markers(self):
        with tempfile.TemporaryDirectory() as folder:
            map_file = Path(folder) / "robot.txt"
            map_file.write_text("S.#\n..G\n", encoding="utf-8")
            problem, start = RobotGridProblem.from_file(map_file)
            self.assertEqual(start, RobotState(0, 0, Direction.EAST))
            self.assertEqual(problem.goal_position, (2, 1))
            self.assertEqual(GraphSearch(problem).search(start).solution_node.depth, 5)

            missing_start = Path(folder) / "no_start.txt"
            missing_start.write_text("..G\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                RobotGridProblem.from_file(missing_start)

            missing_goal = Path(folder) / "no_goal.txt"
            missing_goal.write_text("S..\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                RobotGridProblem.from_file(missing_goal)


class GridPathfindingTests(unittest.TestCase):
    def test_actions_return_only_free_moves(self):
        problem = GridPathfinding((2, 2), GridState(1, 1), obstacles={(1, 0)})
        self.assertEqual([repr(move) for move in problem.actions(GridState(0, 0))], ["D"])

    def test_bfs_and_dls_find_shortest_path_on_open_grid(self):
        problem, start = GridPathfinding.open_square(4)
        for strategy in (BFS(problem), DLS(problem, depth_limit=6), GraphSearch(problem)):
            with self.subTest(strategy=type(strategy).__name__):
                self.assertEqual(strategy.search(start).solution_node.depth, 6)

    def test_diagonals_and_from_file(self):
        problem, start = GridPathfinding.open_square(3, allow_diagonals=True)
        node = GraphSearch(problem).search(start).solution_node
        self.assertEqual(node.depth, 2)
        self.assertAlmostEqual(node.cost, 2 * math.sqrt(2))
        self.assertAlmostEqual(problem.heuristic(start), 2 * math.sqrt(2))

        with tempfile.TemporaryDirectory() as folder:
            map_file = Path(folder) / "m.txt"
            map_file.write_text("S.#\n..G\n", encoding="utf-8")
            loaded, loaded_start = GridPathfinding.from_file(map_file)
            self.assertEqual(loaded_start, GridState(0, 0))
            self.assertEqual(GraphSearch(loaded).search(loaded_start).solution_node.depth, 3)
            self.assertEqual(GridPathfinding(file=map_file).goal, GridState(2, 1))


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
        self.assertEqual(NQueensProblem(4).actions(state), [PlaceQueenAction(2), PlaceQueenAction(3)])

    def test_bfs_finds_valid_four_queens_solution(self):
        problem = NQueensProblem(4)
        self.assert_valid_solution(BFS(problem).search(NQueensState()).solution_node.state, 4)

    def test_dfs_and_dls_find_eight_queens_solution(self):
        problem = NQueensProblem(8)
        for strategy in (DFS(problem), DLS(problem, depth_limit=8)):
            with self.subTest(strategy=type(strategy).__name__):
                self.assert_valid_solution(strategy.search(NQueensState()).solution_node.state, 8)

    def test_depth_limit_and_unsolvable_instances(self):
        problem = NQueensProblem(4)
        self.assertIsNone(DLS(problem, depth_limit=3).search(NQueensState()).solution_node)
        for size in (2, 3):
            with self.subTest(size=size):
                self.assertIsNone(GraphSearch(NQueensProblem(size)).search(NQueensState()).solution_node)

    def test_invalid_size_and_completed_state_actions(self):
        with self.assertRaises(ValueError):
            NQueensProblem(0)
        problem = NQueensProblem(1)
        solution = DFS(problem).search(NQueensState()).solution_node
        self.assert_valid_solution(solution.state, 1)
        self.assertEqual(problem.actions(solution.state), [])


if __name__ == "__main__":
    unittest.main()
