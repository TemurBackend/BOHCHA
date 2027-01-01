from pathlib import Path

from django import forms

from core.files import VIDEO_EXTENSIONS, clean_image, validate_video
from core.forms import BootstrapFormMixin
from core.utils import today

from .models import DailyReport, MediaFile

CONTENT_FIELDS = [
    "mood", "breakfast", "lunch", "snack", "dinner", "sleep_start", "sleep_end", "sleep_quality",
    "activities", "learning", "observations", "parent_note",
]


class DailyReportForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = DailyReport
        fields = ["child", "date"] + CONTENT_FIELDS

    def __init__(self, *args, children, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["child"].queryset = children
        if self.instance.pk:
            self.fields["child"].disabled = True
            self.fields["date"].disabled = True

    def clean(self):
        data = super().clean()
        if not any(data.get(f) for f in CONTENT_FIELDS):
            raise forms.ValidationError("Hisobotda kamida bitta ma'lumot kiriting.")
        return data


class QuickEntryForm(BootstrapFormMixin, forms.ModelForm):
    """Butun guruh uchun ovqat va uyqu yozish (bitta qator)."""

    FIELDS = ["breakfast", "lunch", "snack", "dinner", "sleep_start", "sleep_end", "sleep_quality"]

    class Meta:
        model = DailyReport
        fields = ["breakfast", "lunch", "snack", "dinner", "sleep_start", "sleep_end", "sleep_quality"]


class MediaForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = MediaFile
        fields = ["child", "file", "caption"]
        widgets = {"file": forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp,.mp4,.webm"})}

    def __init__(self, *args, children, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["child"].queryset = children

    def clean_file(self):
        upload = self.cleaned_data["file"]
        if Path(upload.name).suffix.lower() in VIDEO_EXTENSIONS:
            self.instance.kind = MediaFile.Kind.VIDEO
            return validate_video(upload)
        self.instance.kind = MediaFile.Kind.IMAGE
        return clean_image(upload)


class DayForm(forms.Form):
    date = forms.DateField(initial=today)
