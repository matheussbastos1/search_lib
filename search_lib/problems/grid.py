from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from search_lib.core import Action, Problem, State


@dataclass(frozen=True)
class Grid:
    width: int
    height: int
    obstacles: frozenset[tuple[int, int]] = frozenset()

    def is_free(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height and (x, y) not in self.obstacles


@dataclass(frozen=True)
class GridState(State):
    x: int
    y: int


@dataclass(frozen=True)
class GridMove(Action):
    name: str
    dx: int
    dy: int
    grid: Grid

    def apply(self, state: GridState) -> tuple[GridState, float] | None:
        x, y = state.x + self.dx, state.y + self.dy
        return (GridState(x, y), 1.0) if self.grid.is_free(x, y) else None

    def __repr__(self) -> str:
        return self.name


class GridPathfinding(Problem):
    def __init__(self, grid: Grid, initial_state: GridState, goal: GridState):
        self.grid = grid
        self.initial_state = initial_state
        self.goal = goal
        self._moves = [
            GridMove("U", 0, -1, grid),
            GridMove("D", 0, 1, grid),
            GridMove("L", -1, 0, grid),
            GridMove("R", 1, 0, grid),
        ]

    @classmethod
    def open_square(cls, size: int) -> GridPathfinding:
        return cls(Grid(size, size), GridState(0, 0), GridState(size - 1, size - 1))

    @classmethod
    def from_file(cls, path: str | Path) -> GridPathfinding:
        rows = [line for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
        obstacles, start, goal = set(), None, None
        for y, row in enumerate(rows):
            for x, char in enumerate(row):
                if char == "#":
                    obstacles.add((x, y))
                elif char == "S":
                    start = GridState(x, y)
                elif char == "G":
                    goal = GridState(x, y)
        if start is None or goal is None:
            raise ValueError("O mapa precisa ter 'S' (início) e 'G' (objetivo).")
        return cls(Grid(max(map(len, rows)), len(rows), frozenset(obstacles)), start, goal)

    def actions(self, state: GridState) -> list[Action]:
        return self._moves

    def is_goal(self, state: GridState) -> bool:
        return state == self.goal

    def heuristic(self, state: GridState) -> float:
        return abs(state.x - self.goal.x) + abs(state.y - self.goal.y)
