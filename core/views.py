from django.contrib import messages
from django.shortcuts import redirect, render

from .access import admin_required, role_required
from .dashboard import admin_context, parent_context, teacher_context
from .forms import KindergartenInfoForm
from .models import KindergartenInfo
from .utils import log_activity, today


@role_required("admin", "teacher", "parent")
def dashboard(request):
    builders = {"admin": admin_context, "teacher": teacher_context, "parent": parent_context}
    context = builders[request.user.role](request.user)
    context["today"] = today()
    return render(request, f"dashboard/{request.user.role}.html", context)


@admin_required
def settings_view(request):
    form = KindergartenInfoForm(request.POST or None, instance=KindergartenInfo.load())
    if request.method == "POST" and form.is_valid():
        form.save()
        log_activity(request.user, "Bog'cha sozlamalari yangilandi")
        messages.success(request, "Sozlamalar saqlandi.")
        return redirect("core:settings")
    return render(request, "crud/form.html", {"form": form, "title": "Bog'cha sozlamalari", "cancel_url": "/"})


def error_403(request, exception=None):
    return render(request, "errors/403.html", status=403)


def error_404(request, exception=None):
    return render(request, "errors/404.html", status=404)
