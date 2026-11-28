import pytest

from shop.models import Client, Order, RepairObject, Review, Service
from shop.tests.conftest import PHONE

pytestmark = pytest.mark.django_db

GOOD = {'username': 'anna', 'first_name': 'Анна', 'last_name': 'Ким',
        'password1': 'Testpass123!', 'password2': 'Testpass123!',
        'phone': PHONE, 'birth_date': '1995-05-05'}


def set_status(web, order, status):
    return web.post(f'/master/order/{order.pk}/status/', {'status': status})


def test_order_lifecycle(cust, mast, svc, login):
    obj = RepairObject.objects.create(client=cust, item_type='shoes', description='Ботинки')
    owner, master = login(cust.user), login(mast.user)

    owner.post('/dashboard/order/new/', {'repair_object': obj.pk, 'services': [svc.pk]})
    order = Order.objects.get()
    assert order.status == 'new'

    order.master = mast
    order.save()
    for status, text in [('in_progress', 'В работе'), ('ready', 'Готов'), ('issued', 'Выдан')]:
        set_status(master, order, status)
        order.refresh_from_db()
        assert order.status == status
        assert text in owner.get('/dashboard/').content.decode()


@pytest.mark.parametrize('path, final', [
    (['in_progress', 'cancelled'], 'cancelled'),
    (['cancelled'], 'cancelled'),
    (['in_progress', 'ready'], 'ready'),
])
def test_status_path(order, login, path, final):
    web = login(order.master.user)

    for status in path:
        set_status(web, order, status)

    order.refresh_from_db()
    assert order.status == final


@pytest.mark.parametrize('status', ['', 'done', 'READY'])
def test_bad_status(order, login, status):
    set_status(login(order.master.user), order, status)

    order.refresh_from_db()
    assert order.status == 'new'


@pytest.mark.parametrize('who, code', [('mast2', 404), ('cust', 302), ('anon', 302)])
def test_status_forbidden(order, mast2, login, client, who, code):
    web = {'mast2': login(mast2.user), 'cust': login(order.client.user), 'anon': client}[who]

    response = set_status(web, order, 'ready')

    order.refresh_from_db()
    assert response.status_code == code
    assert order.status == 'new'


def test_register_and_order(client, svc):
    client.post('/register/', GOOD)
    cust = Client.objects.get(user__username='anna')
    obj = RepairObject.objects.create(client=cust, item_type='shoes', description='Туфли')

    client.post('/dashboard/order/new/', {'repair_object': obj.pk, 'services': [svc.pk]})
    client.get('/logout/')

    assert Order.objects.filter(client=cust, status='new').count() == 1
    assert '/login/' in client.get('/dashboard/').url


@pytest.mark.parametrize('bad', [{'phone': '123'}, {'birth_date': '2020-01-01'}, {'password2': 'other'}])
def test_register_bad_data(client, bad):
    page = client.post('/register/', {**GOOD, **bad})

    assert page.status_code == 200
    assert Client.objects.count() == 0


@pytest.mark.parametrize('with_obj, with_svc', [(False, True), (True, False)])
def test_order_missing_data(cust, svc, login, with_obj, with_svc):
    obj = RepairObject.objects.create(client=cust, item_type='shoes', description='Ботинки')
    data = {}
    if with_obj:
        data['repair_object'] = obj.pk
    if with_svc:
        data['services'] = [svc.pk]

    login(cust.user).post('/dashboard/order/new/', data)

    assert Order.objects.count() == 0


def test_cart_and_payment(client, svc):
    client.post(f'/catalog/{svc.pk}/')
    client.post(f'/catalog/{svc.pk}/')
    assert client.get('/cart/').context['total'] == 50

    client.post(f'/cart/update/{svc.pk}/', {'action': 'decrease'})
    assert client.get('/cart/').context['total'] == 25

    client.post('/payment/', {'card_number': '', 'card_name': ''})
    assert client.session['cart'] == {str(svc.pk): 1}

    client.post('/payment/', {'card_number': '4111', 'card_name': 'IVAN'})
    assert client.session['cart'] == {}


def test_payment_empty_cart(client, db):
    response = client.get('/payment/')

    assert response.url == '/cart/'


def test_review(cust, login):
    web = login(cust.user)

    web.post('/reviews/add/', {'rating': 4, 'text': 'ok'})
    review = Review.objects.get()
    web.post(f'/reviews/{review.pk}/edit/', {'rating': 5, 'text': 'top'})
    review.refresh_from_db()
    assert review.rating == 5

    web.post(f'/reviews/{review.pk}/delete/')
    assert Review.objects.count() == 0


@pytest.mark.parametrize('rating', [0, 6])
def test_review_bad_rating(cust, login, rating):
    login(cust.user).post('/reviews/add/', {'rating': rating, 'text': 'ok'})

    assert Review.objects.count() == 0


def test_review_foreign(cust, mast, login):
    review = Review.objects.create(user=mast.user, rating=3, text='x')

    login(cust.user).post(f'/reviews/{review.pk}/delete/')

    assert Review.objects.count() == 1


def test_service_admin(admin_client, svc):
    data = {'name': 'Новая', 'service_type': svc.service_type.pk, 'price': '10', 'duration_days': 1}

    admin_client.post('/services/new/', data)
    new = Service.objects.get(name='Новая')
    admin_client.post(f'/services/{new.pk}/edit/', {**data, 'price': '12'})
    new.refresh_from_db()
    assert new.price == 12

    admin_client.post(f'/services/{new.pk}/delete/')
    assert not Service.objects.filter(pk=new.pk).exists()


def test_service_client_denied(cust, svc, login):
    login(cust.user).post(f'/services/{svc.pk}/delete/')

    assert Service.objects.count() == 1


def test_statistics(admin_client, order):
    page = admin_client.get('/statistics/')

    assert page.status_code == 200
    assert page.context['statistics_chart']


def test_statistics_denied(cust, login):
    page = login(cust.user).get('/statistics/')

    assert page.status_code == 302


@pytest.mark.parametrize('password, ok', [('pass', True), ('wrong', False)])
def test_login(cust, client, password, ok):
    client.post('/login/', {'username': 'c1', 'password': password})

    assert ('_auth_user_id' in client.session) is ok
