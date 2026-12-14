from django.contrib import admin
from django.urls import path, include
from dashboard_app.views import dashboard_home, health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health, name="health"),
    path("api/v1/", include("dashboard_app.urls")),
    path("", dashboard_home, name="dashboard-home"),
]
