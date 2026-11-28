"""Собирает docs/traceability.md. Запуск: python docs/make_traceability.py"""
import re
from pathlib import Path

D = Path(__file__).parent
FR = [f'FR{i}' for i in range(1, 25)]
NFR = [f'NFR{i}' for i in range(1, 12)]
REQS = FR + NFR

# ЛР3: тест-кейсы читаем из test_cases.md
tc = {r: [] for r in REQS}
for line in (D / 'test_cases.md').read_text(encoding='utf-8').splitlines():
    m = re.match(r'\| (TC-\d+) \| \S+ \| (\S+) \|', line)
    if m:
        tc[m.group(2)].append(m.group(1))

# ЛР2: автотесты pytest (по смыслу имён тестов)
py = {
    'FR1': 'test_index_public, test_company_history_items', 'FR2': 'test_service_full_price*',
    'FR3': 'test_catalog_search', 'FR4': 'test_catalog_filters_by_category',
    'FR5': 'test_catalog_sort_by_price', 'FR6': 'test_register_*', 'FR7': 'test_phone_validator_*',
    'FR8': 'test_age_*, test_underage_user_rejected', 'FR9': 'test_login_with_password',
    'FR10': 'test_cart_*', 'FR11': 'test_payment_*', 'FR12': 'test_order_lifecycle_*, test_order_with_several_*',
    'FR13': 'test_order_total_*', 'FR14': 'test_login_client_dashboard_*',
    'FR15': 'test_order_follows_status_path, test_master_dashboard_*',
    'FR16': 'test_master_cannot_change_foreign_order, test_client_cannot_change_*',
    'FR17': 'test_review_*', 'FR18': 'test_promo_is_active', 'FR19': 'test_admin_service_*, test_client_cannot_manage_services',
    'FR20': 'test_statistics_*', 'FR22': 'test_index_shows_weather_*, test_index_works_when_*',
    'NFR2': 'test_index_works_when_services_are_unreachable', 'NFR4': 'test_statistics_closed_*, test_order_page_requires_client_profile',
    'NFR7': 'test_base_context_uses_minsk_time_*', 'NFR8': 'весь набор (180 тестов)',
}
# ЛР4
l4 = {
    'FR1': 'вёрстка, API-1, UI', 'FR2': 'API-1', 'FR3': 'API-1, UI', 'FR4': 'API-1', 'FR5': 'API-1',
    'FR6': 'API-2, UI', 'FR7': 'API-2, UI', 'FR8': 'API-2', 'FR9': 'API-2, UI', 'FR10': 'API-3, UI',
    'FR11': 'API-3, UI', 'FR12': 'API-4, UI', 'FR14': 'API-4', 'FR15': 'API-6, UI', 'FR16': 'API-6, безопасность',
    'FR17': 'API-5, UI, безопасность', 'FR19': 'API-7', 'FR20': 'API-7', 'FR23': 'вёрстка, UI (xfail)',
    'FR24': 'безопасность', 'NFR3': 'безопасность', 'NFR4': 'API-8, безопасность', 'NFR6': 'безопасность',
}
# ЛР5
l5 = {'NFR1': 'нагрузочный', 'NFR9': 'нагрузочный', 'NFR10': 'стрессовый', 'NFR11': 'ruff'}
# дефекты (ISSUES.md) и важность: 3 высокая, 2 средняя, 1 низкая
defects = {
    'FR4': [('ISSUE-2', 1)], 'FR15': [('ISSUE-4', 2)], 'FR18': [('ISSUE-1', 1)], 'FR23': [('ISSUE-6', 1)],
    'FR24': [('ISSUE-9', 3)], 'NFR1': [('ISSUE-13', 1)], 'NFR6': [('ISSUE-11', 1)], 'NFR8': [('ISSUE-3', 1)],
    'NFR9': [('ISSUE-13', 1)],
}
no_req_defects = 'ISSUE-5, ISSUE-7, ISSUE-8 (вёрстка), ISSUE-10, ISSUE-12 (безопасность)'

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
        f'- Без тест-кейсов ЛР3, но с автотестами: {", ".join(r for r in no_tc if r in by_any)}.',
        '- Пояснения: NFR5 — в среде нет Docker; проверено только чтением docker-compose.yml и entrypoint.sh. '
        'FR21 (админ-панель) покрыт только ручным ТК-36, автотеста нет.', '',
        '## Тесты без требований', '',
        'Тесты, которые не относятся ни к одному требованию (нужно добавить требование или признать тест лишним):', '',
        '| Тесты | Что проверяют | Решение |', '|---|---|---|',
        '| test_promo_clean_*, test_promo_with_end_before_start_*, test_promo_discount_limit_*, test_promo_code_must_be_unique | правила данных промокода | пропущено требование: добавить в FR21 или FR18 |',
        '| test_deleting_* (4 теста), test_orders_are_sorted_newest_first, test_new_order_has_status_new_and_dates | целостность данных, порядок | пропущено требование к целостности данных |',
        '| test_company_info_str, test_article_ordering | строка модели, порядок новостей | лишние, можно удалить |',
        '| test_seed_data_command_populates_demo_content | команда seed_data | пропущено требование (README, запуск) |', '',
        'Дефекты без требования: ' + no_req_defects + '. Для вёрстки и безопасности в SRS нет требований, поэтому дефекты нашлись «вне» них. Нужно добавить требования (адаптивность, отсутствие 404 в консоли, DEBUG выключен, секреты не в коде).', '',
        '## Зоны риска (дефекты по требованиям)', '',
        '| Требование | Дефекты | Важность | Вес |', '|---|---|---|---|']
rows = sorted(((r, v) for r, v in defects.items()), key=lambda x: -sum(w for _, w in x[1]))
name = {3: 'высокая', 2: 'средняя', 1: 'низкая'}
for r, v in rows:
    out.append(f"| {r} | {', '.join(i for i, _ in v)} | {', '.join(name[w] for _, w in v)} | {sum(w for _, w in v)} |")
out += ['', 'Вес: высокая 3, средняя 2, низкая 1. У каждого требования не больше одного дефекта, поэтому высокий риск определяет важность: '
        'FR24 (чужая вещь в заказе, высокая) и FR15 (переход статусов, средняя). Это зоны, где тестов нужно больше: добавить автотесты на FR24 и на запрет возврата статуса.']
(D / 'traceability.md').write_text('\n'.join(out) + '\n', encoding='utf-8')
print(len(by_tc), len(by_any), none)
