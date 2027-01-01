from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q


class KindergartenGroup(models.Model):
    name = models.CharField("Guruh nomi", max_length=80, unique=True)
    age_min = models.PositiveSmallIntegerField("Yosh (dan)", default=3, validators=[MaxValueValidator(10)])
    age_max = models.PositiveSmallIntegerField("Yosh (gacha)", default=4, validators=[MaxValueValidator(10)])
    capacity = models.PositiveSmallIntegerField("Sig'imi", default=20, validators=[MinValueValidator(1)])
    room = models.CharField("Xona", max_length=40, blank=True)
    monthly_fee = models.DecimalField(
        "Oylik to'lov (so'm)", max_digits=12, decimal_places=0, default=0, validators=[MinValueValidator(0)]
    )
    teachers = models.ManyToManyField("teachers.TeacherProfile", blank=True, related_name="groups", verbose_name="Tarbiyachilar")
    is_active = models.BooleanField("Faol", default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(condition=Q(age_min__lte=F("age_max")), name="group_age_range"),
        ]

    def __str__(self):
        return self.name


class Schedule(models.Model):
    class Weekday(models.IntegerChoices):
        MON = 0, "Dushanba"
        TUE = 1, "Seshanba"
        WED = 2, "Chorshanba"
        THU = 3, "Payshanba"
        FRI = 4, "Juma"
        SAT = 5, "Shanba"

    group = models.ForeignKey(KindergartenGroup, on_delete=models.CASCADE, related_name="schedules", verbose_name="Guruh")
    teacher = models.ForeignKey(
        "teachers.TeacherProfile", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="schedules", verbose_name="Mas'ul tarbiyachi",
    )
    weekday = models.PositiveSmallIntegerField("Hafta kuni", choices=Weekday.choices)
    start_time = models.TimeField("Boshlanishi")
    end_time = models.TimeField("Tugashi")
    title = models.CharField("Mashg'ulot", max_length=120)

    class Meta:
        ordering = ["weekday", "start_time", "group__name"]
        constraints = [
            models.CheckConstraint(condition=Q(start_time__lt=F("end_time")), name="schedule_time_order"),
            models.UniqueConstraint(fields=["group", "weekday", "start_time"], name="schedule_unique_slot"),
        ]

    def clean(self):
        if not (self.start_time and self.end_time and self.weekday is not None):
            return
        if self.start_time >= self.end_time:
            raise ValidationError({"end_time": "Tugash vaqti boshlanishdan keyin bo'lishi kerak."})
        overlap = Schedule.objects.filter(
            weekday=self.weekday, start_time__lt=self.end_time, end_time__gt=self.start_time
        ).exclude(pk=self.pk)
        if self.group_id and overlap.filter(group_id=self.group_id).exists():
            raise ValidationError("Bu vaqtda guruhning boshqa mashg'uloti bor.")
        if self.teacher_id and overlap.filter(teacher_id=self.teacher_id).exists():
            raise ValidationError("Bu vaqtda tarbiyachi band.")

    def __str__(self):
        return f"{self.group} — {self.get_weekday_display()} {self.start_time:%H:%M} {self.title}"
