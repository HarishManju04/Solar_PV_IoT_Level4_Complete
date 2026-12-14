"""Export telemetry from the configured database as rule-pseudo-labelled CSV.

By default this uses payload.local_diagnosis as fault_label. These are labels
created by the existing rule-based firmware, not independent ground truth.
"""
from pathlib import Path
import argparse, csv, os, sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "solar_pv_site.settings")
import django
django.setup()
from dashboard_app.models import TelemetryRecord

FEATURES = ["irradiance_w_m2", "temperature_c", "humidity_pct", "pv_voltage_v", "pv_current_a", "pv_power_w", "sensor_health_pct"]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(BACKEND_DIR / "data" / "collected_rule_pseudolabels.csv"))
    parser.add_argument("--limit", type=int, default=100000)
    args = parser.parse_args()
    records = TelemetryRecord.objects.select_related("device").order_by("received_at")[:max(1, args.limit)]
    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FEATURES + ["fault_label", "data_source", "device_id", "received_at"])
        writer.writeheader()
        for rec in records:
            payload = rec.payload if isinstance(rec.payload, dict) else {}
            label = str(payload.get("local_diagnosis", "")).strip().upper()
            if not label:
                continue
            row = {name: payload.get(name) for name in FEATURES}
            row.update({"fault_label": label, "data_source": "RULE_BASED_PSEUDO_LABEL", "device_id": rec.device.device_id, "received_at": rec.received_at.isoformat()})
            writer.writerow(row)
            count += 1
    print(f"Exported {count} rows to {out}")
    print("WARNING: local_diagnosis is a rule-generated pseudo-label. Use independently verified labels for final research evaluation.")

if __name__ == "__main__":
    main()
