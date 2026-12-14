from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("admin-api/", include("adminpanel.urls")),
    path("accounts/", include("accounts.urls")),
    path("payments/", include("api.urls")),
]
