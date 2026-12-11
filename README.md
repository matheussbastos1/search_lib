# search_lib

Biblioteca para implementação e experimentação de algoritmos de busca em espaços de estados.

## Equipe

* **Erik Vinicius**
* **Kélven Alves**
* **João Pedro Araújo**
* **Matheus Bastos**

## Objetivo

Modelar e validar problemas clássicos de Inteligência Artificial (Torre de Hanoi, N-Queens, Robô em Grid e
Labirinto) reutilizando as abstrações da biblioteca, sem duplicar a lógica dos algoritmos de busca.

## Estrutura

```text
search_lib/
├── core.py          State, Action, Problem, SearchNode, SearchStrategy, SearchMetrics, SearchResult
├── algorithms.py    BFS, DFS, DLS, GraphSearch
└── problems/        hanoi, n_queens, robot_grid, grid
examples/
├── run.py           launcher (CLI e menu interativo)
├── experiments.py   métricas em CSV e gráficos opcionais
└── maps/            labirintos em texto
tests/
```

## Núcleo

| Componente       | Responsabilidade                                                                             |
| ---------------- | -------------------------------------------------------------------------------------------- |
| `State`          | Configuração do problema. Deve ser imutável e hashável (ex.: `dataclass(frozen=True)`).      |
| `Action`         | `apply(state)` retorna `(próximo_estado, custo)` ou `None` se a ação não se aplicar.         |
| `Problem`        | `actions(state)`, `is_goal(state)`, `heuristic(state)` e `random_walk(state, steps, ...)`.   |
| `SearchNode`     | Estado, pai, ação, custo acumulado e profundidade; `expand()` e `get_path()`.                |
| `SearchStrategy` | Base dos algoritmos: recebe um `Problem` e implementa `search(initial_state)`.               |
| `SearchResult`   | Nó solução (ou `None`) e `SearchMetrics`.                                                    |

`Problem` representa apenas o espaço de estados e as regras — ele **não armazena o estado inicial**, que é
passado diretamente para `strategy.search(initial_state)`. O método `actions(state)` retorna apenas as ações
aplicáveis ao estado, e o controle de estados visitados fica sempre na estratégia.

### Métricas

| Métrica             | Descrição                              |
| ------------------- | -------------------------------------- |
| `nodes_expanded`    | Nós retirados da fronteira.            |
| `nodes_generated`   | Nós criados (incluindo a raiz).        |
| `max_frontier_size` | Maior tamanho atingido pela fronteira. |
| `execution_time`    | Tempo de execução em segundos.         |

## Algoritmos

Todos derivam de `FrontierSearch`, que implementa o laço de busca uma única vez:

| Algoritmo                    | Fronteira          | Observações                                              |
| ---------------------------- | ------------------ | -------------------------------------------------------- |
| `BFS(problem)`               | FIFO               | Árvore; ótima com custos unitários, mas revisita estados.|
| `DFS(problem)`               | LIFO               | Árvore; não é ótima e pode não terminar com ciclos.      |
| `DLS(problem, depth_limit)`  | LIFO               | DFS que não expande nós na profundidade limite.          |
| `GraphSearch(problem, mode)` | `"bfs"` ou `"dfs"` | Descarta estados já gerados; termina em espaços finitos. |

## Problemas

Importe de `search_lib.problems`.

* **`HanoiProblem(disks=3, pegs=3)`**: discos em tuplas da base ao topo; estado inicial criado via
  `HanoiState.initial(disks, pegs)`. A solução ótima tem `2**n - 1` movimentos.
* **`NQueensProblem(size=8)`**: posiciona uma rainha por linha a partir de `NQueensState()`, rejeitando
  conflitos de coluna e diagonal. `N=2` e `N=3` não têm solução.
* **`RobotGridProblem(map_size, goal_position, obstacles=(), allowed_actions=..., goal_direction=None)`**:
  robô com `x`, `y` e `Direction`; ações `L`, `R` e `F` (configuráveis). Como as ações são reversíveis,
  prefira `GraphSearch`.
* **`GridPathfinding(map_limits=(10, 10), goal=None, obstacles=(), allow_diagonals=False, file=None)`**:
  caminho em um `Grid` com movimentos ortogonais e diagonais opcionais (custo $\sqrt{2}$). `from_file(path)`
  e `open_square(n)` retornam o par `(problem, initial_state)`.

```python
from search_lib import GraphSearch
from search_lib.problems import HanoiProblem, HanoiState

problem = HanoiProblem(disks=3)
result = GraphSearch(problem).search(HanoiState.initial(disks=3))
print(result.solution_node.get_path(), result.metrics)
```

## Execução

Comandos executados a partir da raiz do projeto:

```text
python -m unittest discover -s tests -v
```

Launcher (sem argumentos abre um menu interativo):

```text
python run.py
python run.py hanoi 4 --algorithm graph-bfs
python run.py robot 6
python run.py queens 8 --algorithm dls --depth-limit 8
python run.py maze small --algorithm bfs
```

Experimentos (CSV na saída padrão; `--plot` salva gráficos em `examples/plots`, requer `pip install .[plot]`):

```text
python -m examples.experiments
python -m examples.experiments grid-tree --plot
```
