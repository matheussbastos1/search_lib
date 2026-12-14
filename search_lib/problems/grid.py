from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from search_lib.core import Action, Problem, State

CARDINAL_MOVES = (("U", 0, -1), ("D", 0, 1), ("L", -1, 0), ("R", 1, 0))
DIAGONAL_MOVES = (("UL", -1, -1), ("UR", 1, -1), ("DL", -1, 1), ("DR", 1, 1))


@dataclass(frozen=True)
class Grid:
    width: int
    height: int
    obstacles: frozenset[tuple[int, int]] = frozenset()

    def __post_init__(self) -> None:
        if self.width < 1 or self.height < 1:
            raise ValueError(f"dimensões do grid devem ser >= 1, recebido: {(self.width, self.height)}")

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
    cost: float = 1.0

    def apply(self, state: GridState) -> tuple[GridState, float] | None:
        x, y = state.x + self.dx, state.y + self.dy
        return (GridState(x, y), self.cost) if self.grid.is_free(x, y) else None

    def __repr__(self) -> str:
        return self.name


def _parse_map(path: str | Path) -> tuple[Grid, GridState | None, GridState]:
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
    if goal is None:
        raise ValueError("O mapa precisa ter 'G' (objetivo).")
    return Grid(max(map(len, rows)), len(rows), frozenset(obstacles)), start, goal


def load_map(path: str | Path) -> tuple[Grid, GridState, GridState]:
    grid, start, goal = _parse_map(path)
    if start is None:
        raise ValueError("O mapa precisa ter 'S' (início) e 'G' (objetivo).")
    return grid, start, goal


class GridPathfinding(Problem):
    def __init__(
        self,
        map_limits: tuple[int, int] = (10, 10),
        goal: GridState | None = None,
        obstacles: Iterable[tuple[int, int]] = (),
        allow_diagonals: bool = False,
        file: str | Path | None = None,
    ):
        if file is not None:
            self.grid, _, self.goal = _parse_map(file)
        else:
            width, height = map_limits
            self.grid = Grid(width, height, frozenset(obstacles))
            self.goal = goal or GridState(width - 1, height - 1)
        self.allow_diagonals = allow_diagonals
        specs = CARDINAL_MOVES + (DIAGONAL_MOVES if allow_diagonals else ())
        self._moves = [GridMove(name, dx, dy, self.grid, math.hypot(dx, dy)) for name, dx, dy in specs]

    @classmethod
    def open_square(cls, size: int, allow_diagonals: bool = False) -> tuple[GridPathfinding, GridState]:
        return cls((size, size), GridState(size - 1, size - 1), allow_diagonals=allow_diagonals), GridState(0, 0)

    @classmethod
    def from_file(cls, path: str | Path, allow_diagonals: bool = False) -> tuple[GridPathfinding, GridState]:
        grid, start, goal = load_map(path)
        return cls((grid.width, grid.height), goal, grid.obstacles, allow_diagonals=allow_diagonals), start

    def actions(self, state: GridState) -> list[Action]:
        return [move for move in self._moves if self.grid.is_free(state.x + move.dx, state.y + move.dy)]

    def is_goal(self, state: GridState) -> bool:
        return state == self.goal

    def heuristic(self, state: GridState) -> float:
        dx, dy = abs(state.x - self.goal.x), abs(state.y - self.goal.y)
        return math.hypot(dx, dy) if self.allow_diagonals else float(dx + dy)
