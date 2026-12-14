import argparse
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from search_lib import BFS, DFS, DLS, GraphSearch, Problem, SearchMetrics, SearchNode, SearchStrategy, State
from search_lib.problems import (
    Direction,
    Grid,
    GridPathfinding,
    HanoiProblem,
    HanoiState,
    NQueensProblem,
    NQueensState,
    RobotGridProblem,
)

MAPS = Path(__file__).parent / "maps"

STRATEGIES: dict[str, Callable[[Problem], SearchStrategy]] = {
    "bfs": BFS,
    "dfs": DFS,
    "graph-bfs": partial(GraphSearch, mode="bfs"),
    "graph-dfs": partial(GraphSearch, mode="dfs"),
}
ALGORITHMS = [*STRATEGIES, "dls"]


def build_strategy(name: str, problem: Problem, depth_limit: int | None = None) -> SearchStrategy:
    if name == "dls":
        if depth_limit is None:
            raise ValueError("DLS exige um limite de profundidade (--depth-limit)")
        return DLS(problem, depth_limit)
    if name not in STRATEGIES:
        raise ValueError(f"Algoritmo desconhecido: {name}")
    return STRATEGIES[name](problem)


def show_path(problem: Problem, node: SearchNode) -> None:
    print("Ações:", " ".join(map(str, node.get_path())))


def show_board(problem: NQueensProblem, node: SearchNode) -> None:
    print("Colunas por linha:", node.state.positions)
    for column in node.state.positions:
        print(" ".join("Q" if square == column else "." for square in range(problem.size)))


DIRECTION_ARROWS = {
    Direction.NORTH: "^",
    Direction.EAST: ">",
    Direction.SOUTH: "v",
    Direction.WEST: "<",
}


def render_grid(grid: Grid, marks: dict[tuple[int, int], str]) -> None:
    for y in range(grid.height):
        print("".join(marks.get((x, y), "#" if (x, y) in grid.obstacles else ".") for x in range(grid.width)))


def show_maze(problem: GridPathfinding, node: SearchNode) -> None:
    show_path(problem, node)
    marks: dict[tuple[int, int], str] = {}
    while node.parent:
        marks[(node.state.x, node.state.y)] = "*"
        node = node.parent
    marks[(node.state.x, node.state.y)] = "S"
    marks[(problem.goal.x, problem.goal.y)] = "G"
    render_grid(problem.grid, marks)


def show_robot(problem: RobotGridProblem, node: SearchNode) -> None:
    show_path(problem, node)
    trail: list[SearchNode] = []
    current: SearchNode | None = node
    while current:
        trail.append(current)
        current = current.parent
    marks = {(step.state.x, step.state.y): DIRECTION_ARROWS[step.state.direction] for step in reversed(trail)}
    root = trail[-1].state
    marks[(root.x, root.y)] = "S"
    marks[problem.goal_position] = "G"
    render_grid(problem.grid, marks)


@dataclass(frozen=True)
class Example:
    title: str
    parameter: str
    default: str
    algorithm: str
    build: Callable[[str], tuple[Problem, State]]
    show: Callable[[Problem, SearchNode], None] = show_path


EXAMPLES = {
    "hanoi": Example(
        "Torre de Hanoi",
        "Número de discos",
        "3",
        "graph-bfs",
        lambda p: (HanoiProblem(int(p)), HanoiState.initial(int(p))),
    ),
    "robot": Example(
        "Robô em grid",
        "Lado do grid",
        "5",
        "graph-bfs",
        lambda p: RobotGridProblem.open_square(int(p)),
        show_robot,
    ),
    "queens": Example(
        "N-queens",
        "Valor de N",
        "8",
        "dfs",
        lambda p: (NQueensProblem(int(p)), NQueensState()),
        show_board,
    ),
    "maze": Example(
        "Labirinto",
        "Mapa em examples/maps",
        "maze",
        "graph-bfs",
        lambda p: GridPathfinding.from_file(MAPS / f"{p}.txt"),
        show_maze,
    ),
}


def print_metrics(metrics: SearchMetrics) -> None:
    print(f"Nós expandidos: {metrics.nodes_expanded}")
    print(f"Nós gerados: {metrics.nodes_generated}")
    print(f"Fronteira máxima: {metrics.max_frontier_size}")
    print(f"Tempo: {metrics.execution_time * 1000:.3f} ms")


def run(name: str, parameter: str | None, algorithm: str | None, depth_limit: int | None) -> None:
    example = EXAMPLES[name]
    parameter = parameter or example.default
    problem, initial_state = example.build(parameter)
    strategy = build_strategy(algorithm or example.algorithm, problem, depth_limit)
    result = strategy.search(initial_state)

    print(f"\n=== {example.title} ({parameter}) ===")
    node = result.solution_node
    if node is None:
        print("Solução não encontrada.")
    else:
        example.show(problem, node)
        print(f"Custo: {node.cost} | Profundidade: {node.depth}")
    print_metrics(result.metrics)


def ask(prompt: str, default: str) -> str:
    return input(f"{prompt} [{default}]: ").strip() or default


def ask_arguments() -> argparse.Namespace | None:
    names = list(EXAMPLES)
    print("\nEscolha um problema:")
    for index, name in enumerate(names, start=1):
        print(f"  {index}. {EXAMPLES[name].title}")
    print("  0. Sair")

    choice = input("Opção: ").strip()
    if choice == "0":
        return None
    if choice not in {str(index) for index in range(1, len(names) + 1)}:
        print("Opção inválida.")
        return ask_arguments()

    name = names[int(choice) - 1]
    example = EXAMPLES[name]
    parameter = ask(example.parameter, example.default)
    algorithm = ask(f"Algoritmo ({', '.join(ALGORITHMS)})", example.algorithm)
    depth_limit = int(ask("Limite de profundidade", "10")) if algorithm == "dls" else None
    return argparse.Namespace(problem=name, parameter=parameter, algorithm=algorithm, depth_limit=depth_limit)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Executa um problema de busca")
    parser.add_argument("problem", nargs="?", choices=EXAMPLES)
    parser.add_argument("parameter", nargs="?", help="tamanho da instância ou nome do mapa")
    parser.add_argument("--algorithm", choices=ALGORITHMS)
    parser.add_argument("--depth-limit", type=int)
    args = parser.parse_args(argv)

    if args.problem is None:
        args = ask_arguments()
        if args is None:
            return 0

    try:
        run(args.problem, args.parameter, args.algorithm, args.depth_limit)
    except (ValueError, FileNotFoundError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
