import base64
import calendar
import io
import logging
from collections import defaultdict
from decimal import Decimal
from statistics import mean, median, multimode

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Count
from django.db.models.functions import TruncMonth, TruncYear
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from matplotlib.ticker import MaxNLocator

from .forms import RegisterClientForm, ReviewForm
from .models import (
    Article,
    Client,
    CompanyInfo,
    Employee,
    GlossaryTerm,
    Master,
    Order,
    OrderService,
    Partner,
    PromoCode,
    RepairCategory,
    Review,
    Service,
    Vacancy,
)

CART_SESSION_KEY = 'cart'


def _get_cart(request):
    return request.session.get(CART_SESSION_KEY, {})


def _save_cart(request, cart):
    request.session[CART_SESSION_KEY] = cart
    request.session.modified = True


def _cart_items(request):
    cart = _get_cart(request)
    items = []
    total = Decimal('0.00')
    if cart:
        services = Service.objects.filter(pk__in=[int(k) for k in cart]) \
            .select_related('service_type__category').prefetch_related('servicepart_set__part')
        for service in services:
            qty = cart.get(str(service.pk), 0)
            if qty <= 0:
                continue
            line_total = service.full_price() * qty
            total += line_total
            items.append({'service': service, 'quantity': qty, 'line_total': line_total})
    return items, total

logger = logging.getLogger(__name__)


def get_weather(city='Minsk'):
    api_key = settings.OPENWEATHER_API_KEY
    if not api_key:
        return None
    try:
        url = (
            'https://api.openweathermap.org/data/2.5/weather'
            f'?q={city}&appid={api_key}&units=metric&lang=ru'
        )
        response = requests.get(url, timeout=3)
        response.raise_for_status()
        data = response.json()
        return {
            'city': city,
            'temp': data['main']['temp'],
            'description': data['weather'][0]['description'],
            'icon': data['weather'][0].get('icon', ''),
        }
    except Exception:
        logger.exception('Failed to fetch weather data')
        return None


def get_quote():
    try:
        headers = {'Authorization': f'Token token={settings.FAVQS_API_KEY}'} if settings.FAVQS_API_KEY else {}
        response = requests.get('https://favqs.com/api/qotd', headers=headers, timeout=3)
        response.raise_for_status()
        data = response.json()
        quote = data.get('quote', {})
        return {'body': quote.get('body', ''), 'author': quote.get('author', '')}
    except Exception:
        logger.exception('Failed to fetch quote data')
        return None



def base_context():
    now = timezone.localtime(timezone.now())

    # 1. Корректный перевод в UTC и форматирование в строку,
    # чтобы Django-шаблон не конвертировал время обратно в местное
    utc_now_obj = timezone.now()
    utc_now_str = utc_now_obj.strftime('%d/%m/%Y %H:%M')

    return {
        'now': now,
        'utc_now': utc_now_str,  # Теперь в шаблоне гарантированно будет UTC
        'today': now.date(),
        'calendar_text': calendar.month(now.year, now.month),
    }


def _build_statistics_chart(client_stats, category_stats, monthly_orders):
    try:
        plt.rcParams['font.family'] = 'DejaVu Sans'

        # Цвета графиков
        PRIMARY_COLOR = '#ECE0CE'
        SECONDARY_COLOR = '#DEE8D5'

        fig = plt.figure(
            figsize=(16, 15),
            dpi=140,
            constrained_layout=True
        )

        grid = fig.add_gridspec(3, 2)

        # Top clients by total
        ax1 = fig.add_subplot(grid[0, :])

        top_clients = sorted(
            client_stats,
            key=lambda item: item['total'],
            reverse=True
        )[:10]

        if top_clients:
            labels = [
                f"{row['client'].user.get_full_name() or row['client'].user.username}"
                for row in top_clients
            ]

            values = [float(row['total']) for row in top_clients]
            positions = range(len(labels))

            ax1.barh(
                list(positions),
                values,
                color=PRIMARY_COLOR
            )

            ax1.set_yticks(list(positions), labels)
            ax1.invert_yaxis()
            ax1.set_title('Топ клиентов по сумме заказов')
            ax1.set_xlabel('Сумма, руб.')

            for idx, value in enumerate(values):
                ax1.text(
                    value,
                    idx,
                    f' {value:.2f}',
                    va='center',
                    fontsize=9
                )
        else:
            ax1.text(
                0.5,
                0.5,
                'Нет данных',
                ha='center',
                va='center'
            )
            ax1.set_axis_off()

        # Category revenue
        ax2 = fig.add_subplot(grid[1, 0])

        category_stats_sorted = sorted(
            category_stats,
            key=lambda item: item['revenue'],
            reverse=True
        )

        if category_stats_sorted:
            labels = [row['name'] for row in category_stats_sorted]
            values = [
                float(row['revenue'])
                for row in category_stats_sorted
            ]
            positions = range(len(labels))

            ax2.bar(
                list(positions),
                values,
                color=PRIMARY_COLOR
            )

            ax2.set_xticks(
                list(positions),
                labels,
                rotation=25
            )

            ax2.set_title('Выручка по категориям ремонта')
            ax2.set_ylabel('Руб.')

            for idx, value in enumerate(values):
                ax2.text(
                    idx,
                    value,
                    f'{value:.0f}',
                    ha='center',
                    va='bottom',
                    fontsize=9
                )
        else:
            ax2.text(
                0.5,
                0.5,
                'Нет данных',
                ha='center',
                va='center'
            )
            ax2.set_axis_off()

        # Category popularity
        ax3 = fig.add_subplot(grid[1, 1])

        popularity = sorted(
            category_stats,
            key=lambda item: item['orders_count'],
            reverse=True
        )

        if popularity:
            labels = [row['name'] for row in popularity]
            values = [row['orders_count'] for row in popularity]

            # Чередуем два заданных цвета
            pie_colors = [
                PRIMARY_COLOR if i % 2 == 0 else SECONDARY_COLOR
                for i in range(len(values))
            ]

            ax3.pie(
                values,
                labels=labels,
                autopct='%1.0f%%',
                startangle=90,
                colors=pie_colors
            )

            ax3.set_title(
                'Популярность категорий по количеству услуг'
            )
        else:
            ax3.text(
                0.5,
                0.5,
                'Нет данных',
                ha='center',
                va='center'
            )
            ax3.set_axis_off()

        # Orders by month
        ax4 = fig.add_subplot(grid[2, :])

        if monthly_orders:
            x_labels = [
                row['month'].strftime('%m.%Y')
                for row in monthly_orders
            ]

            values = [
                row['count']
                for row in monthly_orders
            ]

            positions = list(range(len(x_labels)))

            ax4.plot(
                positions,
                values,
                marker='o',
                color=SECONDARY_COLOR
            )

            ax4.fill_between(
                positions,
                values,
                color=SECONDARY_COLOR,
                alpha=0.5
            )

            ax4.set_xticks(
                positions,
                x_labels,
                rotation=30
            )

            ax4.set_title('Заказы по месяцам')
            ax4.set_ylabel('Кол-во заказов')

            ax4.yaxis.set_major_locator(
                MaxNLocator(integer=True)
            )
        else:
            ax4.text(
                0.5,
                0.5,
                'Нет данных',
                ha='center',
                va='center'
            )
            ax4.set_axis_off()

        buffer = io.BytesIO()

        fig.savefig(
            buffer,
            format='png'
        )

        plt.close(fig)

        buffer.seek(0)

        return base64.b64encode(
            buffer.getvalue()
        ).decode('utf-8')

    except Exception:
        logger.exception(
            'Failed to build statistics chart'
        )

        return None


# Public pages

def index(request):
    ctx = base_context()
    ctx['last_article'] = Article.objects.first()
    ctx['catalog_services'] = Service.objects.select_related('service_type__category')[:6]
    ctx['partners'] = Partner.objects.all()
    ctx['banners'] = [
        {'src': '/media/banners/banner1.png', 'alt': 'Скидка 10% на первый заказ'},
        {'src': '/media/banners/banner2.png', 'alt': 'Экспресс-ремонт за 1 день'},
        {'src': '/media/banners/banner3.png', 'alt': 'Бесплатная консультация мастера'},
    ]
    if request.user.is_authenticated:
        ctx['weather'] = get_weather()
        ctx['quote'] = get_quote()
    else:
        ctx['weather'] = None
        ctx['quote'] = None
    return render(request, 'shop/index.html', ctx)


def about(request):
    ctx = base_context()
    company = CompanyInfo.objects.first()
    ctx['company'] = company
    ctx['company_logo'] = settings.MEDIA_URL + 'company_logo.png'
    ctx['history_items'] = company.history_items() if company else []
    return render(request, 'shop/about.html', ctx)


def service_detail(request, pk):
    service = get_object_or_404(
        Service.objects.select_related('service_type__category').prefetch_related('servicepart_set__part'),
        pk=pk
    )
    if request.method == 'POST':
        cart = _get_cart(request)
        key = str(service.pk)
        cart[key] = cart.get(key, 0) + 1
        _save_cart(request, cart)
        messages.success(request, f'«{service.name}» добавлена в корзину.')
        return redirect('service_detail', pk=service.pk)
    ctx = base_context()
    ctx['service'] = service
    ctx['similar'] = Service.objects.filter(
        service_type__category=service.service_type.category
    ).exclude(pk=service.pk)[:4]
    return render(request, 'shop/service_detail.html', ctx)


def cart_view(request):
    items, total = _cart_items(request)
    ctx = base_context()
    ctx['items'] = items
    ctx['total'] = total
    return render(request, 'shop/cart.html', ctx)


def cart_update(request, pk):
    if request.method == 'POST':
        cart = _get_cart(request)
        key = str(pk)
        action = request.POST.get('action')
        if action == 'increase':
            cart[key] = cart.get(key, 0) + 1
        elif action == 'decrease':
            cart[key] = cart.get(key, 0) - 1
            if cart[key] <= 0:
                cart.pop(key, None)
        _save_cart(request, cart)
    return redirect('cart')


def cart_remove(request, pk):
    if request.method == 'POST':
        cart = _get_cart(request)
        cart.pop(str(pk), None)
        _save_cart(request, cart)
        messages.success(request, 'Услуга удалена из корзины.')
    return redirect('cart')


def payment(request):
    items, total = _cart_items(request)
    if not items:
        messages.error(request, 'Корзина пуста — оплата недоступна.')
        return redirect('cart')
    if request.method == 'POST':
        card_number = request.POST.get('card_number', '')
        card_name = request.POST.get('card_name', '')
        if card_number and card_name:
            _save_cart(request, {})
            logger.info('Fake payment completed for %s, total %s', card_name, total)
            messages.success(request, f'Оплата на сумму {total:.2f} руб. прошла успешно! Спасибо за заказ.')
            return redirect('index')
        messages.error(request, 'Проверьте правильность заполнения формы оплаты.')
    ctx = base_context()
    ctx['items'] = items
    ctx['total'] = total
    return render(request, 'shop/payment.html', ctx)


def news(request):
    ctx = base_context()
    ctx['articles'] = Article.objects.all()
    return render(request, 'shop/news.html', ctx)


def news_detail(request, pk):
    ctx = base_context()
    ctx['article'] = get_object_or_404(Article, pk=pk)
    return render(request, 'shop/news_detail.html', ctx)


def glossary(request):
    ctx = base_context()
    ctx['terms'] = GlossaryTerm.objects.all()
    return render(request, 'shop/glossary.html', ctx)


def contacts(request):
    ctx = base_context()
    ctx['employees'] = Employee.objects.all()
    return render(request, 'shop/contacts.html', ctx)


def privacy(request):
    return render(request, 'shop/privacy.html', base_context())

def blank(request):
    """Пустая HTML-страница, открывается из подвала в новой вкладке."""
    return render(request, 'shop/blank.html')


def vacancies(request):
    ctx = base_context()
    ctx['vacancies'] = Vacancy.objects.filter(is_active=True)
    return render(request, 'shop/vacancies.html', ctx)


def reviews(request):
    reviews_qs = Review.objects.select_related('user').all()
    form = ReviewForm()
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('login')
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.save()
            logger.info('Review created by %s', request.user.username)
            messages.success(request, 'Отзыв добавлен!')
            return redirect('review_list')
    ctx = base_context()
    ctx.update({'reviews': reviews_qs, 'form': form})
    return render(request, 'shop/reviews.html', ctx)




def review_list(request):
    reviews_qs = Review.objects.select_related('user').all().order_by('-created_at')
    ctx = base_context()
    ctx.update({'reviews': reviews_qs})
    return render(request, 'shop/review_list.html', ctx)


def review_detail(request, pk):
    review = get_object_or_404(Review, pk=pk)
    ctx = base_context()
    ctx.update({'review': review})
    return render(request, 'shop/review_detail.html', ctx)


@login_required
def review_create(request):
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.save()
            messages.success(request, 'Отзыв успешно добавлен')
            return redirect('review_list')
    else:
        form = ReviewForm()

    ctx = base_context()
    ctx.update({'form': form, 'title': 'Добавить отзыв'})
    return render(request, 'shop/review_form.html', ctx)


@login_required
def review_update(request, pk):
    review = get_object_or_404(Review, pk=pk)

    if review.user != request.user and not request.user.is_superuser:
        messages.error(request, 'Нет доступа')
        return redirect('review_list')

    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, 'Отзыв обновлён')
            return redirect('review_detail', pk=review.pk)
    else:
        form = ReviewForm(instance=review)

    ctx = base_context()
    ctx.update({'form': form, 'title': 'Редактировать отзыв'})
    return render(request, 'shop/review_form.html', ctx)


@login_required
def review_delete(request, pk):
    review = get_object_or_404(Review, pk=pk)

    if review.user != request.user and not request.user.is_superuser:
        messages.error(request, 'Нет доступа')
        return redirect('review_list')

    if request.method == 'POST':
        review.delete()
        messages.success(request, 'Отзыв удалён')
        return redirect('review_list')

    ctx = base_context()
    ctx.update({'review': review})
    return render(request, 'shop/review_confirm_delete.html', ctx)


def promo_codes(request):
    ctx = base_context()
    ctx.update({
        'active': PromoCode.objects.filter(is_archive=False),
        'archive': PromoCode.objects.filter(is_archive=True),
    })
    return render(request, 'shop/promo_codes.html', ctx)


def services_list(request):
    services = Service.objects.select_related('service_type__category').prefetch_related('servicepart_set__part').all()
    q = request.GET.get('q', '').strip()
    cat_id = request.GET.get('category', '').strip()
    sort = request.GET.get('sort', '').strip()
    if q:
        services = services.filter(name__icontains=q)
    if cat_id:
        services = services.filter(service_type__category_id=cat_id)
    if sort == 'price_asc':
        services = services.order_by('price')
    elif sort == 'price_desc':
        services = services.order_by('-price')
    ctx = base_context()
    ctx.update({
        'services': services,
        'categories': RepairCategory.objects.all(),
        'q': q,
        'cat_id': cat_id,
        'sort': sort,
    })
    return render(request, 'shop/services.html', ctx)


# Authentication

def register(request):
    form = RegisterClientForm()
    if request.method == 'POST':
        form = RegisterClientForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация прошла успешно!')
            logger.info('Client registered: %s', user.username)
            return redirect('index')
    return render(request, 'shop/register.html', {'form': form, **base_context()})


def user_login(request):
    form = AuthenticationForm(request)
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            logger.info('User logged in: %s', user.username)
            return redirect(request.GET.get('next', 'index'))
    return render(request, 'shop/login.html', {'form': form, **base_context()})


def user_logout(request):
    username = getattr(request.user, 'username', 'anonymous')
    logout(request)
    logger.info('User logged out: %s', username)
    return redirect('index')


@login_required
def client_dashboard(request):
    try:
        client = request.user.client
    except Client.DoesNotExist:
        messages.error(request, 'Профиль клиента не найден.')
        return redirect('index')
    ctx = base_context()
    ctx.update({
        'client': client,
        'orders': Order.objects.filter(client=client)
                .prefetch_related('services').select_related('master', 'repair_object'),
    })
    return render(request, 'shop/client_dashboard.html', ctx)


@login_required
def create_order(request):
    try:
        client = request.user.client
    except Client.DoesNotExist:
        messages.error(request, 'Профиль клиента не найден.')
        return redirect('index')
    services = Service.objects.select_related('service_type__category').all()
    if request.method == 'POST':
        obj_id = request.POST.get('repair_object')
        service_ids = request.POST.getlist('services')
        notes = request.POST.get('notes', '').strip()
        promo_id = request.POST.get('promo_code') or None
        if not obj_id or not service_ids:
            messages.error(request, 'Укажите вещь и хотя бы одну услугу.')
        else:
            order = Order.objects.create(
                client=client,
                repair_object_id=obj_id,
                notes=notes,
                promo_code_id=promo_id,
            )
            for sid in service_ids:
                OrderService.objects.create(order=order, service_id=sid, quantity=1)
            logger.info('Order created: #%s by %s', order.pk, client.user.username)
            messages.success(request, f'Заказ #{order.pk} создан!')
            return redirect('client_dashboard')
    ctx = base_context()
    ctx.update({
        'client': client,
        'services': services,
        'repair_objects': client.repair_objects.all(),
        'promos': PromoCode.objects.filter(is_archive=False),
    })
    return render(request, 'shop/create_order.html', ctx)


@login_required
def master_dashboard(request):
    try:
        master = request.user.master
    except Master.DoesNotExist:
        messages.error(request, 'Профиль мастера не найден.')
        return redirect('index')
    ctx = base_context()
    ctx.update({
        'master': master,
        'orders': Order.objects.filter(master=master)
                .select_related('client', 'repair_object').prefetch_related('services'),
    })
    return render(request, 'shop/master_dashboard.html', ctx)


@login_required
def update_order_status(request, pk):
    try:
        master = request.user.master
    except Master.DoesNotExist:
        return redirect('index')
    order = get_object_or_404(Order, pk=pk, master=master)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Order.STATUS):
            order.status = new_status
            order.save(update_fields=['status', 'updated_at'])
            logger.info('Order #%s status updated to %s by %s', order.pk, new_status, master.user.username)
            messages.success(request, 'Статус обновлён.')
    return redirect('master_dashboard')


@login_required
def statistics(request):
    if not request.user.is_superuser:
        messages.error(request, 'Доступ запрещён.')
        return redirect('index')

    clients = (Client.objects.select_related('user')
               .prefetch_related('orders__orderservice_set__service__service_type__category')
               .order_by('user__last_name', 'user__first_name'))
    client_stats = []
    for client in clients:
        total = sum((order.total_price() for order in client.orders.all()), Decimal('0.00'))
        client_stats.append({'client': client, 'total': total})

    totals = [item['total'] for item in client_stats]
    stats = {
        'mean': round(mean(totals), 2) if totals else Decimal('0.00'),
        'median': round(median(totals), 2) if totals else Decimal('0.00'),
        'mode': ', '.join(f'{value:.2f}' for value in multimode(totals)) if totals else '—',
        'total_sum': round(sum(totals), 2) if totals else Decimal('0.00'),
    }

    ages = [client.age() for client in clients]
    age_stats = {
        'mean': round(mean(ages), 2) if ages else 0,
        'median': round(median(ages), 2) if ages else 0,
    }

    category_map = defaultdict(lambda: {'name': '', 'orders_count': 0, 'revenue': Decimal('0.00')})
    orders = (Order.objects.select_related('client', 'master', 'repair_object', 'promo_code')
              .prefetch_related('orderservice_set__service__service_type__category'))
    for order in orders:
        for order_service in order.orderservice_set.all():
            category = order_service.service.service_type.category
            bucket = category_map[category.pk]
            bucket['name'] = category.name
            bucket['orders_count'] += order_service.quantity
            bucket['revenue'] += order_service.service.full_price() * order_service.quantity

    category_stats = list(category_map.values())
    most_popular_category = max(category_stats, key=lambda item: item['orders_count'], default=None)
    most_profitable_category = max(category_stats, key=lambda item: item['revenue'], default=None)

    monthly_orders = list(
        Order.objects.annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )

    stats_chart = _build_statistics_chart(client_stats, category_stats, monthly_orders)

    orders_by_year = (
        Order.objects
        .annotate(year=TruncYear('created_at'))
        .values('year')
        .annotate(count=Count('id'))
        .order_by('year')
    )

    ctx = base_context()
    ctx.update({
        'client_stats': client_stats,
        'stats': stats,
        'age_stats': age_stats,
        'category_stats': sorted(category_stats, key=lambda item: item['orders_count'], reverse=True),
        'most_popular_category': most_popular_category,
        'most_profitable_category': most_profitable_category,
        'orders_by_year': orders_by_year,
        'statistics_chart': stats_chart,
    })
    return render(request, 'shop/statistics.html', ctx)


@login_required
def service_create(request):
    if not request.user.is_superuser:
        return redirect('services')
    from django import forms as dj_forms
    class ServiceForm(dj_forms.ModelForm):
        class Meta:
            from .models import Service
            model = Service
            fields = ['name', 'service_type', 'price', 'duration_days']
    form = ServiceForm()
    if request.method == 'POST':
        form = ServiceForm(request.POST)
        if form.is_valid():
            form.save()
            logger.info('Service created by %s', request.user.username)
            messages.success(request, 'Услуга добавлена.')
            return redirect('services')
    return render(request, 'shop/service_form.html', {'form': form, 'action': 'Добавить', **base_context()})


@login_required
def service_update(request, pk):
    if not request.user.is_superuser:
        return redirect('services')
    from django import forms as dj_forms
    service = get_object_or_404(Service, pk=pk)
    class ServiceForm(dj_forms.ModelForm):
        class Meta:
            from .models import Service
            model = Service
            fields = ['name', 'service_type', 'price', 'duration_days']
    form = ServiceForm(instance=service)
    if request.method == 'POST':
        form = ServiceForm(request.POST, instance=service)
        if form.is_valid():
            form.save()
            logger.info('Service updated by %s', request.user.username)
            messages.success(request, 'Услуга обновлена.')
            return redirect('services')
    return render(request, 'shop/service_form.html', {'form': form, 'action': 'Сохранить', **base_context()})


@login_required
def service_delete(request, pk):
    if not request.user.is_superuser:
        return redirect('services')
    service = get_object_or_404(Service, pk=pk)
    if request.method == 'POST':
        service.delete()
        logger.info('Service deleted by %s', request.user.username)
        messages.success(request, 'Услуга удалена.')
        return redirect('services')
    return render(request, 'shop/confirm_delete.html', {'obj': service, **base_context()})
