from django.urls import path

from . import views

app_name = "payments"
urlpatterns = [
    path("", views.InvoiceList.as_view(), name="list"),
    path("add/", views.InvoiceCreate.as_view(), name="add"),
    path("generate/", views.generate, name="generate"),
    path("<int:pk>/", views.invoice_detail, name="detail"),
    path("<int:pk>/edit/", views.InvoiceUpdate.as_view(), name="edit"),
    path("<int:pk>/delete/", views.InvoiceDelete.as_view(), name="delete"),
    path("receipt/<int:pk>/", views.receipt, name="receipt"),
    path("cancel/<int:pk>/", views.cancel, name="cancel"),
]
