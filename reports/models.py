from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from core.files import RandomName
from core.utils import today


class DailyReport(models.Model):
    class Eating(models.TextChoices):
        ALL = "all", "Hammasini yedi"
        PART = "part", "Qisman yedi"
        NONE = "none", "Yemadi"

    class Sleep(models.TextChoices):
        GOOD = "good", "Yaxshi uxladi"
        RESTLESS = "restless", "Notinch uxladi"
        NONE = "none", "Uxlamadi"

    class Mood(models.TextChoices):
        HAPPY = "happy", "😊 Xursand"
        CALM = "calm", "🙂 Xotirjam"
        SAD = "sad", "😟 Xafa"
        SICK = "sick", "🤒 Holsiz"

    child = models.ForeignKey("children.Child", on_delete=models.CASCADE, related_name="daily_reports", verbose_name="Bola")
    date = models.DateField("Sana", default=today)
    mood = models.CharField("Kayfiyat", max_length=10, choices=Mood.choices, blank=True)
    breakfast = models.CharField("Nonushta", max_length=5, choices=Eating.choices, blank=True)
    lunch = models.CharField("Tushlik", max_length=5, choices=Eating.choices, blank=True)
    snack = models.CharField("Tushdan keyingi taom", max_length=5, choices=Eating.choices, blank=True)
    dinner = models.CharField("Kechki ovqat", max_length=5, choices=Eating.choices, blank=True)
    sleep_start = models.TimeField("Uyqu boshlanishi", null=True, blank=True)
    sleep_end = models.TimeField("Uyqu tugashi", null=True, blank=True)
    sleep_quality = models.CharField("Uyqu sifati", max_length=10, choices=Sleep.choices, blank=True)
    activities = models.TextField("Mashg'ulotlar", blank=True)
    learning = models.TextField("O'rganish natijalari", blank=True)
    observations = models.TextField("Umumiy kuzatuvlar", blank=True)
    parent_note = models.TextField("Ota-onaga eslatma", blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="daily_reports")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "child__full_name"]
        indexes = [models.Index(fields=["date"])]
        constraints = [models.UniqueConstraint(fields=["child", "date"], name="daily_report_once")]

    def clean(self):
        if self.date and self.date > today():
            raise ValidationError({"date": "Kelajak sana uchun hisobot yozib bo'lmaydi."})
        if bool(self.sleep_start) != bool(self.sleep_end):
            raise ValidationError("Uyqu boshlanishi va tugashini birga kiriting.")
        if self.sleep_start and self.sleep_start >= self.sleep_end:
            raise ValidationError({"sleep_end": "Uyg'onish vaqti uxlash vaqtidan keyin bo'lsin."})

    @property
    def meals(self):
        fields = ("breakfast", "lunch", "snack", "dinner")
        return [
            (self._meta.get_field(f).verbose_name, getattr(self, f"get_{f}_display")())
            for f in fields if getattr(self, f)
        ]

    def __str__(self):
        return f"{self.child} — {self.date:%d.%m.%Y}"


class MediaFile(models.Model):
    class Kind(models.TextChoices):
        IMAGE = "image", "Rasm"
        VIDEO = "video", "Video"

    child = models.ForeignKey("children.Child", on_delete=models.CASCADE, related_name="media", verbose_name="Bola")
    file = models.FileField("Fayl", upload_to=RandomName("activities"))
    kind = models.CharField(max_length=5, choices=Kind.choices)
    caption = models.CharField("Izoh", max_length=200, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.caption or f"{self.get_kind_display()} — {self.child}"
