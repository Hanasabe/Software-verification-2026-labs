# UI-автотесты (Playwright)

Папка ui_tests в корне проекта. Запуск:

    pip install -r requirements-dev.txt
    pip install playwright
    pytest ui_tests --no-cov

Браузер берётся из переменной UI_BROWSER_PATH (по умолчанию /opt/pw-browsers/chromium; если файла нет, Playwright использует свой Chromium). Сервер поднимается сам (live_server из pytest-django).

## Как выполнены рекомендации

- Page Object: ui_tests/pages (base.py, auth.py, shop.py, orders.py). В тестах нет селекторов, только методы страниц (login, register, search, add_to_cart, pay, create, change_status и т.д.).
- Свои данные у каждого теста: фикстуры в ui_tests/conftest.py создают клиента, мастера, услугу и заказ с уникальными именами (uuid). Тесты не зависят друг от друга: проверено запуском в случайном порядке (pytest-randomly), 3 запуска подряд.
- Явные ожидания: проверки через expect(...) и wait_for_url, фиксированных пауз (sleep) нет. Максимум ожидания 5 секунд.
- Скриншот при падении: фикстура page сохраняет ui_tests/screenshots/<имя теста>.png. Пример: docs/ui_failure_screenshot_example.png (искусственно упавший тест).

## Тесты

| Тест | Что проверяет |
|---|---|
| test_login_shows_logout_link | вход клиента |
| test_login_with_wrong_password_shows_error | неверный пароль |
| test_register_new_client_logs_in | регистрация и автоматический вход |
| test_register_with_bad_phone_stays_on_form | неверный телефон |
| test_catalog_search_shows_only_matching_service | поиск в каталоге |
| test_cart_add_and_pay_empties_cart | корзина и оплата |
| test_client_creates_order_with_status_new | создание заказа |
| test_master_changes_status_and_client_sees_it | мастер меняет статус, клиент видит |
| test_review_is_shown_in_list | добавление отзыва |
| test_logo_click_opens_home_page | переход на главную по логотипу (xfail, ISSUE-5) |

Результат: 9 прошли, 1 ожидаемо падает (xfail, ISSUE-5).
