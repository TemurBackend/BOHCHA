from django.db.models import Q

from accounts.models import User


def contacts_for(user):
    """Foydalanuvchi yozishi mumkin bo'lgan odamlar."""
    users = User.objects.filter(is_active=True).exclude(pk=user.pk)
    if user.role == "admin":
        return users
    admins = Q(role="admin")
    if user.role == "teacher":
        related = Q(
            role="parent",
            parent_profile__children__status="active",
            parent_profile__children__group__teachers__user=user,
        )
    else:
        related = Q(
            role="teacher",
            teacher_profile__groups__children__parents__user=user,
            teacher_profile__groups__children__status="active",
        )
    return users.filter(admins | related).distinct()
