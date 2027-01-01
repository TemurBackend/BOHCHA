from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce

from core.utils import today

MONEY = DecimalField(max_digits=14, decimal_places=0)


class InvoiceQuerySet(models.QuerySet):
    def with_totals(self):
        paid = Coalesce(
            Sum("payments__amount", filter=Q(payments__is_cancelled=False)), Value(0), output_field=MONEY
        )
        return self.annotate(paid_total=paid).annotate(
            balance_total=models.ExpressionWrapper(F("amount") - F("paid_total"), output_field=MONEY)
        ).order_by("-month", "child__full_name", "pk")


class Invoice(models.Model):
    """Bir bola uchun bir oylik to'lov majburiyati."""

    child = models.ForeignKey("children.Child", on_delete=models.CASCADE, related_name="invoices", verbose_name="Bola")
    month = models.DateField("Oy")
    amount = models.DecimalField("Summa", max_digits=12, decimal_places=0, validators=[MinValueValidator(1)])
    due_date = models.DateField("To'lov muddati")
    note = models.CharField("Izoh", max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = InvoiceQuerySet.as_manager()

    class Meta:
        ordering = ["-month", "child__full_name"]
        indexes = [models.Index(fields=["month"])]
        constraints = [
            models.UniqueConstraint(fields=["child", "month"], name="invoice_once_per_month"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="invoice_amount_positive"),
        ]

    @property
    def paid(self):
        if hasattr(self, "paid_total"):
            return self.paid_total
        return self.payments.filter(is_cancelled=False).aggregate(s=Sum("amount"))["s"] or 0

    @property
    def balance(self):
        return self.amount - self.paid

    @property
    def state(self):
        if self.balance <= 0:
            return ("To'langan", "success")
        if self.due_date < today():
            return ("Muddati o'tgan", "danger")
        if self.paid > 0:
            return ("Qisman", "warning")
        return ("Kutilmoqda", "secondary")

    def __str__(self):
        return f"{self.child} — {self.month:%m.%Y}"


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "Naqd"
        CARD = "card", "Plastik karta (terminal)"
        TRANSFER = "transfer", "Bank o'tkazmasi"
        ONLINE = "online", "Onlayn (to'lov tizimi)"

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField("Summa", max_digits=12, decimal_places=0, validators=[MinValueValidator(1)])
    method = models.CharField("To'lov usuli", max_length=10, choices=Method.choices)
    paid_on = models.DateField("To'lov sanasi", default=today, db_index=True)
    note = models.CharField("Izoh", max_length=255, blank=True)
    provider = models.CharField(max_length=40, blank=True)
    external_id = models.CharField(max_length=120, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    is_cancelled = models.BooleanField("Bekor qilingan", default=False)
    cancel_reason = models.CharField("Bekor qilish sababi", max_length=255, blank=True)

    class Meta:
        ordering = ["-paid_on", "-pk"]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="payment_amount_positive"),
            models.UniqueConstraint(
                fields=["provider", "external_id"], condition=~Q(external_id=""), name="payment_unique_external"
            ),
        ]

    @property
    def receipt_number(self):
        return f"KV-{self.paid_on:%Y}-{self.pk:06d}"

    def __str__(self):
        return f"{self.receipt_number}: {self.amount}"
