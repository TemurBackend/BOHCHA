from django import forms

from core.forms import BootstrapFormMixin

from .models import Attendance


class AttendanceForm(BootstrapFormMixin, forms.ModelForm):
    """Guruh varaqasidagi bitta qator."""

    status = forms.ChoiceField(choices=[("", "— belgilanmagan —")] + Attendance.Status.choices, required=False)

    class Meta:
        model = Attendance
        fields = ["status", "arrival_time", "departure_time", "note"]

    def _post_clean(self):
        # Holat tanlanmagan qator saqlanmaydi, shuning uchun model tekshiruvi kerak emas.
        if self.cleaned_data.get("status"):
            super()._post_clean()

    def clean(self):
        data = super().clean()
        if not data.get("status") and any(data.get(f) for f in ("arrival_time", "departure_time", "note")):
            self.add_error("status", "Holatni tanlang.")
        return data


class AttendanceEditForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ["status", "arrival_time", "departure_time", "note"]
