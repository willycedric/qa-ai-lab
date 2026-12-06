"""Deliberately broken: the add-to-cart locator uses a test id that does not exist.
The healer demo repairs it. Not collected by the default test run (see pyproject)."""

from playwright.sync_api import Page, expect


def test_add_backpack_to_cart(logged_in_page: Page) -> None:
    page = logged_in_page
    page.get_by_test_id("add-to-cart-backpack").click()
    expect(page.get_by_test_id("shopping-cart-badge")).to_have_text("1")
    page.get_by_test_id("shopping-cart-link").click()
    expect(page.get_by_test_id("inventory-item-name")).to_have_text(["Sauce Labs Backpack"])
