"""
Команда для заполнения базы тестовыми данными.
Запуск: python manage.py seed_data
"""
from datetime import date, timedelta
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from shop.models import (
    Article, Client, CompanyInfo, Employee, GlossaryTerm, Master,
    Order, OrderService, Partner, PromoCode, RepairCategory, RepairObject,
    Review, Service, ServicePart, ServiceType, Specialization, SparePart,
    Vacancy
)


# def build_placeholder_image(text, background):
#     image = Image.new('RGB', (900, 500), background)
#     draw = ImageDraw.Draw(image)
#     font = ImageFont.load_default()
#     bbox = draw.textbbox((0, 0), text, font=font)
#     x = (image.width - (bbox[2] - bbox[0])) // 2
#     y = (image.height - (bbox[3] - bbox[1])) // 2
#     draw.text((x, y), text, fill='white', font=font)
#     buffer = BytesIO()
#     image.save(buffer, format='PNG')
#     return ContentFile(buffer.getvalue())


class Command(BaseCommand):
    help = 'Заполняет базу тестовыми данными'

    def handle(self, *args, **kwargs):
        self.stdout.write('Создаём данные...')

        company, _ = CompanyInfo.objects.get_or_create(name='Ателье «Мастер»')
        company.description = 'Профессиональный ремонт одежды и обуви с 2005 года.'
        company.address = 'г. Минск, ул. Ленина, 10'
        company.phone = '+375 (17) 123-45-67'
        company.email = 'info@master-atelier.by'
        company.founded_year = 2005
        company.video = 'company/about_company.mp4'
        company.legal_name = 'ООО «Мастер Ателье»'
        company.unp = '190123456'
        company.bank_details = 'р/с BY00 ALFA 3012 0000 0000 0000, ОАО «Альфа-Банк», BIC ALFABY2X'
        company.history = (
            '2005: Открыта первая мастерская по ремонту обуви в Минске\n'
            '2010: Добавлено направление ремонта одежды\n'
            '2015: Открыт второй филиал и приём заказов онлайн\n'
            '2020: Внедрена система промокодов и личных кабинетов клиентов\n'
            '2024: Мастерская вышла в интернет с каталогом услуг и онлайн-корзиной'
        )
        company.certificate_text = (
            'СЕРТИФИКАТ СООТВЕТСТВИЯ №BY/112 04.01.033 00123\n'
            'Настоящим подтверждается, что услуги по ремонту одежды и обуви, '
            'оказываемые Ателье «Мастер», соответствуют требованиям СТБ ISO 9001-2017. '
            'Сертификат действителен до 31.12.2027. Орган по сертификации: '
            'БГЦА «Белстандарт», г. Минск.'
        )
        company.save()

        partners = [
            ('ShoeCare BY', 'https://example.com/shoecare'),
            ('LeatherPro', 'https://example.com/leatherpro'),
            ('ZipperWorld', 'https://example.com/zipperworld'),
            ('TextileHouse', 'https://example.com/textilehouse'),
        ]
        for idx, (name, url) in enumerate(partners, start=1):
            partner, _ = Partner.objects.get_or_create(name=name, defaults={'website': url, 'order': idx})
            partner.logo = f'partners/partner{idx}.png'
            partner.save()

        cat1, _ = RepairCategory.objects.get_or_create(name='Обувь', defaults={'description': 'Ремонт обуви'})
        cat2, _ = RepairCategory.objects.get_or_create(name='Одежда', defaults={'description': 'Ремонт одежды'})

        st1, _ = ServiceType.objects.get_or_create(name='Набойки', defaults={'category': cat1})
        st2, _ = ServiceType.objects.get_or_create(name='Замена молнии', defaults={'category': cat1})
        st3, _ = ServiceType.objects.get_or_create(name='Покраска', defaults={'category': cat1})
        st4, _ = ServiceType.objects.get_or_create(name='Подшивка', defaults={'category': cat2})
        st5, _ = ServiceType.objects.get_or_create(name='Замена пуговиц', defaults={'category': cat2})
        st6, _ = ServiceType.objects.get_or_create(name='Ушивка', defaults={'category': cat2})

        p1, _ = SparePart.objects.get_or_create(name='Набойка кожаная', defaults={'unit': 'пара', 'price': 5, 'stock': 50})
        p2, _ = SparePart.objects.get_or_create(name='Молния металлическая 30см', defaults={'unit': 'шт', 'price': 8, 'stock': 30})
        p3, _ = SparePart.objects.get_or_create(name='Молния пластиковая 50см', defaults={'unit': 'шт', 'price': 5, 'stock': 40})
        p4, _ = SparePart.objects.get_or_create(name='Краска для кожи чёрная', defaults={'unit': 'мл', 'price': 12, 'stock': 20})
        p5, _ = SparePart.objects.get_or_create(name='Нитки №40', defaults={'unit': 'катушка', 'price': 3, 'stock': 100})
        p6, _ = SparePart.objects.get_or_create(name='Пуговица рубашечная', defaults={'unit': 'шт', 'price': 1, 'stock': 200})

        svcs = [
            Service.objects.get_or_create(name='Замена набоек (пара)', defaults={'service_type': st1, 'price': 15, 'duration_days': 1}),
            Service.objects.get_or_create(name='Замена молнии на ботинке', defaults={'service_type': st2, 'price': 25, 'duration_days': 2}),
            Service.objects.get_or_create(name='Замена молнии на куртке', defaults={'service_type': st2, 'price': 30, 'duration_days': 3}),
            Service.objects.get_or_create(name='Покраска туфель', defaults={'service_type': st3, 'price': 40, 'duration_days': 3}),
            Service.objects.get_or_create(name='Подшивка брюк', defaults={'service_type': st4, 'price': 10, 'duration_days': 1}),
            Service.objects.get_or_create(name='Подшивка платья', defaults={'service_type': st4, 'price': 15, 'duration_days': 2}),
            Service.objects.get_or_create(name='Замена пуговиц на рубашке', defaults={'service_type': st5, 'price': 8, 'duration_days': 1}),
            Service.objects.get_or_create(name='Ушивка джинс в талии', defaults={'service_type': st6, 'price': 20, 'duration_days': 2}),
            Service.objects.get_or_create(name='Ушивка пиджака', defaults={'service_type': st6, 'price': 35, 'duration_days': 4}),
            Service.objects.get_or_create(name='Замена подошвы', defaults={'service_type': st1, 'price': 50, 'duration_days': 5}),
            Service.objects.get_or_create(name='Реставрация каблука', defaults={'service_type': st3, 'price': 30, 'duration_days': 3}),
            Service.objects.get_or_create(name='Замена молнии на сапоге', defaults={'service_type': st2, 'price': 35, 'duration_days': 2}),
        ]
        svc_objs = [s for s, _ in svcs]

        ServicePart.objects.get_or_create(service=svc_objs[0], part=p1, defaults={'quantity': 1})
        ServicePart.objects.get_or_create(service=svc_objs[1], part=p2, defaults={'quantity': 1})
        ServicePart.objects.get_or_create(service=svc_objs[2], part=p3, defaults={'quantity': 1})
        ServicePart.objects.get_or_create(service=svc_objs[3], part=p4, defaults={'quantity': 50})
        ServicePart.objects.get_or_create(service=svc_objs[4], part=p5, defaults={'quantity': 1})
        ServicePart.objects.get_or_create(service=svc_objs[6], part=p6, defaults={'quantity': 5})

        spec1, _ = Specialization.objects.get_or_create(name='Ремонт обуви')
        spec2, _ = Specialization.objects.get_or_create(name='Ремонт одежды')

        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
            self.stdout.write('Суперюзер admin / admin123 создан')

        master_data = [
            ('master1', 'Иван', 'Петров', '+375 (29) 111-11-11', date(1985, 3, 15), [spec1], 'Ремонт обуви'),
            ('master2', 'Ольга', 'Сидорова', '+375 (29) 222-22-22', date(1990, 7, 20), [spec2], 'Ремонт одежды'),
        ]
        for uname, fn, ln, phone, bd, specs, label in master_data:
            if not User.objects.filter(username=uname).exists():
                u = User.objects.create_user(uname, password='master123', first_name=fn, last_name=ln)
                m = Master.objects.create(user=u, phone=phone, birth_date=bd)
                m.specializations.set(specs)

        client_data = [
            ('client1', 'Алексей', 'Новиков', '+375 (29) 301-22-33', date(1990, 1, 5)),
            ('client2', 'Мария', 'Козлова', '+375 (33) 402-55-66', date(1988, 6, 12)),
            ('client3', 'Дмитрий', 'Соколов', '+375 (44) 503-77-88', date(1995, 11, 3)),
            ('client4', 'Анна', 'Попова', '+375 (29) 604-99-11', date(1992, 4, 18)),
            ('client5', 'Сергей', 'Морозов', '+375 (33) 705-33-44', date(1987, 9, 25)),
            ('client6', 'Елена', 'Орлова', '+375 (44) 806-11-22', date(1993, 2, 14)),
            ('client7', 'Павел', 'Васильев', '+375 (29) 907-22-44', date(1989, 8, 9)),
            ('client8', 'Ирина', 'Фёдорова', '+375 (33) 208-33-55', date(1994, 12, 1)),
            ('client9', 'Никита', 'Павлов', '+375 (44) 309-44-66', date(1991, 5, 23)),
            ('client10', 'Оксана', 'Громова', '+375 (29) 410-55-77', date(1986, 10, 30)),
        ]
        for uname, fn, ln, phone, bd in client_data:
            if not User.objects.filter(username=uname).exists():
                u = User.objects.create_user(uname, password='client123', first_name=fn, last_name=ln)
                Client.objects.create(user=u, phone=phone, birth_date=bd)

        emp_data = [
            ('Иван Петров', 'Мастер по ремонту обуви', '+375 (29) 111-11-11', 'petrov@master.by', 'Ремонт обуви'),
            ('Ольга Сидорова', 'Швея', '+375 (29) 222-22-22', 'sidorova@master.by', 'Подшивка одежды'),
            ('Татьяна Иванова', 'Администратор', '+375 (17) 123-45-67', 'ivanova@master.by', 'Приём заказов'),
            ('Сергей Орлов', 'Мастер по покраске', '+375 (29) 333-33-33', 'orlov@master.by', 'Покраска и реставрация'),
            ('Марина Белова', 'Швея', '+375 (29) 444-44-44', 'belova@master.by', 'Ремонт одежды'),
            ('Андрей Мельников', 'Сапожник', '+375 (29) 555-55-55', 'melnikov@master.by', 'Замена подошвы'),
            ('Екатерина Лебедева', 'Менеджер', '+375 (17) 234-56-78', 'lebedeva@master.by', 'Консультации клиентов'),
            ('Роман Ковалёв', 'Мастер по коже', '+375 (29) 666-66-66', 'kovalev@master.by', 'Ремонт кожи'),
            ('Наталья Зайцева', 'Контролёр качества', '+375 (17) 345-67-89', 'zaytseva@master.by', 'Проверка готовых заказов'),
            ('Виктор Соловьёв', 'Универсальный мастер', '+375 (29) 777-77-77', 'solovyov@master.by', 'Сложный ремонт'),
        ]
        for idx, (name, pos, phone, email, desc) in enumerate(emp_data, start=1):
            employee, _ = Employee.objects.get_or_create(name=name, defaults={'position': pos, 'phone': phone, 'email': email, 'description': desc})
            employee.photo = f'employees/employee_{((idx - 1) % 3) + 1}.png'
            employee.save()

        client_objs = list(Client.objects.all())
        master_objs = list(Master.objects.all())
        statuses = ['new', 'in_progress', 'ready', 'issued']

        for i, client in enumerate(client_objs):
            obj, _ = RepairObject.objects.get_or_create(client=client, item_type='shoes', defaults={'description': f'Туфли клиента {client}'})
            obj2, _ = RepairObject.objects.get_or_create(client=client, item_type='clothes', defaults={'description': f'Куртка клиента {client}'})
            for j in range(2):
                order, created = Order.objects.get_or_create(
                    client=client,
                    repair_object=obj if j == 0 else obj2,
                    defaults={
                        'master': master_objs[j % len(master_objs)],
                        'status': statuses[(i + j) % len(statuses)],
                        'created_at': timezone.now() - timedelta(days=(i * 10 + j * 3)),
                    }
                )
                if created:
                    svc = svc_objs[(i + j) % len(svc_objs)]
                    OrderService.objects.create(order=order, service=svc, quantity=1)

        articles = [
            ('Открытие нового отдела обуви', 'Мы расширяем спектр услуг по ремонту обуви.', 'Рады сообщить, что с этого месяца мы открываем новый отдел, специализирующийся исключительно на ремонте обуви премиум-класса. В нашем распоряжении новейшее оборудование и материалы.'),
            ('Скидки в апреле', 'В апреле скидка 20% на все виды ушивки одежды.', 'Весна — время обновлений! Весь апрель мы предлагаем скидку 20% на услуги по ушивке и подгонке одежды. Запишитесь заранее!'),
            ('Новая краска для кожи', 'Поступила в продажу итальянская краска для кожи.', 'Мы начали использовать профессиональную итальянскую краску для кожи, которая даёт идеальный результат и держится годами.'),
            ('Экспресс-ремонт за 1 день', 'Часть услуг теперь выполняется быстрее.', 'Для простых работ мы сократили сроки выполнения до одного дня без потери качества.'),
            ('Обновление оборудования', 'В мастерской установлено новое оборудование.', 'Новое оборудование позволяет выполнять аккуратную обработку материалов и повышает точность ремонта.'),
            ('Уход за зимней обувью', 'Рассказываем, как продлить срок службы сапог.', 'После зимы обуви особенно нужен уход: очистка, просушка и замена фурнитуры.'),
            ('Новые нитки и фурнитура', 'Расширили ассортимент материалов.', 'В мастерскую поступила новая партия ниток, пуговиц и фурнитуры для срочных заказов.'),
            ('Весенняя реставрация', 'Комплексная реставрация обуви и одежды.', 'Клиентам доступны комплексные услуги по восстановлению внешнего вида любимых вещей.'),
            ('Как выбрать мастерскую', 'Несколько советов перед сдачей вещи в ремонт.', 'Смотрите на отзывы, сроки выполнения, гарантию и прозрачность расчёта стоимости.'),
            ('Новые скидочные купоны', 'Запущена серия промокодов для клиентов.', 'Следите за разделом промокодов и получайте скидки на популярные услуги.'),
        ]
        for idx, (title, summary, content) in enumerate(articles, start=1):
            article, _ = Article.objects.get_or_create(title=title, defaults={'summary': summary, 'content': content})
            article.image = f'articles/article{((idx - 1) % 3) + 1}.png'
            article.save()

        terms = [
            ('Что такое набойка?', 'Набойка — это сменная деталь каблука обуви, защищающая его от износа.'),
            ('Как долго делается ремонт?', 'Срок зависит от вида работы: от 1 часа до нескольких дней.'),
            ('Можно ли починить замок-молнию?', 'Да, мы меняем молнии на одежде, обуви и аксессуарах.'),
            ('Что такое ушивка?', 'Ушивка — это уменьшение размера одежды по фигуре.'),
            ('Как записаться?', 'Позвоните нам или придите лично. Запись ведётся в порядке очереди.'),
            ('Что такое реставрация?', 'Это восстановление внешнего вида и функциональности вещи.'),
            ('Есть ли гарантия?', 'Да, на большинство работ предоставляется гарантия.'),
            ('Можно ли срочно?', 'Некоторые виды ремонта выполняются в срочном порядке.'),
            ('Что делать с обувью после дождя?', 'Не сушить рядом с батареей и не использовать агрессивный нагрев.'),
            ('Как подготовить вещь к ремонту?', 'Очистите её от грязи и сообщите мастеру о проблеме подробно.'),
        ]
        for q, a in terms:
            GlossaryTerm.objects.get_or_create(question=q, defaults={'answer': a})

        vacs = [
            ('Сапожник', 'Опыт работы от 2 лет. График 5/2.', '600-900 BYN'),
            ('Швея', 'Умение работать на промышленных машинах. Опыт от 1 года.', '500-800 BYN'),
            ('Приёмщик заказов', 'Без опыта. Обучение за счёт компании.', '450-600 BYN'),
            ('Мастер по коже', 'Ремонт сумок, ремней и кожгалантереи.', '700-1000 BYN'),
            ('Мастер по покраске', 'Подбор цвета и восстановление поверхности.', '650-950 BYN'),
            ('Универсальный мастер', 'Опыт в ремонте обуви и одежды.', '800-1200 BYN'),
            ('Кладовщик', 'Учёт запчастей и материалов.', '550-750 BYN'),
            ('Администратор', 'Приём заказов и работа с клиентами.', '500-800 BYN'),
            ('Контролёр качества', 'Проверка готовых работ.', '600-850 BYN'),
            ('Консультант', 'Помощь клиентам и продажа услуг.', '450-700 BYN'),
        ]
        for title, desc, sal in vacs:
            Vacancy.objects.get_or_create(title=title, defaults={'description': desc, 'salary': sal})

        today = date.today()
        promos = [
            ('SPRING25', 25, today - timedelta(days=10), today + timedelta(days=20), False),
            ('SALE10', 10, today - timedelta(days=5), today + timedelta(days=60), False),
            ('OLD20', 20, today - timedelta(days=100), today - timedelta(days=30), True),
            ('SHOE15', 15, today - timedelta(days=3), today + timedelta(days=30), False),
            ('CLOTH20', 20, today - timedelta(days=2), today + timedelta(days=25), False),
            ('VIP30', 30, today - timedelta(days=7), today + timedelta(days=15), False),
            ('WINTER5', 5, today - timedelta(days=200), today - timedelta(days=100), True),
            ('NEWUSER12', 12, today - timedelta(days=1), today + timedelta(days=45), False),
            ('REPAIR7', 7, today - timedelta(days=12), today + timedelta(days=18), False),
            ('ARCHIVE50', 50, today - timedelta(days=300), today - timedelta(days=200), True),
        ]
        for code, disc, vf, vt, arch in promos:
            PromoCode.objects.get_or_create(code=code, defaults={
                'discount_percent': disc, 'valid_from': vf, 'valid_to': vt, 'is_archive': arch
            })

        users = list(User.objects.filter(username__startswith='client').order_by('username'))
        reviews_data = [
            (users[0] if len(users) > 0 else None, 5, 'Отличный ремонт! Набойки поменяли за час.'),
            (users[1] if len(users) > 1 else None, 4, 'Хорошая работа, молнию заменили аккуратно.'),
            (users[2] if len(users) > 2 else None, 5, 'Очень довольна! Брюки подшили идеально.'),
            (users[3] if len(users) > 3 else None, 4, 'Быстро и вежливо, спасибо!'),
            (users[4] if len(users) > 4 else None, 5, 'Качественно отремонтировали ботинки.'),
            (users[5] if len(users) > 5 else None, 5, 'Сумку восстановили отлично.'),
            (users[6] if len(users) > 6 else None, 4, 'Хороший сервис и адекватные цены.'),
            (users[7] if len(users) > 7 else None, 5, 'Понравился результат и сроки.'),
            (users[8] if len(users) > 8 else None, 4, 'Быстро приняли заказ и всё объяснили.'),
            (users[9] if len(users) > 9 else None, 5, 'Отличная мастерская, вернусь ещё.'),
        ]
        for user, rating, text in reviews_data:
            if user:
                Review.objects.get_or_create(user=user, defaults={'rating': rating, 'text': text})

        self.stdout.write(self.style.SUCCESS('База данных заполнена успешно!'))
