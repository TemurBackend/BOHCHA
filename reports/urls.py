from django.urls import path

from . import views

app_name = "reports"
urlpatterns = [
    path("", views.report_list, name="list"),
    path("add/", views.report_edit, name="add"),
    path("quick/", views.quick_entry, name="quick"),
    path("<int:pk>/", views.report_detail, name="detail"),
    path("<int:pk>/edit/", views.report_edit, name="edit"),
    path("gallery/", views.gallery, name="gallery"),
    path("media/<int:pk>/", views.media_file, name="media"),
    path("media/<int:pk>/delete/", views.media_delete, name="media_delete"),
]
