from datetime import date
from decimal import Decimal

import pytest
import responses
from django.contrib.auth.models import User
from django.test import Client as Web

from shop.models import (
    Client,
    Master,
    Order,
    OrderService,
    RepairCategory,
    RepairObject,
    Service,
    ServicePart,
    ServiceType,
    SparePart,
)

PHONE = '+375 (29) 111-11-11'


@pytest.fixture(autouse=True)
def fast_hash(settings):
    settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']


@pytest.fixture
def api():
    with responses.RequestsMock(assert_all_requests_are_fired=False) as r:
        yield r


@pytest.fixture
def login():
    def do(user):
        web = Web()
        web.login(username=user.username, password='pass')
        return web
    return do


@pytest.fixture
def svc(db):
    cat = RepairCategory.objects.create(name='Обувь')
    st = ServiceType.objects.create(name='Набойки', category=cat)
    part = SparePart.objects.create(name='Набойка', price=Decimal('5'))
    s = Service.objects.create(name='Набойки', service_type=st, price=Decimal('15'))
    ServicePart.objects.create(service=s, part=part, quantity=2)
    return s


def person(model, name):
    user = User.objects.create_user(name, password='pass')
    return model.objects.create(user=user, phone=PHONE, birth_date=date(1990, 1, 1))


@pytest.fixture
def cust(db):
    return person(Client, 'c1')


@pytest.fixture
def mast(db):
    return person(Master, 'm1')


@pytest.fixture
def mast2(db):
    return person(Master, 'm2')


@pytest.fixture
def order(cust, mast, svc):
    obj = RepairObject.objects.create(client=cust, item_type='shoes', description='Ботинки')
    o = Order.objects.create(client=cust, master=mast, repair_object=obj)
    OrderService.objects.create(order=o, service=svc, quantity=1)
    return o
