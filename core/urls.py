"""Root routing."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.auth_app.api.urls")),
    path("api/", include("apps.quiz_app.api.urls")),
]
