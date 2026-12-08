"""Command line entry point."""

from .config import read_args
from .graph import build_graph
from .maven import MavenRepository
from .repository import MavenGraphSource, TestRepository
from .reverse import ReverseSource


def source_and_root(args):
    """Create the appropriate data source and root identifier."""
    if args.test:
        return TestRepository(args.repository), args.package
    repository = MavenRepository(args.repository)
    root = repository.resolve_root(args.package, args.version)
    return MavenGraphSource(repository), root


def main():
    """Run configuration, direct dependency, or graph stage."""
    args = read_args()
    if args.stage == 1:
        for name, value in vars(args).items():
            print(f"{name} = {value}")
        return
    try:
        source, root = source_and_root(args)
        if args.stage == 2:
            print(f"Package: {root}")
            for dependency in source.dependencies(root):
                print(dependency)
            return
        if args.reverse or args.stage == 4:
            if not args.test:
                raise ValueError("reverse lookup requires a test repository")
            source = ReverseSource(source)
        graph = build_graph(source, root, args.max_depth)
        for package, dependencies in graph.items():
            print(f"{package}: {', '.join(map(str, dependencies))}")
    except ValueError as error:
        raise SystemExit(f"Error: {error}") from error


if __name__ == "__main__":
    main()
