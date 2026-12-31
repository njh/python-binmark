"""The binmark command line tool."""

import argparse
import sys
from typing import BinaryIO

from binmark import ParseError, __version__, iter_parse

STDIN = 0
STDOUT = 1


def main(argv: list[str] | None = None) -> str | int:
    """Run the command line tool, returning a value for sys.exit()."""
    args = parse_args(argv)

    try:
        # Using a new file for standard output means that everything is written by
        # the end of this block, so problems with it are caught here too.
        with open(STDOUT, "wb", closefd=False) as output, open_source(args.file) as source:
            pieces = iter_parse(source)
            if args.hex:
                pieces = (piece.hex().encode() for piece in pieces)
            output.writelines(pieces)
    except BrokenPipeError:
        # Stop quietly if the output is no longer wanted, for example by `head`
        return 1
    except KeyboardInterrupt:
        return 130
    except (ParseError, OSError) as error:
        return f"Error: {error}"

    return 0


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="binmark",
        description="Convert binmark to binary.",
    )
    parser.add_argument(
        "file",
        nargs="?",
        default="-",
        help="the binmark file to convert (default: standard input)",
    )
    parser.add_argument("-V", "--version", action="version", version=f"binmark {__version__}")

    formats = parser.add_mutually_exclusive_group()
    formats.add_argument(
        "-b", "--binary", action="store_true", help="binary output format (default)"
    )
    formats.add_argument("-x", "--hex", action="store_true", help="hexadecimal text stream")

    return parser.parse_args(argv)


def open_source(filename: str) -> BinaryIO:
    if filename == "-":
        return open(STDIN, "rb", closefd=False)
    return open(filename, "rb")


if __name__ == "__main__":
    sys.exit(main())
