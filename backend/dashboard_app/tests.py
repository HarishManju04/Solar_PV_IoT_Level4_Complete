import json
from django.test import TestCase, override_settings
from django.urls import reverse
from .models import Device, TelemetryRecord, FaultEvent

TOKENS = {"PV_NODE_01": "node-1-test-token", "PV_NODE_02": "node-2-test-token", "PV_NODE_03": "node-3-test-token"}

@override_settings(REQUIRE_DEVICE_TOKEN=True, DEVICE_TOKENS=TOKENS)
class TelemetryApiTests(TestCase):
    def setUp(self):
        self.url = "/api/v1/telemetry/"
        self.payload = {
            "device_id": "PV_NODE_02", "sequence": 1,
            "irradiance_w_m2": 850, "temperature_c": 37, "humidity_pct": 45,
            "pv_voltage_v": 30, "pv_current_a": 2.4, "pv_power_w": 72,
            "sensor_health_pct": 98, "local_diagnosis": "SOILING_LIKELY",
            "local_issues": ["SOILING_LIKELY"], "severity": "warning",
        }

    def test_missing_token_is_rejected(self):
        response = self.client.post(self.url, data=json.dumps(self.payload), content_type="application/json")
        self.assertEqual(response.status_code, 403)

    def test_authenticated_telemetry_is_saved_and_fault_is_deduplicated(self):
        headers = {"HTTP_AUTHORIZATION": "Bearer " + TOKENS["PV_NODE_02"]}
        response = self.client.post(self.url, data=json.dumps(self.payload), content_type="application/json", **headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(TelemetryRecord.objects.count(), 1)
        event = FaultEvent.objects.get(device__device_id="PV_NODE_02", fault_code="SOILING_LIKELY", is_active=True)
        self.assertEqual(event.details["occurrences"], 1)

        self.payload["sequence"] = 2
        response = self.client.post(self.url, data=json.dumps(self.payload), content_type="application/json", **headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(FaultEvent.objects.filter(device__device_id="PV_NODE_02", fault_code="SOILING_LIKELY", is_active=True).count(), 1)
        event.refresh_from_db()
        self.assertEqual(event.details["occurrences"], 2)

    def test_fault_is_resolved_when_no_longer_reported(self):
        headers = {"HTTP_AUTHORIZATION": "Bearer " + TOKENS["PV_NODE_02"]}
        self.client.post(self.url, data=json.dumps(self.payload), content_type="application/json", **headers)
        self.payload["local_issues"] = []
        self.payload["local_diagnosis"] = "NORMAL"
        # Move the measured current/power back into the clean reference range so
        # the independent ML prediction also clears the fault.
        self.payload["pv_current_a"] = 3.7
        self.payload["pv_power_w"] = 111
        response = self.client.post(self.url, data=json.dumps(self.payload), content_type="application/json", **headers)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(FaultEvent.objects.get(device__device_id="PV_NODE_02", fault_code="SOILING_LIKELY").is_active)

    def test_health_checks_database(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["database"], "connected")
