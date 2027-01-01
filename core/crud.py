"""Ro'yxat / yaratish / tahrirlash / o'chirish sahifalari uchun umumiy bazaviy klasslar."""
from django.contrib import messages
from django.db.models import ProtectedError, Q
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .access import RoleRequiredMixin
from .utils import log_activity, parse_int


class CrudListView(RoleRequiredMixin, ListView):
    paginate_by = 12
    template_name = "crud/list.html"
    title = ""
    search_fields = ()
    filters = ()  # (parametr, yorliq, [(qiymat, matn)] yoki funksiya, orm_maydoni)
    create_url_name = None

    def get_filters(self):
        result = []
        for param, label, choices, lookup in self.filters:
            options = choices(self.request.user) if callable(choices) else choices
            options = [(str(v), str(t)) for v, t in options]
            current = self.request.GET.get(param, "")
            if current not in dict(options):
                current = ""
            result.append({"param": param, "label": label, "options": options, "current": current, "lookup": lookup})
        return result

    def filter_queryset(self, queryset):
        query = self.request.GET.get("q", "").strip()[:100]
        if query and self.search_fields:
            for word in query.split():
                condition = Q()
                for field in self.search_fields:
                    condition |= Q(**{f"{field}__icontains": word})
                queryset = queryset.filter(condition)
        for item in self.get_filters():
            if item["current"]:
                value = item["current"]
                if item["lookup"].endswith("_id"):
                    value = parse_int(value)
                queryset = queryset.filter(**{item["lookup"]: value})
        return queryset.distinct()

    def get_queryset(self):
        return self.filter_queryset(super().get_queryset())

    def get_row(self, obj):
        raise NotImplementedError

    headers = ()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop("page", None)
        context.update(
            title=self.title,
            headers=self.headers,
            rows=[self.get_row(obj) for obj in context["object_list"]],
            filters=self.get_filters(),
            searchable=bool(self.search_fields),
            query=self.request.GET.get("q", ""),
            querystring=params.urlencode(),
            create_url=reverse(self.create_url_name)
            if self.create_url_name and self.request.user.role == "admin"
            else None,
        )
        return context


class FormPageMixin(RoleRequiredMixin):
    template_name = "crud/form.html"
    title = ""
    success_message = "Ma'lumot saqlandi."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(title=self.title, cancel_url=self.get_cancel_url())
        return context

    def get_cancel_url(self):
        return str(self.success_url)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, self.success_message)
        log_activity(self.request.user, f"{self.title}: {self.object}")
        return response


class CrudCreateView(FormPageMixin, CreateView):
    pass


class CrudUpdateView(FormPageMixin, UpdateView):
    pass


class CrudDeleteView(RoleRequiredMixin, DeleteView):
    template_name = "crud/confirm_delete.html"
    title = "O'chirish"
    protected_message = "Bu yozuvga bog'liq ma'lumotlar bor, uni o'chirib bo'lmaydi."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(title=self.title, cancel_url=str(self.success_url))
        return context

    def form_valid(self, form):
        label = str(self.object)
        try:
            self.perform_delete()
        except ProtectedError:
            messages.error(self.request, self.protected_message)
        else:
            log_activity(self.request.user, f"{self.title}: {label}")
            messages.success(self.request, f"“{label}” o'chirildi.")
        return HttpResponseRedirect(str(self.success_url))

    def perform_delete(self):
        self.object.delete()


def cell(text, url=None, badge=None, sub=None, avatar=None):
    return {"text": text, "url": url, "badge": badge, "sub": sub, "avatar": avatar}


def actions(*items):
    """items: ('edit'|'delete'|'view', url)"""
    icons = {
        "view": ("fa-eye", "Ko'rish", "primary"),
        "edit": ("fa-pen", "Tahrirlash", "secondary"),
        "delete": ("fa-trash", "O'chirish", "danger"),
    }
    return {
        "actions": [
            {"kind": kind, "url": url, "icon": icons[kind][0], "label": icons[kind][1], "color": icons[kind][2]}
            for kind, url in items
        ]
    }
