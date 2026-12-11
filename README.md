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

| Componente       | Responsabilidade                                                                        |
| ---------------- | --------------------------------------------------------------------------------------- |
| `State`          | Configuração do problema. Deve ser imutável e hashável (ex.: `dataclass(frozen=True)`). |
| `Action`         | `apply(state)` retorna `(próximo_estado, custo)` ou `None` se a ação for inválida.      |
| `Problem`        | `actions(state)`, `is_goal(state)` e, opcionalmente, `heuristic(state)`.                |
| `SearchNode`     | Estado, pai, ação, custo acumulado e profundidade; `expand()` e `get_path()`.           |
| `SearchStrategy` | Base dos algoritmos: recebe um `Problem` e implementa `search(initial_state)`.          |
| `SearchResult`   | Nó solução (ou `None`) e `SearchMetrics`.                                               |

`actions(state)` pode devolver ações candidatas: as que não se aplicam ao estado são descartadas pelo
algoritmo quando `apply` retorna `None`. O controle de estados visitados é responsabilidade da estratégia,
nunca do problema.

### Métricas

| Métrica             | Descrição                              |
| ------------------- | -------------------------------------- |
| `nodes_expanded`    | Nós retirados da fronteira.            |
| `nodes_generated`   | Nós criados (incluindo a raiz).        |
| `max_frontier_size` | Maior tamanho atingido pela fronteira. |
| `execution_time`    | Tempo de execução em segundos.         |

## Algoritmos

Todos derivam de `FrontierSearch`, que implementa o laço de busca uma única vez:

| Algoritmo                   | Fronteira | Observações                                                       |
| --------------------------- | --------- | ----------------------------------------------------------------- |
| `BFS(problem)`              | FIFO      | Árvore; ótima com custos unitários, mas revisita estados.         |
| `DFS(problem)`              | LIFO      | Árvore; não é ótima e pode não terminar com ciclos.               |
| `DLS(problem, depth_limit)` | LIFO      | DFS que não expande nós na profundidade limite.                   |
| `GraphSearch(problem, mode)`| `"bfs"` ou `"dfs"` | Descarta estados já gerados; termina em espaços finitos. |

Para criar um novo algoritmo, estenda `SearchStrategy` (ou `FrontierSearch`, ajustando `lifo`,
`depth_limit` e `skip_reached`).

## Problemas

Importe de `search_lib.problems`. Todos expõem `initial_state`.

* **`HanoiProblem(disks=3, pegs=3)`**: os discos ficam em tuplas da base para o topo e devem ir da primeira
  para a última haste. A solução ótima tem `2**n - 1` movimentos.
* **`NQueensProblem(size=8)`**: posiciona uma rainha por linha, rejeitando conflitos de coluna e diagonal.
  `N=2` e `N=3` não têm solução.
* **`RobotGridProblem(map_size, initial_state, goal_position, obstacles=(), allowed_actions=..., goal_direction=None)`**:
  robô com `x`, `y` e `Direction`; ações `L`, `R` e `F` (configuráveis). Como as ações são reversíveis,
  prefira `GraphSearch`.
* **`GridPathfinding(grid, initial_state, goal)`**: caminho com movimentos `U`, `D`, `L`, `R` em um `Grid`
  com obstáculos. Pode ser lido de arquivo com `GridPathfinding.from_file(path)` (`S` início, `G` objetivo,
  `#` obstáculo, `.` livre).

`RobotGridProblem.open_square(n)` e `GridPathfinding.open_square(n)` criam um grid `n x n` vazio, do canto
superior esquerdo ao inferior direito.

```python
from search_lib import GraphSearch
from search_lib.problems import HanoiProblem

problem = HanoiProblem(disks=3)
result = GraphSearch(problem).search(problem.initial_state)
print(result.solution_node.get_path(), result.metrics)
```

## Execução

Comandos executados a partir da raiz do projeto.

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

O segundo argumento é o tamanho da instância ou, para `maze`, o nome de um mapa em `examples/maps`.

Experimentos (CSV na saída padrão; `--plot` salva gráficos em `examples/plots`, requer `pip install .[plot]`):

```text
python -m examples.experiments
python -m examples.experiments grid-tree --plot
```
