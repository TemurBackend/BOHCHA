from django.shortcuts import get_object_or_404, render
from django.urls import reverse, reverse_lazy

from core.access import can_view_finance, children_for, groups_for, role_required
from core.crud import CrudCreateView, CrudDeleteView, CrudListView, CrudUpdateView, actions, cell
from core.files import private_file_response

from .forms import ChildForm
from .models import Child

STATUS_COLORS = {"active": "success", "inactive": "secondary", "graduated": "info"}


class ChildList(CrudListView):
    roles = ("admin", "teacher", "parent")
    title = "Bolalar"
    create_url_name = "children:add"
    search_fields = ("full_name", "emergency_phone", "parents__user__first_name", "parents__user__last_name")
    filters = (
        ("group", "Guruh", lambda user: [(g.pk, g.name) for g in groups_for(user)], "group_id"),
        ("status", "Holat", Child.Status.choices, "status"),
        ("gender", "Jinsi", Child.Gender.choices, "gender"),
    )
    headers = ("Bola", "Yoshi", "Guruh", "Favqulodda aloqa", "Holat", "")

    def get_queryset(self):
        queryset = Child.objects.filter(pk__in=children_for(self.request.user)).select_related("group")
        return self.filter_queryset(queryset).order_by("full_name", "pk")

    def get_row(self, obj):
        url = reverse("children:detail", args=[obj.pk])
        items = [("view", url)]
        if self.request.user.role == "admin":
            items += [("edit", reverse("children:edit", args=[obj.pk])), ("delete", reverse("children:delete", args=[obj.pk]))]
        photo = reverse("children:photo", args=[obj.pk]) if obj.photo else True
        return [
            cell(obj.full_name, url=url, avatar=photo),
            cell(f"{obj.age} yosh"),
            cell(obj.group.name if obj.group else "—"),
            cell(obj.emergency_phone, sub=obj.emergency_name),
            cell(obj.get_status_display(), badge=STATUS_COLORS[obj.status]),
            actions(*items),
        ]


@role_required("admin", "teacher", "parent")
def child_detail(request, pk):
    child = get_object_or_404(children_for(request.user).select_related("group"), pk=pk)
    attendance = child.attendance.all()
    context = {
        "child": child,
        "attendance": attendance[:10],
        "stats": {
            "present": attendance.exclude(status="absent").count(),
            "absent": attendance.filter(status="absent").count(),
            "late": attendance.filter(status="late").count(),
        },
        "reports": child.daily_reports.all()[:5],
        "media": child.media.all()[:8],
        "parents": child.parents.select_related("user"),
    }
    if can_view_finance(request.user):
        context["invoices"] = child.invoices.with_totals()[:6]
    return render(request, "children/detail.html", context)


@role_required("admin", "teacher", "parent")
def child_photo(request, pk):
    child = get_object_or_404(children_for(request.user), pk=pk)
    return private_file_response(child.photo)


class ChildCreate(CrudCreateView):
    model = Child
    form_class = ChildForm
    title = "Yangi bola"
    success_url = reverse_lazy("children:list")


class ChildUpdate(CrudUpdateView):
    model = Child
    form_class = ChildForm
    title = "Bola ma'lumotini tahrirlash"
    success_url = reverse_lazy("children:list")

    def form_valid(self, form):
        old_name = Child.objects.get(pk=self.object.pk).photo.name
        response = super().form_valid(form)
        if old_name and old_name != self.object.photo.name:
            self.object.photo.storage.delete(old_name)
        return response


class ChildDelete(CrudDeleteView):
    model = Child
    title = "Bolani o'chirish"
    success_url = reverse_lazy("children:list")
    protected_message = "Bu bolada to'lov yozuvlari bor. O'chirish o'rniga holatini “Faol emas” qiling."

    def perform_delete(self):
        storage = self.object.photo.storage
        files = [self.object.photo.name] + [m.file.name for m in self.object.media.all()]
        self.object.delete()
        for name in filter(None, files):
            storage.delete(name)
