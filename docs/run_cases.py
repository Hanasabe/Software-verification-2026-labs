"""Выполнение тест-кейсов из docs/test_cases.md в браузере (Playwright) со скриншотами.

Запуск: python docs/run_cases.py http://127.0.0.1:8000 db.sqlite3 docs/screenshots
Сервер должен быть запущен на копии проекта с БД из архива (команда runserver).
Скрипт меняет данные в БД, поэтому запускать только на копии.
"""
import json
import re
import sqlite3
import sys
from datetime import date

from playwright.sync_api import sync_playwright

BASE, DB, SHOTS = sys.argv[1], sys.argv[2], sys.argv[3]
BROWSER = '/opt/pw-browsers/chromium'
PASS, FAIL = 'PASS', 'FAIL'


def sql(query, *args):
    con = sqlite3.connect(DB)
    try:
        rows = con.execute(query, args).fetchall()
        con.commit()
        return rows
    finally:
        con.close()


def one(query, *args):
    return sql(query, *args)[0][0]


def note(p, text):
    """Пишет результат проверки на странице, чтобы он попал на скриншот."""
    p.evaluate("t => { const d = document.createElement('div');"
               "d.style = 'background:#ffd;border:2px solid #c90;padding:6px;font:14px monospace';"
               "d.textContent = t; document.body.prepend(d); }", text)


def body(p):
    return p.inner_text('body')


def login(p, user, password):
    p.goto(BASE + '/login/')
    p.fill('#id_username', user)
    p.fill('#id_password', password)
    p.click('button[type=submit]')


def post(p, url, data):
    """POST из страницы с CSRF-токеном. Возвращает (статус, итоговый адрес)."""
    return p.evaluate("""async ([url, data]) => {
        const token = document.cookie.split('; ').find(c => c.startsWith('csrftoken=')).split('=')[1];
        const body = new URLSearchParams(data);
        const r = await fetch(url, {method: 'POST', body, headers: {'X-CSRFToken': token}});
        return [r.status, r.url];
    }""", [url, data])


def status_of(order_id):
    return one('select status from shop_order where id=?', order_id)


def set_status_ui(p, order_id, label):
    p.goto(BASE + '/master/')
    row = p.locator('tr', has=p.locator(f'select[aria-label="Статус заказа {order_id}"]'))
    row.locator('select').select_option(label=label)
    row.locator('button').click()


def fill_register(p, username, phone='+375 (29) 111-22-33', birth='1995-05-05'):
    p.goto(BASE + '/register/')
    for field, value in [('username', username), ('first_name', 'Анна'), ('last_name', 'Ким'),
                         ('password1', 'Testpass123!'), ('password2', 'Testpass123!'),
                         ('phone', phone), ('birth_date', birth), ('address', 'Минск')]:
        p.fill(f'#id_{field}', value)
    p.click('button[type=submit]')


def add_to_cart(p, service_id=1):
    p.goto(f'{BASE}/catalog/{service_id}/')
    p.click('text=Добавить в корзину')


def pay_form(p, name='IVAN IVANOV', number='4111 1111 1111 1111'):
    p.goto(BASE + '/payment/')
    p.fill('#id_card_name', name)
    p.fill('#id_card_number', number)
    p.fill('#id_card_expiry', '2030-12')
    p.fill('#id_card_cvc', '123')
    p.check('#id_agree')
    p.click('button[type=submit]')


def create_order(p, services, promo_code=None):
    p.goto(BASE + '/dashboard/order/new/')
    p.select_option('#id_repair_object', index=0)
    if services:
        p.select_option('#id_services', [str(s) for s in services])
    if promo_code:
        p.select_option('#id_promo_code', str(one('select id from shop_promocode where code=?', promo_code)))
    p.fill('#id_notes', 'Тест')
    p.click('button[type=submit]')


# ---------------------------------------------------------------- тест-кейсы
# Каждая функция получает страницу p и возвращает (фактический результат, прошёл ли).

def tc01(p):
    pages = ['/', '/about/', '/news/', '/glossary/', '/contacts/', '/vacancies/', '/reviews/', '/promo/', '/services/']
    codes = [p.goto(BASE + u).status for u in pages]
    note(p, f'Коды ответов: {codes}')
    return f'Коды ответов: {codes}', all(c == 200 for c in codes)


def tc02(p):
    p.goto(BASE + '/catalog/1/')
    price = one('select price from shop_service where id=1')
    found = bool(re.search(r'20[.,]00', body(p)))
    note(p, f'Работа {price}, с запчастями ожидается 20.00; на странице найдено: {found}')
    return f'Работа {price}, полная цена 20.00 {"показана" if found else "не найдена"}', found


def _names(where, *args):
    return [r[0] for r in sql(f'select name from shop_service where {where}', *args)]


def tc03(p):
    p.goto(BASE + '/services/?q=молни')
    t = body(p)
    ok = 'Замена молнии на ботинке' in t and 'Покраска туфель' not in t
    return 'Показаны только услуги с «молни»' if ok else 'Список не совпал с ожидаемым', ok


def tc04(p):
    p.goto(BASE + '/services/?q=ааааааа')
    ok = 'Замена' not in body(p) and 'Покраска' not in body(p)
    return 'Услуги не показаны, страница открылась' if ok else 'Услуги показаны', ok


def tc05(p):
    cat = one("select id from shop_repaircategory where name='Одежда'")
    p.goto(f'{BASE}/services/?category={cat}')
    t = body(p)
    mine = [n for (n,) in sql('select s.name from shop_service s join shop_servicetype t on s.service_type_id=t.id '
                              'where t.category_id=?', cat)]
    other = [n for (n,) in sql('select s.name from shop_service s join shop_servicetype t on s.service_type_id=t.id '
                               'where t.category_id!=?', cat)]
    ok = all(n in t for n in mine) and not any(n in t for n in other)
    return 'Только услуги категории «Одежда»' if ok else 'Список не совпал', ok


def tc06(p):
    r = p.goto(BASE + '/services/?category=abc')
    note(p, f'Код ответа: {r.status}')
    return f'Код ответа {r.status} (ожидалось не 500)', r.status != 500


def tc07(p):
    p.goto(BASE + '/services/?sort=price_desc')
    t = body(p)
    names = _names('1=1 order by price desc')
    pos = [t.index(n) for n in names if n in t]
    ok = pos == sorted(pos) and len(pos) > 3
    return 'Услуги идут от дорогих к дешёвым' if ok else 'Порядок неверный', ok


def tc08(p):
    fill_register(p, 'tcuser1')
    ok = 'Выйти' in body(p) and one("select count(*) from auth_user where username='tcuser1'") == 1
    return 'Клиент создан, вход выполнен автоматически' if ok else 'Регистрация не прошла', ok


def tc09(p):
    fill_register(p, 'tcuser2', phone='123')
    ok = '/register/' in p.url and one("select count(*) from auth_user where username='tcuser2'") == 0
    return 'Регистрация отклонена, пользователь не создан' if ok else 'Телефон принят', ok


def tc10(p):
    today = date.today()
    fill_register(p, 'tcuser3', birth=today.replace(year=today.year - 10).isoformat())
    ok = '/register/' in p.url and one("select count(*) from auth_user where username='tcuser3'") == 0
    return 'Регистрация отклонена, пользователь не создан' if ok else 'Возраст принят', ok


def tc11(p):
    today = date.today()
    fill_register(p, 'tcuser4', birth=today.replace(year=today.year - 18).isoformat())
    ok = one("select count(*) from auth_user where username='tcuser4'") == 1
    return 'Клиент 18 лет сегодня зарегистрирован' if ok else 'Регистрация отклонена', ok


def tc12(p):
    login(p, 'client1', 'client123')
    logged_in = 'Выйти' in body(p)
    p.click('text=Выйти')
    ok = logged_in and 'Войти' in body(p)
    return 'Вход выполнен, после выхода снова видна ссылка «Войти»' if ok else 'Вход или выход не работает', ok


def tc13(p):
    login(p, 'client1', 'wrong-password')
    ok = '/login/' in p.url and 'Выйти' not in body(p)
    return 'Вход не выполнен, показана ошибка' if ok else 'Вход выполнен с неверным паролем', ok


def tc14(p):
    add_to_cart(p)
    add_to_cart(p)
    p.goto(BASE + '/cart/')
    qty2 = '40' in body(p).replace(',', '.')  # 2 x 20.00
    p.click('button[value=decrease]')
    qty1 = '20,00' in p.locator('tr', has_text='Итого').inner_text()
    p.click('text=Удалить')
    empty = 'Итого' not in body(p)
    return f'Количество 2: {qty2}, после «−» итого 20,00: {qty1}, после «Удалить» корзина пуста: {empty}', qty2 and qty1 and empty


def tc15(p):
    p.goto(BASE + '/payment/')
    return f'Переход на {p.url.replace(BASE, "")}', p.url.endswith('/cart/')


def tc16(p):
    add_to_cart(p)
    p.goto(BASE + '/payment/')
    p.click('button[type=submit]')
    p.goto(BASE + '/cart/')
    ok = 'Итого' in body(p)
    return 'Оплата не прошла, услуга осталась в корзине' if ok else 'Корзина очищена без оплаты', ok


def tc17(p):
    add_to_cart(p)
    pay_form(p)
    p.goto(BASE + '/cart/')
    ok = 'Итого' not in body(p)
    return 'Оплата прошла, корзина пуста' if ok else 'Корзина не очищена', ok


def tc18(p):
    login(p, 'client1', 'client123')
    before = one('select count(*) from shop_order')
    create_order(p, [1])
    new_id = one('select max(id) from shop_order')
    ok = one('select count(*) from shop_order') == before + 1 and status_of(new_id) == 'new'
    p.goto(BASE + '/dashboard/')
    return f'Создан заказ №{new_id}, статус «Новый»' if ok else 'Заказ не создан', ok


def tc19(p):
    login(p, 'client1', 'client123')
    before = one('select count(*) from shop_order')
    create_order(p, [])
    ok = one('select count(*) from shop_order') == before
    return 'Заказ не создан' if ok else 'Заказ создан без услуг', ok


def tc20(p):
    sql("insert into shop_promocode (code, discount_percent, valid_from, valid_to, is_archive, description) "
        "values ('TEST10', 10, '2020-01-01', '2099-01-01', 0, 'тест')")
    login(p, 'client1', 'client123')
    create_order(p, [1], 'TEST10')
    p.goto(BASE + '/dashboard/')
    row = p.locator('tbody tr').first.inner_text()
    ok = bool(re.search(r'18[.,]00', row))
    note(p, f'Первая строка: {row}')
    return 'Сумма заказа 18,00 руб. (скидка 10% применена)' if ok else f'Сумма не 18.00: {row}', ok


def tc21(p):
    login(p, 'client1', 'client123')
    create_order(p, [1], 'SALE10')  # SALE10 просрочен
    p.goto(BASE + '/dashboard/')
    row = p.locator('tbody tr').first.inner_text()
    ok = bool(re.search(r'20[.,]00', row))
    note(p, f'Первая строка: {row}')
    return 'Сумма 20.00, скидка не применена' if ok else f'Скидка применена: {row}', ok


def tc22(p):
    login(p, 'client1', 'client123')
    p.goto(BASE + '/dashboard/')
    rows = p.locator('tbody tr').count()
    expected = one("select count(*) from shop_order o join shop_client c on o.client_id=c.id "
                   "join auth_user u on c.user_id=u.id where u.username='client1'")
    return f'Строк в таблице {rows}, заказов клиента в БД {expected}', rows == expected


def tc23(p):
    login(p, 'master1', 'master123')
    p.goto(BASE + '/master/')
    rows = p.locator('tbody tr').count()
    expected = one("select count(*) from shop_order o join shop_master m on o.master_id=m.id "
                   "join auth_user u on m.user_id=u.id where u.username='master1'")
    set_status_ui(p, 1, 'В работе')
    ok = rows == expected and status_of(1) == 'in_progress'
    return f'Строк {rows} из {expected} своих; заказ №1 теперь «{status_of(1)}»', ok


def tc24(p):
    login(p, 'master1', 'master123')
    p.goto(BASE + '/master/')
    before = status_of(2)  # заказ №2 назначен master2
    code, _ = post(p, '/master/order/2/status/', {'status': 'ready'})
    note(p, f'POST статуса чужого заказа: код {code}')
    return f'Код ответа {code}, статус заказа №2 «{status_of(2)}»', code == 404 and status_of(2) == before


def tc25(p):
    login(p, 'client1', 'client123')
    p.goto(BASE + '/dashboard/')
    before = status_of(1)
    post(p, '/master/order/1/status/', {'status': 'issued'})
    note(p, f'Статус заказа №1 до: {before}, после: {status_of(1)}')
    return f'Статус остался «{status_of(1)}»', status_of(1) == before


def tc26(p):
    login(p, 'master1', 'master123')
    seen = []
    for label, code in [('В работе', 'in_progress'), ('Готов', 'ready'), ('Выдан', 'issued')]:
        set_status_ui(p, 1, label)
        seen.append(status_of(1))
    p.goto(BASE + '/master/')
    return f'Статусы по шагам: {seen}', seen == ['in_progress', 'ready', 'issued']


def tc27(p):
    login(p, 'master1', 'master123')
    set_status_ui(p, 1, 'Новый')  # заказ №1 уже «Выдан»
    p.goto(BASE + '/master/')
    note(p, f'Статус заказа №1 после попытки вернуть в «Новый»: {status_of(1)}')
    return f'Статус заказа №1 стал «{status_of(1)}»', status_of(1) == 'issued'


def tc28(p):
    login(p, 'client1', 'client123')
    p.goto(BASE + '/reviews/add/')
    p.select_option('#id_rating', '5')
    p.fill('#id_text', 'Отличный ремонт, спасибо')
    p.click('button[type=submit]')
    p.goto(BASE + '/reviews/')
    ok = 'Отличный ремонт, спасибо' in body(p)
    return 'Отзыв добавлен и виден в списке' if ok else 'Отзыва нет в списке', ok


def tc29(p):
    login(p, 'client1', 'client123')
    p.goto(BASE + '/reviews/add/')
    before = one('select count(*) from shop_review')
    code, _ = post(p, '/reviews/add/', {'rating': '6', 'text': 'оценка шесть'})
    ok = one('select count(*) from shop_review') == before
    note(p, f'POST с оценкой 6: код {code}, отзывов до {before}, после {one("select count(*) from shop_review")}')
    return 'Отзыв с оценкой 6 не сохранён' if ok else 'Отзыв с оценкой 6 сохранён', ok


def tc30(p):
    login(p, 'client1', 'client123')
    foreign = one("select r.id from shop_review r join auth_user u on r.user_id=u.id where u.username!='client1' limit 1")
    p.goto(BASE + '/reviews/')
    post(p, f'/reviews/{foreign}/delete/', {})
    ok = one('select count(*) from shop_review where id=?', foreign) == 1
    note(p, f'Чужой отзыв №{foreign} {"остался" if ok else "удалён"}')
    return f'Чужой отзыв №{foreign} {"остался" if ok else "удалён"}', ok


def tc31(p):
    p.goto(BASE + '/promo/')
    codes = [c.strip() for c in p.locator('#active-title ~ table tbody th').all_inner_texts()]
    expired = [c for c in codes if one('select valid_to < date("now") from shop_promocode where code=?', c)]
    note(p, f'В «Действующие»: {codes}. Из них просрочено: {expired}')
    return f'В «Действующие» {len(codes)} кодов, просрочено {len(expired)}: {expired}', not expired


def tc32(p):
    login(p, 'admin', 'admin123')
    p.goto(BASE + '/services/new/')
    p.fill('#id_name', 'Тестовая услуга')
    p.select_option('#id_service_type', index=1)
    p.fill('#id_price', '11.00')
    if p.locator('#id_duration_days').count():
        p.fill('#id_duration_days', '2')
    p.click('button[type=submit]')
    sid = one("select id from shop_service where name='Тестовая услуга'")
    p.goto(f'{BASE}/services/{sid}/edit/')
    p.fill('#id_price', '12.50')
    p.click('button[type=submit]')
    price = one('select price from shop_service where id=?', sid)
    p.goto(f'{BASE}/services/{sid}/delete/')
    p.click('button[type=submit]')
    gone = one('select count(*) from shop_service where id=?', sid) == 0
    p.goto(BASE + '/services/')
    return f'Создана, цена изменена на {price}, удалена: {gone}', float(price) == 12.5 and gone


def tc33(p):
    login(p, 'client1', 'client123')
    p.goto(BASE + '/services/new/')
    return f'Адрес после перехода: {p.url.replace(BASE, "")}', '/services/new/' not in p.url


def tc34(p):
    login(p, 'admin', 'admin123')
    p.goto(BASE + '/statistics/')
    t = body(p)
    ok = all(w in t for w in ['Общая выручка', 'Среднее по клиентам', 'Медиана', 'Мода']) and p.locator('img').count() > 0
    return 'Показаны среднее, медиана, мода и график' if ok else 'Статистика неполная', ok


def tc35(p):
    login(p, 'client1', 'client123')
    p.goto(BASE + '/statistics/')
    return f'Адрес после перехода: {p.url.replace(BASE, "")}', '/statistics/' not in p.url


def tc36(p):
    login(p, 'admin', 'admin123')
    r = p.goto(BASE + '/admin/')
    return f'Код ответа {r.status}', r.status == 200 and 'Django' in body(p)


def tc37(p):
    p.goto(BASE + '/dashboard/')
    return f'Адрес после перехода: {p.url.replace(BASE, "")}', '/login/' in p.url


def tc38(p):
    login(p, 'client1', 'client123')
    r = p.goto(BASE + '/')
    return f'Код ответа {r.status}, погода недоступна, страница открылась', r.status == 200


RUNNERS = {k: v for k, v in globals().items() if re.fullmatch(r'tc\d\d', k)}

if __name__ == '__main__':
    results = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=BROWSER, args=['--no-sandbox'])
        for name in sorted(RUNNERS):
            tc_id = 'TC-' + name[2:]
            ctx = browser.new_context(viewport={'width': 1100, 'height': 800}, locale='ru-RU')
            page = ctx.new_page()
            try:
                actual, ok = RUNNERS[name](page)
            except Exception as exc:  # ошибка самого прогона считается провалом
                actual, ok = f'Ошибка выполнения: {type(exc).__name__}: {str(exc)[:150]}', False
            tall = page.evaluate('document.body.scrollHeight') > 3000  # страница ошибки очень длинная
            page.screenshot(path=f'{SHOTS}/{tc_id}.png', full_page=not tall)
            ctx.close()
            results[tc_id] = {'actual': actual, 'status': PASS if ok else FAIL}
            print(tc_id, results[tc_id]['status'], actual)
        browser.close()
    json.dump(results, open(SHOTS + '/../results.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
