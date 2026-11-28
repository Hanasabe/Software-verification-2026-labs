from datetime import date, timedelta
from decimal import Decimal
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client as HttpClient
from django.test import TestCase, override_settings
from django.urls import reverse

from shop.models import (
    Article,
    Client,
    CompanyInfo,
    Employee,
    GlossaryTerm,
    Master,
    Order,
    OrderService,
    PromoCode,
    RepairCategory,
    RepairObject,
    Review,
    Service,
    ServicePart,
    ServiceType,
    SparePart,
    Specialization,
    Vacancy,
)


class ViewTests(TestCase):
    def setUp(self):
        self.http = HttpClient()
        self.cat = RepairCategory.objects.create(name='Обувь')
        self.st = ServiceType.objects.create(name='Набойки', category=self.cat)
        self.part = SparePart.objects.create(name='Набойка', price=Decimal('5.00'), stock=10)
        self.service = Service.objects.create(name='Замена набоек', service_type=self.st, price=Decimal('15.00'))
        ServicePart.objects.create(service=self.service, part=self.part, quantity=2)

        user = User.objects.create_user(username='client1', password='pass12345', first_name='Иван', last_name='Петров')
        self.client_profile = Client.objects.create(user=user, phone='+375 (29) 111-11-11', birth_date=date(1990, 1, 1))
        self.obj = RepairObject.objects.create(client=self.client_profile, item_type='shoes', description='Ботинки')
        self.promo = PromoCode.objects.create(
            code='SALE10',
            discount_percent=10,
            valid_from=date.today() - timedelta(days=1),
            valid_to=date.today() + timedelta(days=1),
        )
        self.master_user = User.objects.create_user(username='master1', password='pass12345')
        self.master = Master.objects.create(user=self.master_user, phone='+375 (29) 222-22-22', birth_date=date(1985, 1, 1))
        self.master.specializations.add(Specialization.objects.create(name='Ремонт обуви'))
        self.order = Order.objects.create(client=self.client_profile, repair_object=self.obj, master=self.master)
        OrderService.objects.create(order=self.order, service=self.service, quantity=1)

        Article.objects.create(title='News', summary='Summary', content='Content')
        CompanyInfo.objects.create(name='Company', description='Desc')
        GlossaryTerm.objects.create(question='Q', answer='A')
        Vacancy.objects.create(title='Job', description='Desc')
        Employee.objects.create(name='Emp', position='Pos', phone='1', email='e@example.com')
        Review.objects.create(user=self.client_profile.user, rating=5, text='Great')

    def test_index_public(self):
        resp = self.http.get(reverse('index'))
        self.assertEqual(resp.status_code, 200)
        self.assertIsNone(resp.context['weather'])
        self.assertIsNone(resp.context['quote'])

    def test_index_authenticated_uses_api_helpers(self):
        self.http.login(username='client1', password='pass12345')
        with patch('shop.views.get_weather', return_value={'city': 'Minsk'}), patch('shop.views.get_quote', return_value={'body': 'x', 'author': 'y'}):
            resp = self.http.get(reverse('index'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['weather']['city'], 'Minsk')

    def test_services_search(self):
        resp = self.http.get(reverse('services'), {'q': 'набоек', 'sort': 'price_desc'})
        self.assertContains(resp, 'Замена набоек')

    def test_reviews_requires_login_for_post(self):
        resp = self.http.post(reverse('review_create'), {'rating': 5, 'text': 'Text'})
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('login'), resp.url)

    def test_login_client_dashboard_and_order_create(self):
        self.http.login(username='client1', password='pass12345')
        dash = self.http.get(reverse('client_dashboard'))
        self.assertEqual(dash.status_code, 200)
        create = self.http.post(reverse('create_order'), {
            'repair_object': self.obj.pk,
            'services': [self.service.pk],
            'promo_code': self.promo.pk,
            'notes': 'note',
        })
        self.assertEqual(create.status_code, 302)
        self.assertTrue(Order.objects.filter(client=self.client_profile).exists())

    def test_master_dashboard_and_status_update(self):
        self.http.login(username='master1', password='pass12345')
        dash = self.http.get(reverse('master_dashboard'))
        self.assertEqual(dash.status_code, 200)
        upd = self.http.post(reverse('update_order_status', args=[self.order.pk]), {'status': 'ready'})
        self.assertEqual(upd.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'ready')


    def test_seed_data_command_populates_demo_content(self):
        with TemporaryDirectory() as tmpdir, override_settings(MEDIA_ROOT=tmpdir):
            call_command('seed_data', verbosity=0)

        self.assertGreaterEqual(Article.objects.count(), 3)
        self.assertGreaterEqual(Service.objects.count(), 12)
        self.assertGreaterEqual(Employee.objects.exclude(photo='').count(), 3)
        self.assertGreaterEqual(Client.objects.count(), 5)
        self.assertTrue(User.objects.filter(username='admin').exists())

    def test_superuser_only_statistics_and_crud(self):
        User.objects.create_superuser('admin', 'admin@example.com', 'pass12345')
        self.http.login(username='admin', password='pass12345')
        stats = self.http.get(reverse('statistics'))
        self.assertEqual(stats.status_code, 200)
        service_create = self.http.post(reverse('service_create'), {
            'name': 'New service',
            'service_type': self.st.pk,
            'price': '11.00',
            'duration_days': 2,
        })
        self.assertEqual(service_create.status_code, 302)
        self.assertTrue(Service.objects.filter(name='New service').exists())
