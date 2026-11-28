"""Сценарные тесты: несколько запросов подряд переводят сущность из состояния в состояние."""
from datetime import date

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from shop.models import Client, Order, OrderService, RepairObject, Review, Service
from shop.tests.conftest import PASSWORD, PHONE, login

pytestmark = pytest.mark.django_db


def set_status(master_http, order, status):
    return master_http.post(reverse('update_order_status', args=[order.pk]), {'status': status})


# ---------- жизненный цикл заказа (диаграмма состояний из ЛР1) ----------

def test_order_lifecycle_new_to_issued(client_profile, repair_object, service, master):
    # Arrange: клиент и мастер входят, администратор потом назначит мастера
    client_http, master_http = login(client_profile.user), login(master.user)

    # Act + Assert: клиент создаёт заказ -> Новый
    client_http.post(reverse('create_order'), {'repair_object': repair_object.pk,
                                                'services': [service.pk], 'notes': 'Скорее'})
    order = Order.objects.get()
    assert order.status == 'new'
    assert 'Новый' in client_http.get(reverse('client_dashboard')).content.decode()

    # администратор назначает мастера (в админ-панели)
    order.master = master
    order.save()

    # мастер двигает заказ дальше, клиент видит каждый статус
    for status, label in [('in_progress', 'В работе'), ('ready', 'Готов'), ('issued', 'Выдан')]:
        assert set_status(master_http, order, status).status_code == 302
        order.refresh_from_db()
        assert order.status == status
        assert label in client_http.get(reverse('client_dashboard')).content.decode()


@pytest.mark.parametrize('path, final', [
    (['in_progress', 'ready', 'issued'], 'issued'),
    (['in_progress', 'ready'], 'ready'),
    (['in_progress', 'cancelled'], 'cancelled'),
    (['cancelled'], 'cancelled'),  # отмена сразу из «Новый»
])
def test_order_follows_status_path(order, master, path, final):
    master_http = login(master.user)

    for status in path:
        set_status(master_http, order, status)

    order.refresh_from_db()
    assert order.status == final


def test_status_change_updates_updated_at(order, master):
    before = order.updated_at

    set_status(login(master.user), order, 'in_progress')

    order.refresh_from_db()
    assert order.updated_at > before


@pytest.mark.parametrize('bad_status', ['', 'done', 'READY', 'ready ', 'in progress'])
def test_unknown_status_is_ignored(order, master, bad_status):
    set_status(login(master.user), order, bad_status)

    order.refresh_from_db()
    assert order.status == 'new'


def test_master_cannot_change_foreign_order(order, other_master):
    response = set_status(login(other_master.user), order, 'ready')

    assert response.status_code == 404
    order.refresh_from_db()
    assert order.status == 'new'


def test_client_cannot_change_order_status(order, client_profile):
    response = set_status(login(client_profile.user), order, 'ready')

    assert response.status_code == 302
    order.refresh_from_db()
    assert order.status == 'new'


def test_anonymous_cannot_change_order_status(order, http):
    response = set_status(http, order, 'ready')

    assert reverse('login') in response.url
    order.refresh_from_db()
    assert order.status == 'new'


def test_status_is_not_changed_by_get_request(order, master):
    login(master.user).get(reverse('update_order_status', args=[order.pk]), {'status': 'ready'})

    order.refresh_from_db()
    assert order.status == 'new'


# ---------- создание заказа: плохие данные ----------

def test_order_with_several_services_creates_lines(client_profile, repair_object, service):
    other = Service.objects.create(name='Другая', service_type=service.service_type, price=10)

    login(client_profile.user).post(reverse('create_order'), {
        'repair_object': repair_object.pk, 'services': [service.pk, other.pk]})

    assert OrderService.objects.filter(order=Order.objects.get()).count() == 2


@pytest.mark.parametrize('with_object, with_services', [(False, True), (True, False), (False, False)])
def test_order_not_created_without_object_or_services(client_profile, repair_object, service,
                                                      with_object, with_services):
    data = {}
    if with_object:
        data['repair_object'] = repair_object.pk
    if with_services:
        data['services'] = [service.pk]

    response = login(client_profile.user).post(reverse('create_order'), data)

    assert response.status_code == 200
    assert Order.objects.count() == 0


def test_order_page_requires_client_profile(admin_user):
    response = login(admin_user).get(reverse('create_order'))

    assert response.status_code == 302
    assert response.url == reverse('index')


# ---------- регистрация -> заказ -> выход ----------

def test_register_then_create_order_then_logout(http, service):
    # регистрация сразу входит в систему
    data = {'username': 'newbie', 'first_name': 'Анна', 'last_name': 'Ким',
            'password1': 'Testpass123!', 'password2': 'Testpass123!',
            'phone': PHONE, 'birth_date': '1995-05-05'}
    assert http.post(reverse('register'), data).status_code == 302
    client = Client.objects.get(user__username='newbie')

    # вещь клиенту добавляет администратор, затем клиент создаёт заказ
    item = RepairObject.objects.create(client=client, item_type='shoes', description='Туфли')
    http.post(reverse('create_order'), {'repair_object': item.pk, 'services': [service.pk]})
    assert Order.objects.filter(client=client, status='new').count() == 1

    # после выхода кабинет недоступен
    http.get(reverse('logout'))
    assert reverse('login') in http.get(reverse('client_dashboard')).url


@pytest.mark.parametrize('field, value', [
    ('phone', '123'),
    ('birth_date', date.today().isoformat()),  # родился сегодня
    ('username', ''),
    ('password2', 'другой пароль'),
])
def test_register_with_bad_data_creates_nothing(http, field, value):
    data = {'username': 'newbie', 'first_name': 'Анна', 'last_name': 'Ким',
            'password1': 'Testpass123!', 'password2': 'Testpass123!',
            'phone': PHONE, 'birth_date': '1995-05-05'}
    data[field] = value

    response = http.post(reverse('register'), data)

    assert response.status_code == 200
    assert User.objects.count() == 0


# ---------- корзина -> оплата ----------

def test_cart_flow_add_increase_pay(http, service):
    # добавить услугу дважды
    http.post(reverse('service_detail', args=[service.pk]))
    http.post(reverse('service_detail', args=[service.pk]))
    assert http.session['cart'] == {str(service.pk): 2}

    # сумма в корзине = полная цена x 2
    assert http.get(reverse('cart')).context['total'] == service.full_price() * 2

    # оплата очищает корзину
    response = http.post(reverse('payment'), {'card_number': '4111111111111111', 'card_name': 'IVAN'})
    assert response.status_code == 302
    assert http.session['cart'] == {}


def test_cart_decrease_to_zero_removes_item(http, service):
    http.post(reverse('service_detail', args=[service.pk]))

    http.post(reverse('cart_update', args=[service.pk]), {'action': 'decrease'})

    assert http.session['cart'] == {}


def test_cart_remove_deletes_item(http, service):
    http.post(reverse('service_detail', args=[service.pk]))

    http.post(reverse('cart_remove', args=[service.pk]))

    assert http.session['cart'] == {}


@pytest.mark.parametrize('number, name', [('', ''), ('4111', ''), ('', 'IVAN')])
def test_payment_with_incomplete_form_keeps_cart(http, service, number, name):
    http.post(reverse('service_detail', args=[service.pk]))

    response = http.post(reverse('payment'), {'card_number': number, 'card_name': name})

    assert response.status_code == 200
    assert http.session['cart'] == {str(service.pk): 1}


def test_payment_with_empty_cart_redirects_to_cart(http, db):
    response = http.get(reverse('payment'))

    assert response.url == reverse('cart')


# ---------- отзывы: создать -> изменить -> удалить ----------

def test_review_create_edit_delete(client_profile):
    http = login(client_profile.user)

    http.post(reverse('review_create'), {'rating': 4, 'text': 'Хорошо'})
    review = Review.objects.get()
    assert (review.user, review.rating) == (client_profile.user, 4)

    http.post(reverse('review_update', args=[review.pk]), {'rating': 5, 'text': 'Отлично'})
    review.refresh_from_db()
    assert (review.rating, review.text) == (5, 'Отлично')

    http.post(reverse('review_delete', args=[review.pk]))
    assert Review.objects.count() == 0


def test_review_with_wrong_rating_is_not_saved(client_profile):
    login(client_profile.user).post(reverse('review_create'), {'rating': 6, 'text': 'Много'})

    assert Review.objects.count() == 0


@pytest.mark.parametrize('action', ['review_update', 'review_delete'])
def test_user_cannot_change_foreign_review(client_profile, other_client, action):
    review = Review.objects.create(user=other_client.user, rating=3, text='Чужой')

    login(client_profile.user).post(reverse(action, args=[review.pk]), {'rating': 1, 'text': 'Взлом'})

    review.refresh_from_db()
    assert (review.rating, review.text) == (3, 'Чужой')


def test_superuser_can_delete_any_review(admin_user, other_client):
    review = Review.objects.create(user=other_client.user, rating=3, text='Чужой')

    login(admin_user).post(reverse('review_delete', args=[review.pk]))

    assert Review.objects.count() == 0


# ---------- администратор: услуги и статистика ----------

def test_admin_service_create_update_delete(admin_user, service):
    http = login(admin_user)
    data = {'name': 'Новая', 'service_type': service.service_type.pk, 'price': '11.00', 'duration_days': 2}

    http.post(reverse('service_create'), data)
    created = Service.objects.get(name='Новая')

    http.post(reverse('service_update', args=[created.pk]), {**data, 'price': '12.50'})
    created.refresh_from_db()
    assert str(created.price) == '12.50'

    http.post(reverse('service_delete', args=[created.pk]))
    assert not Service.objects.filter(pk=created.pk).exists()


@pytest.mark.parametrize('url_name', ['service_create', 'service_update', 'service_delete'])
def test_client_cannot_manage_services(client_profile, service, url_name):
    args = [] if url_name == 'service_create' else [service.pk]

    response = login(client_profile.user).post(reverse(url_name, args=args), {'name': 'X'})

    assert response.status_code == 302
    assert Service.objects.count() == 1


def test_statistics_counts_client_totals(admin_user, order):
    response = login(admin_user).get(reverse('statistics'))

    assert response.status_code == 200
    assert response.context['stats']['total_sum'] == order.total_price()
    assert response.context['statistics_chart']


def test_statistics_closed_for_client(client_profile):
    response = login(client_profile.user).get(reverse('statistics'))

    assert response.url == reverse('index')


def test_statistics_closed_for_anonymous(http, db):
    response = http.get(reverse('statistics'))

    assert reverse('login') in response.url


# ---------- вход ----------

@pytest.mark.parametrize('password, ok', [(PASSWORD, True), ('wrong', False), ('', False)])
def test_login_with_password(http, client_profile, password, ok):
    http.post(reverse('login'), {'username': 'client1', 'password': password})

    assert ('_auth_user_id' in http.session) is ok
