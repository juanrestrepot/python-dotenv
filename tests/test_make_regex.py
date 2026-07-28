import re

import pytest

from dotenv.parser import make_regex


def test_make_regex_returns_compiled_pattern() -> None:
    """make_regex must return a compiled re.Pattern object (requirement a)."""
    pattern = make_regex(r"abc")
    assert isinstance(pattern, re.Pattern)


def test_make_regex_matches_described_expression() -> None:
    """The compiled pattern must match the strings its expression describes (requirement b)."""
    pattern = make_regex(r"\d+")
    match = pattern.match("12345")
    assert match is not None
    assert match.group(0) == "12345"


def test_make_regex_applies_extra_flags() -> None:
    """extra_flags must be applied to the compiled pattern (requirement c).

    re.IGNORECASE changes the result: a lowercased character class that only
    matches ``abc`` without the flag also matches ``ABC`` once it is applied.
    """
    without_flag = make_regex(r"[a-z]+")
    assert without_flag.match("ABC") is None

    with_flag = make_regex(r"[a-z]+", extra_flags=re.IGNORECASE)
    match = with_flag.match("ABC")
    assert match is not None
    assert match.group(0) == "ABC"


def test_make_regex_does_not_match_unexpected_strings() -> None:
    """A pattern compiled by make_regex must NOT match out-of-scope strings (requirement d)."""
    pattern = make_regex(r"\d+")
    assert pattern.match("abc") is None


def test_make_regex_is_unicode_aware_by_default() -> None:
    """Patterns are unicode-aware: ``\\w`` matches non-ASCII word characters."""
    match = make_regex(r"\w+").match("café")
    assert match is not None
    assert match.group(0) == "café"


def test_make_regex_hardcoded_unicode_rejects_ascii_extra_flag() -> None:
    """Passing ``re.ASCII`` raises, because ``make_regex`` hardcodes ``re.UNICODE``.

    This is requirement (e) -- "the default flags include ``re.UNICODE``" -- expressed as
    something a test can actually observe.

    The obvious form, ``assert pattern.flags & re.UNICODE``, is VACUOUS: in Python 3
    ``re.UNICODE`` is implicit for every ``str`` pattern, so that assertion holds even
    when ``make_regex`` stops passing the flag. Verified by mutation -- dropping
    ``re.UNICODE`` from ``make_regex`` left the whole file green. It asserted a property
    of Python, not of the function.

    ``re.compile`` rejects ``re.ASCII | re.UNICODE`` as incompatible, so this call raises
    *only* while the flag is really hardcoded. Drop it and the call quietly succeeds and
    this test goes red -- which is also the caveat callers need: you cannot ask
    ``make_regex`` for an ASCII-only pattern.
    """
    with pytest.raises(ValueError, match="ASCII and UNICODE flags are incompatible"):
        make_regex(r"\w+", extra_flags=re.ASCII)
