"""Command-line arguments and validation."""

import argparse
import re
from pathlib import Path
from urllib.parse import urlparse

COORDINATES = re.compile(r"[A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+")
TEST_NAME = re.compile(r"[A-Z]+")
DEFAULT_DEPTH = 3


def non_negative(value):
    """Parse a nonnegative integer."""
    try:
        result = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected an integer") from error
    if result < 0:
        raise argparse.ArgumentTypeError("depth must not be negative")
    return result


def parser():
    """Create the command line parser."""
    result = argparse.ArgumentParser(
        description="Explore Maven dependencies using iterative DFS"
    )
    result.add_argument("--package", required=True, help="group:artifact or A")
    result.add_argument("--repository", required=True, help="Maven URL or file")
    result.add_argument("--test", action="store_true", help="use JSON graph")
    result.add_argument("--ascii", action="store_true", help="print ASCII tree")
    result.add_argument("--max-depth", type=non_negative, default=DEFAULT_DEPTH)
    result.add_argument("--version", help="optional version of root artifact")
    result.add_argument("--reverse", action="store_true", help="reverse graph")
    result.add_argument(
        "--stage", type=int, choices=range(1, 6), default=5,
        help="run a particular assignment stage (default: 5)",
    )
    return result


def validate(args, argument_parser):
    """Validate package name and repository according to the chosen mode."""
    if args.test:
        if not TEST_NAME.fullmatch(args.package):
            argument_parser.error("test package must use uppercase A-Z")
        if not Path(args.repository).is_file():
            argument_parser.error("test repository file does not exist")
        if args.version:
            argument_parser.error("--version cannot be used in test mode")
        return
    if not COORDINATES.fullmatch(args.package):
        argument_parser.error("Maven package must be groupId:artifactId")
    address = urlparse(args.repository)
    if address.scheme not in ("http", "https") or not address.netloc:
        argument_parser.error("repository must be an HTTP(S) URL")
    if args.version and not re.fullmatch(r"[A-Za-z0-9_.+-]+", args.version):
        argument_parser.error("invalid Maven version")


def read_args(argv=None):
    """Parse and validate user input."""
    argument_parser = parser()
    args = argument_parser.parse_args(argv)
    validate(args, argument_parser)
    return args
