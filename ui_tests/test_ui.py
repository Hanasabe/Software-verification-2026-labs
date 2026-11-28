"""UI-тесты (Playwright, Page Object). Каждый тест создаёт свои данные."""
import re

import pytest
from playwright.sync_api import expect

from shop.models import Order

from .conftest import PASSWORD
from .pages.auth import LoginPage, RegisterPage
from .pages.orders import DashboardPage, MasterPage, NewOrderPage
from .pages.shop import CartPage, CatalogPage, PaymentPage, ReviewPage, ServicePage


def login_as(page, base_url, user):
    login = LoginPage(page, base_url).open()
    login.login(user.username, PASSWORD)
    login.expect_logged_in()


def test_login_shows_logout_link(page, base_url, client_profile):
    login = LoginPage(page, base_url).open()

    login.login(client_profile.user.username, PASSWORD)

    login.expect_logged_in()


def test_login_with_wrong_password_shows_error(page, base_url, client_profile):
    login = LoginPage(page, base_url).open()

    login.login(client_profile.user.username, 'wrong-password')

    login.expect_error()


def test_register_new_client_logs_in(page, base_url, transactional_db):
    register = RegisterPage(page, base_url).open()

    register.register('newbie_ui')

    register.expect_logged_in()


def test_register_with_bad_phone_stays_on_form(page, base_url, transactional_db):
    register = RegisterPage(page, base_url).open()

    register.register('badphone_ui', phone='123')

    expect(page).to_have_url(re.compile('/register/'))


def test_catalog_search_shows_only_matching_service(page, base_url, service):
    other = type(service).objects.create(name='Совсем другое', service_type=service.service_type, price=5)
    catalog = CatalogPage(page, base_url).open()

    catalog.search(service.name)

    catalog.expect_visible(service.name)
    catalog.expect_absent(other.name)


def test_cart_add_and_pay_empties_cart(page, base_url, service):
    ServicePage(page, base_url, service.pk).open().add_to_cart()
    cart = CartPage(page, base_url).open()
    cart.expect_total('15')

    PaymentPage(page, base_url).open().pay()

    cart.open()
    cart.expect_empty()


def test_client_creates_order_with_status_new(page, base_url, client_profile, repair_object, service):
    login_as(page, base_url, client_profile.user)

    NewOrderPage(page, base_url).open().create(service.pk)

    DashboardPage(page, base_url).open().expect_status('Новый')
    assert Order.objects.filter(client=client_profile, status='new').count() == 1


def test_master_changes_status_and_client_sees_it(page, base_url, order):
    login_as(page, base_url, order.master.user)
    MasterPage(page, base_url).open().change_status(order.pk, 'В работе')
    page.get_by_role('link', name='Выйти').click()

    login_as(page, base_url, order.client.user)

    DashboardPage(page, base_url).open().expect_status('В работе')


def test_review_is_shown_in_list(page, base_url, client_profile):
    login_as(page, base_url, client_profile.user)

    ReviewPage(page, base_url).open().add(5, 'Отзыв из UI-теста')

    page.goto(base_url + '/reviews/')
    expect(page.get_by_text('Отзыв из UI-теста')).to_be_visible()


@pytest.mark.xfail(reason='ISSUE-6: логотип не ссылка на главную', strict=True)
def test_logo_click_opens_home_page(page, base_url):
    CatalogPage(page, base_url).open()

    page.click('img.logo')

    expect(page).to_have_url(base_url + '/')
