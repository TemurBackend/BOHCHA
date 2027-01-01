from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.access import children_for, groups_for, role_required
from core.files import private_file_response
from core.utils import log_activity, parse_date, parse_int, today
from notifications.services import notify_parents

from .forms import DailyReportForm, MediaForm, QuickEntryForm
from .models import DailyReport, MediaFile


@role_required("admin", "teacher", "parent")
def report_list(request):
    children = children_for(request.user)
    reports = DailyReport.objects.filter(child__in=children).select_related("child", "author")
    child_id = parse_int(request.GET.get("child"))
    day = parse_date(request.GET.get("date"))
    query = request.GET.get("q", "").strip()[:100]
    if child_id:
        reports = reports.filter(child_id=child_id)
    if day:
        reports = reports.filter(date=day)
    if query:
        reports = reports.filter(child__full_name__icontains=query)
    params = request.GET.copy()
    params.pop("page", None)
    page = Paginator(reports.order_by("-date", "child__full_name", "pk"), 10).get_page(request.GET.get("page"))
    return render(request, "daily/list.html", {
        "page_obj": page, "children": children, "child_id": child_id, "day": day, "query": query,
        "querystring": params.urlencode(),
    })


@role_required("admin", "teacher", "parent")
def report_detail(request, pk):
    report = get_object_or_404(DailyReport, pk=pk, child__in=children_for(request.user))
    return render(request, "daily/detail.html", {
        "report": report, "media": report.child.media.filter(created_at__date=report.date),
    })


@role_required("admin", "teacher")
def report_edit(request, pk=None):
    children = children_for(request.user).filter(status="active")
    instance = get_object_or_404(DailyReport, pk=pk, child__in=children) if pk else None
    initial = None if instance else {"child": parse_int(request.GET.get("child")), "date": today()}
    form = DailyReportForm(request.POST or None, instance=instance, initial=initial, children=children)
    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.author = request.user
        try:
            with transaction.atomic():
                report.save()
        except IntegrityError:
            form.add_error(None, "Bu bola uchun shu kunga hisobot allaqachon bor.")
        else:
            if not instance:
                notify_parents(report.child, "Kundalik hisobot",
                               f"{report.child.full_name}: {report.date:%d.%m.%Y} kungi hisobot tayyor.",
                               reverse("reports:detail", args=[report.pk]))
            log_activity(request.user, f"Kundalik hisobot: {report}")
            messages.success(request, "Hisobot saqlandi.")
            return redirect("reports:detail", pk=report.pk)
    return render(request, "crud/form.html", {
        "form": form, "title": "Hisobotni tahrirlash" if instance else "Yangi kundalik hisobot",
        "cancel_url": reverse("reports:list"),
    })


@role_required("admin", "teacher")
def quick_entry(request):
    groups = groups_for(request.user).filter(is_active=True)
    group_id = parse_int(request.GET.get("group"))
    group = get_object_or_404(groups, pk=group_id) if group_id else groups.first()
    day = min(parse_date(request.GET.get("date"), today()), today())
    rows = []
    if group:
        children = list(group.children.filter(status="active"))
        existing = {r.child_id: r for r in DailyReport.objects.filter(child__in=children, date=day)}
        for child in children:
            instance = existing.get(child.pk) or DailyReport(child=child, date=day)
            rows.append((child, QuickEntryForm(request.POST or None, instance=instance, prefix=f"c{child.pk}")))
    if request.method == "POST" and group:
        if all([form.is_valid() for _, form in rows]):
            saved = 0
            with transaction.atomic():
                for child, form in rows:
                    if form.has_changed():
                        report = form.save(commit=False)
                        is_new = report.pk is None
                        report.author = request.user
                        report.save()
                        saved += 1
                        if is_new:
                            notify_parents(child, "Kundalik hisobot",
                                           f"{child.full_name}: ovqat va uyqu qaydlari kiritildi.",
                                           reverse("reports:detail", args=[report.pk]))
            log_activity(request.user, f"Ovqat/uyqu qaydlari: {group.name}, {day:%d.%m.%Y} ({saved})")
            messages.success(request, f"{saved} ta yozuv saqlandi.")
            return redirect(f"{reverse('reports:quick')}?group={group.pk}&date={day.isoformat()}")
        messages.error(request, "Ayrim qatorlarda xato bor.")
    return render(request, "daily/quick.html", {
        "groups": groups, "group": group, "day": day, "rows": rows, "today": today(),
    })


@role_required("admin", "teacher", "parent")
def gallery(request):
    children = children_for(request.user)
    form = None
    if request.user.role != "parent":
        form = MediaForm(
            request.POST or None, request.FILES or None, children=children.filter(status="active")
        )
        if request.method == "POST" and form.is_valid():
            item = form.save(commit=False)
            item.uploaded_by = request.user
            item.save()
            notify_parents(item.child, "Yangi media", f"{item.child.full_name} uchun yangi {item.get_kind_display().lower()}.",
                           reverse("reports:gallery"))
            log_activity(request.user, f"Media yuklandi: {item.child}")
            messages.success(request, "Fayl yuklandi.")
            return redirect("reports:gallery")
    elif request.method == "POST":
        raise PermissionDenied
    media = MediaFile.objects.filter(child__in=children).select_related("child", "uploaded_by")
    child_id = parse_int(request.GET.get("child"))
    if child_id:
        media = media.filter(child_id=child_id)
    page = Paginator(media, 12).get_page(request.GET.get("page"))
    return render(request, "daily/gallery.html", {
        "page_obj": page, "children": children, "child_id": child_id, "form": form,
        "querystring": f"child={child_id}" if child_id else "",
    })


@role_required("admin", "teacher", "parent")
def media_file(request, pk):
    item = get_object_or_404(MediaFile, pk=pk, child__in=children_for(request.user))
    return private_file_response(item.file)


@role_required("admin", "teacher")
@require_POST
def media_delete(request, pk):
    item = get_object_or_404(MediaFile, pk=pk, child__in=children_for(request.user))
    if request.user.role == "teacher" and item.uploaded_by_id != request.user.pk:
        raise PermissionDenied
    item.file.delete(save=False)
    log_activity(request.user, f"Media o'chirildi: {item.child}")
    item.delete()
    messages.success(request, "Fayl o'chirildi.")
    return redirect("reports:gallery")
