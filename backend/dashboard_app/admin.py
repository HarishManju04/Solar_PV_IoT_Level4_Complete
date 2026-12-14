from django.contrib import admin
from .models import Device, TelemetryRecord, FaultEvent
admin.site.register(Device)
admin.site.register(TelemetryRecord)
admin.site.register(FaultEvent)
