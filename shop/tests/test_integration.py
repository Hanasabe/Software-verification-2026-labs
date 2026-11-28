from datetime import date, timedelta
from decimal import Decimal

import pytest
import requests
import responses
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from shop.forms import RegisterClientForm
from shop.models import Client, Order, PromoCode, Service
from shop.tests.conftest import PHONE

pytestmark = pytest.mark.django_db

WEATHER = 'https://api.openweathermap.org/data/2.5/weather'
QUOTE = 'https://favqs.com/api/qotd'


@pytest.mark.parametrize('percent, days, total', [
    (10, 1, Decimal('22.5')),
    (100, 1, Decimal('0')),
    (10, -1, Decimal('25')),
])
def test_total_with_promo(order, percent, days, total):
    today = date.today()
    order.promo_code = PromoCode.objects.create(
        code='P', discount_percent=percent,
        valid_from=today - timedelta(10), valid_to=today + timedelta(days))
    order.save()

    result = order.total_price()

    assert result == total


@pytest.mark.parametrize('phone, year, ok', [
    (PHONE, 2000, True),
    (PHONE, date.today().year - 10, False),
    ('123', 2000, False),
])
def test_client_save(phone, year, ok):
    user = User.objects.create_user('u', password='x')

    if ok:
        Client.objects.create(user=user, phone=phone, birth_date=date(year, 1, 1))
    else:
        with pytest.raises(ValidationError):
            Client.objects.create(user=user, phone=phone, birth_date=date(year, 1, 1))

    assert Client.objects.count() == int(ok)


@pytest.mark.parametrize('change', [{'discount_percent': 101}, {'valid_to': date(2025, 1, 1)}])
def test_promo_invalid(change):
    data = {'code': 'X', 'discount_percent': 10,
            'valid_from': date(2026, 1, 1), 'valid_to': date(2026, 12, 31), **change}

    with pytest.raises(ValidationError):
        PromoCode.objects.create(**data)

    assert PromoCode.objects.count() == 0


def test_delete_master(order, mast):
    mast.delete()

    order.refresh_from_db()
    assert order.master is None


def test_delete_client(order, cust):
    cust.delete()

    assert Order.objects.count() == 0


def test_register_form():
    form = RegisterClientForm(data={
        'username': 'anna', 'first_name': 'Анна', 'last_name': 'Ким',
        'password1': 'Testpass123!', 'password2': 'Testpass123!',
        'phone': PHONE, 'birth_date': date(1995, 5, 5)})

    user = form.save() if form.is_valid() else None

    assert user.client.phone == PHONE


@pytest.mark.parametrize('params, names', [
    ({'q': 'Молн'}, ['Молния']),
    ({'q': 'xyz'}, []),
    ({'sort': 'price_asc'}, ['Набойки', 'Молния']),
    ({'sort': 'price_desc'}, ['Молния', 'Набойки']),
])
def test_catalog(client, svc, params, names):
    Service.objects.create(name='Молния', service_type=svc.service_type, price=Decimal('40'))

    page = client.get('/services/', params)

    assert [s.name for s in page.context['services']] == names


def test_index_with_api(api, login, cust):
    api.add(responses.GET, WEATHER, json={'main': {'temp': 7}, 'weather': [{'description': 'облачно'}]})
    api.add(responses.GET, QUOTE, json={'quote': {'body': 'Цитата', 'author': 'Автор'}})

    html = login(cust.user).get('/').content.decode()

    assert 'облачно' in html
    assert 'Цитата' in html
    assert 'q=Minsk' in api.calls[0].request.url


@pytest.mark.parametrize('answer', [{'status': 500}, {'body': requests.Timeout()}])
def test_index_api_down(api, login, cust, answer):
    api.add(responses.GET, WEATHER, **answer)
    api.add(responses.GET, QUOTE, **answer)

    page = login(cust.user).get('/')

    assert page.status_code == 200
    assert page.context['weather'] is None
    assert page.context['quote'] is None
