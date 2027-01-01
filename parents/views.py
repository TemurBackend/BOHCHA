from django.urls import reverse, reverse_lazy

from core.crud import CrudCreateView, CrudDeleteView, CrudListView, CrudUpdateView, actions, cell

from .forms import ParentForm
from .models import ParentProfile


class ParentList(CrudListView):
    queryset = ParentProfile.objects.select_related("user").prefetch_related("children")
    title = "Ota-onalar"
    create_url_name = "parents:add"
    search_fields = ("user__first_name", "user__last_name", "user__username", "user__phone", "children__full_name")
    filters = (("active", "Holat", [("1", "Faol"), ("0", "Faol emas")], "user__is_active"),)
    headers = ("F.I.Sh.", "Telefon", "Farzandlari", "Holat", "")

    def get_row(self, obj):
        return [
            cell(obj.user.display_name, sub=obj.user.username, avatar=True),
            cell(obj.user.phone or "—"),
            cell(", ".join(c.full_name for c in obj.children.all()) or "—"),
            cell("Faol" if obj.user.is_active else "Faol emas", badge="success" if obj.user.is_active else "secondary"),
            actions(("edit", reverse("parents:edit", args=[obj.pk])), ("delete", reverse("parents:delete", args=[obj.pk]))),
        ]


class ParentCreate(CrudCreateView):
    model = ParentProfile
    form_class = ParentForm
    title = "Yangi ota-ona"
    success_url = reverse_lazy("parents:list")


class ParentUpdate(CrudUpdateView):
    queryset = ParentProfile.objects.select_related("user")
    form_class = ParentForm
    title = "Ota-onani tahrirlash"
    success_url = reverse_lazy("parents:list")


class ParentDelete(CrudDeleteView):
    model = ParentProfile
    title = "Ota-onani o'chirish"
    success_url = reverse_lazy("parents:list")

    def perform_delete(self):
        self.object.user.delete()
