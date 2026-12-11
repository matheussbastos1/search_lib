from __future__ import annotations

import random
from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass


class State(ABC):
    pass


class Action(ABC):
    @abstractmethod
    def apply(self, state: State) -> tuple[State, float] | None: ...


class Problem(ABC):
    @abstractmethod
    def actions(self, state: State) -> list[Action]: ...

    @abstractmethod
    def is_goal(self, state: State) -> bool: ...

    def heuristic(self, state: State) -> float:
        return 0.0

    def random_walk(
        self,
        initial_state: State,
        steps: int,
        avoid_repeats: bool = False,
        rng: random.Random | None = None,
    ) -> State:
        chooser = rng or random
        current = initial_state
        visited = {current}
        for _ in range(steps):
            neighbors = [
                outcome[0]
                for action in self.actions(current)
                if (outcome := action.apply(current)) is not None
            ]
            if not neighbors:
                break
            candidates = [state for state in neighbors if state not in visited] if avoid_repeats else neighbors
            current = chooser.choice(candidates or neighbors)
            visited.add(current)
        return current


class SearchNode:
    def __init__(
        self,
        state: State,
        parent: SearchNode | None = None,
        action: Action | None = None,
        cost: float = 0.0,
    ):
        self.state = state
        self.parent = parent
        self.action = action
        self.cost = cost
        self.depth = parent.depth + 1 if parent else 0

    def expand(self, problem: Problem) -> Iterator[SearchNode]:
        for action in problem.actions(self.state):
            if outcome := action.apply(self.state):
                next_state, step_cost = outcome
                yield SearchNode(next_state, self, action, self.cost + step_cost)

    def get_path(self) -> list[Action]:
        path = []
        node = self
        while node.parent:
            path.append(node.action)
            node = node.parent
        return path[::-1]


@dataclass
class SearchMetrics:
    nodes_expanded: int = 0
    nodes_generated: int = 0
    max_frontier_size: int = 0
    execution_time: float = 0.0


@dataclass
class SearchResult:
    solution_node: SearchNode | None
    metrics: SearchMetrics


class SearchStrategy(ABC):
    def __init__(self, problem: Problem):
        self.problem = problem

    @abstractmethod
    def search(self, initial_state: State) -> SearchResult: ...
