import pickle

import pytest

import binmark


def parse_error(source: str | bytes) -> binmark.ParseError:
    with pytest.raises(binmark.ParseError) as caught:
        binmark.parse(source)
    return caught.value


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("01 02 0Z", "got non-hex digit after hex digit: 'Z' (line 1, column 7)"),
        ("0\n1", "got non-hex digit after hex digit: '\\n' (line 1, column 1)"),
        ("ff f", "unexpected end of input after hex digit (line 1, column 4)"),
        ("01 G", "unrecognised character in input: 'G' (line 1, column 4)"),
        ("01 é", "unrecognised character in input: 'é' (line 1, column 4)"),
        ("01\n  \0", "unrecognised character in input: '\\x00' (line 2, column 3)"),
        (".", "invalid integer: . must be followed by a digit (line 1, column 1)"),
        ("01 .Z", "invalid integer: . must be followed by a digit (line 1, column 4)"),
        ("01 .-Z", "invalid integer: - must be followed by a digit (line 1, column 4)"),
        (".256", "integer out of range: 256 (line 1, column 1)"),
        (".-129", "integer out of range: -129 (line 1, column 1)"),
        (r"\D", "invalid escape sequence 'D' (line 1, column 1)"),
        (r'"abc\D"', "invalid escape sequence 'D' (line 1, column 5)"),
        ("01 \\", "missing character after escape (line 1, column 4)"),
        (r"\400", r"octal escape sequence is greater than 255: \400 (line 1, column 1)"),
        ('"café"', "non-ASCII character in string: 0xc3 0xa9 (line 1, column 5)"),
        (b'"caf\xe9"', "non-ASCII character in string: 0xe9 (line 1, column 5)"),
    ],
)
def test_message(source: str | bytes, message: str) -> None:
    assert str(parse_error(source)) == message


def test_attributes() -> None:
    error = parse_error("01\n02\n  .256")

    assert error.msg == "integer out of range: 256"
    assert error.lineno == 3
    assert error.colno == 3


def test_position_after_a_string_over_several_lines() -> None:
    error = parse_error('"one\ntwo" G')

    assert (error.lineno, error.colno) == (2, 6)


def test_unterminated_string_is_reported_where_it_starts() -> None:
    error = parse_error('01\n02 "AB\n03\n')

    assert str(error) == "string is missing a closing quote (line 2, column 4)"


def test_is_a_value_error() -> None:
    assert issubclass(binmark.ParseError, ValueError)


def test_can_be_pickled() -> None:
    error = parse_error("01 G")

    assert str(pickle.loads(pickle.dumps(error))) == str(error)
