"""Юнит-тесты: без БД, зависимости заменены моками."""
from datetime import date, datetime
from datetime import timezone as dt_tz
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, PropertyMock, patch

import pytest
import requests
from django.core.exceptions import ValidationError

from shop import views
from shop.forms import RegisterClientForm, ReviewForm
from shop.models import (
    CompanyInfo,
    Order,
    PromoCode,
    Service,
    _age_from_birth_date,
    phone_validator,
)

TODAY = date(2026, 10, 12)


def fake_date(today=TODAY):
    """Подмена класса date, чтобы date.today() возвращал нужный день."""
    fake = MagicMock()
    fake.today.return_value = today
    return fake


# ---------- возраст и промокод ----------

@pytest.mark.parametrize('birth, expected', [
    (date(2000, 10, 12), 26),  # день рождения сегодня
    (date(2000, 10, 11), 26),
    (date(2000, 10, 13), 25),  # день рождения завтра
    (date(2008, 10, 12), 18),  # ровно 18
    (date(2008, 10, 13), 17),  # до 18 остался один день
])
def test_age_from_birth_date(birth, expected):
    with patch('shop.models.date', fake_date()):
        assert _age_from_birth_date(birth) == expected


@pytest.mark.parametrize('valid_from, valid_to, archived, expected', [
    (date(2026, 10, 1), date(2026, 10, 31), False, True),   # внутри срока
    (date(2026, 10, 12), date(2026, 10, 31), False, True),  # первый день
    (date(2026, 10, 1), date(2026, 10, 12), False, True),   # последний день
    (date(2026, 10, 1), date(2026, 10, 11), False, False),  # срок вышел
    (date(2026, 10, 13), date(2026, 10, 31), False, False), # ещё не начался
    (date(2026, 10, 1), date(2026, 10, 31), True, False),   # в архиве
])
def test_promo_is_active(valid_from, valid_to, archived, expected):
    promo = PromoCode(code='X', discount_percent=10, valid_from=valid_from,
                      valid_to=valid_to, is_archive=archived)

    with patch('shop.models.date', fake_date()):
        result = promo.is_active()

    assert result is expected


def test_promo_clean_rejects_end_before_start():
    promo = PromoCode(code='X', discount_percent=5,
                      valid_from=date(2026, 10, 10), valid_to=date(2026, 10, 9))

    with pytest.raises(ValidationError):
        promo.clean()


def test_promo_clean_allows_one_day_promo():
    promo = PromoCode(code='X', discount_percent=5,
                      valid_from=date(2026, 10, 10), valid_to=date(2026, 10, 10))

    promo.clean()  # не должно быть исключения


# ---------- телефон ----------

@pytest.mark.parametrize('phone', [
    '+375 (29) 123-45-67', '+375 (33) 000-00-00', '+375 (44) 999-99-99', '+375 (25) 123-45-67',
])
def test_phone_validator_accepts_valid(phone):
    phone_validator(phone)


@pytest.mark.parametrize('phone', [
    '', '123', '+375 (17) 123-45-67', '+375 (29) 1234567',
    '375 (29) 123-45-67', '+375 (29) 123-45-678', '+375(29)123-45-67',
])
def test_phone_validator_rejects_invalid(phone):
    with pytest.raises(ValidationError):
        phone_validator(phone)


# ---------- суммы (репозиторий заменён моком) ----------

@pytest.mark.parametrize('parts, work_price, expected', [
    ([(Decimal('5.00'), 2)], Decimal('15.00'), Decimal('25.00')),
    ([(Decimal('5.00'), 2), (Decimal('1.50'), 4)], Decimal('10.00'), Decimal('26.00')),
    ([], Decimal('15.00'), Decimal('15.00')),  # услуга без запчастей
])
def test_service_full_price(parts, work_price, expected):
    service = Service(price=work_price)
    links = [SimpleNamespace(part=SimpleNamespace(price=p), quantity=q) for p, q in parts]

    with patch.object(Service, 'servicepart_set', new_callable=PropertyMock) as manager:
        manager.return_value.all.return_value = links
        total = service.full_price()

    assert total == expected


def promo_stub(active, percent):
    return SimpleNamespace(is_active=lambda: active, discount_percent=percent)


@pytest.mark.parametrize('lines, promo, expected', [
    ([(Decimal('25.00'), 2)], promo_stub(True, 10), Decimal('45.00')),
    ([(Decimal('25.00'), 2)], promo_stub(False, 10), Decimal('50.00')),  # промокод не действует
    ([(Decimal('25.00'), 1)], promo_stub(True, 100), Decimal('0.00')),   # скидка 100%
    ([(Decimal('25.00'), 1)], None, Decimal('25.00')),                   # без промокода
    ([], promo_stub(True, 10), Decimal('0.00')),                         # пустой заказ
])
def test_order_total_price(lines, promo, expected):
    order = Order()
    items = [SimpleNamespace(service=SimpleNamespace(full_price=lambda p=p: p), quantity=q)
             for p, q in lines]

    with patch.object(Order, 'orderservice_set', new_callable=PropertyMock) as manager, \
            patch.object(Order, 'promo_code', new_callable=PropertyMock, return_value=promo):
        manager.return_value.all.return_value = items
        total = order.total_price()

    assert total == expected


# ---------- история компании ----------

@pytest.mark.parametrize('history, expected', [
    ('2005: Открылись\n2010: Одежда', [('2005', 'Открылись'), ('2010', 'Одежда')]),
    ('Без года', [('', 'Без года')]),
    ('2020: Тут: два двоеточия', [('2020', 'Тут: два двоеточия')]),
    ('\n  \n2005: A\n\n', [('2005', 'A')]),  # пустые строки пропускаются
    ('', []),
])
def test_company_history_items(history, expected):
    company = CompanyInfo(name='X', description='Y', history=history)

    assert company.history_items() == expected


# ---------- формы ----------

def form_with(**cleaned):
    form = RegisterClientForm()
    form.cleaned_data = cleaned
    return form


@pytest.mark.parametrize('phone', ['+375 (29) 123-45-67', '+375 (44) 555-55-55'])
def test_register_form_phone_valid(phone):
    assert form_with(phone=phone).clean_phone() == phone


@pytest.mark.parametrize('phone', ['', '+375 (17) 123-45-67', 'abc', '+375 29 123-45-67'])
def test_register_form_phone_invalid(phone):
    with pytest.raises(ValidationError):
        form_with(phone=phone).clean_phone()


@pytest.mark.parametrize('birth, ok', [
    (date(2008, 10, 12), True),   # сегодня исполнилось 18
    (date(1990, 1, 1), True),
    (date(2008, 10, 13), False),  # исполнится завтра
    (date(2020, 1, 1), False),
])
def test_register_form_birth_date_boundary(birth, ok):
    form = form_with(birth_date=birth)

    with patch('shop.forms.date', fake_date()):
        if ok:
            assert form.clean_birth_date() == birth
        else:
            with pytest.raises(ValidationError):
                form.clean_birth_date()


@pytest.mark.parametrize('rating, valid', [
    (1, True), (5, True), (3, True),
    (0, False), (6, False), (-1, False),  # граница 1..5
])
def test_review_form_rating_range(rating, valid):
    form = ReviewForm(data={'rating': rating, 'text': 'Отлично'})

    assert form.is_valid() is valid


def test_review_form_requires_text():
    form = ReviewForm(data={'rating': 5, 'text': ''})

    assert not form.is_valid()
    assert 'text' in form.errors


# ---------- помощники представлений ----------

class FakeSession(dict):
    modified = False


def test_cart_is_empty_by_default():
    request = SimpleNamespace(session=FakeSession())

    assert views._get_cart(request) == {}


def test_save_cart_marks_session_modified():
    request = SimpleNamespace(session=FakeSession())

    views._save_cart(request, {'1': 2})

    assert request.session['cart'] == {'1': 2}
    assert request.session.modified is True


def api_response(payload=None, error=None):
    response = MagicMock()
    response.json.return_value = payload
    response.raise_for_status.side_effect = error
    return response


WEATHER = {'main': {'temp': 7.5}, 'weather': [{'description': 'облачно', 'icon': '04d'}]}


def test_get_weather_returns_parsed_data():
    with patch('shop.views.requests.get', return_value=api_response(WEATHER)) as get:
        result = views.get_weather('Minsk')

    assert result == {'city': 'Minsk', 'temp': 7.5, 'description': 'облачно', 'icon': '04d'}
    assert get.call_args.kwargs['timeout'] == 3


def test_get_weather_without_api_key_does_not_call_api(settings):
    settings.OPENWEATHER_API_KEY = ''

    with patch('shop.views.requests.get') as get:
        result = views.get_weather()

    assert result is None
    get.assert_not_called()


@pytest.mark.parametrize('response', [
    api_response(error=requests.HTTPError('500')),   # ошибка сервера
    api_response({'unexpected': 1}),                 # неожиданный ответ
])
def test_get_weather_returns_none_on_bad_response(response):
    with patch('shop.views.requests.get', return_value=response):
        assert views.get_weather() is None


@pytest.mark.parametrize('error', [requests.Timeout(), requests.ConnectionError()])
def test_get_weather_returns_none_on_network_error(error):
    with patch('shop.views.requests.get', side_effect=error):
        assert views.get_weather() is None


def test_get_quote_returns_body_and_author():
    payload = {'quote': {'body': 'Текст', 'author': 'Автор'}}

    with patch('shop.views.requests.get', return_value=api_response(payload)):
        assert views.get_quote() == {'body': 'Текст', 'author': 'Автор'}


def test_get_quote_sends_token_when_key_is_set(settings):
    settings.FAVQS_API_KEY = 'secret'

    with patch('shop.views.requests.get', return_value=api_response({'quote': {}})) as get:
        views.get_quote()

    assert get.call_args.kwargs['headers'] == {'Authorization': 'Token token=secret'}


def test_get_quote_returns_none_on_error():
    with patch('shop.views.requests.get', side_effect=requests.Timeout()):
        assert views.get_quote() is None


def test_base_context_uses_minsk_time_and_utc_string(settings):
    settings.TIME_ZONE = 'Europe/Minsk'
    fixed = datetime(2026, 10, 12, 7, 0, tzinfo=dt_tz.utc)

    with patch('shop.views.timezone.now', return_value=fixed):
        ctx = views.base_context()

    assert ctx['utc_now'] == '12/10/2026 07:00'
    assert ctx['now'].hour == 10  # UTC+3
    assert ctx['today'] == date(2026, 10, 12)


def chart_data():
    user = SimpleNamespace(get_full_name=lambda: 'Иван Петров', username='ivan')
    clients = [{'client': SimpleNamespace(user=user), 'total': Decimal('50.00')}]
    categories = [{'name': 'Обувь', 'orders_count': 2, 'revenue': Decimal('50.00')}]
    months = [{'month': date(2026, 9, 1), 'count': 3}]
    return clients, categories, months


@pytest.mark.parametrize('with_data', [True, False])
def test_statistics_chart_returns_png_base64(with_data):
    args = chart_data() if with_data else ([], [], [])

    result = views._build_statistics_chart(*args)

    assert result.startswith('iVBOR')  # начало PNG в base64


def test_statistics_chart_returns_none_when_drawing_fails():
    with patch('shop.views.plt.figure', side_effect=RuntimeError('boom')):
        assert views._build_statistics_chart([], [], []) is None
