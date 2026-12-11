from dataclasses import dataclass
from itertools import permutations

from search_lib.core import Action, Problem, State


@dataclass(frozen=True)
class HanoiState(State):
    pegs: tuple[tuple[int, ...], ...]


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
        tower = tuple(range(disks, 0, -1))
        empty = ((),) * (pegs - 1)
        self.initial_state = HanoiState((tower,) + empty)
        self.goal_state = HanoiState(empty + (tower,))
        self._moves = [HanoiMove(source, target) for source, target in permutations(range(pegs), 2)]

    def actions(self, state: HanoiState) -> list[Action]:
        return self._moves

    def is_goal(self, state: HanoiState) -> bool:
        return state == self.goal_state
