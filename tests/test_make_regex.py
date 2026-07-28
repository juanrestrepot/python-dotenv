import re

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


def test_make_regex_default_unicode_flag_present() -> None:
    """make_regex must include re.UNICODE in the compiled pattern by default (requirement e)."""
    pattern = make_regex(r"abc")
    assert (pattern.flags & re.UNICODE) == re.UNICODE
