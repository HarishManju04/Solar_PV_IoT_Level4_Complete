"""Local three-node simulator. Posts telemetry to Django (which stores it in TiDB if configured)."""
import argparse, csv, json, os, random, time, urllib.request, urllib.error
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
load_dotenv(BACKEND / ".env")
API_URL = os.getenv("SIMULATOR_API_URL", "http://127.0.0.1:8000/api/v1/telemetry/")
INTERVAL_SECONDS = float(os.getenv("SIMULATOR_INTERVAL_SECONDS", "3"))
TOKENS = {}
for item in os.getenv("DEVICE_TOKENS", "").split(","):
    if ":" in item:
        device_id, token = item.split(":", 1)
        TOKENS[device_id.strip()] = token.strip()

FEATURES = ["irradiance_w_m2", "temperature_c", "humidity_pct", "pv_voltage_v", "pv_current_a", "pv_power_w", "sensor_health_pct"]
CSV_FIELDS = FEATURES + ["fault_label", "data_source", "device_id", "timestamp"]
NODES = [
    {"device_id": "PV_NODE_01", "diagnosis": "NORMAL", "soiling_pct": 10, "shading_pct": 5, "issues": [], "severity": "normal", "current_factor": (0.92, 1.06)},
    {"device_id": "PV_NODE_02", "diagnosis": "SOILING_LIKELY", "soiling_pct": 78, "shading_pct": 5, "issues": ["SOILING_LIKELY"], "severity": "warning", "current_factor": (0.60, 0.72)},
    {"device_id": "PV_NODE_03", "diagnosis": "PARTIAL_SHADING", "soiling_pct": 10, "shading_pct": 68, "issues": ["PARTIAL_SHADING"], "severity": "warning", "current_factor": (0.40, 0.52)},
]

def create_reading(node, sequence):
    irradiance = random.uniform(700, 980)
    temperature = random.uniform(31, 43)
    humidity = random.uniform(35, 65)
    voltage = random.uniform(29, 31)
    temp_factor = max(0.78, 1.0 - 0.0035 * (temperature - 25))
    clean_current = (irradiance / 1000.0) * 4.35 * temp_factor
    current = clean_current * random.uniform(*node["current_factor"])
    current = max(0.02, current)
    power = voltage * current
    payload = {
        "device_id": node["device_id"],
        "sequence": sequence,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime_ms": sequence * int(INTERVAL_SECONDS * 1000),
        "irradiance_w_m2": round(irradiance, 2),
        "temperature_c": round(temperature, 2),
        "humidity_pct": round(humidity, 2),
        "pv_voltage_v": round(voltage, 3),
        "pv_current_a": round(current, 3),
        "pv_power_w": round(power, 3),
        "soiling_pct": node["soiling_pct"],
        "shading_pct": node["shading_pct"],
        "sensor_health_pct": round(random.uniform(96, 100), 2),
        "local_diagnosis": node["diagnosis"],
        "local_issues": node["issues"],
        "severity": node["severity"],
        "confidence_pct": 95 if node["diagnosis"] == "NORMAL" else 85,
        "cleaning_allowed": node["diagnosis"] == "SOILING_LIKELY",
    }
    return payload

def post(payload):
    device_id = payload["device_id"]
    body = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if TOKENS.get(device_id):
        headers["Authorization"] = "Bearer " + TOKENS[device_id]
    req = urllib.request.Request(API_URL, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"

def append_csv(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists()
    row = {name: payload.get(name) for name in FEATURES}
    row.update({"fault_label": payload.get("local_diagnosis"), "data_source": "SIMULATOR_PSEUDO_LABEL", "device_id": payload.get("device_id"), "timestamp": payload.get("timestamp")})
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerow(row)

def main():
    global API_URL
    parser = argparse.ArgumentParser()
    parser.add_argument("--record-csv", action="store_true", help="append simulated readings to backend/data/collected_simulator_training_data.csv")
    parser.add_argument("--api-url", default=API_URL)
    args = parser.parse_args()
    API_URL = args.api_url
    missing_tokens = [n["device_id"] for n in NODES if not TOKENS.get(n["device_id"])]
    if missing_tokens:
        raise SystemExit("Missing DEVICE_TOKENS in backend/.env for: " + ", ".join(missing_tokens))
    csv_path = BACKEND / "data" / "collected_simulator_training_data.csv"
    print("Solar PV three-node local simulator")
    print("POST target:", API_URL)
    print("Django database engine:", os.getenv("DB_ENGINE", "not set"))
    print("CSV capture:", str(csv_path) if args.record_csv else "off")
    print("Press Ctrl+C to stop. This simulator generates scenario-labelled synthetic readings, not physical sensor measurements.\n")
    seq = 0
    while True:
        for node in NODES:
            seq += 1
            payload = create_reading(node, seq)
            status, message = post(payload)
            print(node["device_id"], node["diagnosis"], "->", status, message[:180])
            if args.record_csv:
                append_csv(csv_path, payload)
        time.sleep(INTERVAL_SECONDS)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSimulator stopped.")
