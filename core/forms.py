from django import forms

from .models import KindergartenInfo


class BootstrapFormMixin:
    """Barcha maydonlarga Bootstrap klasslari va to'g'ri input turlarini beradi."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(field, forms.DateField) and not isinstance(widget, forms.HiddenInput):
                widget = field.widget = forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
            elif isinstance(field, forms.TimeField):
                widget = field.widget = forms.TimeInput(format="%H:%M", attrs={"type": "time"})
            if isinstance(widget, forms.CheckboxSelectMultiple):
                css = ""
            elif isinstance(widget, forms.CheckboxInput):
                css = "form-check-input"
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                css = "form-select"
            else:
                css = "form-control"
            widget.attrs["class"] = f"{widget.attrs.get('class', '')} {css}".strip()
            if isinstance(widget, forms.Textarea):
                widget.attrs.setdefault("rows", 3)

    def full_clean(self):
        super().full_clean()
        if self.is_bound:
            for name in self.errors:
                if name in self.fields:
                    attrs = self.fields[name].widget.attrs
                    attrs["class"] = f"{attrs.get('class', '')} is-invalid"


class KindergartenInfoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = KindergartenInfo
        fields = "__all__"

    def clean_payment_due_day(self):
        day = self.cleaned_data["payment_due_day"]
        if not 1 <= day <= 28:
            raise forms.ValidationError("1 dan 28 gacha kun kiriting.")
        return day

    def clean(self):
        data = super().clean()
        if data.get("opening_time") and data.get("closing_time") and data["opening_time"] >= data["closing_time"]:
            self.add_error("closing_time", "Tugash vaqti boshlanishdan keyin bo'lishi kerak.")
        return data
