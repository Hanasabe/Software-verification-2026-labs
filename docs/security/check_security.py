"""Базовые проверки безопасности.

Запуск (на копии проекта, сервер с DEBUG по умолчанию и второй с DJANGO_DEBUG=0):
  python docs/security/check_security.py http://127.0.0.1:8001 http://127.0.0.1:8002 django.log
"""
import json
import os
import re
import sys

import requests

DEBUG_URL, PROD_URL, LOG = sys.argv[1], sys.argv[2], sys.argv[3]
results = []


def check(group, name, ok, info=''):
    results.append({'group': group, 'name': name, 'ok': bool(ok), 'info': info})
    print(('PASS ' if ok else 'FAIL ') + f'[{group}] {name} {info}')


def session(base, user=None, password=None):
    s = requests.Session()
    s.base = base
    if user:
        page = s.get(base + '/login/')
        s.post(base + '/login/', {'username': user, 'password': password, 'csrfmiddlewaretoken': token(page.text)})
    return s


def token(html):
    return re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html).group(1)


def post(s, path, data=None, page='/reviews/add/'):
    data = dict(data or {})
    data['csrfmiddlewaretoken'] = token(s.get(s.base + page).text)
    return s.post(s.base + path, data, allow_redirects=False)


# 1. Доступ без входа по прямому URL
G = '1. Без входа'
guest = session(DEBUG_URL)
for url in ['/dashboard/', '/dashboard/order/new/', '/master/', '/statistics/', '/services/new/', '/services/1/edit/',
            '/services/1/delete/', '/reviews/add/', '/reviews/3/edit/', '/reviews/3/delete/', '/admin/']:
    r = guest.get(DEBUG_URL + url, allow_redirects=False)
    check(G, f'GET {url}', r.status_code == 302 and 'login' in r.headers.get('Location', ''), f'код {r.status_code}')
r = post(guest, '/master/order/1/status/', {'status': 'ready'}, page='/login/')
check(G, 'POST /master/order/1/status/', r.status_code == 302 and 'login' in r.headers.get('Location', ''), f'код {r.status_code}')

# 2. Подмена идентификаторов (IDOR)
G = '2. IDOR'
c1 = session(DEBUG_URL, 'client1', 'client123')
c2 = session(DEBUG_URL, 'client2', 'client123')
m1 = session(DEBUG_URL, 'master1', 'master123')
admin_count = lambda: None
foreign = int(re.search(r'/reviews/(\d+)/', requests.get(DEBUG_URL + '/reviews/').text).group(1))  # любой отзыв
owner_page = requests.get(f'{DEBUG_URL}/reviews/{foreign}/').text
# отзыв чужого пользователя: берём отзыв, которого нет у client2
mine2 = session(DEBUG_URL, 'client2', 'client123')
r = mine2.get(f'{DEBUG_URL}/reviews/add/')
rid = None
for i in range(1, 30):
    page = requests.get(f'{DEBUG_URL}/reviews/{i}/')
    if page.status_code == 200 and 'client1' in page.text:
        rid = i
        break
if rid:
    r = c2.get(f'{DEBUG_URL}/reviews/{rid}/edit/', allow_redirects=False)
    check(G, f'Чужой отзыв №{rid}: открыть редактирование', r.status_code in (302, 403, 404) and 'Сохранить' not in r.text, f'код {r.status_code}')
    r = post(c2, f'/reviews/{rid}/delete/')
    after = requests.get(f'{DEBUG_URL}/reviews/{rid}/').status_code
    check(G, f'Чужой отзыв №{rid}: удаление', after == 200, f'отзыв после попытки: код {after}')
else:
    check(G, 'Найден отзыв client1 для проверки', False, 'нет отзывов client1')
r = post(m1, '/master/order/2/status/', {'status': 'ready'}, page='/master/')
check(G, 'Мастер меняет статус заказа другого мастера (№2)', r.status_code == 404, f'код {r.status_code}')
r = post(c1, '/master/order/1/status/', {'status': 'issued'}, page='/dashboard/order/new/')
check(G, 'Клиент меняет статус заказа', r.status_code in (302, 403, 404), f'код {r.status_code}')
base = c1.get(DEBUG_URL + '/dashboard/').text
for q in ['?client=2', '?client_id=2', '?user=2', '?id=2']:
    check(G, f'Кабинет клиента с параметром {q} не меняется', c1.get(DEBUG_URL + '/dashboard/' + q).text == base)
# вещь другого клиента в форме заказа
other_obj = c2.get(DEBUG_URL + '/dashboard/order/new/').text
m = re.search(r'<option value="(\d+)"[^>]*>', other_obj[other_obj.find('id_repair_object'):])
if m:
    before = c1.get(DEBUG_URL + '/dashboard/').text.count('<tr')
    r = post(c1, '/dashboard/order/new/', {'repair_object': m.group(1), 'services': '1'}, page='/dashboard/order/new/')
    after = c1.get(DEBUG_URL + '/dashboard/').text.count('<tr')
    check(G, 'Заказ на вещь другого клиента (repair_object=чужой id)', after == before, f'строк до {before}, после {after}')

# 3. Сообщения об ошибках
G = '3. Ошибки'
LEAK = ['Traceback', 'Exception Value', 'Request Method', '/home/', 'site-packages', 'SELECT ', 'settings.py', 'urlpatterns']
for name, base_url in [('DEBUG включён (настройка по умолчанию)', DEBUG_URL), ('DJANGO_DEBUG=0', PROD_URL)]:
    for path in ['/services/?category=abc', '/no-such-page/']:
        r = requests.get(base_url + path)
        leaked = [w for w in LEAK if w in r.text]
        check(G, f'{name}: {path} (код {r.status_code})', not leaked, 'раскрыто: ' + ', '.join(leaked) if leaked else '')

# 4. Журнал
G = '4. Журнал'
log = open(LOG, encoding='utf-8').read()
for label, pat in [('вход пользователя', 'User logged in'), ('выход', 'User logged out'), ('создание заказа', 'Order created'),
                   ('смена статуса', 'status updated'), ('создание отзыва', 'Review created'),
                   ('ошибка 500 с трассировкой', 'Traceback')]:
    check(G, f'В журнале есть запись: {label}', pat in log)
before = len(open(LOG, encoding='utf-8').read())
requests.post(DEBUG_URL + '/login/', {'username': 'client1', 'password': 'bad', 'csrfmiddlewaretoken': token(requests.get(DEBUG_URL + '/login/').text)})
check(G, 'Неудачный вход попадает в журнал', len(open(LOG, encoding='utf-8').read()) > before + 0 and 'client1' in open(LOG, encoding='utf-8').read()[before:])

json.dump(results, open(os.path.join(os.path.dirname(__file__), 'results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
