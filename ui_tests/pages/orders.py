from playwright.sync_api import expect

from .base import BasePage


class NewOrderPage(BasePage):
    path = '/dashboard/order/new/'

    def create(self, service_id):
        self.page.select_option('#id_repair_object', index=0)
        self.page.select_option('#id_services', str(service_id))
        self.page.fill('#id_notes', 'Автотест')
        self.page.click('button[type=submit]')


class DashboardPage(BasePage):
    path = '/dashboard/'

    def expect_status(self, label):
        expect(self.page.locator('tbody tr').first).to_contain_text(label)


class MasterPage(BasePage):
    path = '/master/'

    def change_status(self, order_id, label):
        row = self.page.locator('tr', has=self.page.locator(f'select[aria-label="Статус заказа {order_id}"]'))
        row.locator('select').select_option(label=label)
        row.locator('button').click()
        self.page.wait_for_load_state('load')
