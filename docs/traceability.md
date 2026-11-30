# Матрица трассируемости

Требования: docs/requirements.md. Работы: ЛР2 автотесты (pytest), ЛР3 тест-кейсы, ЛР4 (API, безопасность, UI, вёрстка), ЛР5 (нагрузка, ruff). Таблица собирается скриптом docs/make_traceability.py.

| Требование | ТК (ЛР3) | pytest (ЛР2) | ЛР4 | ЛР5 | Дефекты |
|---|---|---|---|---|---|
| FR1 | TC-01 | - | вёрстка, API-1 | - | - |
| FR2 | TC-02 | - | API-1 | - | - |
| FR3 | TC-03, TC-04, TC-07 | test_catalog | API-1, UI | - | - |
| FR4 | TC-05, TC-06 | - | API-1 | - | ISSUE-2 |
| FR5 | TC-08 | test_register_form, test_register_and_order, test_register_bad_data | API-2, UI | - | - |
| FR6 | TC-09 | test_phone, test_client_save, test_register_bad_data | API-2, UI | - | - |
| FR7 | TC-10, TC-11 | test_age, test_client_save, test_register_bad_data | API-2 | - | - |
| FR8 | TC-12, TC-13 | test_login | API-2, UI | - | - |
| FR9 | TC-14 | test_cart_and_payment | API-3, UI | - | - |
| FR10 | TC-15, TC-16, TC-17 | test_cart_and_payment, test_payment_empty_cart | API-3, UI | - | - |
| FR11 | TC-18, TC-19, TC-20, TC-21, TC-22, TC-37 | test_order_total, test_total_with_promo, test_order_lifecycle, test_order_missing_data | API-4, UI, безопасность | - | ISSUE-8 |
| FR12 | TC-23, TC-24, TC-25, TC-26, TC-27 | test_order_lifecycle, test_status_path, test_bad_status, test_status_forbidden | API-6, UI, безопасность | - | ISSUE-3 |
| FR13 | TC-28, TC-29, TC-30 | test_review, test_review_bad_rating, test_review_foreign | API-5, UI, безопасность | - | - |
| FR14 | TC-31 | test_promo_active | - | - | ISSUE-1 |
| FR15 | TC-32, TC-33, TC-36 | test_service_admin, test_service_client_denied | API-7 | - | - |
| FR16 | TC-34, TC-35 | test_statistics, test_statistics_denied, test_chart_* | API-7 | - | - |
| FR17 | TC-38 | test_weather_*, test_index_with_api, test_index_api_down | - | - | - |
| NFR1 | - | - | - | нагрузочный | ISSUE-12 |
| NFR2 | - | test_weather_error, test_index_api_down | - | - | - |
| NFR3 | - | test_status_forbidden, test_statistics_denied | API-8, безопасность | - | - |
| NFR4 | - | - | - | - | - |
| NFR5 | - | - | безопасность | - | ISSUE-10 |
| NFR6 | - | - | - | - | - |
| NFR7 | - | - | - | нагрузочный, стрессовый | ISSUE-12 |
| NFR8 | - | - | - | ruff | - |

## Покрытие требований

| Показатель | Значение |
|---|---|
| Требований всего | 25 (FR 17, NFR 8) |
| Покрыто тест-кейсами ЛР3 | 17 из 25 (68%), из них FR 17 из 17 |
| Покрыто любым тестом (ЛР2–ЛР5) | 23 из 25 (92%) |
| Тест-кейсов ЛР3 | 38, все связаны с требованием |

## Требования без тестов

- Совсем без тестов: NFR4, NFR6.

## Тесты без требований

Тесты и проверки, для которых в docs/requirements.md нет подходящего требования (нужно добавить требование или признать тест лишним):

| Тесты | Что проверяют | Решение |
|---|---|---|
| test_promo_wrong_dates, test_promo_invalid | правила данных промокода (скидка до 100, даты) | пропущено требование, добавить к FR14 |
| test_delete_master, test_delete_client | что удаление не ломает заказы | пропущено требование к целостности данных |
| TC-07 | сортировка каталога по цене | привязан к FR3, но в FR3 только поиск: расширить FR3 |
| TC-20, TC-21 | сумма заказа и скидка по промокоду | привязаны к FR11, сумму стоит вынести в отдельное требование |
| TC-22, TC-37 | клиент видит только свои заказы | привязаны к FR11, нужно отдельное требование |
| TC-24, TC-25 | чужой заказ менять нельзя | привязаны к FR12, нужно отдельное требование |
| TC-36 | админ-панель открывается | привязан к FR15, нужно отдельное требование |
| проверки безопасности: пароль в виде хеша, CSRF | NFR3 ЛР1 не вошёл в версию спецификации ЛР2 | пропущено требование |
| тест test_logo_click_opens_home_page (xfail) | логотип ведёт на главную | пропущено требование (ISSUE-5) |

Дефекты без требования: ISSUE-4, ISSUE-5, ISSUE-6, ISSUE-7 (вёрстка), ISSUE-9, ISSUE-11 (безопасность). Для вёрстки и безопасности в спецификации нет требований, поэтому дефекты нашлись «вне» них. Нужно добавить требования (адаптивность, отсутствие 404 в консоли, DEBUG выключен, секреты не в коде).

## Зоны риска (дефекты по требованиям)

| Требование | Дефекты | Важность | Вес |
|---|---|---|---|
| FR11 | ISSUE-8 | высокая | 3 |
| FR12 | ISSUE-3 | средняя | 2 |
| FR4 | ISSUE-2 | низкая | 1 |
| FR14 | ISSUE-1 | низкая | 1 |
| NFR1 | ISSUE-12 | низкая | 1 |
| NFR5 | ISSUE-10 | низкая | 1 |
| NFR7 | ISSUE-12 | низкая | 1 |

Вес: высокая 3, средняя 2, низкая 1. Самые рискованные: FR11 (чужая вещь в заказе, высокая важность) и FR12 (возврат статуса заказа, средняя). Тестов на эти зоны нужно больше: добавить автотесты на чужую вещь в заказе и на запрет возврата статуса.
