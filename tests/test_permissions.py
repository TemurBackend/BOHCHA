from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from attendance.models import Attendance
from core.utils import month_start, today
from payments.models import Invoice
from payments.services import record_payment
from reports.models import DailyReport, MediaFile

from .base import BaseCase, image_upload


class IsolationTests(BaseCase):
    def setUp(self):
        self.report_b = DailyReport.objects.create(child=self.child_b, activities="private-b", author=self.teacher_b)
        self.attendance_b = Attendance.objects.create(child=self.child_b, status="present")
        self.invoice_b = Invoice.objects.create(child=self.child_b, month=month_start(today()), amount=500,
                                                due_date=today())
        self.payment_b = record_payment(self.invoice_b.pk, 100, "cash", self.admin)
        self.media_b = MediaFile.objects.create(child=self.child_b, kind="image", file=image_upload(),
                                                uploaded_by=self.teacher_b)

    def foreign_urls(self):
        return [
            reverse("children:detail", args=[self.child_b.pk]),
            reverse("children:photo", args=[self.child_b.pk]),
            reverse("reports:detail", args=[self.report_b.pk]),
            reverse("reports:media", args=[self.media_b.pk]),
            reverse("payments:detail", args=[self.invoice_b.pk]),
            reverse("payments:receipt", args=[self.payment_b.pk]),
            f"/api/children/{self.child_b.pk}/",
            f"/api/daily-reports/{self.report_b.pk}/",
            f"/api/attendance/{self.attendance_b.pk}/",
        ]

    def test_parent_cannot_open_other_childs_data(self):
        self.login(self.parent_a)
        for url in self.foreign_urls():
            self.assertIn(self.client.get(url).status_code, (403, 404), url)
        self.assertEqual(self.client.get(f"/api/invoices/{self.invoice_b.pk}/").status_code, 404)

    def test_parent_lists_show_only_own_children(self):
        self.login(self.parent_a)
        for url in ["/", "/children/", "/attendance/history/", "/daily/", "/daily/gallery/", "/payments/",
                    f"/daily/?child={self.child_b.pk}", f"/payments/?child={self.child_b.pk}", "/children/?q=Child"]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            self.assertNotContains(response, "Child-B", msg_prefix=url)
        for url in ["/api/children/", "/api/invoices/", "/api/daily-reports/", "/api/attendance/"]:
            data = self.client.get(url).json()["results"]
            self.assertFalse([r for r in data if r.get("child", r.get("id")) == self.child_b.pk], url)

    def test_parent_can_open_own_child_with_medical_notes(self):
        self.login(self.parent_a)
        self.assertContains(self.client.get(reverse("children:detail", args=[self.child_a.pk])), "secret-a")

    def test_owner_parent_can_open_own_private_files(self):
        self.login(self.parent_b)
        response = self.client.get(reverse("reports:media", args=[self.media_b.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content))

    def test_media_not_public(self):
        self.assertEqual(self.client.get(f"/media/{self.media_b.file.name}").status_code, 404)
        self.assertEqual(self.client.get(reverse("reports:media", args=[self.media_b.pk])).status_code, 302)

    def test_parent_cannot_use_staff_pages(self):
        self.login(self.parent_a)
        for url in ["/attendance/", "/daily/add/", "/daily/quick/", "/children/add/", "/parents/", "/teachers/",
                    "/groups/", "/analytics/", "/analytics/children/", "/settings/", "/payments/add/",
                    "/meals/add/", "/notifications/announcements/add/"]:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.assertEqual(self.client.post("/daily/gallery/", {}).status_code, 403)
        self.assertEqual(self.client.post("/api/attendance/", {
            "child": self.child_a.pk, "date": today(), "status": "present"}).status_code, 403)

    def test_teacher_restricted_to_own_group(self):
        self.login(self.teacher_a)
        for url in self.foreign_urls():
            self.assertIn(self.client.get(url).status_code, (403, 404), url)
        self.assertEqual(self.client.get(f"/attendance/?group={self.group_b.pk}").status_code, 404)
        self.assertEqual(self.client.get(reverse("attendance:edit", args=[self.attendance_b.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("reports:edit", args=[self.report_b.pk])).status_code, 404)
        response = self.client.post("/daily/add/", {"child": self.child_b.pk, "date": today(), "activities": "x"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(DailyReport.objects.filter(child=self.child_b).count(), 1)
        response = self.client.post("/daily/gallery/", {"child": self.child_b.pk, "file": image_upload()})
        self.assertEqual(MediaFile.objects.count(), 1)
        response = self.client.post("/api/attendance/", {"child": self.child_b.pk, "date": today(), "status": "late"})
        self.assertEqual(response.status_code, 400)

    def test_teacher_has_no_finance_or_admin_access(self):
        self.login(self.teacher_a)
        invoice = Invoice.objects.create(child=self.child_a, month=month_start(today()), amount=700, due_date=today())
        for url in ["/payments/", reverse("payments:detail", args=[invoice.pk]), "/analytics/financial/",
                    "/analytics/payments/?export=xlsx", "/analytics/teachers/", "/parents/", "/teachers/",
                    "/children/add/", "/groups/add/", "/settings/", "/api/invoices/"]:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        page = self.client.get(reverse("children:detail", args=[self.child_a.pk]))
        self.assertNotContains(page, "/payments/")
        self.assertNotContains(self.client.get("/groups/"), "Oylik to")

    def test_authorized_teacher_sees_only_own_group_finance_readonly(self):
        self.teacher_profile_a.can_view_finance = True
        self.teacher_profile_a.save()
        invoice = Invoice.objects.create(child=self.child_a, month=month_start(today()), amount=700, due_date=today())
        self.login(self.teacher_a)
        response = self.client.get("/payments/")
        self.assertContains(response, "Child-A")
        self.assertNotContains(response, "Child-B")
        url = reverse("payments:detail", args=[invoice.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url, {"amount": 100, "method": "cash", "paid_on": today()}).status_code, 403)
        self.assertEqual(self.client.get(reverse("payments:detail", args=[self.invoice_b.pk])).status_code, 404)

    def test_fake_upload_rejected(self):
        self.login(self.teacher_a)
        for name in ("evil.jpg", "evil.mp4", "page.html", "x.svg"):
            upload = SimpleUploadedFile(name, b"<script>alert(1)</script>")
            response = self.client.post("/daily/gallery/", {"child": self.child_a.pk, "file": upload})
            self.assertEqual(response.status_code, 200, name)
        self.assertEqual(MediaFile.objects.count(), 1)
