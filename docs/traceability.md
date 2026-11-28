# Матрица трассируемости

Требования: docs/requirements.md. Работы: ЛР2 автотесты (pytest), ЛР3 тест-кейсы, ЛР4 (API, безопасность, UI, вёрстка), ЛР5 (нагрузка, ruff). Таблица собирается скриптом docs/make_traceability.py.

| Требование | ТК (ЛР3) | pytest (ЛР2) | ЛР4 | ЛР5 | Дефекты |
|---|---|---|---|---|---|
| FR1 | TC-01 | test_index_public, test_company_history_items | вёрстка, API-1, UI | - | - |
| FR2 | TC-02 | test_service_full_price* | API-1 | - | - |
| FR3 | TC-03, TC-04 | test_catalog_search | API-1, UI | - | - |
| FR4 | TC-05, TC-06 | test_catalog_filters_by_category | API-1 | - | ISSUE-2 |
| FR5 | TC-07 | test_catalog_sort_by_price | API-1 | - | - |
| FR6 | TC-08 | test_register_* | API-2, UI | - | - |
| FR7 | TC-09 | test_phone_validator_* | API-2, UI | - | - |
| FR8 | TC-10, TC-11 | test_age_*, test_underage_user_rejected | API-2 | - | - |
| FR9 | TC-12, TC-13 | test_login_with_password | API-2, UI | - | - |
| FR10 | TC-14 | test_cart_* | API-3, UI | - | - |
| FR11 | TC-15, TC-16, TC-17 | test_payment_* | API-3, UI | - | - |
| FR12 | TC-18, TC-19 | test_order_lifecycle_*, test_order_with_several_* | API-4, UI | - | - |
| FR13 | TC-20, TC-21 | test_order_total_* | - | - | - |
| FR14 | TC-22, TC-37 | test_login_client_dashboard_* | API-4 | - | - |
| FR15 | TC-23, TC-26, TC-27 | test_order_follows_status_path, test_master_dashboard_* | API-6, UI | - | ISSUE-4 |
| FR16 | TC-24, TC-25 | test_master_cannot_change_foreign_order, test_client_cannot_change_* | API-6, безопасность | - | - |
| FR17 | TC-28, TC-29, TC-30 | test_review_* | API-5, UI, безопасность | - | - |
| FR18 | TC-31 | test_promo_is_active | - | - | ISSUE-1 |
| FR19 | TC-32, TC-33 | test_admin_service_*, test_client_cannot_manage_services | API-7 | - | - |
| FR20 | TC-34, TC-35 | test_statistics_* | API-7 | - | - |
| FR21 | TC-36 | - | - | - | - |
| FR22 | TC-38 | test_index_shows_weather_*, test_index_works_when_* | - | - | - |
| FR23 | - | - | вёрстка, UI (xfail) | - | ISSUE-6 |
| FR24 | - | - | безопасность | - | ISSUE-9 |
| NFR1 | - | - | - | нагрузочный | ISSUE-13 |
| NFR2 | - | test_index_works_when_services_are_unreachable | - | - | - |
| NFR3 | - | - | безопасность | - | - |
| NFR4 | - | test_statistics_closed_*, test_order_page_requires_client_profile | API-8, безопасность | - | - |
| NFR5 | - | - | - | - | - |
| NFR6 | - | - | безопасность | - | ISSUE-11 |
| NFR7 | - | test_base_context_uses_minsk_time_* | - | - | - |
| NFR8 | - | весь набор (180 тестов) | - | - | ISSUE-3 |
| NFR9 | - | - | - | нагрузочный | ISSUE-13 |
| NFR10 | - | - | - | стрессовый | - |
| NFR11 | - | - | - | ruff | - |

## Покрытие требований

| Показатель | Значение |
|---|---|
| Требований всего | 35 (FR 24, NFR 11) |
| Покрыто тест-кейсами ЛР3 | 22 из 35 (62%), из них FR 22 из 24 |
| Покрыто любым тестом (ЛР2–ЛР5) | 34 из 35 (97%) |
| Тест-кейсов ЛР3 | 38, все связаны с требованием |

## Требования без тестов

- Совсем без тестов: NFR5.
- Без тест-кейсов ЛР3, но с автотестами: FR23, FR24, NFR1, NFR2, NFR3, NFR4, NFR6, NFR7, NFR8, NFR9, NFR10, NFR11.
- Пояснения: NFR5 — в среде нет Docker; проверено только чтением docker-compose.yml и entrypoint.sh. FR21 (админ-панель) покрыт только ручным ТК-36, автотеста нет.

## Тесты без требований

Тесты, которые не относятся ни к одному требованию (нужно добавить требование или признать тест лишним):

| Тесты | Что проверяют | Решение |
|---|---|---|
| test_promo_clean_*, test_promo_with_end_before_start_*, test_promo_discount_limit_*, test_promo_code_must_be_unique | правила данных промокода | пропущено требование: добавить в FR21 или FR18 |
| test_deleting_* (4 теста), test_orders_are_sorted_newest_first, test_new_order_has_status_new_and_dates | целостность данных, порядок | пропущено требование к целостности данных |
| test_company_info_str, test_article_ordering | строка модели, порядок новостей | лишние, можно удалить |
| test_seed_data_command_populates_demo_content | команда seed_data | пропущено требование (README, запуск) |

Дефекты без требования: ISSUE-5, ISSUE-7, ISSUE-8 (вёрстка), ISSUE-10, ISSUE-12 (безопасность). Для вёрстки и безопасности в SRS нет требований, поэтому дефекты нашлись «вне» них. Нужно добавить требования (адаптивность, отсутствие 404 в консоли, DEBUG выключен, секреты не в коде).

## Зоны риска (дефекты по требованиям)

| Требование | Дефекты | Важность | Вес |
|---|---|---|---|
| FR24 | ISSUE-9 | высокая | 3 |
| FR15 | ISSUE-4 | средняя | 2 |
| FR4 | ISSUE-2 | низкая | 1 |
| FR18 | ISSUE-1 | низкая | 1 |
| FR23 | ISSUE-6 | низкая | 1 |
| NFR1 | ISSUE-13 | низкая | 1 |
| NFR6 | ISSUE-11 | низкая | 1 |
| NFR8 | ISSUE-3 | низкая | 1 |
| NFR9 | ISSUE-13 | низкая | 1 |

Вес: высокая 3, средняя 2, низкая 1. У каждого требования не больше одного дефекта, поэтому высокий риск определяет важность: FR24 (чужая вещь в заказе, высокая) и FR15 (переход статусов, средняя). Это зоны, где тестов нужно больше: добавить автотесты на FR24 и на запрет возврата статуса.
