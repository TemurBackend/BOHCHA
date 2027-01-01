from django import forms

from core.forms import BootstrapFormMixin
from core.utils import month_start, today

from .models import Invoice, Payment


class InvoiceForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ["child", "month", "amount", "due_date", "note"]
        help_texts = {"month": "Oyning istalgan kunini tanlang."}

    def clean_month(self):
        return month_start(self.cleaned_data["month"])

    def clean(self):
        data = super().clean()
        child, month, amount = data.get("child"), data.get("month"), data.get("amount")
        if child and month and Invoice.objects.filter(child=child, month=month).exclude(pk=self.instance.pk).exists():
            self.add_error("month", "Bu bola uchun shu oyga hisob allaqachon bor.")
        if self.instance.pk and amount and amount < self.instance.paid:
            self.add_error("amount", "Summa to'langan miqdordan kam bo'lmasin.")
        return data


class PaymentForm(BootstrapFormMixin, forms.Form):
    amount = forms.DecimalField(label="Summa (so'm)", min_value=1, max_digits=12, decimal_places=0)
    method = forms.ChoiceField(
        label="To'lov usuli", choices=[c for c in Payment.Method.choices if c[0] != Payment.Method.ONLINE]
    )
    paid_on = forms.DateField(label="Sana", initial=today)
    note = forms.CharField(label="Izoh", max_length=255, required=False)


class GenerateForm(BootstrapFormMixin, forms.Form):
    month = forms.RegexField(
        r"^20\d\d-(0[1-9]|1[0-2])$", label="Oy", widget=forms.TextInput(attrs={"type": "month"})
    )


class CancelForm(BootstrapFormMixin, forms.Form):
    reason = forms.CharField(label="Sabab", max_length=255)
