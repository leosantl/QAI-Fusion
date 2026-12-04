import itertools

import networkx as nx


class GraphDefinitionError(Exception):
    pass


def build_graph(edges: list[tuple[int, int]], num_nodes: int) -> nx.Graph:
    if num_nodes < 2:
        raise GraphDefinitionError("O grafo precisa de ao menos 2 nós.")
    graph = nx.Graph()
    graph.add_nodes_from(range(num_nodes))
    for u, v in edges:
        if not (0 <= u < num_nodes) or not (0 <= v < num_nodes):
            raise GraphDefinitionError(f"Aresta ({u}, {v}) referencia nó fora de [0, {num_nodes - 1}].")
        if u == v:
            raise GraphDefinitionError(f"Laço inválido: ({u}, {v}).")
        graph.add_edge(u, v)
    return graph


def cut_value(graph: nx.Graph, partition: list[int]) -> int:
    return sum(1 for u, v in graph.edges() if partition[u] != partition[v])


def classical_exact_maxcut(graph: nx.Graph, max_nodes: int = 20) -> dict:
    """Brute-force over all 2^n partitions. Exponential — intentionally
    capped, matching the spec's "pequena escala" (small scale) requirement.
    """
    n = graph.number_of_nodes()
    if n > max_nodes:
        raise GraphDefinitionError(
            f"Busca exaustiva é O(2^n); {n} nós excede o limite de {max_nodes} para o solver exato."
        )

    best_value = -1
    best_partition: list[int] = []
    for bits in itertools.product((0, 1), repeat=n):
        value = cut_value(graph, list(bits))
        if value > best_value:
            best_value = value
            best_partition = list(bits)

    return {"cut_value": best_value, "partition": best_partition}
