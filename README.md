# EcoWatch AI

EcoWatch AI is a university IoT project for monitoring local air and noise conditions. It tracks temperature, humidity, relative gas response and relative noise activity. The project aligns with **UN SDG 3 (Good Health and Well-being)** and **UN SDG 11 (Sustainable Cities and Communities)** through local environmental monitoring.

## Architecture and status

```text
ESP32 + MQ-135 + DHT11 + RBD-2098 microphone
  -> Arduino firmware
  -> Wi-Fi and an MQTT broker
  -> Python MQTT receiver
  -> SQLite (ecowatch.db)
  -> Streamlit dashboard

Planned extension -> Local AI agent using Ollama
```

The integrated ESP32 sketch publishes JSON on `ecowatch/ECOWATCH_01/telemetry` at five-second intervals while connected. The OLED shows sensor values and connectivity. LEDs indicate Wi-Fi disconnected (red), MQTT disconnected (yellow), or both connected (green).

The Python receiver subscribes to the same topic, adds the receiver's local timestamp with UTC offset, and stores parsed fields and the original JSON in SQLite. The Streamlit dashboard reads up to the latest 5,000 rows, refreshes every five seconds, and displays live readings, historical charts and a data table. It filters readings by location and session, displays chart time in `Asia/Dhaka`, and marks the telemetry feed stale after 30 seconds without a recent reading. Ollama integration is planned and has no agent implementation in this checkout.

## Repository layout

| Path | Contents |
| --- | --- |
| [hardware/](hardware/) | ESP32 signal assignments and component notes derived from the integrated sketch |
| [firmware/](firmware/) | Integrated Arduino sketch, MQTT connectivity sketch and Wi-Fi connectivity sketch |
| [software/](software/) | MQTT receiver, Streamlit dashboard, Python dependencies and SQLite inspection scripts |
| [agent/](agent/) | Status of the planned local Ollama component |
| [data/](data/) | Runtime database location, schema overview and local data guidance |
| [docs/](docs/) | Telemetry format and reference inventory |
| [screenshots/](screenshots/) | Location for future project screenshots |

## Setup on Windows

### ESP32 firmware

1. In Arduino IDE, install ESP32 board support and select your board. The integrated sketch uses `WiFi` and `Wire` from the ESP32 Arduino core plus `PubSubClient`, `Adafruit GFX Library`, `Adafruit SSD1306` and `DHT sensor library`. Install the dependencies offered by Arduino Library Manager. See the [signal assignments](hardware/README.md).
2. Start a reachable MQTT broker such as Mosquitto. The sketches and receiver use MQTT on TCP port `1883` with username/password authentication and no TLS. Use a trusted local network. Point the ESP32 and the receiver to the same broker.
3. Open [EcoWatch_MQTT_Integrated.ino](firmware/EcoWatch_MQTT_Integrated/EcoWatch_MQTT_Integrated.ino). In its sketch folder, copy `secrets.example.h` to `secrets.h` and enter the local 2.4 GHz Wi-Fi and broker settings. Repeat for a diagnostic sketch only if you plan to use it. Git ignores each `secrets.h`.
4. Upload the integrated sketch and open the serial monitor at `9600` baud. `sketch_dec10b` checks Wi-Fi connectivity. `EcoWatch_MQTT_Test` publishes a connectivity message on the same topic, which the receiver skips because it lacks sensor fields.

### Python receiver and dashboard

From the repository root in PowerShell, create a virtual environment. The original development environment used Python 3.12.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r software\requirements.txt
```

In PowerShell 7, set the MQTT values in the receiver's terminal and start the receiver. `Read-Host -MaskInput` masks the password as you type.

```powershell
$env:MQTT_HOST = Read-Host 'MQTT broker hostname or IP'
$env:MQTT_USERNAME = Read-Host 'MQTT username'
$env:MQTT_PASSWORD = Read-Host 'MQTT password' -MaskInput
.\.venv\Scripts\python.exe software\ecowatch_receiver.py
```

The receiver creates `software/ecowatch.db` and the `readings` table. Leave the receiver running and start the dashboard in a second terminal from the repository root.

```powershell
.\.venv\Scripts\python.exe -m streamlit run software\app.py
```

Open the local URL printed by Streamlit. The dashboard can also read an existing compatible database placed locally at `software/ecowatch.db`.

### Inspect local data

Run the inspection scripts from `software/`. `inspect_db.py` resolves `ecowatch.db` relative to the current directory. The other two scripts resolve it relative to their script files.

```powershell
Set-Location software
..\.venv\Scripts\python.exe inspect_db.py
..\.venv\Scripts\python.exe check_data_quality.py
..\.venv\Scripts\python.exe inspect_anomalies.py
```

## Measurement and ingestion limits

- `gas_raw` is a raw ADC average from the MQ-135. AQI and gas concentration require calibration and a conversion method.
- `noise_index` is the peak-to-peak ADC range from a microphone sampling window. It represents relative noise activity. The firmware sends the index and does not send audio. Calibrated dBA requires a separate measurement method.
- The firmware publishes `null` temperature and humidity when it flags a DHT11 reading as invalid. The current receiver attempts numeric conversion on both values and skips that message, so the corresponding gas and noise values also stay out of SQLite. See the [telemetry reference](docs/telemetry.md).
