from django.conf import settings
from django.db import models


class ParentProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parent_profile")
    address = models.CharField("Manzil", max_length=255, blank=True)
    workplace = models.CharField("Ish joyi", max_length=150, blank=True)

    class Meta:
        ordering = ["user__last_name", "user__first_name"]

    def __str__(self):
        phone = f" ({self.user.phone})" if self.user.phone else ""
        return f"{self.user.display_name}{phone}"
