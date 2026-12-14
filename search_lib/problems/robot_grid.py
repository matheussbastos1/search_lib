from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path

from search_lib.core import Action, Problem, State
from search_lib.problems.grid import Grid, load_map


class Direction(Enum):
    NORTH = (0, -1)
    EAST = (1, 0)
    SOUTH = (0, 1)
    WEST = (-1, 0)

    def turn(self, quarter_turns: int) -> Direction:
        clockwise = list(Direction)
        return clockwise[(clockwise.index(self) + quarter_turns) % len(clockwise)]


@dataclass(frozen=True)
class RobotState(State):
    x: int
    y: int
    direction: Direction


class RobotActionKind(Enum):
    TURN_LEFT = "L"
    TURN_RIGHT = "R"
    FORWARD = "F"


@dataclass(frozen=True)
class RobotAction(Action):
    kind: RobotActionKind
    grid: Grid

    def apply(self, state: RobotState) -> tuple[RobotState, float] | None:
        if self.kind is RobotActionKind.TURN_LEFT:
            return replace(state, direction=state.direction.turn(-1)), 1.0
        if self.kind is RobotActionKind.TURN_RIGHT:
            return replace(state, direction=state.direction.turn(1)), 1.0
        dx, dy = state.direction.value
        x, y = state.x + dx, state.y + dy
        return (replace(state, x=x, y=y), 1.0) if self.grid.is_free(x, y) else None

    def __repr__(self) -> str:
        return self.kind.value


class RobotGridProblem(Problem):
    def __init__(
        self,
        map_size: tuple[int, int],
        goal_position: tuple[int, int],
        obstacles: Iterable[tuple[int, int]] = (),
        allowed_actions: Iterable[RobotActionKind | str] = tuple(RobotActionKind),
        goal_direction: Direction | None = None,
    ):
        self.grid = Grid(*map_size, frozenset(obstacles))
        self.goal_position = goal_position
        self.goal_direction = goal_direction
        kinds = dict.fromkeys(map(RobotActionKind, allowed_actions))
        self._actions = [RobotAction(kind, self.grid) for kind in kinds]

    @classmethod
    def open_square(cls, size: int) -> tuple[RobotGridProblem, RobotState]:
        return cls((size, size), (size - 1, size - 1)), RobotState(0, 0, Direction.EAST)

    @classmethod
    def from_file(
        cls,
        path: str | Path,
        initial_direction: Direction = Direction.EAST,
        allowed_actions: Iterable[RobotActionKind | str] = tuple(RobotActionKind),
        goal_direction: Direction | None = None,
    ) -> tuple[RobotGridProblem, RobotState]:
        grid, start, goal = load_map(path)
        problem = cls(
            (grid.width, grid.height),
            (goal.x, goal.y),
            grid.obstacles,
            allowed_actions=allowed_actions,
            goal_direction=goal_direction,
        )
        return problem, RobotState(start.x, start.y, initial_direction)

    def actions(self, state: RobotState) -> list[Action]:
        dx, dy = state.direction.value
        can_advance = self.grid.is_free(state.x + dx, state.y + dy)
        return [action for action in self._actions if action.kind is not RobotActionKind.FORWARD or can_advance]

    def is_goal(self, state: RobotState) -> bool:
        return (state.x, state.y) == self.goal_position and self.goal_direction in (None, state.direction)

    def heuristic(self, state: RobotState) -> float:
        return float(abs(state.x - self.goal_position[0]) + abs(state.y - self.goal_position[1]))
