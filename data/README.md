# Data

The receiver creates `software/ecowatch.db` on startup. The dashboard and analysis scripts read from that database. The `readings` table stores a receiver timestamp, MQTT topic, device and session metadata, sensor readings, status and the original JSON. The receiver creates indexes on `received_at` and `session_id`.

SQLite files, SQLite sidecars and generated `quality_report.txt` files stay local. Keep local exports in `data/local/`, which Git ignores. See the [telemetry reference](../docs/telemetry.md) for field semantics.
