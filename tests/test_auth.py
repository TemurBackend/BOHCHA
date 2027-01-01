from django.test import Client
from django.urls import reverse

from accounts.models import LoginAttempt, User

from .base import PASSWORD, BaseCase


class AuthTests(BaseCase):
    def login_post(self, password=PASSWORD, **extra):
        return self.client.post(reverse("accounts:login"), {"username": "parent_a", "password": password}, **extra)

    def test_anonymous_redirected(self):
        for url in ["/", "/children/", "/payments/", "/messages/", "/analytics/", "/settings/"]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn("/accounts/login/", response.url)

    def test_login_and_logout(self):
        self.assertRedirects(self.login_post(), "/")
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.client.post(reverse("accounts:logout"))
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_wrong_password_locks_account(self):
        for _ in range(5):
            self.login_post("wrong")
        response = self.login_post()
        self.assertContains(response, "Juda ko")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(LoginAttempt.objects.get().failures, 5)

    def test_open_redirect_blocked(self):
        response = self.client.post(reverse("accounts:login"),
                                    {"username": "parent_a", "password": PASSWORD, "next": "https://evil.example/"})
        self.assertEqual(response.url, "/")

    def test_password_is_hashed_and_superuser_is_admin(self):
        self.assertNotEqual(User.objects.get(username="parent_a").password, PASSWORD)
        self.assertEqual(User.objects.create_superuser("root", "r@x.uz", PASSWORD).role, "admin")

    def test_csrf_enforced(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post("/settings/", {"name": "x"}).status_code, 403)

    def test_password_change(self):
        self.login(self.parent_a)
        response = self.client.post(reverse("accounts:profile"), {
            "action": "password", "old_password": PASSWORD,
            "new_password1": "Another-Pass-987", "new_password2": "Another-Pass-987"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertTrue(User.objects.get(pk=self.parent_a.pk).check_password("Another-Pass-987"))
