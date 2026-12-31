import io
from pathlib import Path

import pytest

import binmark

MQTT_PUBLISH_PATH = Path(__file__).parent / "fixtures" / "mqtt_publish.bm"
MQTT_PUBLISH = b"0\x11\x00\x04testhello world"


def test_parse_str() -> None:
    assert binmark.parse('.5 "hello" 0d0a') == b"\x05hello\r\n"


def test_parse_bytes() -> None:
    assert binmark.parse(b'.5 "hello" 0d0a') == b"\x05hello\r\n"
    assert binmark.parse(bytearray(b'.5 "hello" 0d0a')) == b"\x05hello\r\n"


def test_parse_empty() -> None:
    assert binmark.parse("") == b""
    assert binmark.parse(b"") == b""


def test_parse_open_file() -> None:
    with MQTT_PUBLISH_PATH.open() as text_file:
        assert binmark.parse(text_file) == MQTT_PUBLISH
    with MQTT_PUBLISH_PATH.open("rb") as binary_file:
        assert binmark.parse(binary_file) == MQTT_PUBLISH


def test_parse_lines() -> None:
    assert binmark.parse(["01 # one", "02 # two"]) == b"\x01\x02"


def test_parse_file() -> None:
    assert binmark.parse_file(MQTT_PUBLISH_PATH) == MQTT_PUBLISH
    assert binmark.parse_file(str(MQTT_PUBLISH_PATH)) == MQTT_PUBLISH


def test_parse_file_missing() -> None:
    with pytest.raises(FileNotFoundError):
        binmark.parse_file("does_not_exist.bm")


def test_iter_parse_only_reads_what_it_needs() -> None:
    source = io.StringIO("01 02\n03 04\nnot valid\n")
    pieces = binmark.iter_parse(source)

    assert [next(pieces), next(pieces), next(pieces)] == [b"\x01", b"\x02", b"\x03"]
    assert source.read() == "not valid\n"
