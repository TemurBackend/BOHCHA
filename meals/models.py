from django.core.validators import MaxValueValidator
from django.db import models


def in_day_order(meals):
    """Taomlarni kun tartibida (nonushta → kechki ovqat) qaytaradi."""
    return sorted(meals, key=lambda m: MealMenu.Type.values.index(m.meal_type))


class MealMenu(models.Model):
    class Type(models.TextChoices):
        BREAKFAST = "breakfast", "Nonushta"
        LUNCH = "lunch", "Tushlik"
        SNACK = "snack", "Tushdan keyingi taom"
        DINNER = "dinner", "Kechki ovqat"

    date = models.DateField("Sana", db_index=True)
    meal_type = models.CharField("Taom vaqti", max_length=10, choices=Type.choices)
    title = models.CharField("Taomlar", max_length=200)
    description = models.TextField("Tarkibi / izoh", blank=True)
    calories = models.PositiveIntegerField("Kaloriya (kkal)", null=True, blank=True, validators=[MaxValueValidator(5000)])

    class Meta:
        ordering = ["date", "meal_type"]
        verbose_name = "Menyu"
        constraints = [models.UniqueConstraint(fields=["date", "meal_type"], name="meal_once_per_day")]

    def __str__(self):
        return f"{self.date:%d.%m.%Y} {self.get_meal_type_display()}: {self.title}"
