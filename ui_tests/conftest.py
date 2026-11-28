import os
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth.models import User
from playwright.sync_api import sync_playwright

from shop.models import Client, Master, Order, OrderService, RepairCategory, RepairObject, Service, ServiceType

os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', 'true')  # ORM в тестах рядом с синхронным Playwright
SHOTS = Path(__file__).parent / 'screenshots'
PASSWORD = 'pass12345'
BROWSER = os.environ.get('UI_BROWSER_PATH', '/opt/pw-browsers/chromium')


@pytest.fixture(autouse=True)
def fast_hasher(settings):
    settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    setattr(item, 'rep_' + call.when, outcome.get_result())


@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as pw:
        kwargs = {'executable_path': BROWSER} if os.path.exists(BROWSER) else {}
        b = pw.chromium.launch(args=['--no-sandbox'], **kwargs)
        yield b
        b.close()


@pytest.fixture
def page(browser, request):
    """Новая страница на каждый тест. При падении теста сохраняет скриншот."""
    context = browser.new_context(viewport={'width': 1100, 'height': 800})
    context.set_default_timeout(5000)  # явные ожидания: максимум 5 секунд
    p = context.new_page()
    yield p
    report = getattr(request.node, 'rep_call', None)
    if report is not None and report.failed:
        SHOTS.mkdir(exist_ok=True)
        p.screenshot(path=str(SHOTS / f'{request.node.name}.png'), full_page=True)
    context.close()


@pytest.fixture
def base_url(live_server):
    return live_server.url


def unique(prefix):
    return f'{prefix}_{uuid.uuid4().hex[:8]}'


@pytest.fixture
def service(transactional_db):
    """Своя услуга: работа 15 + запчастей нет, имя уникальное."""
    cat = RepairCategory.objects.create(name=unique('Кат'))
    stype = ServiceType.objects.create(name=unique('Тип'), category=cat)
    return Service.objects.create(name=unique('Услуга'), service_type=stype, price=Decimal('15.00'))


def _person(model, prefix, **extra):
    user = User.objects.create_user(username=unique(prefix), password=PASSWORD, first_name='Иван', last_name='Петров')
    return model.objects.create(user=user, phone='+375 (29) 111-11-11', birth_date=date(1990, 1, 1), **extra)


@pytest.fixture
def client_profile(transactional_db):
    return _person(Client, 'client')


@pytest.fixture
def master(transactional_db):
    return _person(Master, 'master')


@pytest.fixture
def repair_object(client_profile):
    return RepairObject.objects.create(client=client_profile, item_type='shoes', description='Ботинки')


@pytest.fixture
def order(client_profile, repair_object, master, service):
    o = Order.objects.create(client=client_profile, repair_object=repair_object, master=master)
    OrderService.objects.create(order=o, service=service, quantity=1)
    return o
