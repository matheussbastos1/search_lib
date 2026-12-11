from dataclasses import dataclass

from search_lib.core import Action, Problem, State


@dataclass(frozen=True)
class NQueensState(State):
    positions: tuple[int, ...] = ()


@dataclass(frozen=True)
class PlaceQueenAction(Action):
    column: int

    def apply(self, state: NQueensState) -> tuple[NQueensState, float] | None:
        row = len(state.positions)
        for queen_row, queen_column in enumerate(state.positions):
            if queen_column == self.column or abs(queen_column - self.column) == row - queen_row:
                return None
        return NQueensState(state.positions + (self.column,)), 1.0

    def __repr__(self) -> str:
        return f"QUEEN(col={self.column})"


class NQueensProblem(Problem):
    def __init__(self, size: int = 8):
        if size < 1:
            raise ValueError(f"size deve ser >= 1, recebido: {size}")
        self.size = size
        self._placements = [PlaceQueenAction(column) for column in range(size)]

    def actions(self, state: NQueensState) -> list[Action]:
        row = len(state.positions)
        if row >= self.size:
            return []
        return [
            action
            for action in self._placements
            if all(
                col != action.column and abs(col - action.column) != row - prev_row
                for prev_row, col in enumerate(state.positions)
            )
        ]

    def is_goal(self, state: NQueensState) -> bool:
        return len(state.positions) == self.size
