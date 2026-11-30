"""Собирает docs/traceability.md. Запуск: python docs/make_traceability.py"""
import re
from pathlib import Path

D = Path(__file__).parent
FR = [f'FR{i}' for i in range(1, 18)]
NFR = [f'NFR{i}' for i in range(1, 9)]
REQS = FR + NFR

# ЛР3: тест-кейсы читаем из test_cases.md
tc = {r: [] for r in REQS}
for line in (D / 'test_cases.md').read_text(encoding='utf-8').splitlines():
    m = re.match(r'\| (TC-\d+) \| \S+ \| (\S+) \|', line)
    if m:
        tc[m.group(2)].append(m.group(1))

# ЛР2: автотесты pytest (shop/tests, по именам тестов)
py = {
    'FR3': 'test_catalog', 'FR5': 'test_register_form, test_register_and_order, test_register_bad_data',
    'FR6': 'test_phone, test_client_save, test_register_bad_data', 'FR7': 'test_age, test_client_save, test_register_bad_data',
    'FR8': 'test_login', 'FR9': 'test_cart_and_payment', 'FR10': 'test_cart_and_payment, test_payment_empty_cart',
    'FR11': 'test_order_total, test_total_with_promo, test_order_lifecycle, test_order_missing_data',
    'FR12': 'test_order_lifecycle, test_status_path, test_bad_status, test_status_forbidden',
    'FR13': 'test_review, test_review_bad_rating, test_review_foreign', 'FR14': 'test_promo_active',
    'FR15': 'test_service_admin, test_service_client_denied', 'FR16': 'test_statistics, test_statistics_denied, test_chart_*',
    'FR17': 'test_weather_*, test_index_with_api, test_index_api_down', 'NFR2': 'test_weather_error, test_index_api_down',
    'NFR3': 'test_status_forbidden, test_statistics_denied',
}
# ЛР4
l4 = {
    'FR1': 'вёрстка, API-1', 'FR2': 'API-1', 'FR3': 'API-1, UI', 'FR4': 'API-1', 'FR5': 'API-2, UI', 'FR6': 'API-2, UI',
    'FR7': 'API-2', 'FR8': 'API-2, UI', 'FR9': 'API-3, UI', 'FR10': 'API-3, UI', 'FR11': 'API-4, UI, безопасность',
    'FR12': 'API-6, UI, безопасность', 'FR13': 'API-5, UI, безопасность', 'FR15': 'API-7', 'FR16': 'API-7',
    'NFR3': 'API-8, безопасность', 'NFR5': 'безопасность',
}
# ЛР5
l5 = {'NFR1': 'нагрузочный', 'NFR7': 'нагрузочный, стрессовый', 'NFR8': 'ruff'}
# дефекты (ISSUES.md) и важность: 3 высокая, 2 средняя, 1 низкая
defects = {
    'FR4': [('ISSUE-2', 1)], 'FR11': [('ISSUE-8', 3)], 'FR12': [('ISSUE-3', 2)], 'FR14': [('ISSUE-1', 1)],
    'NFR1': [('ISSUE-12', 1)], 'NFR5': [('ISSUE-10', 1)], 'NFR7': [('ISSUE-12', 1)],
}
no_req_defects = 'ISSUE-4, ISSUE-5, ISSUE-6, ISSUE-7 (вёрстка), ISSUE-9, ISSUE-11 (безопасность)'

out = ['# Матрица трассируемости', '',
       'Требования: docs/requirements.md. Работы: ЛР2 автотесты (pytest), ЛР3 тест-кейсы, ЛР4 (API, безопасность, UI, вёрстка), ЛР5 (нагрузка, ruff). '
       'Таблица собирается скриптом docs/make_traceability.py.', '',
       '| Требование | ТК (ЛР3) | pytest (ЛР2) | ЛР4 | ЛР5 | Дефекты |', '|---|---|---|---|---|---|']
for r in REQS:
    d = ', '.join(i for i, _ in defects.get(r, [])) or '-'
    out.append(f"| {r} | {', '.join(tc.get(r, [])) or '-'} | {py.get(r, '-')} | {l4.get(r, '-')} | {l5.get(r, '-')} | {d} |")

n = len(REQS)
by_tc = [r for r in REQS if tc[r]]
by_any = [r for r in REQS if tc[r] or r in py or r in l4 or r in l5]
fr_tc = [r for r in FR if tc[r]]
no_tc = [r for r in REQS if not tc[r]]
none = [r for r in REQS if r not in by_any]
out += ['', '## Покрытие требований', '',
        '| Показатель | Значение |', '|---|---|',
        f'| Требований всего | {n} (FR {len(FR)}, NFR {len(NFR)}) |',
        f'| Покрыто тест-кейсами ЛР3 | {len(by_tc)} из {n} ({len(by_tc) * 100 // n}%), из них FR {len(fr_tc)} из {len(FR)} |',
        f'| Покрыто любым тестом (ЛР2–ЛР5) | {len(by_any)} из {n} ({len(by_any) * 100 // n}%) |',
        f'| Тест-кейсов ЛР3 | {sum(len(v) for v in tc.values())}, все связаны с требованием |', '',
        '## Требования без тестов', '',
        f'- Совсем без тестов: {", ".join(none)}.',
        f'- Без тест-кейсов ЛР3, но с другими тестами: {", ".join(r for r in no_tc if r in by_any)}.',
        '- Пояснения: NFR4 (docker compose) — в среде нет Docker, проверено только чтением docker-compose.yml и entrypoint.sh. '
        'NFR6 (русский язык, время по Минску) проверено только чтением настроек. FR1, FR2, FR4 не покрыты автотестами ЛР2 (только ТК и API).', '',
        '## Тесты без требований', '',
        'Тесты и проверки, для которых в docs/requirements.md нет подходящего требования (нужно добавить требование или признать тест лишним):', '',
        '| Тесты | Что проверяют | Решение |', '|---|---|---|',
        '| test_promo_wrong_dates, test_promo_invalid | правила данных промокода (скидка до 100, даты) | пропущено требование, добавить к FR14 |',
        '| test_delete_master, test_delete_client | что удаление не ломает заказы | пропущено требование к целостности данных |',
        '| TC-07 | сортировка каталога по цене | привязан к FR3, но в FR3 только поиск: расширить FR3 |',
        '| TC-20, TC-21 | сумма заказа и скидка по промокоду | привязаны к FR11, сумму стоит вынести в отдельное требование |',
        '| TC-22, TC-37 | клиент видит только свои заказы | привязаны к FR11, нужно отдельное требование |',
        '| TC-24, TC-25 | чужой заказ менять нельзя | привязаны к FR12, нужно отдельное требование |',
        '| TC-36 | админ-панель открывается | привязан к FR15, нужно отдельное требование |',
        '| проверки безопасности: пароль в виде хеша, CSRF | NFR3 ЛР1 не вошёл в версию спецификации ЛР2 | пропущено требование |',
        '| тест test_logo_click_opens_home_page (xfail) | логотип ведёт на главную | пропущено требование (ISSUE-5) |', '',
        'Дефекты без требования: ' + no_req_defects + '. Для вёрстки и безопасности в спецификации нет требований, поэтому дефекты нашлись «вне» них. Нужно добавить требования (адаптивность, отсутствие 404 в консоли, DEBUG выключен, секреты не в коде).', '',
        '## Зоны риска (дефекты по требованиям)', '',
        '| Требование | Дефекты | Важность | Вес |', '|---|---|---|---|']
rows = sorted(((r, v) for r, v in defects.items()), key=lambda x: -sum(w for _, w in x[1]))
name = {3: 'высокая', 2: 'средняя', 1: 'низкая'}
for r, v in rows:
    out.append(f"| {r} | {', '.join(i for i, _ in v)} | {', '.join(name[w] for _, w in v)} | {sum(w for _, w in v)} |")
out += ['', 'Вес: высокая 3, средняя 2, низкая 1. Самые рискованные: FR11 (чужая вещь в заказе, высокая важность) и FR12 (возврат статуса заказа, средняя). '
        'Тестов на эти зоны нужно больше: добавить автотесты на чужую вещь в заказе и на запрет возврата статуса.']
(D / 'traceability.md').write_text('\n'.join(out) + '\n', encoding='utf-8')
print(len(by_tc), len(by_any), none)
