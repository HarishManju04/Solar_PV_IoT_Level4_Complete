# PV_NODE_03 - Raspberry Pi Pico W / MicroPython

Fault scenario: partial shading with reduced simulated electrical output.

## Files
- `main.py`: sensor acquisition, local diagnosis, outputs and Wi-Fi connection.
- `config.py`: node identity and node-specific test profile.
- `ssd1306.py`: small SSD1306 I2C driver.
- `diagram.json`: Wokwi circuit using Raspberry Pi Pico W.

## Wokwi
Create a new Raspberry Pi Pico W MicroPython project, then replace/add these four files. Start the simulation and open the MicroPython terminal.

## Pin mapping
| Function | Pico W GPIO |
|---|---:|
| DHT22 data | GP4 |
| LDR analog output | GP26 / ADC0 |
| Voltage potentiometer | GP27 / ADC1 |
| Current potentiometer | GP28 / ADC2 |
| OLED SDA / SCL | GP0 / GP1 |
| Servo signal | GP18 |
| Green / yellow / red LEDs | GP14 / GP15 / GP16 |
| Buzzer | GP19 |

## Important ADC limitation
RP2040 Pico W exposes three external ADC input pins (GP26-GP28). This circuit uses them for LDR, simulated voltage and simulated current. Soiling and shading are node-specific software test values in `config.py`; sensor health is calculated from sensor-read validity. To make soiling and shading independently adjustable hardware inputs later, add an external multi-channel ADC or analog multiplexer.

## Cloud status
Wi-Fi connects to `Wokwi-GUEST`. Cloud posting is disabled until `CLOUD_API_URL` and `DEVICE_TOKEN` are configured and the Django endpoint is implemented. The firmware prints `PVJSON:` messages to the serial terminal.

## Notes
This is a simulation. Potentiometers represent simulated electrical values, the LDR is an irradiance proxy, and the servo is a virtual cleaning brush. The threshold rules are demonstrator settings, not field-validated protection thresholds.

## Cloud API settings

The per-node `DEVICE_TOKEN` is prefilled to match `backend/.env`. `CLOUD_API_URL` is intentionally blank until the Django backend is deployed to a public HTTPS address. After deployment, set it to `https://YOUR-HOST/api/v1/telemetry/` in each node's `config.py`. Do not set it to `127.0.0.1`; Wokwi cannot use your PC's localhost address.
