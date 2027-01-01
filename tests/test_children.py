from datetime import timedelta

from django.urls import reverse

from accounts.models import User
from children.models import Child
from core.utils import month_start, today
from groups.models import KindergartenGroup, Schedule
from meals.models import MealMenu
from payments.models import Invoice

from .base import BaseCase, image_upload


class ChildManagementTests(BaseCase):
    def data(self, **extra):
        values = {
            "full_name": "Yangi Bola", "birth_date": today() - timedelta(days=1500), "gender": "f",
            "group": self.group_a.pk, "parents": [self.parent_profile_a.pk], "registration_date": today(),
            "status": "active", "emergency_name": "Ota", "emergency_phone": "+998 90 111 22 33",
        }
        values.update(extra)
        return values

    def test_crud_with_photo(self):
        self.login(self.admin)
        response = self.client.post("/children/add/", self.data(photo=image_upload()))
        self.assertRedirects(response, "/children/")
        child = Child.objects.get(full_name="Yangi Bola")
        self.assertTrue(child.photo.name.startswith("children/"))
        self.assertNotIn("photo.jpg", child.photo.name)
        self.assertEqual(self.client.get(reverse("children:photo", args=[child.pk])).status_code, 200)
        self.client.post(reverse("children:edit", args=[child.pk]), self.data(full_name="Boshqa Ism"))
        child.refresh_from_db()
        self.assertEqual(child.full_name, "Boshqa Ism")
        self.client.post(reverse("children:delete", args=[child.pk]))
        self.assertFalse(Child.objects.filter(pk=child.pk).exists())

    def test_validation(self):
        self.login(self.admin)
        self.group_a.capacity = 1
        self.group_a.save()
        response = self.client.post("/children/add/", self.data(
            birth_date=today() + timedelta(days=1), emergency_phone="abc"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.context["form"].errors), {"birth_date", "emergency_phone", "group"})

    def test_child_with_invoice_cannot_be_deleted(self):
        Invoice.objects.create(child=self.child_a, month=month_start(today()), amount=10, due_date=today())
        from payments.services import record_payment

        record_payment(Invoice.objects.get().pk, 10, "cash", self.admin)
        self.login(self.admin)
        response = self.client.post(reverse("children:delete", args=[self.child_a.pk]), follow=True)
        # Hisoblar bola bilan o'chadi, lekin to'lovi bor hisob himoyalangan.
        self.assertContains(response, "Faol emas")
        self.assertTrue(Child.objects.filter(pk=self.child_a.pk).exists())

    def test_search_filter_pagination(self):
        for i in range(15):
            Child.objects.create(full_name=f"Zed {i:02d}", birth_date=today() - timedelta(days=1500), gender="f",
                                 group=self.group_b, emergency_name="x", emergency_phone="+998901112233")
        self.login(self.admin)
        page = self.client.get("/children/")
        self.assertEqual(len(page.context["object_list"]), 12)
        self.assertEqual(len(self.client.get("/children/?page=2").context["object_list"]), 5)
        self.assertEqual(len(self.client.get("/children/?q=zed+03").context["object_list"]), 1)
        self.assertEqual(len(self.client.get(f"/children/?group={self.group_a.pk}").context["object_list"]), 1)
        self.assertEqual(self.client.get("/children/?group=abc&status=zzz").status_code, 200)


class AdminCrudTests(BaseCase):
    def setUp(self):
        self.login(self.admin)

    def person(self, username):
        return {"username": username, "first_name": "Ali", "last_name": "Valiyev", "phone": "+998901234567",
                "is_active": "on", "password": "Very-Good-Pass-9"}

    def test_parent_and_teacher_lifecycle(self):
        for kind, extra in [("parents", {}), ("teachers", {"position": "Tarbiyachi"})]:
            username = f"new_{kind}"
            response = self.client.post(f"/{kind}/add/", {**self.person(username), **extra})
            self.assertRedirects(response, f"/{kind}/")
            user = User.objects.get(username=username)
            self.assertEqual(user.role, kind[:-1])
            self.assertTrue(user.check_password("Very-Good-Pass-9"))
            profile = user.parent_profile if kind == "parents" else user.teacher_profile
            data = {**self.person(username), **extra, "first_name": "Vali", "password": ""}
            self.client.post(f"/{kind}/{profile.pk}/edit/", data)
            user.refresh_from_db()
            self.assertEqual(user.first_name, "Vali")
            self.assertTrue(user.check_password("Very-Good-Pass-9"))
            self.client.post(f"/{kind}/{profile.pk}/delete/")
            self.assertFalse(User.objects.filter(username=username).exists())

    def test_duplicate_username_and_weak_password(self):
        response = self.client.post("/parents/add/", {**self.person("PARENT_A"), "password": "123"})
        self.assertEqual(set(response.context["form"].errors), {"username", "password"})

    def test_group_schedule_meal_settings_announcement(self):
        group = {"name": "Yangi", "age_min": 3, "age_max": 4, "capacity": 10, "monthly_fee": 100,
                 "teachers": [self.teacher_profile_a.pk], "is_active": "on"}
        self.assertRedirects(self.client.post("/groups/add/", group), "/groups/")
        pk = KindergartenGroup.objects.get(name="Yangi").pk
        self.client.post(f"/groups/{pk}/edit/", {**group, "name": "Yangi-2"})
        self.assertEqual(KindergartenGroup.objects.get(pk=pk).name, "Yangi-2")

        slot = {"group": pk, "teacher": self.teacher_profile_a.pk, "weekday": 0, "start_time": "09:00",
                "end_time": "10:00", "title": "Dars"}
        self.assertEqual(self.client.post("/groups/schedule/add/", slot).status_code, 302)
        overlap = self.client.post("/groups/schedule/add/", {**slot, "group": self.group_a.pk, "start_time": "09:30"})
        self.assertContains(overlap, "tarbiyachi band")
        item = Schedule.objects.get()
        self.client.post(f"/groups/schedule/{item.pk}/delete/")
        self.assertFalse(Schedule.objects.exists())
        self.client.post(f"/groups/{pk}/delete/")
        self.assertFalse(KindergartenGroup.objects.filter(pk=pk).exists())

        meal = {"date": today(), "meal_type": "lunch", "title": "Osh"}
        self.assertEqual(self.client.post("/meals/add/", meal).status_code, 302)
        self.assertContains(self.client.post("/meals/add/", meal), "allaqachon")
        menu = MealMenu.objects.get()
        self.client.post(f"/meals/{menu.pk}/edit/", {**meal, "title": "Somsa"})
        self.client.post("/meals/copy/", {"week": today() + timedelta(7)})
        self.assertEqual(MealMenu.objects.filter(title="Somsa").count(), 1 if today().weekday() == 6 else 2)
        self.client.post(f"/meals/{menu.pk}/delete/")
        self.assertFalse(MealMenu.objects.filter(pk=menu.pk).exists())

        self.client.post("/settings/", {"name": "Bog'cha X", "opening_time": "08:00", "closing_time": "18:00",
                                        "payment_due_day": 5})
        self.assertContains(self.client.get("/"), "Bog&#x27;cha X")

        self.client.post("/notifications/announcements/add/", {
            "title": "Guruh majlisi", "body": "Soat 18:00", "audience": "group", "group": self.group_a.pk})
        self.assertEqual(self.parent_a.notifications.count(), 1)
        self.assertEqual(self.teacher_a.notifications.count(), 1)
        self.assertEqual(self.parent_b.notifications.count(), 0)
        self.login(self.parent_b)
        self.assertNotContains(self.client.get("/notifications/announcements/"), "Guruh majlisi")
