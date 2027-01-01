from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from .forms import LoginForm, ProfileForm, StyledPasswordChangeForm


class UserLoginView(LoginView):
    form_class = LoginForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


@login_required
def profile(request):
    action = request.POST.get("action")
    profile_form = ProfileForm(request.POST if action == "profile" else None, instance=request.user)
    password_form = StyledPasswordChangeForm(request.user, request.POST if action == "password" else None)
    if action == "profile" and profile_form.is_valid():
        profile_form.save()
        messages.success(request, "Profil yangilandi.")
        return redirect("accounts:profile")
    if action == "password" and password_form.is_valid():
        update_session_auth_hash(request, password_form.save())
        messages.success(request, "Parol o'zgartirildi.")
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"profile_form": profile_form, "password_form": password_form})
