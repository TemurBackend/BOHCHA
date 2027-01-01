from datetime import timedelta

from django.db.models import Count, Q, Sum

from accounts.models import User
from attendance.models import Attendance
from core.access import children_for, groups_for, invoices_for
from core.models import ActivityLog
from core.utils import add_months, month_start, today
from groups.models import KindergartenGroup, Schedule
from meals.models import MealMenu, in_day_order
from notifications.services import announcements_for
from payments.models import Invoice, Payment
from reports.models import DailyReport, MediaFile


def attendance_stats(children, day):
    counts = dict(
        Attendance.objects.filter(date=day, child__in=children).values_list("status").annotate(n=Count("pk"))
    )
    total = children.filter(status="active").count()
    attended = sum(counts.get(s, 0) for s in ("present", "late", "early"))
    return {
        "total": total, "attended": attended, "absent": counts.get("absent", 0), "late": counts.get("late", 0),
        "early": counts.get("early", 0), "unmarked": max(total - sum(counts.values()), 0),
        "rate": round(attended * 100 / total) if total else 0,
    }


def admin_context(user):
    from children.models import Child

    now = today()
    children = Child.objects.all()
    days = [now - timedelta(offset) for offset in range(13, -1, -1)]
    by_day = dict(
        Attendance.objects.filter(date__in=days).exclude(status="absent").values_list("date").annotate(n=Count("pk"))
    )
    months = [add_months(month_start(now), -offset) for offset in range(5, -1, -1)]
    payments = Payment.objects.filter(is_cancelled=False)
    revenue = [
        int(payments.filter(paid_on__year=m.year, paid_on__month=m.month).aggregate(s=Sum("amount"))["s"] or 0)
        for m in months
    ]
    billed = Invoice.objects.aggregate(s=Sum("amount"))["s"] or 0
    paid = payments.aggregate(s=Sum("amount"))["s"] or 0
    groups = KindergartenGroup.objects.filter(is_active=True).annotate(
        n=Count("children", filter=Q(children__status="active"))
    )
    return {
        "total_children": children.filter(status="active").count(),
        "total_parents": User.objects.filter(role="parent", is_active=True).count(),
        "total_teachers": User.objects.filter(role="teacher", is_active=True).count(),
        "active_groups": groups.count(),
        "attendance": attendance_stats(children, now),
        "revenue_month": revenue[-1],
        "unpaid_total": billed - paid,
        "unpaid": list(
            Invoice.objects.select_related("child").with_totals()
            .filter(balance_total__gt=0).order_by("due_date", "child__full_name")[:6]
        ),
        "activities": ActivityLog.objects.select_related("user")[:8],
        "charts": {
            "attendance": {"labels": [f"{d:%d.%m}" for d in days], "values": [by_day.get(d, 0) for d in days]},
            "revenue": {"labels": [f"{m:%m.%Y}" for m in months], "values": revenue},
            "groups": {"labels": [g.name for g in groups], "values": [g.n for g in groups]},
        },
    }


def teacher_context(user):
    now = today()
    children = children_for(user)
    groups = groups_for(user).annotate(n=Count("children", filter=Q(children__status="active"), distinct=True))
    reported = DailyReport.objects.filter(date=now, child__in=children).count()
    return {
        "groups": groups,
        "attendance": attendance_stats(children, now),
        "reported": reported,
        "schedule": Schedule.objects.filter(group__in=groups_for(user), weekday=now.weekday()).select_related("group"),
        "announcements": announcements_for(user)[:4],
        "meals": in_day_order(MealMenu.objects.filter(date=now)),
    }


def parent_context(user):
    now = today()
    cards = []
    for child in children_for(user).select_related("group"):
        cards.append({
            "child": child,
            "today": child.attendance.filter(date=now).first(),
            "report": child.daily_reports.first(),
        })
    children = children_for(user)
    unpaid = list(invoices_for(user).select_related("child").with_totals().filter(balance_total__gt=0))
    return {
        "cards": cards,
        "unpaid": unpaid,
        "unpaid_total": sum(i.balance for i in unpaid),
        "media": MediaFile.objects.filter(child__in=children)[:4],
        "announcements": announcements_for(user)[:4],
        "meals": in_day_order(MealMenu.objects.filter(date=now)),
    }
