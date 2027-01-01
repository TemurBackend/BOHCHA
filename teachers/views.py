from django.urls import reverse, reverse_lazy

from core.crud import CrudCreateView, CrudDeleteView, CrudListView, CrudUpdateView, actions, cell

from .forms import TeacherForm
from .models import TeacherProfile

ACTIVE_CHOICES = [("1", "Faol"), ("0", "Faol emas")]


class TeacherList(CrudListView):
    queryset = TeacherProfile.objects.select_related("user").prefetch_related("groups")
    title = "Tarbiyachilar"
    create_url_name = "teachers:add"
    search_fields = ("user__first_name", "user__last_name", "user__username", "user__phone", "position")
    filters = (("active", "Holat", ACTIVE_CHOICES, "user__is_active"),)
    headers = ("F.I.Sh.", "Lavozim", "Telefon", "Guruhlar", "Holat", "")

    def get_row(self, obj):
        return [
            cell(obj.user.display_name, sub=obj.user.username, avatar=True),
            cell(obj.position),
            cell(obj.user.phone or "—"),
            cell(", ".join(g.name for g in obj.groups.all()) or "—"),
            cell("Faol" if obj.user.is_active else "Faol emas", badge="success" if obj.user.is_active else "secondary"),
            actions(("edit", reverse("teachers:edit", args=[obj.pk])), ("delete", reverse("teachers:delete", args=[obj.pk]))),
        ]


class TeacherCreate(CrudCreateView):
    model = TeacherProfile
    form_class = TeacherForm
    title = "Yangi tarbiyachi"
    success_url = reverse_lazy("teachers:list")


class TeacherUpdate(CrudUpdateView):
    queryset = TeacherProfile.objects.select_related("user")
    form_class = TeacherForm
    title = "Tarbiyachini tahrirlash"
    success_url = reverse_lazy("teachers:list")


class TeacherDelete(CrudDeleteView):
    model = TeacherProfile
    title = "Tarbiyachini o'chirish"
    success_url = reverse_lazy("teachers:list")

    def perform_delete(self):
        self.object.user.delete()
