from django.db.models import Q

from .models import Announcement, Notification


def notify(users, title, body, url=""):
    Notification.objects.bulk_create(
        [Notification(user=user, title=title[:150], body=body[:300], url=url) for user in users]
    )


def notify_parents(child, title, body, url=""):
    notify([p.user for p in child.parents.select_related("user") if p.user.is_active], title, body, url)


def announcement_recipients(item):
    from accounts.models import User

    users = User.objects.filter(is_active=True)
    if item.audience == Announcement.Audience.TEACHERS:
        return users.filter(role="teacher")
    if item.audience == Announcement.Audience.PARENTS:
        return users.filter(role="parent")
    if item.audience == Announcement.Audience.GROUP:
        return users.filter(
            Q(teacher_profile__groups=item.group)
            | Q(parent_profile__children__group=item.group, parent_profile__children__status="active")
        ).distinct()
    return users.exclude(pk=item.author_id)


def announcements_for(user):
    from core.access import groups_for

    if user.role == "admin":
        return Announcement.objects.all()
    role_audience = "teachers" if user.role == "teacher" else "parents"
    return Announcement.objects.filter(
        Q(audience__in=["all", role_audience]) | Q(audience="group", group__in=groups_for(user))
    )
