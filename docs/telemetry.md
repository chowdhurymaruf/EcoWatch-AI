# Telemetry format and storage

Both MQTT sketches publish to `ecowatch/ECOWATCH_01/telemetry`. The integrated sketch sends the following fields. The connectivity sketch sends only a device ID, a message and a counter.

| Field | Receiver expects field | Meaning |
| --- | --- | --- |
| `device_id` | Yes | Node identifier. The integrated sketch uses `ECOWATCH_01`. |
| `location_id` | Yes | Location label. The integrated sketch uses `HOME`. |
| `session_id` | Yes | Session label. The integrated sketch uses `HOME_TEST_01`. |
| `uptime_ms` | Yes | Milliseconds since the ESP32 started, from `millis()`. |
| `temperature_c` | Yes | DHT11 temperature in degrees Celsius. |
| `humidity_pct` | Yes | DHT11 relative humidity percentage. |
| `gas_raw` | Yes | MQ-135 ADC average. |
| `noise_index` | Yes | Microphone ADC peak-to-peak range. |
| `wifi_rssi` | No | ESP32 Wi-Fi signal strength in dBm. |
| `dht_valid` | No | DHT11 validity flag, stored as 1 or 0 when present. |
| `status` | No | Device status string. Published sensor messages use `ONLINE`. |

The receiver adds `id`, `received_at`, `topic` and `raw_json` in SQLite. The receiver's clock provides `received_at`. The dashboard's telemetry status uses the latest reception timestamp across the loaded rows, independent of the location and session filters.

The firmware accepts DHT11 temperature from 0 to 50 °C and humidity from 20 to 90% after checking for invalid numeric readings. Outside these limits or on a failed read, it sends `dht_valid: false` and sets both measurements to JSON `null`. The receiver currently drops the entire message when those nulls fail numeric conversion.
