"""Tests for details of the language that aren't covered by the shared fixtures."""

import pytest

import binmark


# https://github.com/njh/binmark/blob/main/GRAMMAR.md#examples
@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("01:23-45 67", "01 23 45 67"),
        ("%00000010", "02"),
        ("%11110000 01", "f0 01"),
        ("%11110000FF", "f0 ff"),
        (".192.168.1.1", "c0 a8 01 01"),
        (".-1 .255", "ff ff"),
        (".10-20", "0a 20"),
        (".007", "07"),
        (".65FF", "41 ff"),
        (r'"A\012"', "41 0a"),
        (r"\04141", "21 41"),
        (r'"\128"', "0a 38"),
    ],
)
def test_grammar_example(source: str, expected: str) -> None:
    assert binmark.parse(source).hex(" ") == expected


@pytest.mark.parametrize(
    "source",
    ["0 1", "%0000001", "%1111000001", "%00000012", '01 "AB', ".256", r"\400", r"\x41"],
)
def test_grammar_example_error(source: str) -> None:
    with pytest.raises(binmark.ParseError):
        binmark.parse(source)


def test_every_hex_byte() -> None:
    for byte in range(256):
        assert binmark.parse(f"{byte:02x}") == bytes([byte])
        assert binmark.parse(f"{byte:02X}") == bytes([byte])


def test_every_binary_byte() -> None:
    for byte in range(256):
        assert binmark.parse(f"%{byte:08b}") == bytes([byte])


def test_every_integer() -> None:
    for number in range(-128, 256):
        assert binmark.parse(f".{number}") == bytes([number % 256])


def test_every_octal_escape() -> None:
    for byte in range(256):
        assert binmark.parse(f"\\{byte:o}") == bytes([byte])
        assert binmark.parse(f'"\\{byte:03o}"') == bytes([byte])


def test_every_simple_escape() -> None:
    source = r"\a\b\t\n\v\f\r\"\'\?" + r"\\"
    expected = b"\a\b\t\n\v\f\r\"'?\\"

    assert binmark.parse(source) == expected
    assert binmark.parse(f'"{source}"') == expected


def test_every_ascii_character_in_a_string() -> None:
    characters = bytes(byte for byte in range(128) if byte not in b'"\\')

    assert binmark.parse(b'"' + characters + b'"') == characters


def test_integer_with_thousands_of_digits() -> None:
    zeros = "0" * 10_000

    assert binmark.parse(f".{zeros} .{zeros}255 .-{zeros}1") == b"\x00\xff\xff"
    with pytest.raises(binmark.ParseError, match="integer out of range"):
        binmark.parse(f".1{zeros}")


def test_comment_ends_at_carriage_return() -> None:
    assert binmark.parse("01 # one\r02 # two") == b"\x01\x02"


def test_comment_does_not_end_at_other_line_separators() -> None:
    assert binmark.parse("01 # \v 02 \f 03 \x85 04 \u2028 05") == b"\x01"


def test_comment_in_other_encodings() -> None:
    for encoding in ["utf-8", "latin-1"]:
        assert binmark.parse("01 # café\n02".encode(encoding)) == b"\x01\x02"


def test_string_over_several_lines() -> None:
    assert binmark.parse('"one # 1\n\r\ntwo\r" # two') == b"one # 1\n\r\ntwo\r"


@pytest.mark.parametrize(
    "source",
    ["\u0661\u0662", "\uff11\uff12", ".\u0661", "\\\u0661", "01\u00a002", "01\u008502"],
)
def test_only_ascii_digits_and_whitespace(source: str) -> None:
    with pytest.raises(binmark.ParseError):
        binmark.parse(source)
