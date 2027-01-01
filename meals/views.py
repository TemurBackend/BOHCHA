from datetime import timedelta

from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.access import admin_required, role_required
from core.crud import CrudCreateView, CrudDeleteView, CrudUpdateView
from core.utils import log_activity, parse_date, today

from .forms import MealForm
from .models import MealMenu

WEEKDAYS = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba"]


def monday_of(day):
    return day - timedelta(days=day.weekday())


@role_required("admin", "teacher", "parent")
def week(request):
    start = monday_of(parse_date(request.GET.get("week"), today()))
    items = {(m.date, m.meal_type): m for m in MealMenu.objects.filter(date__range=(start, start + timedelta(5)))}
    days = []
    for offset, name in enumerate(WEEKDAYS):
        day = start + timedelta(offset)
        days.append({
            "name": name, "date": day,
            "meals": [(value, label, items.get((day, value))) for value, label in MealMenu.Type.choices],
        })
    return render(request, "meals/week.html", {
        "days": days, "start": start, "today": today(),
        "previous": start - timedelta(7), "next": start + timedelta(7),
    })


@admin_required
@require_POST
def copy_previous(request):
    start = monday_of(parse_date(request.POST.get("week"), today()))
    created = 0
    for meal in MealMenu.objects.filter(date__range=(start - timedelta(7), start - timedelta(2))):
        _, is_new = MealMenu.objects.get_or_create(
            date=meal.date + timedelta(7), meal_type=meal.meal_type,
            defaults={"title": meal.title, "description": meal.description, "calories": meal.calories},
        )
        created += is_new
    log_activity(request.user, f"Menyu nusxalandi: {start:%d.%m.%Y} haftasi ({created})")
    messages.success(request, f"O'tgan haftadan {created} ta taom ko'chirildi.")
    return redirect(f"{reverse('meals:week')}?week={start.isoformat()}")


class MealUrlMixin:
    def get_success_url(self):
        return f"{reverse('meals:week')}?week={monday_of(self.object.date).isoformat()}"

    def get_cancel_url(self):
        return reverse("meals:week")


class MealCreate(MealUrlMixin, CrudCreateView):
    model = MealMenu
    form_class = MealForm
    title = "Menyuga taom qo'shish"

    def get_initial(self):
        return {"date": parse_date(self.request.GET.get("date"), today()), "meal_type": self.request.GET.get("type", "")}


class MealUpdate(MealUrlMixin, CrudUpdateView):
    model = MealMenu
    form_class = MealForm
    title = "Taomni tahrirlash"


class MealDelete(CrudDeleteView):
    model = MealMenu
    title = "Taomni o'chirish"

    @property
    def success_url(self):
        return reverse("meals:week")
