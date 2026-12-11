import argparse
from collections.abc import Callable
from functools import partial
from pathlib import Path

from search_lib import BFS, DFS, DLS, GraphSearch, Problem, SearchMetrics, SearchStrategy, State
from search_lib.problems import (
    GridPathfinding,
    HanoiProblem,
    HanoiState,
    NQueensProblem,
    NQueensState,
    RobotGridProblem,
)

PLOTS = Path(__file__).parent / "plots"

Strategies = dict[str, Callable[[Problem], SearchStrategy]]


def corner_to_corner_dls(problem: GridPathfinding) -> DLS:
    return DLS(problem, problem.grid.width + problem.grid.height - 2)


EXPERIMENTS: dict[str, tuple[range, Callable[[int], tuple[Problem, State]], Strategies]] = {
    "hanoi": (range(1, 7), lambda n: (HanoiProblem(n), HanoiState.initial(n)), {"graph-bfs": GraphSearch}),
    "queens": (range(1, 11), lambda n: (NQueensProblem(n), NQueensState()), {"dfs": DFS}),
    "robot": (range(2, 8), RobotGridProblem.open_square, {"graph-bfs": GraphSearch}),
    "grid-tree": (range(4, 8), GridPathfinding.open_square, {"bfs": BFS, "dls": corner_to_corner_dls}),
    "grid-graph": (
        range(5, 9),
        GridPathfinding.open_square,
        {"graph-bfs": GraphSearch, "graph-dfs": partial(GraphSearch, mode="dfs")},
    ),
}


def run(name: str) -> dict[str, list[SearchMetrics]]:
    sizes, build, strategies = EXPERIMENTS[name]
    results = {algorithm: [] for algorithm in strategies}
    for size in sizes:
        problem, initial_state = build(size)
        for algorithm, strategy in strategies.items():
            result = strategy(problem).search(initial_state)
            depth = result.solution_node.depth if result.solution_node else ""
            metrics = result.metrics
            print(f"{name},{size},{algorithm},{depth},{metrics.nodes_expanded},{metrics.execution_time:.8f}")
            results[algorithm].append(metrics)
    return results


def plot(name: str, results: dict[str, list[SearchMetrics]]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sizes = list(EXPERIMENTS[name][0])
    PLOTS.mkdir(exist_ok=True)
    for metric, label in (("nodes_expanded", "Nós expandidos"), ("execution_time", "Tempo de execução (s)")):
        plt.figure()
        for algorithm, series in results.items():
            plt.plot(sizes, [getattr(metrics, metric) for metrics in series], marker="o", label=algorithm)
        plt.xlabel("Tamanho da instância")
        plt.ylabel(label)
        plt.title(f"{name}: {label}")
        plt.xticks(sizes)
        plt.legend()
        plt.tight_layout()
        plt.savefig(PLOTS / f"{name}_{metric}.png")
        plt.close()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Mede algoritmos de busca em instâncias crescentes")
    parser.add_argument("experiment", nargs="?", choices=EXPERIMENTS, help="padrão: todos")
    parser.add_argument("--plot", action="store_true", help=f"salva gráficos em {PLOTS}")
    args = parser.parse_args(argv)

    print("experimento,tamanho,algoritmo,profundidade,nos_expandidos,tempo_s")
    for name in [args.experiment] if args.experiment else EXPERIMENTS:
        results = run(name)
        if args.plot:
            plot(name, results)


if __name__ == "__main__":
    main()
