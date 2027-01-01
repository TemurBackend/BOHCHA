from rest_framework import serializers

from attendance.models import Attendance
from children.models import Child
from meals.models import MealMenu
from notifications.models import Notification
from payments.models import Invoice
from reports.models import DailyReport


class ChildSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", default=None, read_only=True)

    class Meta:
        model = Child
        fields = ["id", "full_name", "birth_date", "gender", "group", "group_name", "status"]


class AttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ["id", "child", "date", "status", "arrival_time", "departure_time", "note"]

    def validate_child(self, child):
        from core.access import children_for

        user = self.context["request"].user
        if not children_for(user).filter(pk=child.pk, status="active").exists():
            raise serializers.ValidationError("Bu bolaga ruxsat yo'q.")
        return child

    def validate(self, data):
        def value(name):
            return data[name] if name in data else getattr(self.instance, name, None)

        candidate = Attendance(**{f: value(f) for f in ("child", "status", "arrival_time", "departure_time")})
        if value("date"):
            candidate.date = value("date")
        candidate.clean()
        return data


class DailyReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyReport
        exclude = ["author"]


class InvoiceSerializer(serializers.ModelSerializer):
    paid = serializers.DecimalField(max_digits=14, decimal_places=0, read_only=True)
    balance = serializers.DecimalField(max_digits=14, decimal_places=0, read_only=True)

    class Meta:
        model = Invoice
        fields = ["id", "child", "month", "amount", "paid", "balance", "due_date"]


class MealSerializer(serializers.ModelSerializer):
    class Meta:
        model = MealMenu
        fields = "__all__"


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "body", "url", "read_at", "created_at"]
