"""Интеграционные тесты: главная страница и внешние сервисы (HTTP-запросы заменены заглушками)."""
import pytest
import requests
import responses
from django.urls import reverse

from shop.tests.conftest import login

WEATHER_URL = 'https://api.openweathermap.org/data/2.5/weather'
QUOTE_URL = 'https://favqs.com/api/qotd'

WEATHER_JSON = {'main': {'temp': 7.5}, 'weather': [{'description': 'облачно', 'icon': '04d'}]}
QUOTE_JSON = {'quote': {'body': 'Мерь семь раз', 'author': 'Пословица'}}

pytestmark = pytest.mark.django_db


@pytest.fixture
def user_http(client_profile):
    return login(client_profile.user)


def test_index_shows_weather_and_quote_from_external_services(user_http, api):
    api.add(responses.GET, WEATHER_URL, json=WEATHER_JSON)
    api.add(responses.GET, QUOTE_URL, json=QUOTE_JSON)

    response = user_http.get(reverse('index'))

    assert response.status_code == 200
    assert 'облачно' in response.content.decode()
    assert 'Мерь семь раз' in response.content.decode()


def test_weather_request_has_city_units_and_key(user_http, api, settings):
    settings.OPENWEATHER_API_KEY = 'my-key'
    api.add(responses.GET, WEATHER_URL, json=WEATHER_JSON)
    api.add(responses.GET, QUOTE_URL, json=QUOTE_JSON)

    user_http.get(reverse('index'))

    weather_call = api.calls[0].request.url
    assert 'q=Minsk' in weather_call
    assert 'units=metric' in weather_call
    assert 'appid=my-key' in weather_call


def test_quote_request_sends_token_header(user_http, api, settings):
    settings.FAVQS_API_KEY = 'quote-key'
    api.add(responses.GET, WEATHER_URL, json=WEATHER_JSON)
    api.add(responses.GET, QUOTE_URL, json=QUOTE_JSON)

    user_http.get(reverse('index'))

    quote_request = api.calls[1].request
    assert quote_request.headers['Authorization'] == 'Token token=quote-key'


def test_anonymous_user_does_not_trigger_external_requests(http, api):
    response = http.get(reverse('index'))

    assert response.status_code == 200
    assert len(api.calls) == 0


@pytest.mark.parametrize('status', [404, 429, 500, 503])
def test_index_works_when_services_return_error_status(user_http, api, status):
    api.add(responses.GET, WEATHER_URL, status=status)
    api.add(responses.GET, QUOTE_URL, status=status)

    response = user_http.get(reverse('index'))

    assert response.status_code == 200
    assert response.context['weather'] is None
    assert response.context['quote'] is None


@pytest.mark.parametrize('error', [requests.ConnectionError(), requests.Timeout()])
def test_index_works_when_services_are_unreachable(user_http, api, error):
    api.add(responses.GET, WEATHER_URL, body=error)
    api.add(responses.GET, QUOTE_URL, body=error)

    response = user_http.get(reverse('index'))

    assert response.status_code == 200
    assert response.context['weather'] is None
    assert response.context['quote'] is None


def test_index_works_when_service_returns_broken_json(user_http, api):
    api.add(responses.GET, WEATHER_URL, body='not json', status=200)
    api.add(responses.GET, QUOTE_URL, json=QUOTE_JSON)

    response = user_http.get(reverse('index'))

    assert response.context['weather'] is None
    assert response.context['quote']['author'] == 'Пословица'
