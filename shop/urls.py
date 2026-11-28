from django.urls import path, re_path

from . import views

urlpatterns = [
    # Публичные страницы
    path('', views.index, name='index'),
    path('about/', views.about, name='about'),
    path('news/', views.news, name='news'),
    re_path(r'^news/(?P<pk>\d+)/$', views.news_detail, name='news_detail'),
    path('glossary/', views.glossary, name='glossary'),
    path('contacts/', views.contacts, name='contacts'),
    path('privacy/', views.privacy, name='privacy'),
    path('blank/', views.blank, name='blank'),
    path('vacancies/', views.vacancies, name='vacancies'),
    path('reviews/', views.review_list, name='review_list'),
    path('reviews/add/', views.review_create, name='review_create'),
    re_path(r'^reviews/(?P<pk>\d+)/$', views.review_detail, name='review_detail'),
    re_path(r'^reviews/(?P<pk>\d+)/edit/$', views.review_update, name='review_update'),
    re_path(r'^reviews/(?P<pk>\d+)/delete/$', views.review_delete, name='review_delete'),
    path('promo/', views.promo_codes, name='promo_codes'),
    path('services/', views.services_list, name='services'),
    re_path(r'^catalog/(?P<pk>\d+)/$', views.service_detail, name='service_detail'),

    # Корзина и оплата
    path('cart/', views.cart_view, name='cart'),
    re_path(r'^cart/update/(?P<pk>\d+)/$', views.cart_update, name='cart_update'),
    re_path(r'^cart/remove/(?P<pk>\d+)/$', views.cart_remove, name='cart_remove'),
    path('payment/', views.payment, name='payment'),

    # Аутентификация
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Личный кабинет клиента
    path('dashboard/', views.client_dashboard, name='client_dashboard'),
    path('dashboard/order/new/', views.create_order, name='create_order'),

    # Личный кабинет мастера
    path('master/', views.master_dashboard, name='master_dashboard'),
    re_path(r'^master/order/(?P<pk>\d+)/status/$', views.update_order_status, name='update_order_status'),

    # Статистика (superuser)
    path('statistics/', views.statistics, name='statistics'),

    # CRUD услуг (superuser)
    path('services/new/', views.service_create, name='service_create'),
    re_path(r'^services/(?P<pk>\d+)/edit/$', views.service_update, name='service_update'),
    re_path(r'^services/(?P<pk>\d+)/delete/$', views.service_delete, name='service_delete'),
]
