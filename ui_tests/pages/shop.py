from playwright.sync_api import expect

from .base import BasePage


class CatalogPage(BasePage):
    path = '/services/'

    def search(self, text):
        self.page.fill('input[name=q]', text)
        self.page.press('input[name=q]', 'Enter')
        self.page.wait_for_url('**/services/?*q=*')

    def expect_visible(self, name):
        expect(self.page.get_by_text(name).first).to_be_visible()

    def expect_absent(self, name):
        expect(self.page.get_by_text(name)).to_have_count(0)


class ServicePage(BasePage):
    def __init__(self, page, base_url, service_id):
        super().__init__(page, base_url)
        self.path = f'/catalog/{service_id}/'

    def add_to_cart(self):
        self.page.get_by_text('Добавить в корзину').click()


class CartPage(BasePage):
    path = '/cart/'

    def expect_total(self, text):
        expect(self.page.locator('tr', has_text='Итого')).to_contain_text(text)

    def expect_empty(self):
        expect(self.page.get_by_text('Итого')).to_have_count(0)


class PaymentPage(BasePage):
    path = '/payment/'

    def pay(self, name='IVAN IVANOV', number='4111 1111 1111 1111'):
        self.page.fill('#id_card_name', name)
        self.page.fill('#id_card_number', number)
        self.page.fill('#id_card_expiry', '2030-12')
        self.page.fill('#id_card_cvc', '123')
        self.page.check('#id_agree')
        self.page.click('button[type=submit]')


class ReviewPage(BasePage):
    path = '/reviews/add/'

    def add(self, rating, text):
        self.page.select_option('#id_rating', str(rating))
        self.page.fill('#id_text', text)
        self.page.click('button[type=submit]')
