import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from accounts.models import User
from children.models import Child
from core.utils import today
from groups.models import KindergartenGroup
from parents.models import ParentProfile
from teachers.models import TeacherProfile

PASSWORD = "Str0ng-Pass-123"


def image_upload(name="photo.jpg"):
    data = BytesIO()
    Image.new("RGB", (40, 30), "red").save(data, "JPEG")
    return SimpleUploadedFile(name, data.getvalue(), content_type="image/jpeg")


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BaseCase(TestCase):
    """Ikkita alohida guruh: A (teacher_a, parent_a, child_a) va B."""

    @classmethod
    def setUpClass(cls):
        cls.media = tempfile.mkdtemp()
        cls.media_override = override_settings(MEDIA_ROOT=cls.media)
        cls.media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.media_override.disable()
        shutil.rmtree(cls.media, ignore_errors=True)

    @classmethod
    def make_user(cls, username, role, **extra):
        return User.objects.create_user(username, password=PASSWORD, role=role,
                                        first_name=username, last_name="Test", **extra)

    @classmethod
    def setUpTestData(cls):
        cls.admin = cls.make_user("admin", "admin")
        for key in ("a", "b"):
            teacher = cls.make_user(f"teacher_{key}", "teacher")
            parent = cls.make_user(f"parent_{key}", "parent")
            tp = TeacherProfile.objects.create(user=teacher)
            pp = ParentProfile.objects.create(user=parent)
            group = KindergartenGroup.objects.create(name=f"Group-{key}", monthly_fee=1_000_000, capacity=10)
            group.teachers.add(tp)
            child = Child.objects.create(
                full_name=f"Child-{key.upper()}", birth_date=today() - timedelta(days=365 * 4), gender="m",
                group=group, registration_date=today() - timedelta(days=60),
                emergency_name="Ona", emergency_phone="+998901234567", medical_notes=f"secret-{key}",
            )
            child.parents.add(pp)
            for name, value in [("teacher", teacher), ("parent", parent), ("teacher_profile", tp),
                                ("parent_profile", pp), ("group", group), ("child", child)]:
                setattr(cls, f"{name}_{key}", value)

    def login(self, user):
        self.client.force_login(user)
