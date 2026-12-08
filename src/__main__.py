"""Command line entry point."""

from .config import read_args
from .maven import MavenRepository


def main():
    """Print configuration or direct Maven dependencies."""
    args = read_args()
    if args.stage == 1:
        for name, value in vars(args).items():
            print(f"{name} = {value}")
        return
    try:
        repo = MavenRepository(args.repository)
        root = repo.resolve_root(args.package, args.version)
        print(f"Package: {root}")
        for dep in repo.direct_dependencies(root):
            print(f"{dep.coordinate} [{dep.scope}] optional={dep.optional}")
    except ValueError as error:
        raise SystemExit(f"Error: {error}") from error


if __name__ == "__main__":
    main()
