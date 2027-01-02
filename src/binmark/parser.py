"""Convert binmark to bytes.

The language is defined by https://github.com/njh/binmark/blob/main/GRAMMAR.md
and the names used here are the same as the ones in the grammar.
"""

import io
import os
import re
import string
from collections.abc import Iterable, Iterator
from typing import TypeAlias

Source: TypeAlias = str | bytes | bytearray | Iterable[str] | Iterable[bytes]

# Escapes are the same inside and outside of a string
ESCAPE = r"""
    (?P<octal_escape>   \\ [0-7]{1,3} )
  | (?P<simple_escape>  \\ [abfnrtv?"'\\] )
"""

# What can come next, when outside of a string.
ELEMENT = re.compile(
    ESCAPE
    + r"""
  | (?P<ignored>        [\t\n\v\f\r :-]+ )
  | (?P<comment>        \# [^\n\r]* )
  | (?P<hex_bytes>      (?: [0-9A-Fa-f]{2} )+ )
  | (?P<binary_byte>    % [01]{8} (?![01]) )
  | (?P<integer>        \. -? [0-9]+ )
  | (?P<quote>          " )
    """,
    re.VERBOSE,
)

# What can come next, when inside a string.
# The string characters are all of ASCII, except for the double quote and backslash.
STRING_PART = re.compile(
    ESCAPE
    + r"""
  | (?P<string_chars>   [\x00-\x21\x23-\x5B\x5D-\x7F]+ )
  | (?P<quote>          " )
    """,
    re.VERBOSE,
)

SIMPLE_ESCAPES = {
    r"\a": b"\x07",  # Alert
    r"\b": b"\x08",  # Backspace
    r"\t": b"\x09",  # Horizontal tab
    r"\n": b"\x0a",  # Newline (line feed)
    r"\v": b"\x0b",  # Vertical tab
    r"\f": b"\x0c",  # Form feed
    r"\r": b"\x0d",  # Carriage return
    r"\"": b"\x22",  # Double quotation mark
    r"\'": b"\x27",  # Single quotation mark
    r"\?": b"\x3f",  # Question mark
    r"\\": b"\x5c",  # Backslash
}


class ParseError(ValueError):
    """Raised when the source isn't valid binmark.

    The attributes have the same names as the ones in `json.JSONDecodeError`:

    msg:    what is wrong
    lineno: the line number of the problem, starting from 1
    colno:  the position of the problem within the line, starting from 1
    """

    def __init__(self, msg: str, lineno: int, colno: int) -> None:
        super().__init__(msg, lineno, colno)
        self.msg = msg
        self.lineno = lineno
        self.colno = colno

    def __str__(self) -> str:
        return f"{self.msg} (line {self.lineno}, column {self.colno})"


def parse(source: Source) -> bytes:
    """Convert binmark to bytes.

    The source can be a string, bytes, an open file or any other iterable of lines.

    >>> parse('.192.168.1.1 "A" FF')
    b'\\xc0\\xa8\\x01\\x01A\\xff'
    """
    return b"".join(iter_parse(source))


def parse_file(path: str | os.PathLike[str]) -> bytes:
    """Convert the binmark file at the given path to bytes."""
    with open(path, "rb") as file:
        return parse(file)


def iter_parse(source: Source) -> Iterator[bytes]:
    """Convert binmark to bytes, a piece at a time.

    Only a single line is kept in memory, so it is suitable for large files.
    The size of each piece depends on how the source is written.

    >>> list(iter_parse('01 0203 "four"'))
    [b'\\x01', b'\\x02\\x03', b'four']
    """
    # Strings are the only thing that can continue on to another line.
    # While inside one, this is the line and column that it started at.
    string_start: tuple[int, int] | None = None

    for lineno, line in enumerate(_read_lines(source), start=1):
        offset = 0
        while offset < len(line):
            location = (lineno, offset + 1)
            pattern = STRING_PART if string_start else ELEMENT
            token = pattern.match(line, offset)
            if token is None:
                problem = _describe_problem(line[offset:], in_string=bool(string_start))
                raise ParseError(problem, *location)

            text = token[0]
            match token.lastgroup:
                case "hex_bytes":
                    yield bytes.fromhex(text)

                case "binary_byte":
                    yield bytes([int(text[1:], base=2)])

                case "integer":
                    sign = "-" if text.startswith(".-") else ""
                    number = sign + (text.lstrip(".-0") or "0")
                    # Check the length first, because int() has a limit on the number of digits
                    if len(number) > 4 or not -128 <= int(number) <= 255:
                        raise ParseError(f"integer out of range: {number}", *location)
                    # Negative numbers are stored as two's complement
                    yield bytes([int(number) & 0xFF])

                case "octal_escape":
                    value = int(text[1:], base=8)
                    if value > 255:
                        raise ParseError(
                            f"octal escape sequence is greater than 255: {text}", *location
                        )
                    yield bytes([value])

                case "simple_escape":
                    yield SIMPLE_ESCAPES[text]

                case "string_chars":
                    yield text.encode("ascii")

                case "quote":
                    string_start = None if string_start else location

            offset = token.end()

    if string_start:
        raise ParseError("string is missing a closing quote", *string_start)


def _read_lines(source: Source) -> Iterator[str]:
    """Split the source into lines, without changing any of the line endings."""
    if isinstance(source, str):
        source = io.StringIO(source)
    elif isinstance(source, bytes | bytearray):
        source = io.BytesIO(source)

    for line in source:
        # Comments may contain anything, so invalid UTF-8 can't be an error here
        yield line if isinstance(line, str) else line.decode("utf-8", "surrogateescape")


def _describe_problem(text: str, in_string: bool) -> str:
    """Explain why the start of the text doesn't match any of the patterns."""
    first, second = text[0], text[1:2]

    if first == "\\":
        if not second:
            return "missing character after escape"
        return f"invalid escape sequence {second!r}"

    if in_string:
        # Show the bytes, because they could be used in the source instead
        values = [f"0x{byte:02x}" for byte in first.encode("utf-8", "surrogateescape")]
        return f"non-ASCII character in string: {' '.join(values)}"

    if first == "%":
        rest = text[1:].lstrip("01")
        digits = len(text) - len(rest) - 1
        if digits > 8:
            return "binary byte has more than eight digits"
        if rest[:1].isdigit():
            return f"got non-binary digit in binary byte: {rest[0]!r}"
        return "binary byte has fewer than eight digits"

    if first == ".":
        return f"invalid integer: {'-' if second == '-' else '.'} must be followed by a digit"

    if first in string.hexdigits:
        if not second:
            return "unexpected end of input after hex digit"
        return f"got non-hex digit after hex digit: {second!r}"

    return f"unrecognised character in input: {first!r}"
