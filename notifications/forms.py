from django import forms

from core.forms import BootstrapFormMixin

from .models import Announcement


class AnnouncementForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["title", "body", "audience", "group"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        if user.role == "teacher":
            from core.access import groups_for

            self.fields["audience"].choices = [("group", "Bitta guruhga")]
            self.fields["audience"].initial = "group"
            self.fields["group"].queryset = groups_for(user)
            self.fields["group"].required = True
