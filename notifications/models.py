from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=150)
    body = models.CharField(max_length=300)
    url = models.CharField(max_length=200, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["user", "read_at"])]

    def __str__(self):
        return f"{self.title}: {self.body}"


class Announcement(models.Model):
    class Audience(models.TextChoices):
        ALL = "all", "Hammaga"
        TEACHERS = "teachers", "Tarbiyachilarga"
        PARENTS = "parents", "Ota-onalarga"
        GROUP = "group", "Bitta guruhga"

    title = models.CharField("Sarlavha", max_length=150)
    body = models.TextField("Matn")
    audience = models.CharField("Kimga", max_length=10, choices=Audience.choices, default=Audience.ALL)
    group = models.ForeignKey(
        "groups.KindergartenGroup", null=True, blank=True, on_delete=models.CASCADE,
        related_name="announcements", verbose_name="Guruh",
    )
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def clean(self):
        if self.audience == self.Audience.GROUP and not self.group_id:
            raise ValidationError({"group": "Guruhni tanlang."})
        if self.audience != self.Audience.GROUP:
            self.group = None

    def __str__(self):
        return self.title
