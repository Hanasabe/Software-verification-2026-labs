"""Нагрузочное тестирование сайта (Locust).

Базовый прогон выполняется отдельно для каждого типа пользователя: ... Guest, ... Client, ... Master.
Профиль задаётся переменной LOAD_PROFILE: baseline, load или stress.
Пример: LOAD_PROFILE=load locust -f docs/load/locustfile.py --headless --host http://127.0.0.1:8000 --csv docs/load/load
"""
import os
import random
import re

from locust import HttpUser, LoadTestShape, between, task

CLIENTS = [f'client{i}' for i in range(1, 11)]


def csrf_headers(user):
    return {'X-CSRFToken': user.client.cookies.get('csrftoken', '')}


def login(user, username, password):
    user.client.get('/login/', name='/login/ (форма)')
    user.client.post('/login/', {'username': username, 'password': password},
                     headers=csrf_headers(user), name='/login/ (вход)')


class Guest(HttpUser):
    """Гость: смотрит каталог, карточки, поиск, промокоды, отзывы."""
    weight = 6
    wait_time = between(1, 3)

    @task(3)
    def index(self):
        self.client.get('/', name='/')

    @task(4)
    def catalog(self):
        self.client.get('/services/', name='/services/')

    @task(3)
    def service_card(self):
        self.client.get(f'/catalog/{random.randint(1, 10)}/', name='/catalog/[id]/')

    @task(2)
    def search(self):
        self.client.get('/services/?q=замена', name='/services/?q=')

    @task(1)
    def promo(self):
        self.client.get('/promo/', name='/promo/')

    @task(1)
    def reviews(self):
        self.client.get('/reviews/', name='/reviews/')


class Client(HttpUser):
    """Клиент: входит, смотрит кабинет и каталог, кладёт в корзину, иногда создаёт заказ."""
    weight = 3
    wait_time = between(1, 3)

    def on_start(self):
        login(self, random.choice(CLIENTS), 'client123')

    @task(4)
    def dashboard(self):
        self.client.get('/dashboard/', name='/dashboard/')

    @task(3)
    def catalog(self):
        self.client.get('/services/', name='/services/')

    @task(2)
    def cart(self):
        sid = random.randint(1, 10)
        self.client.get(f'/catalog/{sid}/', name='/catalog/[id]/')
        self.client.post(f'/catalog/{sid}/', headers=csrf_headers(self), name='/catalog/[id]/ (в корзину)')
        self.client.get('/cart/', name='/cart/')

    @task(1)
    def create_order(self):
        page = self.client.get('/dashboard/order/new/', name='/dashboard/order/new/ (форма)')
        match = re.search(r'id="id_repair_object".*?<option value="(\d+)"', page.text, re.S)
        if not match:
            return
        self.client.post('/dashboard/order/new/', {'repair_object': match.group(1), 'services': random.randint(1, 10),
                                                   'notes': 'нагрузка'},
                         headers=csrf_headers(self), name='/dashboard/order/new/ (создать)')


class Master(HttpUser):
    """Мастер: смотрит свои заказы и меняет статус."""
    weight = 1
    wait_time = between(1, 3)

    def on_start(self):
        login(self, random.choice(['master1', 'master2']), 'master123')

    orders = []

    @task(4)
    def dashboard(self):
        page = self.client.get('/master/', name='/master/')
        self.orders = re.findall(r'aria-label="Статус заказа (\d+)"', page.text)  # только свои заказы

    @task(1)
    def change_status(self):
        if self.orders:
            self.client.post(f'/master/order/{random.choice(self.orders)}/status/',
                             {'status': random.choice(['in_progress', 'ready'])},
                             headers=csrf_headers(self), name='/master/order/[id]/status/')


# (конец этапа в секундах, число пользователей, скорость набора пользователей в секунду)
PROFILES = {
    'baseline': [(40, 1, 1)],
    'load': [(30, 20, 1), (210, 20, 1)],
    # стресс: ступени по 20 пользователей каждые 40 секунд, затем снижение до 10 для проверки восстановления
    'stress': [(40 * i, 20 * i, 20) for i in range(1, 13)] + [(480 + 100, 10, 20)],
}


class Shape(LoadTestShape):
    def tick(self):
        t = self.get_run_time()
        for end, users, rate in PROFILES[os.environ.get('LOAD_PROFILE', 'load')]:
            if t < end:
                return users, rate
        return None
