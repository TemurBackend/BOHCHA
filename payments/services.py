import calendar

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from core.models import KindergartenInfo
from core.utils import log_activity, money, month_start, today
from notifications.services import notify_parents

from .models import Invoice, Payment


def due_date_for(month):
    day = min(KindergartenInfo.load().payment_due_day, calendar.monthrange(month.year, month.month)[1])
    return month.replace(day=day)


@transaction.atomic
def generate_invoices(month, user=None):
    """Faol bolalar uchun oylik hisoblarni yaratadi. Takror chaqirish xavfsiz."""
    from children.models import Child

    month = month_start(month)
    last_day = month.replace(day=calendar.monthrange(month.year, month.month)[1])
    created = 0
    children = Child.objects.filter(status="active", registration_date__lte=last_day).select_related("group")
    for child in children:
        if child.fee <= 0:
            continue
        _, is_new = Invoice.objects.get_or_create(
            child=child, month=month, defaults={"amount": child.fee, "due_date": due_date_for(month)}
        )
        if is_new:
            created += 1
            notify_parents(child, "Yangi to'lov hisobi",
                           f"{child.full_name}: {month:%m.%Y} uchun {money(child.fee)} so'm.", "/payments/")
    if created:
        log_activity(user, f"{month:%m.%Y} uchun {created} ta hisob yaratildi")
    return created


@transaction.atomic
def record_payment(invoice_id, amount, method, user=None, paid_on=None, note="", provider="", external_id=""):
    invoice = Invoice.objects.select_for_update().get(pk=invoice_id)
    if amount is None or amount <= 0:
        raise ValidationError("Summa musbat bo'lishi kerak.")
    if amount != int(amount):
        raise ValidationError("Summa butun so'mda bo'lishi kerak.")
    if amount > invoice.balance:
        raise ValidationError(f"Summa qarzdorlikdan ({money(invoice.balance)} so'm) oshmasin.")
    paid_on = paid_on or today()
    if paid_on > today():
        raise ValidationError("To'lov sanasi kelajakda bo'lmasin.")
    payment = Payment.objects.create(
        invoice=invoice, amount=amount, method=method, paid_on=paid_on, note=note,
        provider=provider, external_id=external_id, recorded_by=user,
    )
    log_activity(user, f"To'lov qabul qilindi: {invoice.child} — {money(amount)} so'm")
    notify_parents(invoice.child, "To'lov qabul qilindi",
                   f"{invoice.child.full_name}: {money(amount)} so'm ({payment.receipt_number}).",
                   f"/payments/receipt/{payment.pk}/")
    return payment


def confirm_external_payment(provider, external_id, invoice_id, amount):
    """To'lov tizimi imzosi tekshirilgan callback'dan keyin chaqiriladi (idempotent)."""
    if not provider or not external_id:
        raise ValidationError("provider va external_id majburiy.")
    existing = Payment.objects.filter(provider=provider, external_id=external_id).first()
    if existing:
        return existing
    try:
        return record_payment(invoice_id, amount, Payment.Method.ONLINE, provider=provider, external_id=external_id)
    except IntegrityError:
        return Payment.objects.get(provider=provider, external_id=external_id)


@transaction.atomic
def cancel_payment(payment, reason, user):
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    if payment.is_cancelled:
        raise ValidationError("To'lov allaqachon bekor qilingan.")
    payment.is_cancelled = True
    payment.cancel_reason = reason
    payment.save(update_fields=["is_cancelled", "cancel_reason"])
    log_activity(user, f"To'lov bekor qilindi: {payment.receipt_number} ({reason})")
