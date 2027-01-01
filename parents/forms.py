from accounts.forms import AccountProfileForm

from .models import ParentProfile


class ParentForm(AccountProfileForm):
    role = "parent"

    class Meta:
        model = ParentProfile
        fields = ["address", "workplace"]
