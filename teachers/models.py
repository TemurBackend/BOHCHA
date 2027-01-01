from django.conf import settings
from django.db import models


class TeacherProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="teacher_profile")
    position = models.CharField("Lavozim", max_length=100, default="Tarbiyachi")
    hire_date = models.DateField("Ishga kirgan sana", null=True, blank=True)
    can_view_finance = models.BooleanField(
        "Moliyaviy ma'lumotni ko'rishga ruxsat", default=False,
        help_text="Faqat o'z guruhidagi bolalarning to'lovlari (o'zgartira olmaydi).",
    )

    class Meta:
        ordering = ["user__last_name", "user__first_name"]

    def __str__(self):
        return self.user.display_name
