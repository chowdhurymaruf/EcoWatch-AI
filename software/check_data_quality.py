import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "ecowatch.db"

connection = sqlite3.connect(
    DB_PATH.resolve().as_uri() + "?mode=ro",
    uri=True
)

print("\n========== ECOWATCH DATA QUALITY ==========\n")

# 1. Overall statistics

query = """
SELECT
    COUNT(*) AS total_records,

    MIN(temperature_c) AS min_temp,
    MAX(temperature_c) AS max_temp,

    MIN(humidity_pct) AS min_humidity,
    MAX(humidity_pct) AS max_humidity,

    MIN(gas_raw) AS min_gas,
    MAX(gas_raw) AS max_gas,

    MIN(noise_index) AS min_noise,
    MAX(noise_index) AS max_noise,

    SUM(CASE WHEN temperature_c = 0 THEN 1 ELSE 0 END)
        AS zero_temperature,

    SUM(CASE WHEN humidity_pct = 0 THEN 1 ELSE 0 END)
        AS zero_humidity,

    SUM(CASE WHEN gas_raw = 0 THEN 1 ELSE 0 END)
        AS zero_gas,

    SUM(CASE WHEN noise_index = 0 THEN 1 ELSE 0 END)
        AS zero_noise,

    SUM(CASE WHEN dht_valid = 0 THEN 1 ELSE 0 END)
        AS invalid_dht

FROM readings
"""

stats = pd.read_sql_query(query, connection)

print("1. OVERALL STATISTICS")
print(stats.to_string(index=False))


# 2. Investigate unusual readings

query = """
SELECT
    id,
    received_at,
    temperature_c,
    humidity_pct,
    gas_raw,
    noise_index,
    dht_valid,
    status

FROM readings

WHERE
    temperature_c = 0
    OR humidity_pct = 0
    OR gas_raw = 0
    OR noise_index = 0
    OR gas_raw > 1000
    OR noise_index > 100
    OR dht_valid = 0

ORDER BY id DESC

LIMIT 30
"""

unusual = pd.read_sql_query(query, connection)

print("\n2. UNUSUAL READINGS")
print(unusual.to_string(index=False))


# 3. Investigate missing-data intervals

query = """
SELECT id, received_at
FROM readings
ORDER BY id
"""

df = pd.read_sql_query(query, connection)

df["time"] = pd.to_datetime(
    df["received_at"],
    utc=True,
    errors="coerce"
)

df = df.dropna(subset=["time"])

df["gap_seconds"] = (
    df["time"].diff().dt.total_seconds()
)

print("\n3. LARGEST DATA GAPS")

print(
    df.nlargest(10, "gap_seconds")[
        ["id", "received_at", "gap_seconds"]
    ].to_string(index=False)
)

print("\nInspection complete!")

connection.close()