from django.urls import path

from . import views

app_name = "notifications"
urlpatterns = [
    path("", views.center, name="center"),
    path("<int:pk>/open/", views.open_item, name="open"),
    path("read-all/", views.read_all, name="read_all"),
    path("announcements/", views.announcements, name="announcements"),
    path("announcements/add/", views.announcement_form, name="announcement_add"),
    path("announcements/<int:pk>/edit/", views.announcement_form, name="announcement_edit"),
    path("announcements/<int:pk>/delete/", views.announcement_delete, name="announcement_delete"),
]
