from datetime import date
import re

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import Client, Review, Order


PHONE_RE = re.compile(r'^\+375 \((?:29|33|44|25)\) \d{3}-\d{2}-\d{2}$')


def _date_18_years_ago():
    today = date.today()
    try:
        return today.replace(year=today.year - 18)
    except ValueError:
        return today.replace(month=2, day=28, year=today.year - 18)


class RegisterClientForm(UserCreationForm):
    first_name = forms.CharField(label='Имя', max_length=50)
    last_name = forms.CharField(label='Фамилия', max_length=50)
    phone = forms.CharField(
        label='Телефон',
        max_length=20,
        widget=forms.TextInput(attrs={
            'placeholder': '+375 (29) XXX-XX-XX',
            'pattern': r'\+375 \((29|33|44|25)\) \d{3}-\d{2}-\d{2}',
            'title': 'Введите телефон в формате +375 (29) XXX-XX-XX',
            'inputmode': 'tel',
        })
    )
    birth_date = forms.DateField(
        label='Дата рождения',
        widget=forms.DateInput(attrs={
            'type': 'date',
            'max': _date_18_years_ago().isoformat(),
        })
    )
    address = forms.CharField(label='Адрес', max_length=255, required=False)

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email',
                  'password1', 'password2', 'phone', 'birth_date', 'address']

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if not PHONE_RE.match(phone):
            raise ValidationError('Формат: +375 (29) XXX-XX-XX')
        return phone

    def clean_birth_date(self):
        bd = self.cleaned_data['birth_date']
        age = date.today().year - bd.year - (
            (date.today().month, date.today().day) < (bd.month, bd.day)
        )
        if age < 18:
            raise ValidationError('Возраст должен быть 18+')
        return bd

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data.get('email', '')
        if commit:
            user.save()
            Client.objects.create(
                user=user,
                phone=self.cleaned_data['phone'],
                birth_date=self.cleaned_data['birth_date'],
                address=self.cleaned_data.get('address', '')
            )
        return user


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'text']
        widgets = {
            'rating': forms.Select(
                choices=[(i, f'{i}★') for i in range(1, 6)],
                attrs={'required': True},
            ),
            'text': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Напишите ваш отзыв...', 'required': True}),
        }
        labels = {
            'rating': 'Оценка',
            'text': 'Текст отзыва',
        }


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['repair_object', 'notes', 'promo_code']
        labels = {
            'repair_object': 'Вещь для ремонта',
            'notes': 'Примечания',
            'promo_code': 'Промокод',
        }
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, client, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['repair_object'].queryset = client.repair_objects.all()
        self.fields['promo_code'].required = False
