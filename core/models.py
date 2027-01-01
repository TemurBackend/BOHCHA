from django.conf import settings
from django.db import models


class KindergartenInfo(models.Model):
    name = models.CharField("Bog'cha nomi", max_length=150, default="Quyoshcha bog'chasi")
    address = models.CharField("Manzil", max_length=255, blank=True)
    phone = models.CharField("Telefon", max_length=30, blank=True)
    email = models.EmailField("Email", blank=True)
    director = models.CharField("Direktor", max_length=150, blank=True)
    opening_time = models.TimeField("Ish boshlanishi", default="07:30")
    closing_time = models.TimeField("Ish tugashi", default="18:00")
    payment_due_day = models.PositiveSmallIntegerField("To'lov muddati (oyning kuni)", default=10)

    class Meta:
        verbose_name = "Bog'cha ma'lumoti"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]


class ActivityLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="activities")
    action = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.action
