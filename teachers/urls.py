from django.urls import path

from . import views

app_name = "teachers"
urlpatterns = [
    path("", views.TeacherList.as_view(), name="list"),
    path("add/", views.TeacherCreate.as_view(), name="add"),
    path("<int:pk>/edit/", views.TeacherUpdate.as_view(), name="edit"),
    path("<int:pk>/delete/", views.TeacherDelete.as_view(), name="delete"),
]
