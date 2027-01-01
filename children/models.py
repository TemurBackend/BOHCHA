from django.core.exceptions import ValidationError
from django.db import models

from accounts.models import phone_validator
from core.files import RandomName
from core.utils import today


class Child(models.Model):
    class Gender(models.TextChoices):
        MALE = "m", "O'g'il bola"
        FEMALE = "f", "Qiz bola"

    class Status(models.TextChoices):
        ACTIVE = "active", "Faol"
        INACTIVE = "inactive", "Faol emas"
        GRADUATED = "graduated", "Bitirgan"

    full_name = models.CharField("F.I.Sh.", max_length=150, db_index=True)
    photo = models.ImageField("Rasm", upload_to=RandomName("children"), blank=True)
    birth_date = models.DateField("Tug'ilgan sana")
    gender = models.CharField("Jinsi", max_length=1, choices=Gender.choices)
    group = models.ForeignKey(
        "groups.KindergartenGroup", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="children", verbose_name="Guruh",
    )
    parents = models.ManyToManyField("parents.ParentProfile", blank=True, related_name="children", verbose_name="Ota-onasi")
    registration_date = models.DateField("Ro'yxatga olingan sana", default=today)
    emergency_name = models.CharField("Favqulodda holatda kimga", max_length=150)
    emergency_phone = models.CharField("Favqulodda telefon", max_length=20, validators=[phone_validator])
    medical_notes = models.TextField("Tibbiy qaydlar", blank=True)
    allergy_notes = models.TextField("Allergiya", blank=True)
    status = models.CharField("Holati", max_length=10, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    monthly_fee = models.DecimalField(
        "Shaxsiy oylik to'lov", max_digits=12, decimal_places=0, null=True, blank=True,
        help_text="Bo'sh bo'lsa, guruh tarifi olinadi.",
    )

    class Meta:
        ordering = ["full_name", "pk"]
        indexes = [models.Index(fields=["group", "status"])]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(monthly_fee__isnull=True) | models.Q(monthly_fee__gte=0), name="child_fee_positive"
            )
        ]

    def clean(self):
        errors = {}
        if self.birth_date:
            if self.birth_date >= today():
                errors["birth_date"] = "Tug'ilgan sana o'tmishda bo'lishi kerak."
            elif (today() - self.birth_date).days > 365 * 10:
                errors["birth_date"] = "Bolaning yoshi 10 dan katta bo'lmasin."
        if errors:
            raise ValidationError(errors)

    @property
    def age(self):
        now = today()
        return now.year - self.birth_date.year - ((now.month, now.day) < (self.birth_date.month, self.birth_date.day))

    @property
    def fee(self):
        if self.monthly_fee is not None:
            return self.monthly_fee
        return self.group.monthly_fee if self.group else 0

    def __str__(self):
        return self.full_name
