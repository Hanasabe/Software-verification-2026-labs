"""Интеграционные тесты: модели, формы и запросы вместе с БД."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.urls import reverse

from shop.forms import RegisterClientForm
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
from shop.tests.conftest import PHONE, years_ago

pytestmark = pytest.mark.django_db


# ---------- цены ----------

@pytest.mark.parametrize('quantity, expected', [
    (0, Decimal('15.00')),
    (1, Decimal('20.00')),
    (3, Decimal('30.00')),
])
def test_service_full_price_reads_parts_from_db(quantity, expected):
    category = RepairCategory.objects.create(name='Обувь')
    stype = ServiceType.objects.create(name='Набойки', category=category)
    part = SparePart.objects.create(name='Набойка', price=Decimal('5.00'))
    service = Service.objects.create(name='Замена', service_type=stype, price=Decimal('15.00'))
    ServicePart.objects.create(service=service, part=part, quantity=quantity)

    assert service.full_price() == expected


@pytest.mark.parametrize('percent, archived, days_left, expected', [
    (0, False, 1, Decimal('50.00')),
    (10, False, 1, Decimal('45.00')),
    (100, False, 1, Decimal('0.00')),
    (10, False, -1, Decimal('50.00')),  # срок вышел
    (10, True, 1, Decimal('50.00')),    # в архиве
])
def test_order_total_with_promo_from_db(client_profile, repair_object, service,
                                        percent, archived, days_left, expected):
    promo = PromoCode.objects.create(
        code='P', discount_percent=percent, is_archive=archived,
        valid_from=date.today() - timedelta(days=10),
        valid_to=date.today() + timedelta(days=days_left))
    order = Order.objects.create(client=client_profile, repair_object=repair_object, promo_code=promo)
    OrderService.objects.create(order=order, service=service, quantity=2)

    assert order.total_price() == expected


# ---------- проверки при сохранении ----------

@pytest.mark.parametrize('model', [Client, Master])
@pytest.mark.parametrize('birth_date, ok', [
    (years_ago(18), True),                # ровно 18 лет
    (years_ago(18, extra_days=1), False), # до 18 остался день
    (years_ago(10), False),
])
def test_person_age_limit_on_save(model, birth_date, ok):
    user = User.objects.create_user(username='u', password='x')

    if ok:
        assert model.objects.create(user=user, phone=PHONE, birth_date=birth_date).pk
    else:
        with pytest.raises(ValidationError):
            model.objects.create(user=user, phone=PHONE, birth_date=birth_date)
        assert model.objects.count() == 0


def test_client_with_bad_phone_is_not_saved():
    user = User.objects.create_user(username='u', password='x')

    with pytest.raises(ValidationError):
        Client.objects.create(user=user, phone='12345', birth_date=date(1990, 1, 1))

    assert Client.objects.count() == 0


@pytest.mark.parametrize('percent, ok', [(0, True), (100, True), (101, False)])
def test_promo_discount_limit_on_save(percent, ok):
    kwargs = dict(code='X', discount_percent=percent,
                  valid_from=date(2026, 1, 1), valid_to=date(2026, 12, 31))

    if ok:
        assert PromoCode.objects.create(**kwargs).pk
    else:
        with pytest.raises(ValidationError):
            PromoCode.objects.create(**kwargs)


def test_promo_code_must_be_unique(active_promo):
    with pytest.raises(ValidationError):
        PromoCode.objects.create(code=active_promo.code, discount_percent=5,
                                 valid_from=date(2026, 1, 1), valid_to=date(2026, 12, 31))


def test_promo_with_end_before_start_is_not_saved():
    with pytest.raises(ValidationError):
        PromoCode.objects.create(code='X', discount_percent=5,
                                 valid_from=date(2026, 5, 2), valid_to=date(2026, 5, 1))

    assert PromoCode.objects.count() == 0


# ---------- заказ: значения по умолчанию и связи ----------

def test_new_order_has_status_new_and_dates(order):
    assert order.status == 'new'
    assert order.created_at is not None
    assert order.updated_at >= order.created_at


def test_orders_are_sorted_newest_first(order, client_profile, repair_object):
    newer = Order.objects.create(client=client_profile, repair_object=repair_object)

    assert list(Order.objects.all()) == [newer, order]


def test_deleting_master_keeps_order_without_master(order, master):
    master.delete()

    order.refresh_from_db()
    assert order.master is None


def test_deleting_promo_keeps_order_without_promo(order, active_promo):
    order.promo_code = active_promo
    order.save()

    active_promo.delete()

    order.refresh_from_db()
    assert order.promo_code is None


def test_deleting_client_removes_objects_and_orders(order, client_profile):
    client_profile.delete()

    assert Order.objects.count() == 0
    assert RepairObject.objects.count() == 0
    assert OrderService.objects.count() == 0


def test_deleting_service_removes_order_lines(order, service):
    service.delete()

    assert OrderService.objects.count() == 0
    assert Order.objects.count() == 1


# ---------- регистрация (форма + User + Client) ----------

def register_data(**changes):
    data = {
        'username': 'newuser', 'first_name': 'Анна', 'last_name': 'Ким', 'email': 'a@b.by',
        'password1': 'Testpass123!', 'password2': 'Testpass123!',
        'phone': PHONE, 'birth_date': date(1995, 5, 5), 'address': 'Минск',
    }
    data.update(changes)
    return data


def test_register_form_creates_user_and_client():
    form = RegisterClientForm(data=register_data())

    assert form.is_valid(), form.errors
    user = form.save()

    assert User.objects.get(username='newuser') == user
    assert user.client.phone == PHONE
    assert user.client.address == 'Минск'


def test_register_form_rejects_duplicate_username(client_profile):
    form = RegisterClientForm(data=register_data(username='client1'))

    assert not form.is_valid()
    assert 'username' in form.errors


def test_register_form_rejects_different_passwords():
    form = RegisterClientForm(data=register_data(password2='other-pass-1'))

    assert not form.is_valid()
    assert 'password2' in form.errors


# ---------- каталог: фильтры, запросы к БД ----------

@pytest.fixture
def catalog(db):
    shoes = RepairCategory.objects.create(name='Обувь')
    clothes = RepairCategory.objects.create(name='Одежда')
    st_shoes = ServiceType.objects.create(name='Подошва', category=shoes)
    st_clothes = ServiceType.objects.create(name='Молнии', category=clothes)
    Service.objects.create(name='Замена подошвы', service_type=st_shoes, price=Decimal('40.00'))
    Service.objects.create(name='Замена молнии', service_type=st_clothes, price=Decimal('20.00'))
    Service.objects.create(name='Замена набоек', service_type=st_shoes, price=Decimal('10.00'))
    return {'shoes': shoes, 'clothes': clothes}


def names(response):
    return [s.name for s in response.context['services']]


@pytest.mark.parametrize('query, expected', [
    ('молни', ['Замена молнии']),
    ('мена', ['Замена молнии', 'Замена набоек', 'Замена подошвы']),  # часть названия
    ('нет такой', []),
    ('   ', ['Замена молнии', 'Замена набоек', 'Замена подошвы']),     # пробелы игнорируются
])
def test_catalog_search(http, catalog, query, expected):
    response = http.get(reverse('services'), {'q': query})

    assert sorted(names(response)) == expected


@pytest.mark.parametrize('sort, expected', [
    ('price_asc', ['Замена набоек', 'Замена молнии', 'Замена подошвы']),
    ('price_desc', ['Замена подошвы', 'Замена молнии', 'Замена набоек']),
])
def test_catalog_sort_by_price(http, catalog, sort, expected):
    response = http.get(reverse('services'), {'sort': sort})

    assert names(response) == expected


def test_catalog_filters_by_category(http, catalog):
    response = http.get(reverse('services'), {'category': catalog['clothes'].pk})

    assert names(response) == ['Замена молнии']


def test_catalog_unknown_category_gives_empty_list(http, catalog):
    response = http.get(reverse('services'), {'category': 9999})

    assert names(response) == []


def test_service_page_404_for_missing_service(http, db):
    assert http.get('/catalog/9999/').status_code == 404
