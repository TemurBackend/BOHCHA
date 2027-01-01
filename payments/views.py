from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST

from core.access import admin_required, can_view_finance, children_for, invoices_for, role_required
from core.crud import CrudCreateView, CrudDeleteView, CrudListView, CrudUpdateView, actions, cell
from core.templatetags.ui import som
from core.utils import money, month_start, parse_month, today

from .forms import CancelForm, GenerateForm, InvoiceForm, PaymentForm
from .models import Invoice, Payment
from .services import cancel_payment, generate_invoices, record_payment


def _require_finance(user):
    if not can_view_finance(user):
        raise PermissionDenied


class InvoiceList(CrudListView):
    roles = ("admin", "teacher", "parent")
    template_name = "payments/list.html"
    title = "To'lovlar"
    create_url_name = "payments:add"
    search_fields = ("child__full_name",)
    filters = (
        ("state", "Holat", [("debt", "Qarzdor"), ("overdue", "Muddati o'tgan"), ("paid", "To'langan")], ""),
        ("child", "Bola", lambda user: [(c.pk, c.full_name) for c in children_for(user)], "child_id"),
    )
    headers = ("Bola", "Oy", "Summa", "To'langan", "Qoldiq", "Muddat", "Holat", "")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            _require_finance(request.user)
        return super().dispatch(request, *args, **kwargs)

    def base_queryset(self):
        queryset = invoices_for(self.request.user).select_related("child").with_totals()
        month = parse_month(self.request.GET.get("month"))
        if month:
            queryset = queryset.filter(month=month)
        return queryset

    def filter_queryset(self, queryset):
        state = self.request.GET.get("state")
        filters, self.filters = self.filters, self.filters[1:]
        queryset = super().filter_queryset(queryset)
        self.filters = filters
        if state == "debt":
            queryset = queryset.filter(balance_total__gt=0)
        elif state == "overdue":
            queryset = queryset.filter(balance_total__gt=0, due_date__lt=today())
        elif state == "paid":
            queryset = queryset.filter(balance_total__lte=0)
        return queryset.order_by("-month", "child__full_name", "pk")

    def get_queryset(self):
        return self.filter_queryset(self.base_queryset())

    def get_row(self, obj):
        label, color = obj.state
        items = [("view", reverse("payments:detail", args=[obj.pk]))]
        if self.request.user.role == "admin":
            items += [("edit", reverse("payments:edit", args=[obj.pk])), ("delete", reverse("payments:delete", args=[obj.pk]))]
        return [
            cell(obj.child.full_name, url=reverse("payments:detail", args=[obj.pk])),
            cell(f"{obj.month:%m.%Y}"),
            cell(som(obj.amount)),
            cell(som(obj.paid)),
            cell(som(obj.balance)),
            cell(f"{obj.due_date:%d.%m.%Y}"),
            cell(label, badge=color),
            actions(*items),
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        everything = invoices_for(self.request.user)
        billed = everything.aggregate(s=Sum("amount"))["s"] or 0
        paid = Payment.objects.filter(invoice__in=everything, is_cancelled=False).aggregate(s=Sum("amount"))["s"] or 0
        context.update(
            billed=billed, paid=paid, debt=billed - paid,
            month_filter=self.request.GET.get("month", ""),
            generate_form=GenerateForm(initial={"month": month_start(today()).strftime("%Y-%m")}),
        )
        return context


@role_required("admin", "teacher", "parent")
def invoice_detail(request, pk):
    _require_finance(request.user)
    invoice = get_object_or_404(invoices_for(request.user).select_related("child"), pk=pk)
    form = None
    if request.user.role == "admin":
        form = PaymentForm(request.POST or None, initial={"amount": invoice.balance})
        if request.method == "POST" and form.is_valid():
            try:
                payment = record_payment(invoice.pk, user=request.user, **form.cleaned_data)
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, f"{money(payment.amount)} so'm qabul qilindi.")
                return redirect("payments:detail", pk=pk)
    elif request.method == "POST":
        raise PermissionDenied
    return render(request, "payments/detail.html", {
        "invoice": invoice, "payments": invoice.payments.select_related("recorded_by"),
        "form": form, "cancel_form": CancelForm(),
    })


@role_required("admin", "teacher", "parent")
def receipt(request, pk):
    _require_finance(request.user)
    payment = get_object_or_404(
        Payment.objects.select_related("invoice__child", "recorded_by"),
        pk=pk, invoice__in=invoices_for(request.user),
    )
    return render(request, "payments/receipt.html", {"payment": payment})


@admin_required
@require_POST
def cancel(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    form = CancelForm(request.POST)
    if form.is_valid():
        try:
            cancel_payment(payment, form.cleaned_data["reason"], request.user)
            messages.success(request, "To'lov bekor qilindi.")
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
    else:
        messages.error(request, "Bekor qilish sababini yozing.")
    return redirect("payments:detail", pk=payment.invoice_id)


@admin_required
@require_POST
def generate(request):
    form = GenerateForm(request.POST)
    month = parse_month(request.POST.get("month"))
    if form.is_valid() and month:
        count = generate_invoices(month, request.user)
        messages.success(request, f"{count} ta yangi hisob yaratildi.")
    else:
        messages.error(request, "Oyni to'g'ri tanlang.")
    return redirect("payments:list")


class InvoiceCreate(CrudCreateView):
    model = Invoice
    form_class = InvoiceForm
    title = "Yangi to'lov hisobi"
    success_url = reverse_lazy("payments:list")


class InvoiceUpdate(CrudUpdateView):
    model = Invoice
    form_class = InvoiceForm
    title = "Hisobni tahrirlash"
    success_url = reverse_lazy("payments:list")


class InvoiceDelete(CrudDeleteView):
    model = Invoice
    title = "Hisobni o'chirish"
    success_url = reverse_lazy("payments:list")
    protected_message = "Bu hisob bo'yicha to'lovlar bor (bekor qilinganlari ham saqlanadi). O'chirib bo'lmaydi."
