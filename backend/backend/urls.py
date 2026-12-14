from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("admin-api/", include("adminpanel.urls")),
    path("accounts/", include("accounts.urls")),
    path("payments/", include("api.urls")),
    path("content/", include("content.urls")),
]

# Dev only: with DEBUG off the reverse proxy has to serve MEDIA_ROOT.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
