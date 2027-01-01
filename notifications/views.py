from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.access import role_required
from core.utils import log_activity

from .forms import AnnouncementForm
from .models import Announcement, Notification
from .services import announcement_recipients, announcements_for, notify


@role_required("admin", "teacher", "parent")
def center(request):
    items = request.user.notifications.all()
    only_unread = request.GET.get("unread") == "1"
    if only_unread:
        items = items.filter(read_at__isnull=True)
    page = Paginator(items, 15).get_page(request.GET.get("page"))
    return render(request, "notifications/center.html", {
        "page_obj": page, "only_unread": only_unread, "querystring": "unread=1" if only_unread else "",
    })


@role_required("admin", "teacher", "parent")
@require_POST
def open_item(request, pk):
    item = get_object_or_404(Notification, pk=pk, user=request.user)
    if not item.read_at:
        item.read_at = timezone.now()
        item.save(update_fields=["read_at"])
    if item.url and url_has_allowed_host_and_scheme(item.url, {request.get_host()}, request.is_secure()):
        return redirect(item.url)
    return redirect("notifications:center")


@role_required("admin", "teacher", "parent")
@require_POST
def read_all(request):
    request.user.notifications.filter(read_at__isnull=True).update(read_at=timezone.now())
    messages.success(request, "Barcha bildirishnomalar o'qildi.")
    return redirect("notifications:center")


@role_required("admin", "teacher", "parent")
def announcements(request):
    items = announcements_for(request.user).select_related("group", "author")
    query = request.GET.get("q", "").strip()[:100]
    if query:
        items = items.filter(title__icontains=query)
    page = Paginator(items, 10).get_page(request.GET.get("page"))
    return render(request, "notifications/announcements.html", {
        "page_obj": page, "query": query, "querystring": f"q={query}" if query else "",
    })


def _editable(user, pk):
    item = get_object_or_404(Announcement, pk=pk)
    if user.role != "admin" and item.author_id != user.pk:
        raise PermissionDenied
    return item


@role_required("admin", "teacher")
def announcement_form(request, pk=None):
    instance = _editable(request.user, pk) if pk else None
    form = AnnouncementForm(request.POST or None, instance=instance, user=request.user)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        if not instance:
            item.author = request.user
        item.save()
        if not instance:
            notify(announcement_recipients(item), "E'lon", item.title, reverse("notifications:announcements"))
        log_activity(request.user, f"E'lon: {item.title}")
        messages.success(request, "E'lon saqlandi.")
        return redirect("notifications:announcements")
    return render(request, "crud/form.html", {
        "form": form, "title": "E'lonni tahrirlash" if instance else "Yangi e'lon",
        "cancel_url": reverse("notifications:announcements"),
    })


@role_required("admin", "teacher")
def announcement_delete(request, pk):
    item = _editable(request.user, pk)
    if request.method == "POST":
        log_activity(request.user, f"E'lon o'chirildi: {item.title}")
        item.delete()
        messages.success(request, "E'lon o'chirildi.")
        return redirect("notifications:announcements")
    return render(request, "crud/confirm_delete.html", {
        "object": item, "title": "E'lonni o'chirish", "cancel_url": reverse("notifications:announcements"),
    })
