from .access import can_view_finance
from .models import KindergartenInfo


def app_context(request):
    data = {"kindergarten": KindergartenInfo.load()}
    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        data["unread_notifications"] = user.notifications.filter(read_at__isnull=True).count()
        data["unread_messages"] = user.received_messages.filter(read_at__isnull=True).count()
        data["latest_notifications"] = user.notifications.all()[:5]
        data["finance_allowed"] = can_view_finance(user)
    return data
