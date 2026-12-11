import json
import os
import sqlite3
from pathlib import Path
from datetime import datetime

import paho.mqtt.client as mqtt

# ==========================================
# ECOWATCH AI - MQTT RECEIVER CONFIGURATION
# ==========================================

MQTT_HOST = os.environ.get("MQTT_HOST")
MQTT_PORT = 1883

MQTT_USERNAME = os.environ.get("MQTT_USERNAME")
MQTT_PASSWORD = os.environ.get("MQTT_PASSWORD")

MQTT_TOPIC = "ecowatch/ECOWATCH_01/telemetry"

DB_PATH = Path(__file__).resolve().parent / "ecowatch.db"


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_database():

    with sqlite3.connect(DB_PATH) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS readings (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                received_at TEXT NOT NULL,
                topic TEXT NOT NULL,

                device_id TEXT NOT NULL,
                location_id TEXT,
                session_id TEXT,

                uptime_ms INTEGER,

                temperature_c REAL,
                humidity_pct REAL,

                gas_raw INTEGER,
                noise_index REAL,

                wifi_rssi INTEGER,
                dht_valid INTEGER,

                status TEXT,

                raw_json TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_received_at
            ON readings(received_at)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_session
            ON readings(session_id)
        """)

    print("SQLite database initialized.")
    print("Database location:", DB_PATH)


# ==========================================
# MQTT CONNECTION CALLBACK
# ==========================================


def on_connect(client, userdata, flags, reason_code, properties):

    if not reason_code.is_failure:

        print("\nMQTT CONNECTED SUCCESSFULLY!")

        client.subscribe(MQTT_TOPIC)

        print("Subscribed to:", MQTT_TOPIC)

    else:

        print("MQTT connection failed:", reason_code)



# ==========================================
# RECEIVE AND SAVE SENSOR DATA
# ==========================================

def on_message(client, userdata, msg):

    try:

        # Decode incoming JSON
        payload = json.loads(msg.payload.decode("utf-8"))

        if not isinstance(payload, dict):
            print("Invalid JSON structure. Skipping.")
            return

        # Required fields from ESP32
        required_fields = [
            "device_id",
            "location_id",
            "session_id",
            "uptime_ms",
            "temperature_c",
            "humidity_pct",
            "gas_raw",
            "noise_index"
        ]

        missing = [
            field for field in required_fields
            if field not in payload
        ]

        if missing:
            print("Missing fields:", missing)
            return

        # Laptop reception timestamp
        received_at = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

        # Optional fields
        wifi_rssi = payload.get("wifi_rssi")
        dht_valid = payload.get("dht_valid")

        # Save to SQLite
        with sqlite3.connect(DB_PATH, timeout=10) as conn:

            conn.execute("""
                INSERT INTO readings (

                    received_at,
                    topic,

                    device_id,
                    location_id,
                    session_id,

                    uptime_ms,

                    temperature_c,
                    humidity_pct,

                    gas_raw,
                    noise_index,

                    wifi_rssi,
                    dht_valid,

                    status,
                    raw_json

                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (

                received_at,
                msg.topic,

                str(payload["device_id"]),
                str(payload["location_id"]),
                str(payload["session_id"]),

                int(payload["uptime_ms"]),

                float(payload["temperature_c"]),
                float(payload["humidity_pct"]),

                int(payload["gas_raw"]),
                float(payload["noise_index"]),

                None if wifi_rssi is None else int(wifi_rssi),

                None if dht_valid is None else int(bool(dht_valid)),

                payload.get("status"),

                json.dumps(payload)

            ))

        print("\n========== DATA SAVED ==========")

        print("Received:", received_at)
        print("Device:", payload["device_id"])
        print("Location:", payload["location_id"])
        print("Temperature:", payload["temperature_c"], "C")
        print("Humidity:", payload["humidity_pct"], "%")
        print("Gas raw:", payload["gas_raw"])
        print("Noise index:", payload["noise_index"])

        print("Saved to SQLite successfully!")
        print("================================")

    except (json.JSONDecodeError, UnicodeDecodeError) as error:

        print("Invalid MQTT JSON:", error)

    except (ValueError, TypeError, KeyError) as error:

        print("Invalid sensor data:", error)

    except sqlite3.Error as error:

        print("Database error:", error)


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    if not all((MQTT_HOST, MQTT_USERNAME, MQTT_PASSWORD)):
        raise SystemExit("Set MQTT_HOST, MQTT_USERNAME, and MQTT_PASSWORD before starting the receiver.")

    initialize_database()

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="ECOWATCH_PYTHON_RECEIVER"
    )

    client.username_pw_set(
    MQTT_USERNAME,
    MQTT_PASSWORD
    )

    client.on_connect = on_connect
    client.on_message = on_message

    client.reconnect_delay_set(
        min_delay=1,
        max_delay=30
    )

    print("\nStarting EcoWatch AI MQTT Receiver...")
    print("Broker:", MQTT_HOST)
    print("Port:", MQTT_PORT)
    print("Topic:", MQTT_TOPIC)

    try:

        client.connect(
            MQTT_HOST,
            MQTT_PORT,
            keepalive=60
        )

        client.loop_forever()

    except KeyboardInterrupt:

        print("\nReceiver stopped by user.")

    except OSError as error:

        print("\nCould not connect to MQTT broker:", error)
        print("Check whether Mosquitto is running.")

    finally:

        client.disconnect()


if __name__ == "__main__":

    main()
