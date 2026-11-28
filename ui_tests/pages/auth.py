from playwright.sync_api import expect

from .base import BasePage


class LoginPage(BasePage):
    path = '/login/'

    def login(self, username, password):
        self.page.fill('#id_username', username)
        self.page.fill('#id_password', password)
        self.page.click('button[type=submit]')

    def expect_error(self):
        expect(self.page).to_have_url(self.base_url + self.path)
        expect(self.logout_link).to_have_count(0)


class RegisterPage(BasePage):
    path = '/register/'

    def register(self, username, phone='+375 (29) 111-22-33', birth_date='1995-05-05'):
        values = {'username': username, 'first_name': 'Анна', 'last_name': 'Ким', 'password1': 'Testpass123!',
                  'password2': 'Testpass123!', 'phone': phone, 'birth_date': birth_date, 'address': 'Минск'}
        for field, value in values.items():
            self.page.fill(f'#id_{field}', value)
        self.page.click('button[type=submit]')
