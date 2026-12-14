# Generated for the packaged Solar PV IoT project.
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Device",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("device_id", models.CharField(max_length=64, unique=True)),
                ("name", models.CharField(blank=True, max_length=120)),
                ("location", models.CharField(blank=True, max_length=160)),
                ("firmware_version", models.CharField(blank=True, max_length=40)),
                ("is_active", models.BooleanField(default=True)),
                ("last_seen", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name="TelemetryRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sequence", models.PositiveBigIntegerField(blank=True, null=True)),
                ("payload", models.JSONField(default=dict)),
                ("received_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("device", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="telemetry", to="dashboard_app.device")),
            ],
            options={"ordering": ["-received_at"]},
        ),
        migrations.CreateModel(
            name="FaultEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("fault_code", models.CharField(max_length=80)),
                ("severity", models.CharField(default="warning", max_length=20)),
                ("details", models.JSONField(blank=True, default=dict)),
                ("detected_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("is_active", models.BooleanField(default=True)),
                ("device", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="fault_events", to="dashboard_app.device")),
            ],
            options={"ordering": ["-detected_at"]},
        ),
        migrations.AddIndex(
            model_name="telemetryrecord",
            index=models.Index(fields=["device", "-received_at"], name="dashapp_tel_device__6ae2d2_idx"),
        ),
    ]
