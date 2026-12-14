import argparse
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from itertools import groupby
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
    RobotActionKind,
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
DIRECTION_NAMES = {
    Direction.NORTH: "Norte",
    Direction.EAST: "Leste",
    Direction.SOUTH: "Sul",
    Direction.WEST: "Oeste",
}
MOVE_ARROWS = {"U": "^", "D": "v", "L": "<", "R": ">", "UL": "\\", "UR": "/", "DL": "/", "DR": "\\"}
MOVE_NAMES = {
    "U": "Cima (U)",
    "D": "Baixo (D)",
    "L": "Esquerda (L)",
    "R": "Direita (R)",
    "UL": "Cima-Esquerda (UL)",
    "UR": "Cima-Direita (UR)",
    "DL": "Baixo-Esquerda (DL)",
    "DR": "Baixo-Direita (DR)",
}
ROBOT_ACTION_NAMES = {
    RobotActionKind.FORWARD: "F (Avançar)",
    RobotActionKind.TURN_LEFT: "L (Girar esquerda)",
    RobotActionKind.TURN_RIGHT: "R (Girar direita)",
}


def _node_trail(node: SearchNode) -> list[SearchNode]:
    trail = []
    while node:
        trail.append(node)
        node = node.parent
    return trail[::-1]


def render_grid(grid: Grid, marks: dict[tuple[int, int], str], legend: str) -> None:
    col_width = len(str(max(grid.width - 1, 0)))
    row_width = len(str(max(grid.height - 1, 0)))
    header = " " * (row_width + 1) + " ".join(f"{x:>{col_width}}" for x in range(grid.width))
    print(header)
    for y in range(grid.height):
        cells = [
            f"{marks.get((x, y), '#' if (x, y) in grid.obstacles else '.'):>{col_width}}"
            for x in range(grid.width)
        ]
        print(f"{y:>{row_width}} " + " ".join(cells))
    print(f"Legenda: {legend}")


def show_maze(problem: GridPathfinding, node: SearchNode) -> None:
    trail = _node_trail(node)
    marks = {
        (step.state.x, step.state.y): MOVE_ARROWS.get(next_step.action.name, "*")
        for step, next_step in zip(trail, trail[1:])
    }
    marks[(trail[0].state.x, trail[0].state.y)] = "S"
    marks[(problem.goal.x, problem.goal.y)] = "G"
    render_grid(
        problem.grid,
        marks,
        "S = início | G = objetivo | # = parede | . = livre | ^ > v < = direção do movimento",
    )
    show_path(problem, node)
    grouped = [f"{sum(1 for _ in group)}x {MOVE_NAMES.get(name, name)}" for name, group in groupby(map(str, node.get_path()))]
    print("Resumo:", " -> ".join(grouped))


def show_robot(problem: RobotGridProblem, node: SearchNode) -> None:
    trail = _node_trail(node)
    marks = {(step.state.x, step.state.y): DIRECTION_ARROWS[step.state.direction] for step in trail}
    marks[(trail[0].state.x, trail[0].state.y)] = "S"
    marks[problem.goal_position] = "G"
    render_grid(
        problem.grid,
        marks,
        "S = início | G = objetivo | # = parede | . = livre | ^ > v < = direção de saída",
    )
    show_path(problem, node)
    print("Passo a passo:")
    transitions = list(zip(trail, trail[1:]))
    for index, (kind, group) in enumerate(groupby(transitions, key=lambda pair: pair[1].action.kind), start=1):
        steps = list(group)
        start = steps[0][0].state
        end = steps[-1][1].state
        label = f"{len(steps)}x {ROBOT_ACTION_NAMES[kind]}"
        if kind is RobotActionKind.FORWARD:
            detail = f"({start.x}, {start.y}) -> ({end.x}, {end.y}) [{DIRECTION_NAMES[end.direction]}]"
        else:
            detail = f"({start.x}, {start.y}) {DIRECTION_NAMES[start.direction]} -> {DIRECTION_NAMES[end.direction]}"
        print(f"  {index}. {label:<24} : {detail}")


def build_robot(parameter: str) -> tuple[RobotGridProblem, State]:
    if parameter.isdigit():
        return RobotGridProblem.open_square(int(parameter))
    return RobotGridProblem.from_file(MAPS / f"{parameter}.txt")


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
        "Mapa em examples/maps ou lado do grid",
        "maze",
        "graph-bfs",
        build_robot,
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
