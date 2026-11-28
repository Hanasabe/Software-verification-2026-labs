from datetime import date, timedelta

from django.test import TestCase

from shop.forms import RegisterClientForm


class RegisterFormTests(TestCase):
    def test_underage_user_rejected(self):
        data = {
            'username': 'teen',
            'first_name': 'Teen',
            'last_name': 'User',
            'email': 'teen@example.com',
            'password1': 'Testpass123!',
            'password2': 'Testpass123!',
            'phone': '+375 (29) 111-11-11',
            'birth_date': date.today() - timedelta(days=365 * 17),
            'address': 'Address',
        }
        form = RegisterClientForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('birth_date', form.errors)

    def test_bad_phone_rejected(self):
        data = {
            'username': 'clientx',
            'first_name': 'Client',
            'last_name': 'X',
            'email': 'x@example.com',
            'password1': 'Testpass123!',
            'password2': 'Testpass123!',
            'phone': '123',
            'birth_date': date.today() - timedelta(days=365 * 20),
            'address': 'Address',
        }
        form = RegisterClientForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('phone', form.errors)
