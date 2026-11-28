from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from shop.models import (
    Article,
    Client,
    CompanyInfo,
    Order,
    OrderService,
    PromoCode,
    RepairCategory,
    RepairObject,
    Service,
    ServicePart,
    ServiceType,
    SparePart,
)


class ModelTests(TestCase):
    def setUp(self):
        self.cat = RepairCategory.objects.create(name='Обувь')
        self.st = ServiceType.objects.create(name='Набойки', category=self.cat)
        self.part = SparePart.objects.create(name='Набойка', price=Decimal('5.00'), stock=10)
        self.service = Service.objects.create(name='Замена набоек', service_type=self.st, price=Decimal('15.00'))
        ServicePart.objects.create(service=self.service, part=self.part, quantity=2)

        user = User.objects.create_user(username='client1', password='pass12345', first_name='Иван', last_name='Петров')
        self.client = Client.objects.create(user=user, phone='+375 (29) 111-11-11', birth_date=date(1990, 1, 1))
        self.obj = RepairObject.objects.create(client=self.client, item_type='shoes', description='Ботинки')
        self.promo = PromoCode.objects.create(
            code='SALE10',
            discount_percent=10,
            valid_from=date.today() - timedelta(days=1),
            valid_to=date.today() + timedelta(days=1),
        )

    def test_service_full_price_uses_parts(self):
        self.assertEqual(self.service.total_parts_cost(), Decimal('10.00'))
        self.assertEqual(self.service.full_price(), Decimal('25.00'))

    def test_order_total_price_with_promo(self):
        order = Order.objects.create(client=self.client, repair_object=self.obj, promo_code=self.promo)
        OrderService.objects.create(order=order, service=self.service, quantity=2)
        self.assertEqual(order.total_price(), Decimal('45.00'))

    def test_client_age(self):
        self.assertGreaterEqual(self.client.age(), 18)

    def test_company_info_str(self):
        company = CompanyInfo.objects.create(name='Ателье', description='Тест')
        self.assertEqual(str(company), 'Ателье')

    def test_article_ordering(self):
        Article.objects.create(title='A', summary='A', content='A', published_at=timezone.now() - timezone.timedelta(days=1))
        Article.objects.create(title='B', summary='B', content='B', published_at=timezone.now())
        self.assertEqual(list(Article.objects.values_list('title', flat=True)), ['B', 'A'])
