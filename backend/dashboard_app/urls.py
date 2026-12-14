from django.urls import path
from . import views

urlpatterns = [
    path("telemetry/", views.receive_telemetry, name="receive-telemetry"),
    path("devices/", views.devices, name="devices"),
    path("telemetry/latest/", views.latest_telemetry, name="latest-telemetry"),
    path("fleet/summary/", views.fleet_summary, name="fleet-summary"),
    path("faults/", views.fault_events, name="fault-events"),
    path("ml/status/", views.ml_status, name="ml-status"),
]
