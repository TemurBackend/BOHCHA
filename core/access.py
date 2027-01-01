"""Kim qaysi ma'lumotni ko'rishi mumkinligi shu yerda belgilanadi."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied


def role_required(*roles):
    def decorator(view):
        @login_required
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


admin_required = role_required("admin")
staff_required = role_required("admin", "teacher")


class RoleRequiredMixin(LoginRequiredMixin):
    roles = ("admin",)

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.role not in self.roles:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


def children_for(user):
    from children.models import Child

    if user.role == "admin":
        return Child.objects.all()
    if user.role == "teacher":
        return Child.objects.filter(group__teachers__user=user, status=Child.Status.ACTIVE).distinct()
    if user.role == "parent":
        return Child.objects.filter(parents__user=user).distinct()
    return Child.objects.none()


def groups_for(user):
    from groups.models import KindergartenGroup

    if user.role == "admin":
        return KindergartenGroup.objects.all()
    if user.role == "teacher":
        return KindergartenGroup.objects.filter(teachers__user=user).distinct()
    if user.role == "parent":
        return KindergartenGroup.objects.filter(
            children__parents__user=user, children__status="active"
        ).distinct()
    return KindergartenGroup.objects.none()


def can_view_finance(user):
    if user.role in ("admin", "parent"):
        return True
    profile = getattr(user, "teacher_profile", None)
    return bool(profile and profile.can_view_finance)


def invoices_for(user):
    from payments.models import Invoice

    if not can_view_finance(user):
        return Invoice.objects.none()
    if user.role == "admin":
        return Invoice.objects.all()
    return Invoice.objects.filter(child__in=children_for(user))
