from django.db import models

class Device(models.Model):
    device_id = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=120, blank=True)
    location = models.CharField(max_length=160, blank=True)
    firmware_version = models.CharField(max_length=40, blank=True)
    is_active = models.BooleanField(default=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.device_id

class TelemetryRecord(models.Model):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="telemetry")
    sequence = models.PositiveBigIntegerField(null=True, blank=True)
    payload = models.JSONField(default=dict)
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)
    class Meta:
        ordering = ["-received_at"]
        indexes = [models.Index(fields=["device", "-received_at"])]
    def __str__(self):
        return f"{self.device.device_id} @ {self.received_at}"

class FaultEvent(models.Model):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="fault_events")
    fault_code = models.CharField(max_length=80)
    severity = models.CharField(max_length=20, default="warning")
    details = models.JSONField(default=dict, blank=True)
    detected_at = models.DateTimeField(auto_now_add=True, db_index=True)
    is_active = models.BooleanField(default=True)
    class Meta:
        ordering = ["-detected_at"]
    def __str__(self):
        return f"{self.device.device_id}: {self.fault_code}"
