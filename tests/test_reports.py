from io import BytesIO

from openpyxl import load_workbook

from attendance.models import Attendance
from core.utils import today
from messaging.models import Message
from payments.services import generate_invoices
from reports.builders import REPORTS
from reports.models import DailyReport

from .base import BaseCase


class AnalyticsTests(BaseCase):
    def setUp(self):
        Attendance.objects.create(child=self.child_a, status="present")
        generate_invoices(today())

    def test_all_reports_html_excel_pdf(self):
        self.login(self.admin)
        for code in REPORTS:
            self.assertEqual(self.client.get(f"/analytics/{code}/").status_code, 200, code)
            excel = self.client.get(f"/analytics/{code}/?export=xlsx")
            self.assertIsNotNone(load_workbook(BytesIO(excel.content)).active.max_row, code)
            pdf = self.client.get(f"/analytics/{code}/?export=pdf")
            self.assertTrue(pdf.content.startswith(b"%PDF"), code)
        self.assertEqual(self.client.get("/analytics/nothing/").status_code, 404)

    def test_teacher_report_is_scoped(self):
        self.login(self.teacher_a)
        for code in ("daily-attendance", "monthly-attendance", "groups"):
            response = self.client.get(f"/analytics/{code}/?group={self.group_b.pk}")
            self.assertNotIn("Child-B", str(response.context["report"].rows))
            self.assertNotIn("Group-b", str(response.context["report"].rows))

    def test_excel_formula_injection(self):
        self.child_a.full_name = "=HYPERLINK(1)"
        self.child_a.save()
        self.login(self.admin)
        response = self.client.get("/analytics/daily-attendance/?export=xlsx")
        sheet = load_workbook(BytesIO(response.content)).active
        cells = [c for row in sheet.iter_rows() for c in row if c.value == "=HYPERLINK(1)"]
        self.assertEqual([c.data_type for c in cells], ["s"])


class DailyReportTests(BaseCase):
    def test_create_edit_and_duplicate(self):
        self.login(self.teacher_a)
        data = {"child": self.child_a.pk, "date": today(), "lunch": "all", "activities": "Rasm"}
        self.assertEqual(self.client.post("/daily/add/", data).status_code, 302)
        self.assertContains(self.client.post("/daily/add/", data), "allaqachon")
        report = DailyReport.objects.get()
        self.client.post(f"/daily/{report.pk}/edit/", {**data, "activities": "Loy"})
        report.refresh_from_db()
        self.assertEqual(report.activities, "Loy")
        self.login(self.parent_a)
        self.assertContains(self.client.get(f"/daily/{report.pk}/"), "Loy")

    def test_quick_entry(self):
        self.login(self.teacher_a)
        prefix = f"c{self.child_a.pk}"
        url = f"/daily/quick/?group={self.group_a.pk}"
        self.client.post(url, {})
        self.assertFalse(DailyReport.objects.exists())
        bad = self.client.post(url, {f"{prefix}-sleep_start": "14:00", f"{prefix}-sleep_end": "13:00"})
        self.assertEqual(bad.status_code, 200)
        self.client.post(url, {f"{prefix}-lunch": "part", f"{prefix}-sleep_start": "13:00",
                               f"{prefix}-sleep_end": "14:00"})
        self.assertEqual(DailyReport.objects.get().lunch, "part")


class MessagingTests(BaseCase):
    def test_allowed_conversation_and_read_status(self):
        self.login(self.parent_a)
        url = f"/messages/{self.teacher_a.pk}/"
        self.assertEqual(self.client.post(url, {"body": "Salom"}).status_code, 302)
        message = Message.objects.get()
        self.assertIsNone(message.read_at)
        self.login(self.teacher_a)
        self.assertContains(self.client.get(url.replace(str(self.teacher_a.pk), str(self.parent_a.pk))), "Salom")
        message.refresh_from_db()
        self.assertIsNotNone(message.read_at)
        note = self.teacher_a.notifications.get()
        self.assertRedirects(self.client.post(f"/notifications/{note.pk}/open/"), f"/messages/{self.parent_a.pk}/")

    def test_unauthorized_conversations(self):
        self.login(self.parent_a)
        for other in (self.teacher_b, self.parent_b):
            self.assertEqual(self.client.get(f"/messages/{other.pk}/").status_code, 404)
            self.assertEqual(self.client.post(f"/messages/{other.pk}/", {"body": "x"}).status_code, 404)
        self.assertFalse(Message.objects.exists())

    def test_third_party_cannot_read(self):
        Message.objects.create(sender=self.parent_a, recipient=self.teacher_a, body="maxfiy-xabar")
        self.login(self.parent_b)
        self.assertNotContains(self.client.get("/messages/"), "maxfiy-xabar")

    def test_notification_belongs_to_user(self):
        from notifications.services import notify

        notify([self.parent_a], "t", "b", "https://evil.example/")
        note = self.parent_a.notifications.get()
        self.login(self.parent_b)
        self.assertEqual(self.client.post(f"/notifications/{note.pk}/open/").status_code, 404)
        self.login(self.parent_a)
        self.assertRedirects(self.client.post(f"/notifications/{note.pk}/open/"), "/notifications/")
        self.client.post("/notifications/read-all/")
        self.assertFalse(self.parent_a.notifications.filter(read_at__isnull=True).exists())
