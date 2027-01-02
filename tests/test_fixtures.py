"""Run the test files that are shared with the C version.

They are copied from https://github.com/njh/binmark/tree/main/tests/fixtures

.bm     : the input file
.expect : the expected output, in hexadecimal
.error  : the start of the expected error message, only for files that aren't valid
"""

from pathlib import Path

import pytest

import binmark

FIXTURES = sorted(Path(__file__).parent.glob("fixtures/*.bm"))


@pytest.mark.parametrize("path", FIXTURES, ids=lambda path: path.stem)
def test_fixture(path: Path) -> None:
    output = b""
    error = None

    with path.open("rb") as file:
        try:
            for piece in binmark.iter_parse(file):
                output += piece
        except binmark.ParseError as e:
            error = f"Error: {e}"

    # This includes any bytes that came before an error
    assert output.hex() == path.with_suffix(".expect").read_text()

    error_path = path.with_suffix(".error")
    if error_path.exists():
        assert error is not None
        assert error.startswith(error_path.read_text().rstrip("\n"))
    else:
        assert error is None
