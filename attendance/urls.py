from django.urls import path

from . import views

app_name = "attendance"
urlpatterns = [
    path("", views.mark, name="mark"),
    path("history/", views.History.as_view(), name="history"),
    path("<int:pk>/edit/", views.edit, name="edit"),
    path("<int:pk>/delete/", views.delete, name="delete"),
]
