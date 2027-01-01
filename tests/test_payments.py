from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import reverse

from core.utils import month_start, today
from payments.models import Invoice, Payment
from payments.services import cancel_payment, confirm_external_payment, generate_invoices, record_payment

from .base import BaseCase


class PaymentTests(BaseCase):
    def invoice(self):
        generate_invoices(today(), self.admin)
        return Invoice.objects.get(child=self.child_a)

    def test_generation_is_idempotent(self):
        self.assertEqual(generate_invoices(today()), 2)
        self.assertEqual(generate_invoices(today()), 0)
        call_command("generate_invoices", stdout=StringIO())
        self.assertEqual(Invoice.objects.count(), 2)

    def test_partial_payment_overpayment_and_cancel(self):
        invoice = self.invoice()
        payment = record_payment(invoice.pk, 400_000, "cash", self.admin)
        self.assertEqual(invoice.balance, 600_000)
        for amount in (600_001, 0, -5):
            with self.assertRaises(ValidationError):
                record_payment(invoice.pk, amount, "cash", self.admin)
        cancel_payment(payment, "xato", self.admin)
        self.assertEqual(invoice.balance, 1_000_000)
        with self.assertRaises(ValidationError):
            cancel_payment(payment, "yana", self.admin)
        self.assertEqual(Invoice.objects.with_totals().get(pk=invoice.pk).paid, 0)

    def test_web_flow_and_receipt(self):
        invoice = self.invoice()
        self.login(self.admin)
        url = reverse("payments:detail", args=[invoice.pk])
        response = self.client.post(url, {"amount": 1_000_000, "method": "card", "paid_on": today()})
        self.assertRedirects(response, url)
        payment = Payment.objects.get()
        receipt = self.client.get(reverse("payments:receipt", args=[payment.pk]))
        self.assertContains(receipt, payment.receipt_number)
        self.assertContains(self.client.get("/payments/?state=paid"), "Child-A")
        self.assertNotContains(self.client.get("/payments/?state=debt"), f'href="{url}"')
        self.client.post(reverse("payments:cancel", args=[payment.pk]), {"reason": "xato"})
        self.assertContains(self.client.get("/payments/?state=debt"), f'href="{url}"')
        self.assertEqual(self.client.get(reverse("payments:cancel", args=[payment.pk])).status_code, 405)

    def test_online_method_not_available_manually(self):
        invoice = self.invoice()
        self.login(self.admin)
        url = reverse("payments:detail", args=[invoice.pk])
        response = self.client.post(url, {"amount": 100, "method": "online", "paid_on": today()})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Payment.objects.exists())

    def test_external_confirmation_is_idempotent(self):
        invoice = self.invoice()
        first = confirm_external_payment("demo", "tx-1", invoice.pk, 1000)
        second = confirm_external_payment("demo", "tx-1", invoice.pk, 1000)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(Payment.objects.count(), 1)

    def test_invoice_crud(self):
        self.login(self.admin)
        data = {"child": self.child_a.pk, "month": today(), "amount": 500, "due_date": today()}
        self.assertRedirects(self.client.post("/payments/add/", data), "/payments/")
        self.assertEqual(Invoice.objects.get().month, month_start(today()))
        self.assertEqual(self.client.post("/payments/add/", data).status_code, 200)
        pk = Invoice.objects.get().pk
        self.client.post(f"/payments/{pk}/edit/", {**data, "amount": 900})
        self.assertEqual(Invoice.objects.get().amount, 900)
        self.client.post(f"/payments/{pk}/delete/")
        self.assertFalse(Invoice.objects.exists())
        self.client.post("/payments/generate/", {"month": f"{today():%Y-%m}"})
        self.assertEqual(Invoice.objects.count(), 2)
