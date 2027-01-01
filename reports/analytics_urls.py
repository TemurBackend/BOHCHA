from django.urls import path

from . import analytics_views as views

app_name = "analytics"
urlpatterns = [
    path("", views.index, name="index"),
    path("<slug:code>/", views.show, name="show"),
]
