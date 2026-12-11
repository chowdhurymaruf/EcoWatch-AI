import sqlite3
import json
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "ecowatch.db"

connection = sqlite3.connect(
    DB_PATH.resolve().as_uri() + "?mode=ro",
    uri=True
)

connection.row_factory = sqlite3.Row

query = """
SELECT
    id,
    received_at,
    temperature_c,
    humidity_pct,
    gas_raw,
    noise_index,
    dht_valid,
    raw_json

FROM readings

WHERE
    temperature_c = 0
    OR humidity_pct = 0
    OR gas_raw > 1000
    OR noise_index > 100
    OR noise_index = 0

ORDER BY id
"""

rows = connection.execute(query).fetchall()

print("\n========== ANOMALY INVESTIGATION ==========")

for row in rows:

    print("\n" + "=" * 55)

    print("ID:", row["id"])
    print("Time:", row["received_at"])

    print("Temperature:", row["temperature_c"])
    print("Humidity:", row["humidity_pct"])
    print("Gas:", row["gas_raw"])
    print("Noise:", row["noise_index"])
    print("DHT Valid:", row["dht_valid"])

    print("\nOriginal MQTT Payload:")

    try:
        payload = json.loads(row["raw_json"])
        print(json.dumps(payload, indent=4))

    except Exception:
        print(row["raw_json"])

connection.close()

print("\nInvestigation complete!")