import hmac
import json
from datetime import timedelta
from django.conf import settings
from django.db import DatabaseError, connection, transaction
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from .models import Device, TelemetryRecord, FaultEvent
from .ml_service import get_model_status, predict_from_telemetry

EXPECTED_NODES = {
    "PV_NODE_01": "Normal reference panel",
    "PV_NODE_02": "High-soiling scenario",
    "PV_NODE_03": "Partial-shading scenario",
}


def dashboard_home(request):
    return render(request, "dashboard_app/index.html")


@require_GET
def health(request):
    """Check both Django and the configured database; do not report false cloud health."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return JsonResponse({
            "status": "ok",
            "service": "solar-pv-iot-level4-api",
            "database": "connected",
            "database_vendor": connection.vendor,
            "time": timezone.now().isoformat(),
        })
    except DatabaseError as exc:
        return JsonResponse({
            "status": "degraded",
            "service": "solar-pv-iot-level4-api",
            "database": "disconnected",
            "database_error_type": type(exc).__name__,
            "time": timezone.now().isoformat(),
        }, status=503)


@require_GET
def ml_status(request):
    return JsonResponse(get_model_status())


def _authorized(request, device_id):
    if not settings.REQUIRE_DEVICE_TOKEN:
        return True
    expected = settings.DEVICE_TOKENS.get(device_id, "")
    supplied = request.headers.get("Authorization", "").strip()
    if supplied.lower().startswith("bearer "):
        supplied = supplied[7:].strip()
    return bool(expected and supplied and hmac.compare_digest(supplied, expected))


@csrf_exempt
@require_POST
def receive_telemetry(request):
    if len(request.body) > 64 * 1024:
        return HttpResponseBadRequest("Payload too large")
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return HttpResponseBadRequest("Request body must be valid JSON")
    if not isinstance(payload, dict):
        return HttpResponseBadRequest("JSON root must be an object")

    device_id = str(payload.get("device_id", "")).strip()
    if device_id not in EXPECTED_NODES:
        return JsonResponse({"error": "Unknown device_id"}, status=400)
    if not _authorized(request, device_id):
        return HttpResponseForbidden("Invalid or missing device token")

    raw_issues = payload.get("local_issues", [])
    if not isinstance(raw_issues, list):
        raw_issues = []
    issue_sources = {}
    for item in raw_issues:
        code = str(item).strip().upper()[:80]
        if code:
            issue_sources.setdefault(code, set()).add("edge_rule")

    # The Random Forest runs on the Django/Python server, never on the MicroPython Pico W.
    ml_prediction = predict_from_telemetry(payload)
    if ml_prediction.get("status") == "ok":
        predicted_label = str(ml_prediction.get("fault_label", "")).upper()
        if predicted_label and predicted_label != "NORMAL":
            issue_sources.setdefault(predicted_label, set()).add("random_forest")
    payload["ml_prediction"] = ml_prediction

    issue_codes = sorted(issue_sources)
    now = timezone.now()
    severity = str(payload.get("severity", "warning"))[:20]
    if any(c in issue_codes for c in ("OVER_TEMPERATURE", "SENSOR_UNRELIABLE", "ELECTRICAL_OUTPUT_LOW")):
        severity = "critical"
    sequence = payload.get("sequence") if isinstance(payload.get("sequence"), int) and not isinstance(payload.get("sequence"), bool) else None

    with transaction.atomic():
        device, _ = Device.objects.update_or_create(
            device_id=device_id,
            defaults={"name": EXPECTED_NODES[device_id], "last_seen": now, "is_active": True},
        )
        record = TelemetryRecord.objects.create(device=device, sequence=sequence, payload=payload)

        # Update an active fault in place; create a new event only after a fault was resolved.
        for code in issue_codes:
            event = FaultEvent.objects.select_for_update().filter(device=device, fault_code=code, is_active=True).first()
            details = {
                "sources": sorted(issue_sources.get(code, [])),
                "local_diagnosis": payload.get("local_diagnosis"),
                "ml_prediction": ml_prediction if "random_forest" in issue_sources.get(code, set()) else None,
                "sequence": sequence,
                "last_seen_at": now.isoformat(),
            }
            if event:
                old_details = event.details if isinstance(event.details, dict) else {}
                details["occurrences"] = int(old_details.get("occurrences", 1)) + 1
                event.severity = severity
                event.details = details
                event.save(update_fields=["severity", "details"])
            else:
                details["occurrences"] = 1
                FaultEvent.objects.create(
                    device=device, fault_code=code, severity=severity,
                    details=details, is_active=True,
                )

        # Close any active event that this latest reading no longer reports.
        active_events = FaultEvent.objects.select_for_update().filter(device=device, is_active=True)
        if issue_codes:
            active_events = active_events.exclude(fault_code__in=issue_codes)
        for event in active_events:
            details = event.details if isinstance(event.details, dict) else {}
            details["resolved_at"] = now.isoformat()
            event.details = details
            event.is_active = False
            event.save(update_fields=["details", "is_active"])

    return JsonResponse({
        "accepted": True,
        "device_id": device_id,
        "record_id": record.id,
        "active_faults": issue_codes,
        "ml_prediction": ml_prediction,
        "received_at": record.received_at.isoformat(),
    })


@require_GET
def devices(request):
    now = timezone.now()
    records = []
    for device_id, label in EXPECTED_NODES.items():
        device = Device.objects.filter(device_id=device_id).first()
        latest = device.telemetry.first() if device else None
        last_seen = device.last_seen if device else None
        records.append({
            "device_id": device_id,
            "name": device.name if device else label,
            "is_online": bool(last_seen and now - last_seen <= timedelta(seconds=30)),
            "last_seen": last_seen.isoformat() if last_seen else None,
            "latest_payload": latest.payload if latest else {},
        })
    return JsonResponse({"devices": records})


@require_GET
def latest_telemetry(request):
    device_id = request.GET.get("device_id", "").strip()
    qs = TelemetryRecord.objects.select_related("device")
    if device_id:
        qs = qs.filter(device__device_id=device_id)
    record = qs.first()
    if not record:
        return JsonResponse({"record": None, "message": "No telemetry received yet"})
    return JsonResponse({"record": {
        "device_id": record.device.device_id,
        "received_at": record.received_at.isoformat(),
        "payload": record.payload,
    }})


@require_GET
def fleet_summary(request):
    now = timezone.now()
    items = []
    for device_id in EXPECTED_NODES:
        device = Device.objects.filter(device_id=device_id).first()
        latest = device.telemetry.first() if device else None
        online = bool(device and device.last_seen and now - device.last_seen <= timedelta(seconds=30))
        items.append({"device_id": device_id, "online": online, "latest_payload": latest.payload if latest else {}})
    return JsonResponse({
        "node_count": len(items),
        "online_count": sum(1 for item in items if item["online"]),
        "nodes": items,
    })


@require_GET
def fault_events(request):
    try:
        limit = min(max(int(request.GET.get("limit", "50")), 1), 200)
    except ValueError:
        return HttpResponseBadRequest("limit must be an integer")
    data = [{
        "device_id": event.device.device_id,
        "fault_code": event.fault_code,
        "severity": event.severity,
        "detected_at": event.detected_at.isoformat(),
        "details": event.details,
        "is_active": event.is_active,
    } for event in FaultEvent.objects.select_related("device")[:limit]]
    return JsonResponse({"faults": data})
