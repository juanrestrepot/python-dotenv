import pytest

from dotenv.main import mask_value


def test_mask_value_long_value():
    """A long value shows only the last 4 characters, the rest are asterisks."""
    value = "a_very_long_secret_value"
    result = mask_value(value, visible=4)
    assert result == "********************alue"
    assert len(result) == len(value)


def test_mask_value_short_value():
    """A value longer than visible shows the last `visible` chars, rest masked."""
    # "short" has len 5, visible=4 -> 5 > 4, so 1 asterisk + last 4 chars "hort"
    result = mask_value("short", visible=4)
    assert result == "*hort"


def test_mask_value_fully_masked_when_len_le_visible():
    """If len(value) <= visible, the entire value is masked with asterisks."""
    result = mask_value("ab", visible=4)
    assert result == "**"


def test_mask_value_visible_zero():
    """visible=0 masks everything."""
    result = mask_value("secret", visible=0)
    assert result == "******"


def test_mask_value_visible_negative():
    """Negative visible masks everything."""
    result = mask_value("secret", visible=-2)
    assert result == "******"


def test_mask_value_empty_string():
    """An empty value returns an empty string."""
    result = mask_value("", visible=4)
    assert result == ""


@pytest.mark.parametrize(
    "value,visible",
    [
        ("a_very_long_secret_value", 4),
        ("a_very_long_secret_value", 8),
        ("a_very_long_secret_value", 0),
        ("a_very_long_secret_value", -1),
        ("short", 4),
        ("ab", 4),
        ("", 4),
        ("secret", 6),
        ("secret", 10),
        ("x", 0),
        ("x", 1),
        ("x", -1),
        ("abcdefghij", 3),
    ],
)
def test_mask_value_length_match(value, visible):
    """The length of the result always equals the length of the original value."""
    result = mask_value(value, visible=visible)
    assert len(result) == len(value)


@pytest.mark.parametrize(
    "value,visible,expected",
    [
        ("a_very_long_secret_value", 4, "********************alue"),
        ("a_very_long_secret_value", 8, "****************et_value"),
        ("abcdefghij", 3, "*******hij"),
        ("ab", 4, "**"),
        ("x", 0, "*"),
        ("secret", 10, "******"),
        ("short", 4, "*hort"),
        ("", 4, ""),
    ],
)
def test_mask_value_exact_output(value, visible, expected):
    """Verify exact masked output for various inputs."""
    assert mask_value(value, visible=visible) == expected
