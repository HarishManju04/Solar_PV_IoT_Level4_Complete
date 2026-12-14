# Node-specific configuration for PV_NODE_01
DEVICE_ID = "PV_NODE_01"

# Pico W Wi-Fi. Wokwi uses the open access point below.
WIFI_SSID = "Wokwi-GUEST"
WIFI_PASSWORD = ""

# Keep empty until the Django cloud API is deployed.
# Example later: "https://YOUR-DOMAIN/api/v1/telemetry"
CLOUD_API_URL = ""  # Set after deploying Django to a public HTTPS URL.
DEVICE_TOKEN = "i6p9UaKI2enHnYq4wCcxO1dx7jbveOwEEkcvDxLTnxk"

# Simulation profile: Reference node: normal operating condition.
SIMULATED_SOILING_PERCENT = 10
SIMULATED_SHADING_PERCENT = 5
PANEL_RATED_POWER_W = 150.0
SAMPLE_INTERVAL_SECONDS = 3
ENABLE_AUTO_CLEANING = True
