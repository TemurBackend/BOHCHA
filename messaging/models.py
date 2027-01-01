from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Message(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages")
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_messages")
    body = models.TextField("Xabar", max_length=2000)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        indexes = [models.Index(fields=["recipient", "read_at"]), models.Index(fields=["sender", "recipient"])]
        constraints = [models.CheckConstraint(condition=~Q(sender=F("recipient")), name="message_not_to_self")]

    def __str__(self):
        return f"{self.sender} → {self.recipient}: {self.body[:40]}"
