from django.urls import path

from . import views

app_name = "meals"
urlpatterns = [
    path("", views.week, name="week"),
    path("add/", views.MealCreate.as_view(), name="add"),
    path("copy/", views.copy_previous, name="copy"),
    path("<int:pk>/edit/", views.MealUpdate.as_view(), name="edit"),
    path("<int:pk>/delete/", views.MealDelete.as_view(), name="delete"),
]
