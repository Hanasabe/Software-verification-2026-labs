from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, PropertyMock, patch

import pytest
import requests
from django.core.exceptions import ValidationError

from shop import views
from shop.forms import ReviewForm
from shop.models import Order, PromoCode, _age_from_birth_date, phone_validator


def fake_date():
    d = MagicMock()
    d.today.return_value = date(2026, 10, 12)
    return d


@pytest.mark.parametrize('birth, age', [
    (date(2000, 10, 12), 26),
    (date(2000, 10, 13), 25),
    (date(2008, 10, 12), 18),
    (date(2008, 10, 13), 17),
])
def test_age(birth, age):
    with patch('shop.models.date', fake_date()):
        result = _age_from_birth_date(birth)

    assert result == age


@pytest.mark.parametrize('start, end, archive, active', [
    (date(2026, 10, 1), date(2026, 10, 31), False, True),
    (date(2026, 10, 1), date(2026, 10, 12), False, True),
    (date(2026, 10, 1), date(2026, 10, 11), False, False),
    (date(2026, 10, 1), date(2026, 10, 31), True, False),
])
def test_promo_active(start, end, archive, active):
    promo = PromoCode(valid_from=start, valid_to=end, is_archive=archive)

    with patch('shop.models.date', fake_date()):
        result = promo.is_active()

    assert result is active


def test_promo_wrong_dates():
    promo = PromoCode(valid_from=date(2026, 10, 10), valid_to=date(2026, 10, 9))

    with pytest.raises(ValidationError):
        promo.clean()


@pytest.mark.parametrize('phone, ok', [
    ('+375 (29) 123-45-67', True),
    ('+375 (44) 000-00-00', True),
    ('', False),
    ('123', False),
    ('+375 (17) 123-45-67', False),
])
def test_phone(phone, ok):
    if ok:
        phone_validator(phone)
    else:
        with pytest.raises(ValidationError):
            phone_validator(phone)


@pytest.mark.parametrize('promo, total', [
    (SimpleNamespace(is_active=lambda: True, discount_percent=10), Decimal('45')),
    (SimpleNamespace(is_active=lambda: False, discount_percent=10), Decimal('50')),
    (None, Decimal('50')),
])
def test_order_total(promo, total):
    order = Order()
    line = SimpleNamespace(service=SimpleNamespace(full_price=lambda: Decimal('25')), quantity=2)

    with patch.object(Order, 'orderservice_set', new_callable=PropertyMock) as lines, \
            patch.object(Order, 'promo_code', new_callable=PropertyMock, return_value=promo):
        lines.return_value.all.return_value = [line]
        result = order.total_price()

    assert result == total


@pytest.mark.parametrize('rating, ok', [(1, True), (5, True), (0, False), (6, False)])
def test_review_rating(rating, ok):
    form = ReviewForm(data={'rating': rating, 'text': 'ok'})

    assert form.is_valid() is ok


def test_weather_ok():
    data = {'main': {'temp': 7.5}, 'weather': [{'description': 'облачно'}]}
    response = MagicMock()
    response.json.return_value = data

    with patch('shop.views.requests.get', return_value=response):
        result = views.get_weather('Minsk')

    assert result['temp'] == 7.5
    assert result['description'] == 'облачно'


@pytest.mark.parametrize('error', [requests.Timeout(), requests.ConnectionError()])
def test_weather_error(error):
    with patch('shop.views.requests.get', side_effect=error):
        result = views.get_weather()

    assert result is None


def test_weather_no_key(settings):
    settings.OPENWEATHER_API_KEY = ''

    with patch('shop.views.requests.get') as get:
        result = views.get_weather()

    assert result is None
    get.assert_not_called()


def test_chart_empty():
    result = views._build_statistics_chart([], [], [])

    assert result.startswith('iVBOR')


def test_chart_error():
    with patch('shop.views.plt.figure', side_effect=RuntimeError):
        result = views._build_statistics_chart([], [], [])

    assert result is None
