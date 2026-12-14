"""Generate clearly marked synthetic rows for testing the ML pipeline only."""
from pathlib import Path
import csv, random

FEATURES = ["irradiance_w_m2", "temperature_c", "humidity_pct", "pv_voltage_v", "pv_current_a", "pv_power_w", "sensor_health_pct"]
CLASSES = ["NORMAL", "SOILING_LIKELY", "PARTIAL_SHADING", "OVER_TEMPERATURE", "SENSOR_UNRELIABLE", "ELECTRICAL_OUTPUT_LOW"]


def make_row(label, rng):
    irradiance = rng.uniform(450, 1000)
    temperature = rng.uniform(25, 45)
    humidity = rng.uniform(25, 85)
    voltage_nominal = rng.uniform(27, 33)
    expected_current = (irradiance / 1000.0) * 4.35 * max(0.75, 1.0 - 0.0035 * (temperature - 25))
    health = rng.uniform(92, 100)
    voltage = voltage_nominal
    current = expected_current

    if label == "NORMAL":
        current *= rng.uniform(0.88, 1.08)
    elif label == "SOILING_LIKELY":
        # Simulation assumption: dust reduces output current moderately while voltage remains near baseline.
        current *= rng.uniform(0.58, 0.73)
    elif label == "PARTIAL_SHADING":
        # Simulation assumption: the project's partial-shading profile causes a stronger current loss.
        current *= rng.uniform(0.38, 0.53)
    elif label == "OVER_TEMPERATURE":
        temperature = rng.uniform(66, 84)
        voltage *= rng.uniform(0.78, 0.93)
        current *= rng.uniform(0.82, 1.00)
    elif label == "SENSOR_UNRELIABLE":
        health = rng.uniform(18, 55)
        irradiance = rng.uniform(0, 1000)
        temperature = rng.uniform(10, 90)
        voltage = rng.uniform(0, 40)
        current = rng.uniform(0, 8)
    elif label == "ELECTRICAL_OUTPUT_LOW":
        irradiance = rng.uniform(500, 1000)
        temperature = rng.uniform(25, 50)
        voltage = rng.uniform(1.0, 7.5)
        current = rng.uniform(0.02, 0.22)
    power = voltage * current
    return {
        "irradiance_w_m2": round(irradiance, 2),
        "temperature_c": round(temperature, 2),
        "humidity_pct": round(humidity, 2),
        "pv_voltage_v": round(voltage, 3),
        "pv_current_a": round(current, 3),
        "pv_power_w": round(power, 3),
        "sensor_health_pct": round(health, 2),
        "fault_label": label,
        "data_source": "SYNTHETIC_DEMO_ONLY",
    }


def main():
    out = Path(__file__).resolve().parents[1] / "data" / "solar_pv_synthetic_demo.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261214)
    rows = [make_row(label, rng) for label in CLASSES for _ in range(150)]
    rng.shuffle(rows)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Generated {len(rows)} synthetic demo rows: {out}")
    print("Synthetic data is only for verifying the training/integration pipeline. Do not claim it is measured field data.")

if __name__ == "__main__":
    main()
