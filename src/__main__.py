"""Command line entry point."""

from .config import read_args


def main():
    """Print the prototype configuration."""
    args = read_args()
    for name, value in vars(args).items():
        print(f"{name} = {value}")


if __name__ == "__main__":
    main()
