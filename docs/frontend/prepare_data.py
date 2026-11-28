"""Добавляет в БД данные для проверки вёрстки: длинные и короткие строки, много элементов.
Запуск на копии проекта: python manage.py shell < docs/frontend/prepare_data.py"""
from django.contrib.auth.models import User

from shop.models import Review, Service, ServiceType

user = User.objects.get(username='client1')
Review.objects.create(user=user, rating=5, text='Д' * 3000)  # очень длинное слово без пробелов
Review.objects.create(user=user, rating=1, text='.')  # очень короткий текст
Review.objects.bulk_create([Review(user=user, rating=3, text=f'Отзыв номер {i}') for i in range(300)])
stype = ServiceType.objects.first()
Service.objects.create(name='Очень' * 60, service_type=stype, price=10)  # длинное название
Service.objects.bulk_create([Service(name=f'Услуга {i}', service_type=stype, price=10 + i) for i in range(300)])
