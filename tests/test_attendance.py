from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from attendance.models import Attendance
from core.utils import today

from .base import BaseCase


class AttendanceTests(BaseCase):
    def post(self, status="present", **extra):
        prefix = f"c{self.child_a.pk}"
        data = {f"{prefix}-status": status}
        data.update({f"{prefix}-{k}": v for k, v in extra.items()})
        return self.client.post(f"/attendance/?group={self.group_a.pk}&date={today()}", data)

    def test_mark_twice_updates_single_record(self):
        self.login(self.teacher_a)
        self.assertEqual(self.post().status_code, 302)
        self.assertEqual(self.post("late", arrival_time="09:30").status_code, 302)
        record = Attendance.objects.get()
        self.assertEqual((record.status, record.recorded_by), ("late", self.teacher_a))
        self.assertEqual(self.parent_a.notifications.count(), 1)

    def test_database_blocks_duplicates(self):
        Attendance.objects.create(child=self.child_a, status="present")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Attendance.objects.create(child=self.child_a, status="absent")

    def test_validation(self):
        self.login(self.teacher_a)
        self.assertEqual(self.post("absent", arrival_time="08:00").status_code, 200)
        self.assertEqual(self.post("present", arrival_time="10:00", departure_time="09:00").status_code, 200)
        self.assertEqual(self.post("", note="x").status_code, 200)
        self.assertFalse(Attendance.objects.exists())
        with self.assertRaises(ValidationError):
            Attendance(child=self.child_a, status="present", date=today() + timedelta(1)).full_clean()

    def test_unselected_rows_are_skipped(self):
        self.login(self.teacher_a)
        self.assertEqual(self.post("").status_code, 302)
        self.assertFalse(Attendance.objects.exists())

    def test_api_create_and_duplicate(self):
        self.login(self.teacher_a)
        data = {"child": self.child_a.pk, "date": today(), "status": "present"}
        self.assertEqual(self.client.post("/api/attendance/", data).status_code, 201)
        self.assertEqual(self.client.post("/api/attendance/", data).status_code, 400)
        pk = Attendance.objects.get().pk
        response = self.client.patch(f"/api/attendance/{pk}/", {"status": "early"}, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        bad = {**data, "date": today() + timedelta(1)}
        self.assertEqual(self.client.post("/api/attendance/", bad).status_code, 400)

    def test_history_edit_delete(self):
        record = Attendance.objects.create(child=self.child_a, status="present")
        self.login(self.admin)
        self.assertContains(self.client.get(f"/attendance/history/?month={today():%Y-%m}&status=present"), "Child-A")
        self.client.post(f"/attendance/{record.pk}/edit/", {"status": "absent"})
        record.refresh_from_db()
        self.assertEqual(record.status, "absent")
        self.client.post(f"/attendance/{record.pk}/delete/")
        self.assertFalse(Attendance.objects.exists())
