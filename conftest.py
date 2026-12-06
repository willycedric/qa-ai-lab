import os

import pytest
from playwright.sync_api import Page, Playwright, expect

# Public demo password, displayed on the demo site's own login page.
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "secret_sauce")


@pytest.fixture
def logged_in_page(playwright: Playwright, page: Page) -> Page:
    playwright.selectors.set_test_id_attribute("data-test")
    page.goto("/")
    page.get_by_test_id("username").fill("standard_user")
    page.get_by_test_id("password").fill(DEMO_PASSWORD)
    page.get_by_test_id("login-button").click()
    expect(page.get_by_test_id("title")).to_have_text("Products")
    return page
