"""Har bir hisobot: (sarlavha, ustunlar, qatorlar, xulosa). HTML, Excel va PDF bir manbadan."""
import calendar
from dataclasses import dataclass, field

from django.db.models import Count, Q, Sum

from attendance.models import Attendance
from children.models import Child
from core.access import can_view_finance, children_for, groups_for
from core.models import ActivityLog
from core.utils import add_months, money, today
from payments.models import Invoice, Payment


@dataclass
class Report:
    title: str
    headers: list
    rows: list
    summary: list = field(default_factory=list)


def _children(params):
    queryset = children_for(params["user"])
    if params.get("group"):
        queryset = queryset.filter(group_id=params["group"])
    return queryset


def daily_attendance(params):
    day = params["date"]
    children = _children(params).filter(status="active", registration_date__lte=day).select_related("group")
    records = {a.child_id: a for a in Attendance.objects.filter(date=day, child__in=children)}
    rows, counts = [], {}
    for child in children.order_by("group__name", "full_name"):
        item = records.get(child.pk)
        status = item.get_status_display() if item else "Belgilanmagan"
        counts[status] = counts.get(status, 0) + 1
        rows.append([
            child.full_name, child.group.name if child.group else "—", status,
            f"{item.arrival_time:%H:%M}" if item and item.arrival_time else "—",
            f"{item.departure_time:%H:%M}" if item and item.departure_time else "—",
            item.note if item else "",
        ])
    return Report(f"Kunlik davomat — {day:%d.%m.%Y}", ["Bola", "Guruh", "Holat", "Keldi", "Ketdi", "Izoh"],
                  rows, [(k, v) for k, v in counts.items()] + [("Jami", len(rows))])


def monthly_attendance(params):
    month = params["month"]
    end = month.replace(day=calendar.monthrange(month.year, month.month)[1])
    period = Q(attendance__date__range=(month, end))
    children = Child.objects.filter(pk__in=_children(params)).select_related("group").annotate(
        **{key: Count("attendance", filter=period & Q(attendance__status=key)) for key in Attendance.Status.values}
    ).order_by("group__name", "full_name")
    rows, attended_total, total = [], 0, 0
    for c in children:
        attended = c.present + c.late + c.early
        days = attended + c.absent
        if not days and c.status != "active":
            continue
        attended_total += attended
        total += days
        rows.append([c.full_name, c.group.name if c.group else "—", c.present, c.late, c.early, c.absent,
                     f"{round(attended * 100 / days)}%" if days else "—"])
    rate = f"{round(attended_total * 100 / total)}%" if total else "—"
    return Report(f"Oylik davomat — {month:%m.%Y}",
                  ["Bola", "Guruh", "Keldi", "Kechikdi", "Erta ketdi", "Kelmadi", "Qatnashish"],
                  rows, [("Umumiy qatnashish", rate)])


def children_statistics(params):
    children = list(_children(params))
    total = len(children)
    rows = []

    def add(section, label, count):
        rows.append([section, label, count, f"{round(count * 100 / total)}%" if total else "—"])

    for value, label in Child.Status.choices:
        add("Holati", label, sum(c.status == value for c in children))
    for value, label in Child.Gender.choices:
        add("Jinsi", label, sum(c.gender == value for c in children))
    for age in sorted({c.age for c in children}):
        add("Yoshi", f"{age} yosh", sum(c.age == age for c in children))
    return Report("Bolalar statistikasi", ["Bo'lim", "Ko'rsatkich", "Soni", "Ulushi"], rows, [("Jami bolalar", total)])


def group_statistics(params):
    groups = groups_for(params["user"])
    if params.get("group"):
        groups = groups.filter(pk=params["group"])
    rows = []
    for g in groups.prefetch_related("teachers__user").order_by("name"):
        active = g.children.filter(status="active")
        count = active.count()
        rows.append([
            g.name, f"{g.age_min}–{g.age_max}", count, g.capacity, f"{round(count * 100 / g.capacity)}%",
            active.filter(gender="m").count(), active.filter(gender="f").count(),
            ", ".join(t.user.display_name for t in g.teachers.all()) or "—",
        ])
    return Report("Guruhlar statistikasi",
                  ["Guruh", "Yosh", "Bolalar", "Sig'im", "To'liqlik", "O'g'il", "Qiz", "Tarbiyachilar"],
                  rows, [("Guruhlar", len(rows))])


def financial(params):
    month = params["month"]
    invoices = Invoice.objects.filter(child__in=_children(params))
    payments = Payment.objects.filter(invoice__in=invoices, is_cancelled=False)
    rows = []
    for offset in range(11, -1, -1):
        current = add_months(month, -offset)
        billed_set = invoices.filter(month=current)
        billed = billed_set.aggregate(s=Sum("amount"))["s"] or 0
        paid = payments.filter(invoice__in=billed_set).aggregate(s=Sum("amount"))["s"] or 0
        income = payments.filter(paid_on__year=current.year, paid_on__month=current.month).aggregate(s=Sum("amount"))["s"] or 0
        rows.append([f"{current:%m.%Y}", money(billed), money(paid), money(billed - paid), money(income)])
    in_month = payments.filter(paid_on__year=month.year, paid_on__month=month.month)
    summary = [
        (f"{label} ({month:%m.%Y})", f"{money(in_month.filter(method=value).aggregate(s=Sum('amount'))['s'])} so'm")
        for value, label in Payment.Method.choices
    ]
    return Report(f"Moliyaviy hisobot (12 oy, {month:%m.%Y} gacha)",
                  ["Oy", "Hisoblangan", "Shundan to'langan", "Qarzdorlik", "Oyda tushgan pul"], rows, summary)


def payment_report(params):
    month = params["month"]
    invoices = Invoice.objects.filter(child__in=_children(params), month=month).select_related("child__group").with_totals()
    rows, billed, paid = [], 0, 0
    for i in invoices:
        billed += i.amount
        paid += i.paid
        rows.append([i.child.full_name, i.child.group.name if i.child.group else "—", money(i.amount),
                     money(i.paid), money(i.balance), f"{i.due_date:%d.%m.%Y}", i.state[0]])
    return Report(f"To'lovlar — {month:%m.%Y}",
                  ["Bola", "Guruh", "Summa", "To'langan", "Qoldiq", "Muddat", "Holat"], rows,
                  [("Hisoblangan", f"{money(billed)} so'm"), ("To'langan", f"{money(paid)} so'm"),
                   ("Qarzdorlik", f"{money(billed - paid)} so'm")])


def teacher_activity(params):
    from teachers.models import TeacherProfile

    month = params["month"]
    in_month = {"year": month.year, "month": month.month}
    rows = []
    for t in TeacherProfile.objects.select_related("user"):
        u = t.user
        rows.append([
            u.display_name,
            u.daily_reports.filter(date__year=in_month["year"], date__month=in_month["month"]).count(),
            u.attendance_set.filter(date__year=month.year, date__month=month.month).count(),
            u.mediafile_set.filter(created_at__year=month.year, created_at__month=month.month).count(),
            u.sent_messages.filter(created_at__year=month.year, created_at__month=month.month).count(),
            ActivityLog.objects.filter(user=u, created_at__year=month.year, created_at__month=month.month).count(),
        ])
    return Report(f"Tarbiyachilar faoliyati — {month:%m.%Y}",
                  ["Tarbiyachi", "Kundalik hisobotlar", "Davomat yozuvlari", "Media", "Xabarlar", "Jami amallar"], rows)


# kod: (nom, funksiya, rollar, parametr, moliyaviy)
REPORTS = {
    "daily-attendance": ("Kunlik davomat", daily_attendance, ("admin", "teacher"), "date", False),
    "monthly-attendance": ("Oylik davomat", monthly_attendance, ("admin", "teacher"), "month", False),
    "children": ("Bolalar statistikasi", children_statistics, ("admin", "teacher"), None, False),
    "groups": ("Guruhlar statistikasi", group_statistics, ("admin", "teacher"), None, False),
    "financial": ("Moliyaviy hisobot", financial, ("admin", "teacher"), "month", True),
    "payments": ("To'lovlar hisoboti", payment_report, ("admin", "teacher"), "month", True),
    "teachers": ("Tarbiyachilar faoliyati", teacher_activity, ("admin",), "month", False),
}


def allowed_reports(user):
    return {
        key: value for key, value in REPORTS.items()
        if user.role in value[2] and (not value[4] or can_view_finance(user))
    }
