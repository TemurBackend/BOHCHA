from django.utils import timezone
from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from attendance.models import Attendance
from attendance.services import save_attendance
from core.access import can_view_finance, children_for, invoices_for
from meals.models import MealMenu
from reports.models import DailyReport

from . import serializers as s


class ChildViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.ChildSerializer

    def get_queryset(self):
        return children_for(self.request.user).select_related("group").order_by("full_name", "pk")


class CanWriteAttendance(permissions.IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.method in permissions.SAFE_METHODS or request.user.role in ("admin", "teacher")


class AttendanceViewSet(mixins.CreateModelMixin, mixins.UpdateModelMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = s.AttendanceSerializer
    permission_classes = [CanWriteAttendance]

    def get_queryset(self):
        return Attendance.objects.filter(child__in=children_for(self.request.user)).order_by("-date", "child_id")

    def perform_create(self, serializer):
        record = Attendance(**serializer.validated_data)
        save_attendance(record, self.request.user)
        serializer.instance = record

    def perform_update(self, serializer):
        record = serializer.instance
        for key, value in serializer.validated_data.items():
            setattr(record, key, value)
        save_attendance(record, self.request.user)


class DailyReportViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.DailyReportSerializer

    def get_queryset(self):
        return DailyReport.objects.filter(child__in=children_for(self.request.user)).order_by("-date", "child_id")


class HasFinanceAccess(permissions.IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and can_view_finance(request.user)


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.InvoiceSerializer
    permission_classes = [HasFinanceAccess]

    def get_queryset(self):
        return invoices_for(self.request.user).with_totals()


class MealViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.MealSerializer
    queryset = MealMenu.objects.order_by("-date", "meal_type")


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.NotificationSerializer

    def get_queryset(self):
        return self.request.user.notifications.all()

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        item = self.get_object()
        item.read_at = item.read_at or timezone.now()
        item.save(update_fields=["read_at"])
        return Response(self.get_serializer(item).data)


router = DefaultRouter()
router.register("children", ChildViewSet, basename="child")
router.register("attendance", AttendanceViewSet, basename="attendance")
router.register("daily-reports", DailyReportViewSet, basename="daily-report")
router.register("invoices", InvoiceViewSet, basename="invoice")
router.register("meals", MealViewSet, basename="meal")
router.register("notifications", NotificationViewSet, basename="notification")

urlpatterns = router.urls
