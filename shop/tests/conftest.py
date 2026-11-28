from datetime import date, timedelta
from decimal import Decimal

import pytest
import responses
from django.contrib.auth.models import User
from django.test import Client as HttpClient

from shop.models import (
    Client,
    Master,
    Order,
    OrderService,
    PromoCode,
    RepairCategory,
    RepairObject,
    Service,
    ServicePart,
    ServiceType,
    SparePart,
)

PASSWORD = 'pass12345'
PHONE = '+375 (29) 111-11-11'


def years_ago(years, extra_days=0):
    today = date.today()
    try:
        d = today.replace(year=today.year - years)
    except ValueError:  # 29 февраля
        d = today.replace(year=today.year - years, day=28)
    return d + timedelta(days=extra_days)


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    # быстрый хешер, чтобы тесты не тормозили на создании пользователей
    settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']


@pytest.fixture
def api():
    """Заглушка HTTP-запросов библиотеки requests. Незарегистрированные адреса дают ConnectionError."""
    with responses.RequestsMock(assert_all_requests_are_fired=False) as rsps:
        yield rsps


@pytest.fixture
def http():
    return HttpClient()


@pytest.fixture
def service(db):
    """Услуга: работа 15 + запчасть 5 x 2 = полная цена 25."""
    category = RepairCategory.objects.create(name='Обувь')
    stype = ServiceType.objects.create(name='Набойки', category=category)
    part = SparePart.objects.create(name='Набойка', price=Decimal('5.00'), stock=10)
    srv = Service.objects.create(name='Замена набоек', service_type=stype, price=Decimal('15.00'))
    ServicePart.objects.create(service=srv, part=part, quantity=2)
    return srv


def make_client(username='client1'):
    user = User.objects.create_user(username=username, password=PASSWORD,
                                    first_name='Иван', last_name='Петров')
    return Client.objects.create(user=user, phone=PHONE, birth_date=date(1990, 1, 1))


@pytest.fixture
def client_profile(db):
    return make_client('client1')


@pytest.fixture
def other_client(db):
    return make_client('client2')


@pytest.fixture
def repair_object(client_profile):
    return RepairObject.objects.create(client=client_profile, item_type='shoes', description='Ботинки')


@pytest.fixture
def master(db):
    user = User.objects.create_user(username='master1', password=PASSWORD)
    return Master.objects.create(user=user, phone=PHONE, birth_date=date(1985, 1, 1))


@pytest.fixture
def other_master(db):
    user = User.objects.create_user(username='master2', password=PASSWORD)
    return Master.objects.create(user=user, phone=PHONE, birth_date=date(1985, 1, 1))


@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser('admin', 'admin@example.com', PASSWORD)


@pytest.fixture
def active_promo(db):
    return PromoCode.objects.create(code='SALE10', discount_percent=10,
                                    valid_from=date.today() - timedelta(days=1),
                                    valid_to=date.today() + timedelta(days=1))


@pytest.fixture
def order(client_profile, repair_object, master, service):
    """Заказ мастера master1: одна услуга, статус new."""
    o = Order.objects.create(client=client_profile, repair_object=repair_object, master=master)
    OrderService.objects.create(order=o, service=service, quantity=1)
    return o


def login(user):
    """Отдельный HTTP-клиент, уже вошедший под пользователем."""
    c = HttpClient()
    assert c.login(username=user.username, password=PASSWORD)
    return c
