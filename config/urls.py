from django.urls import include, path

urlpatterns = [
    path("", include("core.urls")),
    path("accounts/", include("accounts.urls")),
    path("children/", include("children.urls")),
    path("parents/", include("parents.urls")),
    path("teachers/", include("teachers.urls")),
    path("groups/", include("groups.urls")),
    path("attendance/", include("attendance.urls")),
    path("payments/", include("payments.urls")),
    path("daily/", include("reports.urls")),
    path("analytics/", include("reports.analytics_urls")),
    path("meals/", include("meals.urls")),
    path("messages/", include("messaging.urls")),
    path("notifications/", include("notifications.urls")),
    path("api/", include("config.api_urls")),
]

handler403 = "core.views.error_403"
handler404 = "core.views.error_404"
