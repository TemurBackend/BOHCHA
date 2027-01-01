from django import forms

from core.forms import BootstrapFormMixin

from .models import Message


class MessageForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Message
        fields = ["body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 2, "placeholder": "Xabar yozing..."})}
