from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations

from search_lib.core import Action, Problem, State


@dataclass(frozen=True)
class HanoiState(State):
    pegs: tuple[tuple[int, ...], ...]

    @classmethod
    def initial(cls, disks: int = 3, pegs: int = 3) -> HanoiState:
        return cls((tuple(range(disks, 0, -1)),) + ((),) * (pegs - 1))


@dataclass(frozen=True)
class HanoiMove(Action):
    source: int
    target: int

    def apply(self, state: HanoiState) -> tuple[HanoiState, float] | None:
        source, target = state.pegs[self.source], state.pegs[self.target]
        if not source or (target and target[-1] < source[-1]):
            return None
        pegs = list(state.pegs)
        pegs[self.source] = source[:-1]
        pegs[self.target] = target + source[-1:]
        return HanoiState(tuple(pegs)), 1.0

    def __repr__(self) -> str:
        return f"MOVE({self.source}->{self.target})"


class HanoiProblem(Problem):
    def __init__(self, disks: int = 3, pegs: int = 3):
        self.disks = disks
        self.goal_state = HanoiState(((),) * (pegs - 1) + (tuple(range(disks, 0, -1)),))
        self._moves = [HanoiMove(source, target) for source, target in permutations(range(pegs), 2)]

    def actions(self, state: HanoiState) -> list[Action]:
        valid = []
        for move in self._moves:
            source, target = state.pegs[move.source], state.pegs[move.target]
            if source and (not target or target[-1] > source[-1]):
                valid.append(move)
        return valid

    def is_goal(self, state: HanoiState) -> bool:
        return state == self.goal_state
