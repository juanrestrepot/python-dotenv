import codecs

from dotenv.parser import _double_quote_escapes, decode_escapes


def test_decode_escapes_no_escapes():
    """A string without any escape sequences is returned unchanged."""
    string = "hello world"
    assert decode_escapes(_double_quote_escapes, string) == "hello world"


def test_decode_escapes_newline():
    r"""A backslash-n escape sequence is decoded to a real newline."""
    string = "hello\\nworld"
    assert decode_escapes(_double_quote_escapes, string) == "hello\nworld"


def test_decode_escapes_escaped_backslash():
    r"""A doubled backslash (\\) is decoded to a single backslash."""
    string = "hello\\\\world"
    assert decode_escapes(_double_quote_escapes, string) == "hello\\world"


def test_decode_escapes_leaves_unknown_sequences():
    r"""A backslash sequence NOT recognized by the pattern stays literal.

    The pattern ``_double_quote_escapes`` only recognizes ``\\ \' \" a b f n r t v``
    after a backslash.  Any other character (e.g. ``x``) is left as-is because the
    regex never matches it and therefore ``re.sub`` performs no substitution.
    """
    string = "hello\\xworld"
    assert decode_escapes(_double_quote_escapes, string) == "hello\\xworld"


def test_decode_escapes_empty_string():
    """An empty string is returned unchanged."""
    assert decode_escapes(_double_quote_escapes, "") == ""


def test_decode_escapes_multiple_known_escapes():
    r"""Multiple recognized escape sequences are all decoded."""
    string = "\\n\\t\\\\"
    assert decode_escapes(_double_quote_escapes, string) == "\n\t\\"


def test_decode_escapes_mixed_known_and_unknown():
    r"""Known escapes are decoded while unknown sequences remain literal."""
    string = "\\n\\x\\t"
    assert decode_escapes(_double_quote_escapes, string) == "\n\\x\t"


def test_decode_escapes_uses_pattern_consistently():
    r"""The pattern passed in determines which sequences get decoded.

    Using a custom pattern that only matches ``\\n`` demonstrates that
    ``decode_escapes`` relies entirely on the supplied regex.
    """
    import re

    custom = re.compile(r"\\n")
    string = "\\n\\t"
    assert decode_escapes(custom, string) == "\n\\t"


def test_decode_escapes_unicode_escape_decoding():
    r"""Verify that the actual unicode-escape codec is applied to matches."""
    string = "\\n"
    expected = codecs.decode("\\n", "unicode-escape")
    assert decode_escapes(_double_quote_escapes, string) == expected
