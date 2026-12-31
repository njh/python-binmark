import subprocess
import sys
from pathlib import Path

import pytest

import binmark

FIXTURES = Path(__file__).parent / "fixtures"
MQTT_PUBLISH = FIXTURES / "mqtt_publish.bm"


def run(*args: str | Path, stdin: bytes = b"") -> subprocess.CompletedProcess[bytes]:
    command = [sys.executable, "-m", "binmark", *args]
    return subprocess.run(command, input=stdin, capture_output=True, check=False)


def run_ok(*args: str | Path, stdin: bytes = b"") -> bytes:
    result = run(*args, stdin=stdin)
    assert result.stderr == b""
    assert result.returncode == 0
    return result.stdout


def test_binary_by_default() -> None:
    assert run_ok(MQTT_PUBLISH) == b"0\x11\x00\x04testhello world"


@pytest.mark.parametrize("option", ["-b", "--binary"])
def test_binary(option: str) -> None:
    assert run_ok(option, stdin=b"01 FF 0A 0D") == b"\x01\xff\n\r"


@pytest.mark.parametrize("option", ["-x", "--hex"])
def test_hex(option: str) -> None:
    assert run_ok(option, MQTT_PUBLISH) == b"301100047465737468656c6c6f20776f726c64"


@pytest.mark.parametrize("args", [[], ["-"]])
def test_standard_input(args: list[str]) -> None:
    assert run_ok(*args, stdin=b'"one\r\ntwo"') == b"one\r\ntwo"


def test_invalid_input() -> None:
    result = run("-x", FIXTURES / "integer_out_of_range.bm")

    assert result.stdout == b"00ff80"
    assert result.stderr.splitlines() == [b"Error: integer out of range: 256 (line 4, column 1)"]
    assert result.returncode == 1


@pytest.mark.parametrize("filename", ["does_not_exist.bm", FIXTURES])
def test_unreadable_file(filename: str | Path) -> None:
    result = run(filename)

    assert result.stdout == b""
    assert result.stderr.startswith(b"Error: ")
    assert len(result.stderr.splitlines()) == 1
    assert result.returncode == 1


def test_stops_quietly_when_the_output_is_closed() -> None:
    process = subprocess.Popen(
        [sys.executable, "-m", "binmark"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert process.stdout is not None
    process.stdout.close()
    process.stdout = None
    _, errors = process.communicate(b"41")

    assert errors == b""
    assert process.returncode == 1


def test_version() -> None:
    assert run_ok("--version").decode().strip() == f"binmark {binmark.__version__}"
