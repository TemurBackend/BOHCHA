from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render
from django.urls import reverse, reverse_lazy

from core.access import groups_for, role_required
from core.crud import CrudCreateView, CrudDeleteView, CrudListView, CrudUpdateView, actions, cell
from core.templatetags.ui import som
from core.utils import parse_int

from .forms import GroupForm, ScheduleForm
from .models import KindergartenGroup, Schedule


class GroupList(CrudListView):
    roles = ("admin", "teacher")
    title = "Guruhlar"
    create_url_name = "groups:add"
    search_fields = ("name", "room")
    filters = (("active", "Holat", [("1", "Faol"), ("0", "Faol emas")], "is_active"),)

    @property
    def headers(self):
        base = ["Guruh", "Yosh", "Bolalar / sig'im", "Tarbiyachilar", "Holat", ""]
        if self.request.user.role == "admin":
            base.insert(4, "Oylik to'lov")
        return base

    def get_queryset(self):
        queryset = KindergartenGroup.objects.filter(pk__in=groups_for(self.request.user)).annotate(
            active_children=Count("children", filter=Q(children__status="active"), distinct=True)
        ).prefetch_related("teachers__user").order_by("name")
        return self.filter_queryset(queryset)

    def get_row(self, obj):
        row = [
            cell(obj.name, url=reverse("groups:detail", args=[obj.pk]), sub=obj.room),
            cell(f"{obj.age_min}–{obj.age_max} yosh"),
            cell(f"{obj.active_children} / {obj.capacity}"),
            cell(", ".join(t.user.display_name for t in obj.teachers.all()) or "—"),
            cell("Faol" if obj.is_active else "Faol emas", badge="success" if obj.is_active else "secondary"),
        ]
        items = [("view", reverse("groups:detail", args=[obj.pk]))]
        if self.request.user.role == "admin":
            row.insert(4, cell(som(obj.monthly_fee)))
            items += [("edit", reverse("groups:edit", args=[obj.pk])), ("delete", reverse("groups:delete", args=[obj.pk]))]
        return row + [actions(*items)]


@role_required("admin", "teacher")
def group_detail(request, pk):
    group = get_object_or_404(groups_for(request.user), pk=pk)
    return render(request, "groups/detail.html", {
        "group": group,
        "children": group.children.filter(status="active").prefetch_related("parents__user"),
        "schedules": group.schedules.select_related("teacher__user"),
    })


class GroupCreate(CrudCreateView):
    model = KindergartenGroup
    form_class = GroupForm
    title = "Yangi guruh"
    success_url = reverse_lazy("groups:list")


class GroupUpdate(CrudUpdateView):
    model = KindergartenGroup
    form_class = GroupForm
    title = "Guruhni tahrirlash"
    success_url = reverse_lazy("groups:list")


class GroupDelete(CrudDeleteView):
    model = KindergartenGroup
    title = "Guruhni o'chirish"
    success_url = reverse_lazy("groups:list")


@role_required("admin", "teacher", "parent")
def schedule_week(request):
    groups = groups_for(request.user)
    selected = parse_int(request.GET.get("group"))
    items = Schedule.objects.filter(group__in=groups).select_related("group", "teacher__user")
    if selected:
        items = items.filter(group_id=selected)
    mine = request.user.role == "teacher" and request.GET.get("mine") == "1"
    if mine:
        items = items.filter(teacher__user=request.user)
    items = list(items)
    days = [(label, [i for i in items if i.weekday == value]) for value, label in Schedule.Weekday.choices]
    return render(request, "groups/schedule.html", {"days": days, "groups": groups, "selected": selected, "mine": mine})


class ScheduleCreate(CrudCreateView):
    model = Schedule
    form_class = ScheduleForm
    title = "Yangi mashg'ulot"
    success_url = reverse_lazy("groups:schedule")


class ScheduleUpdate(CrudUpdateView):
    model = Schedule
    form_class = ScheduleForm
    title = "Mashg'ulotni tahrirlash"
    success_url = reverse_lazy("groups:schedule")


class ScheduleDelete(CrudDeleteView):
    model = Schedule
    title = "Mashg'ulotni o'chirish"
    success_url = reverse_lazy("groups:schedule")
