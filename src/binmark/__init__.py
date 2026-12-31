"""binmark is a markup language for describing binary files.

It is easier to read and write than a continuous stream of hexadecimal characters:

>>> import binmark
>>> binmark.parse('.5 "hello" 0d0a  # A length, some text and a line ending')
b'\\x05hello\\r\\n'
"""

from binmark.parser import ParseError, iter_parse, parse, parse_file

__all__ = ["ParseError", "iter_parse", "parse", "parse_file"]

__version__ = "0.1.0"
