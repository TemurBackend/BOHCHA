from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from core.utils import today


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", "Keldi"
        ABSENT = "absent", "Kelmadi"
        LATE = "late", "Kechikdi"
        EARLY = "early", "Erta ketdi"

    child = models.ForeignKey("children.Child", on_delete=models.CASCADE, related_name="attendance", verbose_name="Bola")
    date = models.DateField("Sana", default=today, db_index=True)
    status = models.CharField("Holat", max_length=10, choices=Status.choices)
    arrival_time = models.TimeField("Kelgan vaqti", null=True, blank=True)
    departure_time = models.TimeField("Ketgan vaqti", null=True, blank=True)
    note = models.CharField("Izoh", max_length=255, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "child__full_name"]
        constraints = [
            models.UniqueConstraint(fields=["child", "date"], name="attendance_once_per_day"),
            models.CheckConstraint(
                condition=Q(departure_time__isnull=True) | Q(arrival_time__isnull=True) | Q(departure_time__gte=F("arrival_time")),
                name="attendance_time_order",
            ),
        ]

    def clean(self):
        if self.date and self.date > today():
            raise ValidationError({"date": "Kelajak sanaga davomat kiritib bo'lmaydi."})
        if self.status == self.Status.ABSENT and (self.arrival_time or self.departure_time):
            raise ValidationError("Kelmagan bola uchun vaqt kiritilmaydi.")
        if self.arrival_time and self.departure_time and self.departure_time < self.arrival_time:
            raise ValidationError({"departure_time": "Ketgan vaqt kelgan vaqtdan oldin bo'lmasin."})

    def __str__(self):
        return f"{self.child} — {self.date:%d.%m.%Y}: {self.get_status_display()}"
