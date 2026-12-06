from playwright.sync_api import Page, expect


def test_logged_in_user_sees_six_products(logged_in_page: Page) -> None:
    expect(logged_in_page.get_by_test_id("inventory-item")).to_have_count(6)
