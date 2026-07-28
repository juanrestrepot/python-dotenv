"""Unit tests for parse_stream covering direct, difficult cases.

These tests assert on concrete Binding objects (key, value, error) rather
than just counting results.  All streams are built with io.StringIO.
"""

import io

from dotenv.parser import parse_stream


def test_parse_stream_double_quoted_value_with_spaces() -> None:
    """A value wrapped in double quotes preserves internal spaces."""
    stream = io.StringIO('VALOR="con espacios"\n')
    [binding] = list(parse_stream(stream))

    assert binding.key == "VALOR"
    assert binding.value == "con espacios"
    assert binding.error is False


def test_parse_stream_multiline_quoted_value() -> None:
    """A double-quoted value may span multiple physical lines.

    The parser's _double_quoted_value regex matches [^"]* which includes
    newline characters, so the entire block between quotes is captured
    as the value.
    """
    content = 'MULTILINEA="linea1\nlinea2"\n'
    stream = io.StringIO(content)
    [binding] = list(parse_stream(stream))

    assert binding.key == "MULTILINEA"
    assert binding.value == "linea1\nlinea2"
    assert binding.error is False


def test_parse_stream_comment_and_blank_line() -> None:
    """Comment lines and blank lines produce non-error bindings.

    Behaviour observed in parse_stream:
      * A comment line (starting with #) yields Binding(key=None,
        value=None, error=False).
      * A trailing blank line also yields Binding(key=None, value=None,
        error=False) — the _multiline_whitespace regex consumes the
        newline, and since nothing follows, has_next() is False so the
        binding is returned with those defaults.
    """
    content = "# Esto es un comentario\n\n"
    stream = io.StringIO(content)
    bindings = list(parse_stream(stream))

    # Two bindings: one for the comment, one for the trailing blank line.
    assert len(bindings) == 2

    comment_binding = bindings[0]
    assert comment_binding.key is None
    assert comment_binding.value is None
    assert comment_binding.error is False

    blank_binding = bindings[1]
    assert blank_binding.key is None
    assert blank_binding.value is None
    assert blank_binding.error is False


def test_invalid_line_does_not_stop_the_stream() -> None:
    """An invalid line sets error=True but does NOT interrupt the stream.

    The input ``a: b`` is invalid because after the key ``a:`` the parser
    expects an end-of-line, but finds ``b`` instead — the _end_of_line
    regex fails, raising an Error.  The error is caught inside
    parse_binding, which returns a Binding(error=True) and the stream
    continues with the next line.
    """
    content = "a: b\nVALID_KEY=value\n"
    stream = io.StringIO(content)
    bindings = list(parse_stream(stream))

    assert len(bindings) == 2

    invalid_binding = bindings[0]
    assert invalid_binding.key is None
    assert invalid_binding.value is None
    assert invalid_binding.error is True

    valid_binding = bindings[1]
    assert valid_binding.key == "VALID_KEY"
    assert valid_binding.value == "value"
    assert valid_binding.error is False


def test_parse_stream_export_prefix_is_ignored_for_key() -> None:
    """The ``export `` prefix is stripped; the key is ``FOO``, not
    ``export FOO``.
    """
    stream = io.StringIO("export FOO=bar\n")
    [binding] = list(parse_stream(stream))

    assert binding.key == "FOO"
    assert binding.value == "bar"
    assert binding.error is False
