from django.contrib.auth.models import AbstractUser, UserManager
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(r"^\+?[0-9 ()-]{7,20}$", "Telefon raqami noto'g'ri. Masalan: +998 90 123 45 67")


class AppUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra):
        extra["role"] = User.Role.ADMIN
        return super().create_superuser(username, email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        TEACHER = "teacher", "Tarbiyachi"
        PARENT = "parent", "Ota-ona"

    role = models.CharField("Rol", max_length=10, choices=Role.choices, default=Role.PARENT, db_index=True)
    phone = models.CharField("Telefon", max_length=20, blank=True, validators=[phone_validator])

    objects = AppUserManager()

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    def __str__(self):
        return self.display_name


class LoginAttempt(models.Model):
    key = models.CharField(max_length=200, unique=True)
    failures = models.PositiveSmallIntegerField(default=0)
    last_failure = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.key
