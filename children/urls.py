from django.urls import path

from . import views

app_name = "children"
urlpatterns = [
    path("", views.ChildList.as_view(), name="list"),
    path("add/", views.ChildCreate.as_view(), name="add"),
    path("<int:pk>/", views.child_detail, name="detail"),
    path("<int:pk>/photo/", views.child_photo, name="photo"),
    path("<int:pk>/edit/", views.ChildUpdate.as_view(), name="edit"),
    path("<int:pk>/delete/", views.ChildDelete.as_view(), name="delete"),
]
