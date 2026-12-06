import pytest

from qa_ai_lab.review import check_heal_diff, extract_block

TARGET = "tests/test_cart.py"


def diff(*body: str, path: str = TARGET) -> str:
    return "\n".join([f"--- a/{path}", f"+++ b/{path}", "@@ -1,3 +1,3 @@", *body]) + "\n"


def test_locator_change_is_accepted() -> None:
    result = check_heal_diff(
        diff(
            '-    page.get_by_test_id("add-backpack").click()',
            '+    page.get_by_test_id("add-to-cart-sauce-labs-backpack").click()',
            '     expect(page.get_by_test_id("badge")).to_have_text("1")',
        ),
        TARGET,
    )
    assert result.ok, result.problems


def test_assertion_may_move_to_a_new_locator() -> None:
    result = check_heal_diff(
        diff(
            '-    expect(page.get_by_test_id("badge")).to_have_text("1")',
            '+    expect(page.get_by_test_id("shopping-cart-badge")).to_have_text("1")',
        ),
        TARGET,
    )
    assert result.ok, result.problems


@pytest.mark.parametrize(
    "body",
    [
        ['-    expect(page.get_by_test_id("badge")).to_have_text("1")'],
        [
            '-    expect(page.get_by_test_id("badge")).to_have_text("1")',
            '+    expect(page.get_by_test_id("badge")).to_have_text("2")',
        ],
        [
            '-    expect(page.get_by_test_id("badge")).to_have_text("1")',
            '+    expect(page.get_by_test_id("badge")).to_be_visible()',
        ],
        ["-    assert total == subtotal + tax", "+    assert total >= 0"],
    ],
    ids=["removed", "expected-value-changed", "matcher-loosened", "assert-rewritten"],
)
def test_weakened_assertions_are_rejected(body: list[str]) -> None:
    assert not check_heal_diff(diff(*body), TARGET).ok


def test_other_files_are_rejected() -> None:
    result = check_heal_diff(diff(" x", path="conftest.py"), TARGET)
    assert any("conftest.py" in p for p in result.problems)


def test_extract_last_block() -> None:
    text = "note\n```python\nfirst\n```\nthen\n```python\nsecond\n```"
    assert extract_block(text, "python") == "second\n"


def test_extract_missing_block() -> None:
    with pytest.raises(ValueError):
        extract_block("no code here", "diff")
