"""Direct unit tests for ``dotenv.main.with_warn_for_invalid_lines``.

This filter is what decides that an invalid line in a ``.env`` file is *warned
about* instead of being silently dropped. The ``Binding`` instances are built by
hand (no files are read) so the behaviour of the generator is exercised in
isolation from the parser.
"""

import logging
from unittest import mock

from dotenv.main import with_warn_for_invalid_lines
from dotenv.parser import Binding, Original


def _binding(key, value, original_string, line, error):
    """Build a ``Binding`` by hand with the given original line metadata."""
    return Binding(
        key=key,
        value=value,
        original=Original(string=original_string, line=line),
        error=error,
    )


def test_invalid_line_warns_and_is_not_dropped():
    """An invalid binding warns (mentioning its line) and is still yielded.

    Covers:
      * (b) a binding with ``error=True`` emits a warning via the logger,
      * (c) the generator yields *all* bindings, valid and invalid alike,
      * (d) the warning message mentions the invalid binding's original line.
    """
    valid_first = _binding("FOO", "bar", "FOO=bar\n", line=1, error=False)
    invalid = _binding(None, None, "this is bad\n", line=2, error=True)
    valid_second = _binding("BAZ", "qux", "BAZ=qux\n", line=3, error=False)
    bindings = [valid_first, invalid, valid_second]

    logger = logging.getLogger("dotenv.main")

    # The generator only warns while it is consumed, so drain it inside the
    # patch context.
    with mock.patch.object(logger, "warning") as mock_warning:
        result = list(with_warn_for_invalid_lines(iter(bindings)))

    # (c) every binding is returned, unchanged and in order.
    assert result == bindings

    # (b) exactly one warning was emitted, for the invalid binding only.
    mock_warning.assert_called_once_with(
        "python-dotenv could not parse statement starting at line %s",
        2,
    )

    # (d) the rendered warning message mentions the original line number.
    args, _ = mock_warning.call_args
    rendered_message = args[0] % args[1:]
    assert rendered_message == (
        "python-dotenv could not parse statement starting at line 2"
    )


def test_valid_bindings_pass_through_without_warning():
    """Bindings with ``error=False`` are yielded without emitting any warning."""
    bindings = [
        _binding("A", "1", "A=1\n", line=1, error=False),
        _binding("B", "2", "B=2\n", line=2, error=False),
    ]

    logger = logging.getLogger("dotenv.main")

    with mock.patch.object(logger, "warning") as mock_warning:
        result = list(with_warn_for_invalid_lines(iter(bindings)))

    assert result == bindings
    mock_warning.assert_not_called()


def test_empty_input_emits_no_warning_and_no_bindings():
    """An empty iterator produces no warnings and yields no bindings."""
    logger = logging.getLogger("dotenv.main")

    with mock.patch.object(logger, "warning") as mock_warning:
        result = list(with_warn_for_invalid_lines(iter([])))

    assert result == []
    mock_warning.assert_not_called()
