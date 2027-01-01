from django import forms

from core.forms import BootstrapFormMixin

from .models import MealMenu


class MealForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = MealMenu
        fields = ["date", "meal_type", "title", "description", "calories"]
