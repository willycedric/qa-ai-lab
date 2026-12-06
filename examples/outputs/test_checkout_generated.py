import re

from playwright.sync_api import Page, expect


def amount(text: str) -> float:
    match = re.search(r"\$([\d.]+)", text)
    assert match
    return float(match.group(1))


def go_to_checkout(page: Page, *products: str) -> None:
    for product in products:
        page.get_by_test_id(f"add-to-cart-{product}").click()
    page.get_by_test_id("shopping-cart-link").click()
    page.get_by_test_id("checkout").click()


def test_checkout_opens_customer_form(logged_in_page: Page) -> None:
    go_to_checkout(logged_in_page, "sauce-labs-backpack")
    expect(logged_in_page.get_by_test_id("title")).to_have_text("Checkout: Your Information")
    for field in ("firstName", "lastName", "postalCode"):
        expect(logged_in_page.get_by_test_id(field)).to_be_visible()


def test_postal_code_is_required(logged_in_page: Page) -> None:
    page = logged_in_page
    go_to_checkout(page, "sauce-labs-backpack")
    page.get_by_test_id("continue").click()
    expect(page.get_by_test_id("error")).to_have_text("Error: First Name is required")
    page.get_by_test_id("firstName").fill("Camille")
    page.get_by_test_id("lastName").fill("Durand")
    page.get_by_test_id("continue").click()
    expect(page.get_by_test_id("error")).to_have_text("Error: Postal Code is required")


def test_overview_total_is_subtotal_plus_tax(logged_in_page: Page) -> None:
    page = logged_in_page
    go_to_checkout(page, "sauce-labs-backpack", "sauce-labs-bike-light")
    page.get_by_test_id("firstName").fill("Camille")
    page.get_by_test_id("lastName").fill("Durand")
    page.get_by_test_id("postalCode").fill("75011")
    page.get_by_test_id("continue").click()

    expect(page.get_by_test_id("inventory-item")).to_have_count(2)
    prices = [amount(p) for p in page.get_by_test_id("inventory-item-price").all_inner_texts()]
    subtotal = amount(page.get_by_test_id("subtotal-label").inner_text())
    tax = amount(page.get_by_test_id("tax-label").inner_text())
    total = amount(page.get_by_test_id("total-label").inner_text())
    assert round(sum(prices), 2) == subtotal
    assert round(subtotal + tax, 2) == total


def test_finish_confirms_and_empties_cart(logged_in_page: Page) -> None:
    page = logged_in_page
    go_to_checkout(page, "sauce-labs-backpack")
    page.get_by_test_id("firstName").fill("Camille")
    page.get_by_test_id("lastName").fill("Durand")
    page.get_by_test_id("postalCode").fill("75011")
    page.get_by_test_id("continue").click()
    page.get_by_test_id("finish").click()
    expect(page.get_by_test_id("complete-header")).to_have_text("Thank you for your order!")
    expect(page.get_by_test_id("shopping-cart-badge")).to_have_count(0)
