from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone


def _age_from_birth_date(birth_date):
    today = date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))


# ──────────────────────────────────────────────
# Справочники
# ──────────────────────────────────────────────

class RepairCategory(models.Model):
    """Категория ремонта: одежда / обувь"""
    name = models.CharField('Название', max_length=100)
    description = models.TextField('Описание', blank=True)

    class Meta:
        verbose_name = 'Категория ремонта'
        verbose_name_plural = 'Категории ремонта'

    def __str__(self):
        return self.name


class ServiceType(models.Model):
    """Тип услуги (замена молнии, набойки и т.д.)"""
    name = models.CharField('Название', max_length=100)
    category = models.ForeignKey(RepairCategory, on_delete=models.CASCADE,
                                 related_name='service_types', verbose_name='Категория')
    description = models.TextField('Описание', blank=True)

    class Meta:
        verbose_name = 'Тип услуги'
        verbose_name_plural = 'Типы услуг'

    def __str__(self):
        return f'{self.name} ({self.category})'


class Specialization(models.Model):
    """Специализация мастера"""
    name = models.CharField('Специализация', max_length=100)

    class Meta:
        verbose_name = 'Специализация'
        verbose_name_plural = 'Специализации'

    def __str__(self):
        return self.name


class SparePart(models.Model):
    """Запчасти (молнии, набойки, кожа, нитки...)"""
    name = models.CharField('Название', max_length=100)
    unit = models.CharField('Единица измерения', max_length=20, default='шт')
    price = models.DecimalField('Цена за единицу', max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField('Остаток на складе', default=0)

    class Meta:
        verbose_name = 'Запчасть'
        verbose_name_plural = 'Запчасти'

    def __str__(self):
        return f'{self.name} ({self.price} руб.)'


class Service(models.Model):
    """Конкретная услуга с ценой"""
    name = models.CharField('Название', max_length=200)
    service_type = models.ForeignKey(ServiceType, on_delete=models.CASCADE,
                                     related_name='services', verbose_name='Тип услуги')
    price = models.DecimalField('Стоимость работы', max_digits=10, decimal_places=2)
    duration_days = models.PositiveSmallIntegerField('Срок выполнения (дней)', default=1)
    spare_parts = models.ManyToManyField(SparePart, through='ServicePart',
                                         blank=True, verbose_name='Запчасти')

    class Meta:
        verbose_name = 'Услуга'
        verbose_name_plural = 'Услуги'

    def __str__(self):
        return f'{self.name} — {self.price} руб.'

    def total_parts_cost(self):
        total = sum((sp.part.price * sp.quantity for sp in self.servicepart_set.all()), Decimal('0.00'))
        return total

    def full_price(self):
        return self.price + self.total_parts_cost()


class ServicePart(models.Model):
    """Промежуточная таблица: запчасти в услуге"""
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    part = models.ForeignKey(SparePart, on_delete=models.CASCADE, verbose_name='Запчасть')
    quantity = models.PositiveSmallIntegerField('Количество', default=1)

    class Meta:
        verbose_name = 'Запчасть в услуге'
        verbose_name_plural = 'Запчасти в услуге'


# ──────────────────────────────────────────────
# Клиенты и мастера
# ──────────────────────────────────────────────

phone_validator = RegexValidator(
    regex=r'^\+375 \((?:29|33|44|25)\) \d{3}-\d{2}-\d{2}$',
    message='Формат: +375 (29) XXX-XX-XX'
)


class Client(models.Model):
    """Клиент (связан 1:1 с User)"""
    user = models.OneToOneField(User, on_delete=models.CASCADE,
                                related_name='client', verbose_name='Пользователь')
    phone = models.CharField('Телефон', max_length=20, validators=[phone_validator])
    birth_date = models.DateField('Дата рождения')
    address = models.CharField('Адрес', max_length=255, blank=True)

    class Meta:
        verbose_name = 'Клиент'
        verbose_name_plural = 'Клиенты'

    def __str__(self):
        return f'{self.user.get_full_name() or self.user.username}'

    def clean(self):
        super().clean()
        if self.birth_date and _age_from_birth_date(self.birth_date) < 18:
            raise ValidationError({'birth_date': 'Возраст должен быть 18+'})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def age(self):
        return _age_from_birth_date(self.birth_date)


class Master(models.Model):
    """Мастер (связан 1:1 с User)"""
    user = models.OneToOneField(User, on_delete=models.CASCADE,
                                related_name='master', verbose_name='Пользователь')
    phone = models.CharField('Телефон', max_length=20, validators=[phone_validator])
    birth_date = models.DateField('Дата рождения')
    specializations = models.ManyToManyField(Specialization, blank=True,
                                              verbose_name='Специализации')
    bio = models.TextField('О себе', blank=True)
    photo = models.ImageField('Фото', upload_to='masters/', blank=True, null=True)

    class Meta:
        verbose_name = 'Мастер'
        verbose_name_plural = 'Мастера'

    def __str__(self):
        return f'{self.user.get_full_name() or self.user.username}'

    def clean(self):
        super().clean()
        if self.birth_date and _age_from_birth_date(self.birth_date) < 18:
            raise ValidationError({'birth_date': 'Возраст должен быть 18+'})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def age(self):
        return _age_from_birth_date(self.birth_date)


# ──────────────────────────────────────────────
# Ремонты и заказы
# ──────────────────────────────────────────────

class RepairObject(models.Model):
    """Вещь, сданная в ремонт"""
    TYPES = [
        ('shoes', 'Обувь'),
        ('clothes', 'Одежда'),
        ('bags', 'Сумка/аксессуар'),
        ('other', 'Другое'),
    ]
    client = models.ForeignKey(Client, on_delete=models.CASCADE,
                               related_name='repair_objects', verbose_name='Клиент')
    item_type = models.CharField('Тип вещи', max_length=20, choices=TYPES)
    description = models.CharField('Описание вещи', max_length=255)
    photo = models.ImageField('Фото', upload_to='objects/', blank=True, null=True)

    class Meta:
        verbose_name = 'Объект ремонта'
        verbose_name_plural = 'Объекты ремонта'

    def __str__(self):
        return f'{self.get_item_type_display()} — {self.description}'


class Order(models.Model):
    """Заказ на ремонт"""
    STATUS = [
        ('new', 'Новый'),
        ('in_progress', 'В работе'),
        ('ready', 'Готов'),
        ('issued', 'Выдан'),
        ('cancelled', 'Отменён'),
    ]
    client = models.ForeignKey(Client, on_delete=models.CASCADE,
                               related_name='orders', verbose_name='Клиент')
    master = models.ForeignKey(Master, on_delete=models.SET_NULL, null=True, blank=True,
                               related_name='orders', verbose_name='Мастер')
    repair_object = models.ForeignKey(RepairObject, on_delete=models.CASCADE,
                                      related_name='orders', verbose_name='Объект ремонта')
    services = models.ManyToManyField(Service, through='OrderService',
                                      verbose_name='Услуги')
    status = models.CharField('Статус', max_length=20, choices=STATUS, default='new')
    created_at = models.DateTimeField('Создан', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлён', auto_now=True)
    notes = models.TextField('Примечания', blank=True)
    promo_code = models.ForeignKey('PromoCode', on_delete=models.SET_NULL,
                                   null=True, blank=True, verbose_name='Промокод')

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']

    def __str__(self):
        return f'Заказ #{self.pk} — {self.client}'

    def total_price(self):
        discount = Decimal('0.00')
        if self.promo_code and self.promo_code.is_active():
            discount = Decimal(self.promo_code.discount_percent) / Decimal('100')
        total = sum((os.service.full_price() * os.quantity
                    for os in self.orderservice_set.all()), Decimal('0.00'))
        return total * (Decimal('1.00') - discount)


class OrderService(models.Model):
    """Промежуточная таблица: услуги в заказе"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    service = models.ForeignKey(Service, on_delete=models.CASCADE, verbose_name='Услуга')
    quantity = models.PositiveSmallIntegerField('Количество', default=1)

    class Meta:
        verbose_name = 'Услуга в заказе'
        verbose_name_plural = 'Услуги в заказе'


# ──────────────────────────────────────────────
# Сайтовые страницы
# ──────────────────────────────────────────────

class Article(models.Model):
    """Новости/статьи"""
    title = models.CharField('Заголовок', max_length=200)
    summary = models.CharField('Краткое содержание', max_length=300)
    content = models.TextField('Полный текст')
    image = models.ImageField('Картинка', upload_to='articles/', blank=True, null=True)
    published_at = models.DateTimeField('Опубликована', default=timezone.now)

    class Meta:
        verbose_name = 'Статья'
        verbose_name_plural = 'Статьи'
        ordering = ['-published_at']

    def __str__(self):
        return self.title


class GlossaryTerm(models.Model):
    """Словарь терминов — вопрос/ответ"""
    question = models.CharField('Вопрос/термин', max_length=255)
    answer = models.TextField('Ответ/определение')
    added_at = models.DateField('Дата добавления', auto_now_add=True)

    class Meta:
        verbose_name = 'Термин'
        verbose_name_plural = 'Словарь терминов'

    def __str__(self):
        return self.question


class Employee(models.Model):
    """Контакты сотрудников"""
    name = models.CharField('ФИО', max_length=150)
    position = models.CharField('Должность', max_length=100)
    phone = models.CharField('Телефон', max_length=20, blank=True)
    email = models.EmailField('Email', blank=True)
    photo = models.ImageField('Фото', upload_to='employees/', blank=True, null=True)
    description = models.TextField('Описание работ', blank=True)

    class Meta:
        verbose_name = 'Сотрудник'
        verbose_name_plural = 'Сотрудники'

    def __str__(self):
        return self.name


class Vacancy(models.Model):
    """Вакансии"""
    title = models.CharField('Должность', max_length=150)
    description = models.TextField('Описание')
    salary = models.CharField('Зарплата', max_length=100, blank=True)
    created_at = models.DateField('Опубликовано', auto_now_add=True)
    is_active = models.BooleanField('Активна', default=True)

    class Meta:
        verbose_name = 'Вакансия'
        verbose_name_plural = 'Вакансии'

    def __str__(self):
        return self.title


class Review(models.Model):
    """Отзывы"""
    user = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name='reviews', verbose_name='Пользователь')
    rating = models.PositiveSmallIntegerField(
        'Оценка', validators=[MinValueValidator(1), MaxValueValidator(5)])
    text = models.TextField('Текст отзыва')
    created_at = models.DateTimeField('Дата', auto_now_add=True)

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} — {self.rating}★'


class PromoCode(models.Model):
    """Промокоды и купоны"""
    code = models.CharField('Код', max_length=30, unique=True)
    discount_percent = models.PositiveSmallIntegerField(
        'Скидка %', validators=[MaxValueValidator(100)])
    valid_from = models.DateField('Действует с')
    valid_to = models.DateField('Действует до')
    is_archive = models.BooleanField('В архиве', default=False)
    description = models.CharField('Описание', max_length=200, blank=True)

    class Meta:
        verbose_name = 'Промокод'
        verbose_name_plural = 'Промокоды'

    def __str__(self):
        return f'{self.code} ({self.discount_percent}%)'

    def clean(self):
        super().clean()
        if self.valid_from and self.valid_to and self.valid_from > self.valid_to:
            raise ValidationError({'valid_to': 'Дата окончания должна быть позже даты начала'})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def is_active(self):
        today = date.today()
        return (not self.is_archive and
                self.valid_from <= today <= self.valid_to)


class CompanyInfo(models.Model):
    """О компании (одна запись)"""
    name = models.CharField('Название', max_length=150)
    description = models.TextField('Описание')
    address = models.CharField('Адрес', max_length=255, blank=True)
    phone = models.CharField('Телефон', max_length=50, blank=True)
    email = models.EmailField('Email', blank=True)
    founded_year = models.PositiveSmallIntegerField('Год основания', null=True, blank=True)
    video = models.FileField('Видео о компании', upload_to='company/', blank=True, null=True)
    history = models.TextField(
        'История по годам', blank=True,
        help_text='По одной записи на строку в формате "Год: событие"'
    )
    legal_name = models.CharField('Юридическое наименование', max_length=200, blank=True)
    unp = models.CharField('УНП', max_length=30, blank=True)
    bank_details = models.CharField('Банковские реквизиты', max_length=255, blank=True)
    certificate_text = models.TextField('Текст сертификата', blank=True)

    class Meta:
        verbose_name = 'О компании'
        verbose_name_plural = 'О компании'

    def __str__(self):
        return self.name

    def history_items(self):
        """Разбирает поле history на пары (год, событие) для таблицы/списка."""
        items = []
        for line in self.history.splitlines():
            line = line.strip()
            if not line:
                continue
            if ':' in line:
                year, text = line.split(':', 1)
                items.append((year.strip(), text.strip()))
            else:
                items.append(('', line))
        return items


class Partner(models.Model):
    """Компания-партнёр, отображаемая на главной странице"""
    name = models.CharField('Название компании', max_length=150)
    logo = models.ImageField('Логотип', upload_to='partners/')
    website = models.URLField('Сайт компании')
    order = models.PositiveSmallIntegerField('Порядок', default=0)

    class Meta:
        verbose_name = 'Партнёр'
        verbose_name_plural = 'Партнёры'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name
