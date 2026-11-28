from playwright.sync_api import Page, expect


class BasePage:
    path = '/'

    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url

    def open(self):
        self.page.goto(self.base_url + self.path)
        return self

    @property
    def logout_link(self):
        return self.page.get_by_role('link', name='Выйти')

    def expect_logged_in(self):
        expect(self.logout_link).to_be_visible()

    def go_to(self, path):
        self.page.goto(self.base_url + path)
