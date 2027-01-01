from datetime import timedelta

from django import forms
from django.conf import settings
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.db import transaction
from django.utils import timezone

from core.forms import BootstrapFormMixin

from .models import LoginAttempt, User


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    def clean(self):
        username = (self.cleaned_data.get("username") or "").lower()
        meta = self.request.META if self.request else {}
        address = (settings.BEHIND_PROXY and meta.get("HTTP_X_REAL_IP")) or meta.get("REMOTE_ADDR", "")
        key = f"{username}|{address}"[:200]
        window = timezone.now() - timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
        LoginAttempt.objects.filter(last_failure__lt=window).delete()
        attempt = LoginAttempt.objects.filter(key=key).first()
        if attempt and attempt.failures >= settings.LOGIN_MAX_ATTEMPTS:
            raise forms.ValidationError(
                f"Juda ko'p urinish. {settings.LOGIN_LOCK_MINUTES} daqiqadan keyin qayta urinib ko'ring."
            )
        try:
            data = super().clean()
        except forms.ValidationError:
            attempt, _ = LoginAttempt.objects.get_or_create(key=key)
            attempt.failures += 1
            attempt.save()
            raise
        LoginAttempt.objects.filter(key=key).delete()
        return data


class StyledPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    pass


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone"]


class AccountProfileForm(BootstrapFormMixin, forms.ModelForm):
    """Foydalanuvchi + rol profili (tarbiyachi yoki ota-ona) bitta formada."""

    role = None
    user_fields = ["username", "first_name", "last_name", "email", "phone", "is_active"]

    username = forms.CharField(label="Login", max_length=150, validators=[User.username_validator])
    first_name = forms.CharField(label="Ism", max_length=150)
    last_name = forms.CharField(label="Familiya", max_length=150)
    email = forms.EmailField(label="Email", required=False)
    phone = forms.CharField(label="Telefon", max_length=20, validators=User._meta.get_field("phone").validators)
    is_active = forms.BooleanField(label="Faol (tizimga kira oladi)", required=False, initial=True)
    password = forms.CharField(
        label="Parol",
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Tahrirlashda bo'sh qoldirilsa, parol o'zgarmaydi.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = self.instance.user if self.instance.pk else User(role=self.role)
        if self.instance.pk:
            for name in self.user_fields:
                self.initial[name] = getattr(self.user, name)
        else:
            self.fields["password"].required = True
        self.order_fields(self.user_fields + ["password"])

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=username).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("Bu login band.")
        return username

    def clean(self):
        data = super().clean()
        password = data.get("password")
        if password:
            candidate = User(
                username=data.get("username", ""),
                first_name=data.get("first_name", ""),
                last_name=data.get("last_name", ""),
            )
            try:
                password_validation.validate_password(password, candidate)
            except forms.ValidationError as error:
                self.add_error("password", error)
        return data

    @transaction.atomic
    def save(self, commit=True):
        for name in self.user_fields:
            setattr(self.user, name, self.cleaned_data[name])
        if self.cleaned_data.get("password"):
            self.user.set_password(self.cleaned_data["password"])
        self.user.role = self.role
        self.user.save()
        self.instance.user = self.user
        return super().save(commit)
