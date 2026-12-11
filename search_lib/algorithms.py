import time
from collections import deque

from search_lib.core import Problem, SearchMetrics, SearchNode, SearchResult, SearchStrategy, State


class FrontierSearch(SearchStrategy):
    lifo = False
    depth_limit = float("inf")
    skip_reached = False

    def search(self, initial_state: State) -> SearchResult:
        started = time.perf_counter()
        metrics = SearchMetrics(nodes_generated=1, max_frontier_size=1)
        solution = self._explore(initial_state, metrics)
        metrics.execution_time = time.perf_counter() - started
        return SearchResult(solution, metrics)

    def _explore(self, initial_state: State, metrics: SearchMetrics) -> SearchNode | None:
        frontier = deque([SearchNode(initial_state)])
        reached = {initial_state}
        while frontier:
            node = frontier.pop() if self.lifo else frontier.popleft()
            metrics.nodes_expanded += 1
            if self.problem.is_goal(node.state):
                return node
            if node.depth >= self.depth_limit:
                continue
            for child in node.expand(self.problem):
                if self.skip_reached:
                    if child.state in reached:
                        continue
                    reached.add(child.state)
                frontier.append(child)
                metrics.nodes_generated += 1
                metrics.max_frontier_size = max(metrics.max_frontier_size, len(frontier))
        return None


class BFS(FrontierSearch):
    pass


class DFS(FrontierSearch):
    lifo = True


class DLS(DFS):
    def __init__(self, problem: Problem, depth_limit: int):
        super().__init__(problem)
        self.depth_limit = depth_limit


class GraphSearch(FrontierSearch):
    skip_reached = True

    def __init__(self, problem: Problem, mode: str = "bfs"):
        if mode not in ("bfs", "dfs"):
            raise ValueError(f"mode deve ser 'bfs' ou 'dfs', recebido: {mode!r}")
        super().__init__(problem)
        self.lifo = mode == "dfs"
