"""Command line entry point."""

import sys

from .config import read_args
from .graph import build_graph
from .maven import MavenRepository
from .render import to_ascii, to_dot
from .repository import MavenGraphSource, TestRepository
from .reverse import ReverseSource


CONFIG_STAGE = 1
DIRECT_STAGE = 2
GRAPH_STAGE = 3
REVERSE_STAGE = 4


def source_and_root(args):
    """Create the requested source and resolve the root package."""
    if args.test:
        source = TestRepository(args.repository)
        if args.package not in source.graph:
            raise ValueError(f"test package not found: {args.package}")
        return source, args.package
    repository = MavenRepository(args.repository)
    root = repository.resolve_root(args.package, args.version)
    return MavenGraphSource(repository), root


def print_direct(source, root):
    """Show declared direct dependencies, including scope and optional flag."""
    print(f"Package: {root}")
    if isinstance(source, MavenGraphSource):
        for dep in source.repository.direct_dependencies(root):
            print(f"{dep.coordinate} [{dep.scope}] optional={dep.optional}")
        return
    for dependency in source.dependencies(root):
        print(dependency)


def print_graph(args, source, root):
    """Build the graph and output the chosen stage representation."""
    if args.reverse or args.stage == REVERSE_STAGE:
        if not args.test:
            raise ValueError("reverse lookup requires an enumerable test file")
        source = ReverseSource(source)
    graph = build_graph(source, root, args.max_depth)
    if args.stage in (GRAPH_STAGE, REVERSE_STAGE):
        for package, neighbors in graph.items():
            print(f"{package}: {', '.join(map(str, neighbors))}")
        return
    if args.ascii:
        print(to_ascii(graph, root), file=sys.stderr)
    print(to_dot(graph))


def main():
    """Execute the requested stage and report errors to the console."""
    args = read_args()
    if args.stage == CONFIG_STAGE:
        for name, value in vars(args).items():
            print(f"{name} = {value}")
        return
    try:
        source, root = source_and_root(args)
        if args.stage == DIRECT_STAGE:
            print_direct(source, root)
        else:
            print_graph(args, source, root)
    except (ValueError, OSError) as error:
        raise SystemExit(f"Error: {error}") from error


if __name__ == "__main__":
    main()
