"""Solar PV IoT node - Raspberry Pi Pico W / MicroPython.

This is the local node firmware for the first Wokwi stage.
- Reads local sensor inputs.
- Performs local reliability checks and rule-based diagnosis.
- Controls local LEDs, buzzer, OLED, and a simulated cleaning servo.
- Connects to Wokwi-GUEST Wi-Fi on Pico W.
- Prints JSON telemetry to the serial terminal.

Cloud POST is intentionally disabled until the Django API URL and token are configured.
"""

import time
import ujson
import network
import dht
from machine import Pin, ADC, PWM, I2C
from config import (
    DEVICE_ID, SIMULATED_SOILING_PERCENT, SIMULATED_SHADING_PERCENT,
    PANEL_RATED_POWER_W, WIFI_SSID, WIFI_PASSWORD,
    CLOUD_API_URL, DEVICE_TOKEN, SAMPLE_INTERVAL_SECONDS,
    ENABLE_AUTO_CLEANING,
)

try:
    from ssd1306 import SSD1306_I2C
except Exception as exc:
    SSD1306_I2C = None
    print("OLED driver unavailable:", exc)

# ----------------------------- GPIO mapping -----------------------------
# Raspberry Pi Pico W has only three external ADC inputs: GP26, GP27, GP28.
# The LDR and two electrical simulation potentiometers use those inputs.
# Soiling and shading are node-profile simulation values in config.py.
# Sensor health is calculated from sensor read validity by this firmware.
ldr_adc = ADC(Pin(26))             # LDR AO -> GP26 / ADC0
voltage_adc = ADC(Pin(27))         # Voltage simulation pot -> GP27 / ADC1
current_adc = ADC(Pin(28))         # Current simulation pot -> GP28 / ADC2

temp_sensor = dht.DHT22(Pin(4))    # DHT22 SDA/DATA -> GP4

green_led = Pin(14, Pin.OUT)
yellow_led = Pin(15, Pin.OUT)
red_led = Pin(16, Pin.OUT)

servo = PWM(Pin(18))
servo.freq(50)
buzzer = PWM(Pin(19))
buzzer.duty_u16(0)

# SSD1306 OLED: SDA -> GP0, SCL -> GP1
try:
    i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=400000)
    oled = SSD1306_I2C(128, 64, i2c) if SSD1306_I2C else None
except Exception as exc:
    oled = None
    print("OLED not detected:", exc)

sequence_number = 0
boot_tick = time.ticks_ms()
offline_buffer = []
MAX_BUFFERED_MESSAGES = 40


def clamp(value, low, high):
    return max(low, min(high, value))


def set_servo_angle(angle):
    """Set a 0-180 degree servo angle using 50 Hz PWM."""
    angle = clamp(angle, 0, 180)
    pulse_us = 500 + (angle / 180.0) * 2000
    duty = int((pulse_us / 20000.0) * 65535)
    servo.duty_u16(duty)


def connect_wifi(timeout_seconds=12):
    """Connect to Wokwi-GUEST (or configured Wi-Fi) without blocking forever."""
    try:
        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
        if not wlan.isconnected():
            print("Connecting to Wi-Fi:", WIFI_SSID)
            wlan.connect(WIFI_SSID, WIFI_PASSWORD)
            start = time.ticks_ms()
            while not wlan.isconnected():
                if time.ticks_diff(time.ticks_ms(), start) > timeout_seconds * 1000:
                    print("Wi-Fi connection timeout; local diagnosis will continue.")
                    return None
                time.sleep(0.25)
        print("Wi-Fi connected. IP:", wlan.ifconfig()[0])
        return wlan
    except Exception as exc:
        print("Wi-Fi unavailable; local diagnosis will continue:", exc)
        return None


def read_sensors():
    """Read inputs. LDR output voltage falls as simulated light increases."""
    valid = True
    try:
        raw_ldr = ldr_adc.read_u16()
        raw_voltage = voltage_adc.read_u16()
        raw_current = current_adc.read_u16()

        # This is an uncalibrated simulator proxy, not a calibrated pyranometer.
        irradiance = int((65535 - raw_ldr) * 1000 / 65535)
        pv_voltage = round(raw_voltage * 40.0 / 65535, 2)  # simulated 0-40 V
        pv_current = round(raw_current * 10.0 / 65535, 2)  # simulated clean-condition 0-10 A
        # Apply the configured environmental loss profile to this simulated current.
        # This makes the soiling/shading Wokwi scenarios visibly affect estimated output.
        loss_factor = (1.0 - 0.45 * SIMULATED_SOILING_PERCENT / 100.0) * (1.0 - 0.80 * SIMULATED_SHADING_PERCENT / 100.0)
        pv_current = round(pv_current * max(0.05, loss_factor), 2)

        temp_sensor.measure()
        temperature = round(temp_sensor.temperature(), 1)
        humidity = round(temp_sensor.humidity(), 1)
    except Exception as exc:
        valid = False
        print("Sensor read error:", exc)
        # Safe fallbacks allow the device to keep reporting a sensor fault.
        raw_ldr = raw_voltage = raw_current = 0
        irradiance = 0
        pv_voltage = 0.0
        pv_current = 0.0
        temperature = None
        humidity = None

    sensor_health = 100 if valid else 35
    pv_power = round(pv_voltage * pv_current, 2)

    return {
        "irradiance_w_m2": irradiance,
        "temperature_c": temperature,
        "humidity_pct": humidity,
        "pv_voltage_v": pv_voltage,
        "pv_current_a": pv_current,
        "pv_power_w": pv_power,
        "soiling_pct": SIMULATED_SOILING_PERCENT,
        "shading_pct": SIMULATED_SHADING_PERCENT,
        "sensor_health_pct": sensor_health,
        "raw_adc": {
            "ldr": raw_ldr,
            "voltage": raw_voltage,
            "current": raw_current,
        },
        "sensor_read_ok": valid,
    }


def diagnose(data):
    """Reliability-aware local rule-based diagnosis; thresholds are demo values."""
    temperature = data["temperature_c"]
    irradiance = data["irradiance_w_m2"]
    measured_power = data["pv_power_w"]
    health = data["sensor_health_pct"]

    temp_factor = 1.0
    if temperature is not None:
        temp_factor = max(0.70, 1.0 - 0.004 * (temperature - 25.0))
    clean_baseline = PANEL_RATED_POWER_W * (irradiance / 1000.0) * temp_factor

    power_ratio = (measured_power / clean_baseline) if clean_baseline > 1 else 1.0
    power_deviation_pct = round((1.0 - power_ratio) * 100.0, 1)

    issues = []
    if health < 60:
        issues.append("SENSOR_UNRELIABLE")
    if temperature is not None and temperature > 65:
        issues.append("OVER_TEMPERATURE")
    if data["shading_pct"] >= 45 and power_ratio < 0.90:
        issues.append("PARTIAL_SHADING")
    if data["soiling_pct"] >= 60 and power_ratio < 0.85:
        issues.append("SOILING_LIKELY")
    if irradiance > 300 and (data["pv_voltage_v"] < 8 or data["pv_current_a"] < 0.25):
        issues.append("ELECTRICAL_OUTPUT_LOW")

    if not issues:
        diagnosis = "NORMAL"
        severity = "normal"
    elif "SENSOR_UNRELIABLE" in issues:
        diagnosis = "SENSOR_UNRELIABLE"
        severity = "critical"
    elif "OVER_TEMPERATURE" in issues or "ELECTRICAL_OUTPUT_LOW" in issues:
        diagnosis = issues[0]
        severity = "critical"
    else:
        diagnosis = issues[0]
        severity = "warning"

    # Transparent rule-based confidence indicator, not an ML probability.
    confidence = 95 if diagnosis == "NORMAL" else (85 if health >= 80 else 45)
    cleaning_allowed = (
        data["soiling_pct"] >= 60
        and data["shading_pct"] < 45
        and (temperature is None or temperature < 55)
        and health >= 80
        and "ELECTRICAL_OUTPUT_LOW" not in issues
    )

    return {
        "local_diagnosis": diagnosis,
        "local_issues": issues,
        "severity": severity,
        "confidence_pct": confidence,
        "clean_baseline_power_w": round(clean_baseline, 2),
        "power_deviation_pct": power_deviation_pct,
        "cleaning_allowed": cleaning_allowed,
    }


def update_indicators(severity):
    green_led.value(1 if severity == "normal" else 0)
    yellow_led.value(1 if severity == "warning" else 0)
    red_led.value(1 if severity == "critical" else 0)
    if severity == "critical":
        buzzer.freq(1200)
        buzzer.duty_u16(18000)
    else:
        buzzer.duty_u16(0)


def update_oled(data, result):
    if oled is None:
        return
    oled.fill(0)
    oled.text(DEVICE_ID[:16], 0, 0)
    oled.text("G:{:4d}W/m2".format(data["irradiance_w_m2"]), 0, 12)
    temp = data["temperature_c"]
    oled.text("T:{}C V:{}V".format("--" if temp is None else temp, data["pv_voltage_v"]), 0, 24)
    oled.text("I:{}A P:{}W".format(data["pv_current_a"], data["pv_power_w"]), 0, 36)
    oled.text(result["local_diagnosis"][:21], 0, 50)
    oled.show()


def make_payload(data, result):
    global sequence_number
    sequence_number += 1
    payload = {
        "device_id": DEVICE_ID,
        "sequence": sequence_number,
        "uptime_ms": time.ticks_diff(time.ticks_ms(), boot_tick),
    }
    payload.update(data)
    payload.update(result)
    return payload


def send_to_cloud(payload, wlan):
    """Optional cloud hook. Enable only after the Django API is deployed."""
    if not CLOUD_API_URL:
        return False
    if wlan is None or not wlan.isconnected():
        return False
    try:
        import urequests
        headers = {"Content-Type": "application/json"}
        if DEVICE_TOKEN:
            headers["Authorization"] = "Bearer " + DEVICE_TOKEN
        response = urequests.post(CLOUD_API_URL, data=ujson.dumps(payload), headers=headers)
        status = response.status_code
        response.close()
        print("Cloud POST status:", status)
        return 200 <= status < 300
    except Exception as exc:
        print("Cloud POST failed:", exc)
        return False


def flush_offline_buffer(wlan):
    """Send buffered readings oldest-first when Wi-Fi/cloud are available."""
    if not CLOUD_API_URL or wlan is None or not wlan.isconnected():
        return
    while offline_buffer:
        if send_to_cloud(offline_buffer[0], wlan):
            offline_buffer.pop(0)
        else:
            break


def maybe_clean(result):
    if not ENABLE_AUTO_CLEANING or not result["cleaning_allowed"]:
        set_servo_angle(90)
        return
    print("Cleaning allowed by local safety checks; sweeping simulated brush.")
    set_servo_angle(35)
    time.sleep(0.5)
    set_servo_angle(145)
    time.sleep(0.5)
    set_servo_angle(90)


def main():
    print("\nSolar PV IoT node starting:", DEVICE_ID)
    print("Controller: Raspberry Pi Pico W / MicroPython")
    print("Local sensor fusion and diagnosis enabled.")
    wlan = connect_wifi()
    set_servo_angle(90)

    while True:
        data = read_sensors()
        result = diagnose(data)
        payload = make_payload(data, result)

        update_indicators(result["severity"])
        update_oled(data, result)
        maybe_clean(result)

        print("PVJSON:" + ujson.dumps(payload))

        # Reconnect periodically and queue only when cloud posting is configured.
        if CLOUD_API_URL:
            if wlan is None or not wlan.isconnected():
                wlan = connect_wifi(timeout_seconds=5)
            offline_buffer.append(payload)
            if len(offline_buffer) > MAX_BUFFERED_MESSAGES:
                offline_buffer.pop(0)
            flush_offline_buffer(wlan)

        print("Diagnosis:", result["local_diagnosis"], "| Health:", data["sensor_health_pct"], "%")
        time.sleep(SAMPLE_INTERVAL_SECONDS)


main()
