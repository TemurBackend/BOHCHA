from django.contrib import messages
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from core.access import children_for, groups_for, role_required
from core.crud import CrudListView, actions, cell
from core.utils import log_activity, parse_date, parse_int, parse_month, today

from .forms import AttendanceEditForm, AttendanceForm
from .models import Attendance
from .services import save_attendance

COLORS = {"present": "success", "absent": "danger", "late": "warning", "early": "info"}


@role_required("admin", "teacher")
def mark(request):
    groups = groups_for(request.user).filter(is_active=True)
    group_id = parse_int(request.GET.get("group"))
    group = get_object_or_404(groups, pk=group_id) if group_id else groups.first()
    day = parse_date(request.GET.get("date"), today())
    if day > today():
        day = today()
    rows = []
    if group:
        children = list(group.children.filter(status="active", registration_date__lte=day))
        existing = {a.child_id: a for a in Attendance.objects.filter(child__in=children, date=day)}
        for child in children:
            instance = existing.get(child.pk) or Attendance(child=child, date=day)
            rows.append((child, AttendanceForm(request.POST or None, instance=instance, prefix=f"c{child.pk}")))
    if request.method == "POST" and group:
        if all([form.is_valid() for _, form in rows]):
            saved = 0
            try:
                with transaction.atomic():
                    for _, form in rows:
                        if form.cleaned_data.get("status") and (form.has_changed() or not form.instance.pk):
                            save_attendance(form.instance, request.user)
                            saved += 1
            except IntegrityError:
                messages.error(request, "Davomat boshqa foydalanuvchi tomonidan kiritildi. Sahifani yangilang.")
            else:
                if saved:
                    log_activity(request.user, f"Davomat: {group.name}, {day:%d.%m.%Y} ({saved} ta yozuv)")
                    messages.success(request, f"Davomat saqlandi: {saved} ta yozuv.")
                else:
                    messages.success(request, "O'zgarish yo'q — davomat avval saqlangan.")
            return redirect(f"{reverse('attendance:mark')}?group={group.pk}&date={day.isoformat()}")
        messages.error(request, "Ayrim qatorlarda xato bor.")
    return render(request, "attendance/mark.html", {
        "groups": groups, "group": group, "day": day, "rows": rows, "today": today(),
    })


class History(CrudListView):
    roles = ("admin", "teacher", "parent")
    title = "Davomat tarixi"
    search_fields = ("child__full_name",)
    paginate_by = 20
    filters = (
        ("child", "Bola", lambda user: [(c.pk, c.full_name) for c in children_for(user)], "child_id"),
        ("status", "Holat", Attendance.Status.choices, "status"),
    )
    headers = ("Sana", "Bola", "Holat", "Keldi", "Ketdi", "Izoh", "")
    extra_filter_month = True

    def get_queryset(self):
        queryset = Attendance.objects.filter(child__in=children_for(self.request.user)).select_related("child")
        month = parse_month(self.request.GET.get("month"))
        if month:
            queryset = queryset.filter(date__year=month.year, date__month=month.month)
        return self.filter_queryset(queryset).order_by("-date", "child__full_name")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["month_filter"] = self.request.GET.get("month", "")
        return context

    def get_row(self, obj):
        items = []
        if self.request.user.role in ("admin", "teacher"):
            items.append(("edit", reverse("attendance:edit", args=[obj.pk])))
        if self.request.user.role == "admin":
            items.append(("delete", reverse("attendance:delete", args=[obj.pk])))
        return [
            cell(f"{obj.date:%d.%m.%Y}"),
            cell(obj.child.full_name, url=reverse("children:detail", args=[obj.child_id])),
            cell(obj.get_status_display(), badge=COLORS[obj.status]),
            cell(f"{obj.arrival_time:%H:%M}" if obj.arrival_time else "—"),
            cell(f"{obj.departure_time:%H:%M}" if obj.departure_time else "—"),
            cell(obj.note or "—"),
            actions(*items),
        ]


@role_required("admin", "teacher")
def edit(request, pk):
    record = get_object_or_404(Attendance, pk=pk, child__in=children_for(request.user))
    form = AttendanceEditForm(request.POST or None, instance=record)
    if request.method == "POST" and form.is_valid():
        save_attendance(form.instance, request.user)
        log_activity(request.user, f"Davomat tahrirlandi: {record}")
        messages.success(request, "Davomat yangilandi.")
        return redirect("attendance:history")
    return render(request, "crud/form.html", {
        "form": form, "title": f"Davomat: {record.child} ({record.date:%d.%m.%Y})",
        "cancel_url": reverse("attendance:history"),
    })


@role_required("admin")
def delete(request, pk):
    record = get_object_or_404(Attendance, pk=pk)
    if request.method == "POST":
        log_activity(request.user, f"Davomat o'chirildi: {record}")
        record.delete()
        messages.success(request, "Davomat yozuvi o'chirildi.")
        return redirect("attendance:history")
    return render(request, "crud/confirm_delete.html", {
        "object": record, "title": "Davomatni o'chirish", "cancel_url": reverse("attendance:history"),
    })
