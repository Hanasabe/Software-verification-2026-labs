# Ателье «Мастер» — сайт ремонта одежды и обуви

## Назначение

Веб-сайт ателье. Клиент смотрит каталог услуг, регистрируется, создаёт заказ на ремонт и следит за его статусом. Мастер ведёт свои заказы и меняет их статус. Администратор управляет услугами и смотрит статистику.

Целевые пользователи: клиенты ателье, мастера, администратор.

## Стек

- Язык: Python 3.13
- Фреймворк: Django 5.2 (шаблоны Django, без отдельного фронтенда)
- СУБД: SQLite по умолчанию, PostgreSQL 16 (через docker compose)
- Библиотеки: requests (внешние API), Pillow (картинки), matplotlib (график статистики), django-cleanup, gunicorn
- Запуск в контейнерах: Docker, docker compose

## Архитектура

![Архитектура](docs/architecture.png)

Исходник схемы: docs/architecture.mmd

Браузер обращается к Django. Маршруты (urls.py) вызывают функции в views.py, они работают с БД через модели и отдают HTML-шаблоны. Корзина хранится в сессии. Админ-панель Django работает с теми же моделями.

## Модули

- repair_shop — настройки проекта (settings.py), главные маршруты, wsgi
- shop/models.py — модели: услуги, запчасти, клиенты, мастера, заказы, отзывы, промокоды, новости и т.д.
- shop/views.py — вся логика страниц: каталог, корзина, оплата, кабинеты, отзывы, статистика, CRUD услуг
- shop/forms.py — формы регистрации (телефон, 18+), отзыва, заказа
- shop/urls.py — маршруты приложения
- shop/admin.py — настройка админ-панели
- shop/templates — HTML-шаблоны
- shop/static — стили, иконки, прайс-лист
- shop/management/commands/seed_data.py — команда заполнения БД тестовыми данными
- shop/tests — автотесты
- media — загруженные картинки (баннеры, партнёры, сотрудники)

## Точки интеграции

- БД: SQLite (db.sqlite3) или PostgreSQL (переменные POSTGRES_*)
- Файловая система: папка media (картинки и видео), django.log (журнал), staticfiles (после collectstatic)
- OpenWeather API: погода на главной для вошедших пользователей
- FavQs API: цитата дня на главной для вошедших пользователей
- Сессии Django: хранение корзины

Если внешние API недоступны, страница всё равно открывается, просто без погоды и цитаты.

## Запуск

Тестовые пользователи после seed_data: admin / admin123, master1 и master2 / master123, client1 ... client10 / client123.

Вариант 1. Локально (SQLite):

    pip install -r requirements.txt
    python manage.py migrate
    python manage.py seed_data
    python manage.py runserver

Сайт: http://127.0.0.1:8000/, админка: http://127.0.0.1:8000/admin/

Вариант 2. Docker (PostgreSQL):

    docker compose up --build

Сайт: http://localhost:8000/ . Миграции и тестовые данные применяются при старте (entrypoint.sh).

Тесты и покрытие:

    pip install -r requirements-dev.txt
    pytest
    ruff check .

## Документация

- docs/requirements.md — требования и их верификация
- docs/order_states.md — диаграмма состояний заказа
- docs/tests.md — описание автотестов и покрытие
- docs/test_plan.md — план тестирования
- docs/checklist.md — чек-лист
- docs/test_cases.md — тест-кейсы и результаты выполнения
- docs/frontend_testing.md — вёрстка и совместимость, таблица «проверка × браузер»
- docs/api_testing.md — коллекция Insomnia и отчёт запуска
- docs/security.md — проверки безопасности
- docs/ui_autotests.md — UI-автотесты (папка ui_tests)
- docs/load_testing.md — нагрузочное тестирование (Locust, папка docs/load)
- docs/lint.md — проверка линтером ruff (ruff.toml)
- docs/traceability.md — матрица трассируемости
- ISSUES.md — найденные дефекты
