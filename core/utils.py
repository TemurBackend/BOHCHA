from datetime import date

from django.utils import timezone

from .models import ActivityLog


def log_activity(user, action):
    ActivityLog.objects.create(user=user if user and user.is_authenticated else None, action=action[:255])


def today():
    return timezone.localdate()


def month_start(value):
    return value.replace(day=1)


def add_months(value, months):
    index = value.year * 12 + value.month - 1 + months
    return date(index // 12, index % 12 + 1, 1)


def parse_date(value, default=None):
    try:
        parsed = date.fromisoformat(value or "")
    except ValueError:
        return default
    return parsed if 2000 <= parsed.year <= 2100 else default


def parse_month(value, default=None):
    """'YYYY-MM' -> oyning birinchi kuni."""
    return parse_date(f"{value}-01" if value else "", default)


def parse_int(value):
    """So'rov parametridagi id; noto'g'ri bo'lsa None."""
    value = str(value or "")
    return int(value) if value.isascii() and value.isdigit() and len(value) <= 12 else None


def money(value):
    return f"{int(value or 0):,}".replace(",", " ")
