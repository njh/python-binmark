python-binmark
==============

[![CI](https://github.com/njh/python-binmark/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/njh/python-binmark/actions/workflows/ci.yml)

_binmark_ is a markup language for describing binary files, that is easier to
read and write than a continuous stream of hexadecimal characters.

This implementation is a pure Python library and command line tool.
It requires Python 3.10 or later and has no other dependencies.


The following characters are supported:

| Character     | Description                                                    |
|---------------|----------------------------------------------------------------|
| 0-9 and a-f   | A byte as hexadecimal. Must be two characters long.            |
| %nnnnnnnn     | A byte as binary, for flags and bitmaps. Must be eight digits. |
| Whitespace    | Ignored                                                        |
| Colon or Dash | Ignored - useful for improving readability                     |
| .nnn          | A 8-bit decimal integer (-128 to 255)                          |
| ""            | A string of ASCII characters                                   |
| #             | The start of a comment - the rest of the line is ignored       |
| \             | Escape sequences (\0 \a \b \f \n \r \t \v and octal like \043) |

This is only a summary. See [GRAMMAR.md](https://github.com/njh/binmark/blob/main/GRAMMAR.md)
for the authoritative definition of the language.


Installation
------------

    pip install binmark


Example
-------

A triple-quoted string is a good way to describe some binary data in the middle of your Python code:

```python
import binmark

packet = binmark.parse(r"""
    30             # Packet Type 3: Publish
    .17            # Remaining length (17 bytes)
    0004           # Topic name length
    "test"         # Topic name
    "hello world"  # Payload
""")

print(packet)  # b'0\x11\x00\x04testhello world'
```

The `r` before the quotes stops Python from processing the backslashes, so that escape
sequences like `\n` and `\043` are left for _binmark_ to deal with.


Library
-------

### Parsing

`binmark.parse()` converts _binmark_ to `bytes`:

```python
binmark.parse('.5 "hello" 0d0a')  # b'\x05hello\r\n'
```

As well as a `str`, it accepts `bytes`, an open file or any other iterable of lines.

`binmark.parse_file()` does the same for a filename or `Path`:

```python
binmark.parse_file("tests/fixtures/mqtt_publish.bm")  # b'0\x11\x00\x04testhello world'
```

To convert the result to something else, use the features that Python already has:

```python
binmark.parse('.10 "AB"').hex(" ")                # '0a 41 42'
list(binmark.parse(".192.168.1.1"))               # [192, 168, 1, 1]
struct.unpack(">HH", binmark.parse("0035 cd7b"))  # (53, 52603)
```

### Streaming

`binmark.iter_parse()` yields the output in pieces and only keeps a single line in memory,
so it can be used with large files:

```python
with open("large.bm", "rb") as file:
    for piece in binmark.iter_parse(file):
        socket.sendall(piece)
```

### Errors

`binmark.ParseError` is raised if something isn't valid. The message explains what is wrong and where:

```python
try:
    binmark.parse("01 02 .256")
except binmark.ParseError as error:
    print(error)         # integer out of range: 256 (line 1, column 7)
    print(error.msg)     # integer out of range: 256
    print(error.lineno)  # 1
    print(error.colno)   # 7
```

It is a type of `ValueError`, with the same attribute names as Python's `json.JSONDecodeError`.

### In tests

_binmark_ was created for writing test cases. This is an example using [pytest](https://pytest.org/):

```python
def test_publish_packet():
    packet = mqtt.PublishPacket(topic="test", payload="hello world")

    assert bytes(packet) == binmark.parse_file("tests/fixtures/mqtt_publish.bm")
```


Command Line Tool
-----------------

The default is to output as a binary stream - visualised here using the hexdump command:

    $ binmark tests/fixtures/mqtt_publish.bm | hexdump -C
    00000000  30 11 00 04 74 65 73 74  68 65 6c 6c 6f 20 77 6f  |0...testhello wo|
    00000010  72 6c 64                                          |rld|
    00000013

It is also possible to output as a stream of hexadecimal text:

    $ binmark -x tests/fixtures/mqtt_publish.bm
    301100047465737468656c6c6f20776f726c64

If no filename is given, it reads from standard input:

    $ echo '"Hello" .33' | binmark -x
    48656c6c6f21


More examples
-------------

Some examples of real-world file formats and network packets:

* [GIF image](https://github.com/njh/python-binmark/blob/main/tests/fixtures/3x5_gif_image.bm) - a tiny black and white image, with every field explained
* [PGM image](https://github.com/njh/python-binmark/blob/main/tests/fixtures/pgm_feep.bm) - a greyscale image, laid out so that you can see the picture in the hexadecimal
* [PBM image](https://github.com/njh/python-binmark/blob/main/tests/fixtures/pbm_smiley.bm) - a black and white image, laid out so that you can see the picture in the binary
* [MIDI file](https://github.com/njh/python-binmark/blob/main/tests/fixtures/midi_twinkle.bm) - the first line of "Twinkle, Twinkle, Little Star", with the notes laid out as a table
* [DNS response](https://github.com/njh/python-binmark/blob/main/tests/fixtures/ipv4_dns_packet.bm) - an Ethernet frame containing the IPv4 address of google.com
* [MQTT connect packet](https://github.com/njh/python-binmark/blob/main/tests/fixtures/mqtt_connect.bm) - as sent by the `mosquitto_pub` command


But why?
--------

I created _binmark_ after my test cases, when writing test cases for my Arduino IPv6 Library,
EtherSia, started resulting in long strings of hexadecimal characters in my code. I
decided that these would be better in separate external files and realised that I had the
freedom to decide on the file format, to make them easier to read and write.

A long stream of hexadecimal is difficult to both read and write - particularly picking
out the different fields and sections. By adding some whitespace, punctuation and
comments, it is much easier.

Possible uses:

* Describing expected data for automated tests
* Creating new file formats before tools to generate them exist
* Documenting a data structure in a human readable way
* Alternative to a using a hex editor


Other Languages
---------------

* C/C++: https://github.com/njh/binmark
* JavaScript: https://github.com/njh/binmark-js
* Ruby: https://github.com/njh/ruby-binmark


Development
-----------

To create a virtual environment and install the development dependencies (using pip 25.1 or later):

    python3 -m venv .venv
    source .venv/bin/activate
    pip install --group dev --editable .

Then to run the tests, the linter and the type checker:

    pytest
    ruff check
    ruff format
    mypy

The files in `tests/fixtures` are copied from the
[C version](https://github.com/njh/binmark/tree/main/tests/fixtures), to check that both behave the same.


License
-------

`binmark` is licensed under the terms of the MIT license.
See the file [LICENSE](https://github.com/njh/python-binmark/blob/main/LICENSE.md) for details.


Contact
-------

* Author:    Nicholas J Humfrey
