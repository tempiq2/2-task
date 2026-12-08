"""Render graph as Graphviz DOT and an optional ASCII tree."""

import json


def quoted(value):
    """Quote a node identifier for Graphviz."""
    return json.dumps(str(value), ensure_ascii=False)


def to_dot(graph):
    """Serialize all vertices and directed edges as DOT."""
    lines = ["digraph dependencies {"]
    for node in graph:
        lines.append(f"  {quoted(node)};")
    for node, neighbors in graph.items():
        for neighbor in neighbors:
            lines.append(f"  {quoted(node)} -> {quoted(neighbor)};")
    return "\n".join(lines + ["}"])


def to_ascii(graph, root):
    """Render an ASCII tree iteratively, marking cycles and repeated nodes."""
    lines = [str(root)]
    seen = {root}
    stack = [(node, "", i == len(graph[root]) - 1, frozenset({root}))
             for i, node in reversed(list(enumerate(graph[root])))]
    while stack:
        node, prefix, last, ancestors = stack.pop()
        marker = "`-- " if last else "|-- "
        cycle = node in ancestors
        repeated = node in seen
        suffix = " (cycle)" if cycle else " (seen)" if repeated else ""
        lines.append(prefix + marker + str(node) + suffix)
        if cycle or repeated:
            continue
        seen.add(node)
        next_prefix = prefix + ("    " if last else "|   ")
        neighbors = graph[node]
        for i, neighbor in reversed(list(enumerate(neighbors))):
            stack.append((neighbor, next_prefix, i == len(neighbors) - 1,
                          ancestors | {node}))
    return "\n".join(lines)
