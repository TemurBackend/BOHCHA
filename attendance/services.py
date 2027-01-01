from django.db import transaction

from notifications.services import notify_parents


@transaction.atomic
def save_attendance(record, user):
    """Davomatni saqlaydi; holat o'zgarsa ota-onaga xabar beradi."""
    previous = None
    if record.pk:
        previous = type(record).objects.filter(pk=record.pk).values_list("status", flat=True).first()
    record.recorded_by = user
    record.save()
    if record.status != previous and record.status != record.Status.PRESENT:
        notify_parents(
            record.child,
            "Davomat",
            f"{record.child.full_name}: {record.date:%d.%m.%Y} — {record.get_status_display()}",
            f"/attendance/history/?child={record.child_id}",
        )
    return record
