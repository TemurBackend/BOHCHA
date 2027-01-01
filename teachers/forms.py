from django import forms

from accounts.forms import AccountProfileForm

from .models import TeacherProfile


class TeacherForm(AccountProfileForm):
    role = "teacher"

    class Meta:
        model = TeacherProfile
        fields = ["position", "hire_date", "can_view_finance"]
