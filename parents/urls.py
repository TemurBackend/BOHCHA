from django.urls import path

from . import views

app_name = "parents"
urlpatterns = [
    path("", views.ParentList.as_view(), name="list"),
    path("add/", views.ParentCreate.as_view(), name="add"),
    path("<int:pk>/edit/", views.ParentUpdate.as_view(), name="edit"),
    path("<int:pk>/delete/", views.ParentDelete.as_view(), name="delete"),
]
