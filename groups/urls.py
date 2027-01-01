from django.urls import path

from . import views

app_name = "groups"
urlpatterns = [
    path("", views.GroupList.as_view(), name="list"),
    path("add/", views.GroupCreate.as_view(), name="add"),
    path("<int:pk>/", views.group_detail, name="detail"),
    path("<int:pk>/edit/", views.GroupUpdate.as_view(), name="edit"),
    path("<int:pk>/delete/", views.GroupDelete.as_view(), name="delete"),
    path("schedule/", views.schedule_week, name="schedule"),
    path("schedule/add/", views.ScheduleCreate.as_view(), name="schedule_add"),
    path("schedule/<int:pk>/edit/", views.ScheduleUpdate.as_view(), name="schedule_edit"),
    path("schedule/<int:pk>/delete/", views.ScheduleDelete.as_view(), name="schedule_delete"),
]
