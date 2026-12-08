"""Iterative, depth-limited DFS graph construction."""


def build_graph(source, root, max_depth):
    """Traverse from root, revisiting nodes reached at a shorter depth."""
    graph = {root: []}
    best_depth = {}
    stack = [(root, 0)]
    while stack:
        package, depth = stack.pop()
        previous = best_depth.get(package)
        if previous is not None and previous <= depth:
            continue
        best_depth[package] = depth
        graph.setdefault(package, [])
        if depth >= max_depth:
            continue
        dependencies = source.dependencies(package)
        for dependency in dependencies:
            graph.setdefault(dependency, [])
            if dependency not in graph[package]:
                graph[package].append(dependency)
        stack.extend((dep, depth + 1) for dep in reversed(dependencies))
    return graph
