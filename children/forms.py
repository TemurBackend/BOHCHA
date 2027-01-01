from django import forms

from core.files import clean_image
from core.forms import BootstrapFormMixin

from .models import Child


class ChildForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Child
        fields = [
            "full_name", "photo", "birth_date", "gender", "group", "parents", "registration_date",
            "status", "emergency_name", "emergency_phone", "medical_notes", "allergy_notes", "monthly_fee",
        ]
        widgets = {"parents": forms.SelectMultiple(attrs={"size": 6}), "photo": forms.FileInput(attrs={"accept": "image/*"})}
        help_texts = {"parents": "Bir nechtasini tanlash uchun Ctrl (⌘) tugmasini bosib turing."}

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and "photo" in self.changed_data:
            return clean_image(photo)
        return photo

    def clean(self):
        data = super().clean()
        group, status = data.get("group"), data.get("status")
        if group and status == Child.Status.ACTIVE:
            others = group.children.filter(status=Child.Status.ACTIVE).exclude(pk=self.instance.pk).count()
            if others >= group.capacity:
                self.add_error("group", f"Guruh to'lgan ({group.capacity} o'rin).")
        fee = data.get("monthly_fee")
        if fee is not None and fee < 0:
            self.add_error("monthly_fee", "Manfiy bo'lmasin.")
        return data
