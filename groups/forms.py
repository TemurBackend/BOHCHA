from django import forms

from core.forms import BootstrapFormMixin

from .models import KindergartenGroup, Schedule


class GroupForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = KindergartenGroup
        fields = ["name", "age_min", "age_max", "capacity", "room", "monthly_fee", "teachers", "is_active"]
        widgets = {"teachers": forms.CheckboxSelectMultiple}

    def clean(self):
        data = super().clean()
        if data.get("age_min") is not None and data.get("age_max") is not None and data["age_min"] > data["age_max"]:
            self.add_error("age_max", "Yuqori yosh pastki yoshdan kichik bo'lmasin.")
        if self.instance.pk and data.get("capacity"):
            count = self.instance.children.filter(status="active").count()
            if data["capacity"] < count:
                self.add_error("capacity", f"Guruhda hozir {count} nafar bola bor.")
        return data


class ScheduleForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Schedule
        fields = ["group", "teacher", "weekday", "start_time", "end_time", "title"]
