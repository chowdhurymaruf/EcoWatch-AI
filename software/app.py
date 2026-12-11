import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from streamlit_autorefresh import st_autorefresh


# =====================================
# 1. PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="EcoWatch AI",
    page_icon="🌍",
    layout="wide"
)

DB_PATH = Path(__file__).resolve().parent / "ecowatch.db"

STALE_AFTER_SECONDS = 30


# =====================================
# 2. DATABASE CONNECTION
# =====================================

@st.cache_data(ttl=5)
def load_data():

    if not DB_PATH.exists():
        return pd.DataFrame()

    db_uri = DB_PATH.resolve().as_uri() + "?mode=ro"

    connection = sqlite3.connect(
        db_uri,
        uri=True
    )

    try:
        query = """
        SELECT
            id,
            received_at,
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
            status

        FROM readings

        ORDER BY id DESC

        LIMIT 5000
        """

        df = pd.read_sql_query(
            query,
            connection
        )

    finally:
        connection.close()

    if not df.empty:

        df["received_at_dt"] = pd.to_datetime(
            df["received_at"],
            errors="coerce",
            utc=True
        )

        df["chart_time"] = (
            df["received_at_dt"]
            .dt.tz_convert("Asia/Dhaka")
        )

        df = df.sort_values("id")

    return df


# =====================================
# 3. AUTOMATIC REFRESH
# =====================================

st_autorefresh(
    interval=5000,
    key="ecowatch_refresh"
)


# =====================================
# 4. LOAD DATABASE
# =====================================

st.title("🌍 EcoWatch AI")

st.caption(
    "Smart Air & Noise Pollution Monitoring System"
)

if not DB_PATH.exists():

    st.error("ecowatch.db was not found!")

    st.stop()


df = load_data()


if df.empty:

    st.warning(
        "No sensor readings found in the database."
    )

    st.stop()


# =====================================
# 5. SIDEBAR FILTERS
# =====================================

st.sidebar.title("⚙️ Dashboard Controls")

st.sidebar.caption("Data source: ecowatch.db")

locations = sorted(
    df["location_id"]
    .dropna()
    .astype(str)
    .unique()
)

selected_location = st.sidebar.selectbox(
    "Select Location",
    ["All Locations"] + locations
)


filtered = df.copy()


if selected_location != "All Locations":

    filtered = filtered[
        filtered["location_id"] == selected_location
    ]


sessions = sorted(
    filtered["session_id"]
    .dropna()
    .astype(str)
    .unique()
)

selected_session = st.sidebar.selectbox(
    "Select Session",
    ["All Sessions"] + sessions
)


if selected_session != "All Sessions":

    filtered = filtered[
        filtered["session_id"] == selected_session
    ]


if filtered.empty:

    st.warning("No readings available for this selection.")

    st.stop()


latest = filtered.iloc[-1]


# =====================================
# 6. DEVICE STATUS
# =====================================

latest_global = df.iloc[-1]

now = pd.Timestamp.now(tz="UTC")

last_seen = latest_global["received_at_dt"]

if pd.notna(last_seen):

    age = (now - last_seen).total_seconds()

else:

    age = None


if age is not None and 0 <= age <= STALE_AFTER_SECONDS:
    telemetry_status = "🟢 Receiving"

elif age is not None and age < 0:
    telemetry_status = "⚠️ Clock Mismatch"

else:
    telemetry_status = "🔴 Stale / No recent data"


# =====================================
# 7. DEVICE INFORMATION
# =====================================

st.subheader("📡 Device Information")

info1, info2, info3, info4 = st.columns(4)

info1.metric(
    "Device ID",
    latest["device_id"]
)

info2.metric(
    "Location",
    latest["location_id"]
)

info3.metric(
    "Session",
    latest["session_id"]
)

info4.metric(
    "Telemetry Feed",
    telemetry_status
)

st.caption(
    f"Last database reading: {latest_global['received_at']}"
)


# =====================================
# 8. SENSOR CARDS
# =====================================

st.divider()

st.subheader("🌡️ Live Environmental Readings")

c1, c2, c3, c4 = st.columns(4)


def display_value(value, decimals=1):

    if pd.isna(value):
        return "N/A"

    return f"{value:.{decimals}f}"


c1.metric(
    "Temperature",
    display_value(latest["temperature_c"]) + " °C"
)

c2.metric(
    "Humidity",
    display_value(latest["humidity_pct"]) + " %"
)

c3.metric(
    "Gas Response",
    display_value(latest["gas_raw"], 0)
)

c4.metric(
    "Noise Index",
    display_value(latest["noise_index"])
)


# =====================================
# 9. ADDITIONAL SENSOR INFORMATION
# =====================================

st.subheader("📶 Additional Device Metrics")

m1, m2, m3 = st.columns(3)

m1.metric(
    "Wi-Fi Signal",
    display_value(latest["wifi_rssi"], 0) + " dBm"
)

m2.metric(
    "ESP32 Uptime",
    display_value(latest["uptime_ms"] / 1000, 1) + " seconds"
)

m3.metric(
    "DHT Sensor",
    "Valid" if latest["dht_valid"] == 1 else "Invalid"
)


# =====================================
# 10. HISTORICAL GRAPHS
# =====================================

st.divider()

st.header("📊 Historical Sensor Analysis")

left, right = st.columns(2)


with left:

    st.subheader("Temperature History")

    fig_temp = px.line(
        filtered,
        x="chart_time",
        y="temperature_c",
        title="Temperature Over Time",
        markers=True
    )

    st.plotly_chart(
        fig_temp,
        use_container_width=True
    )


with right:

    st.subheader("Humidity History")

    fig_humidity = px.line(
        filtered,
        x="chart_time",
        y="humidity_pct",
        title="Humidity Over Time",
        markers=True
    )

    st.plotly_chart(
        fig_humidity,
        use_container_width=True
    )


left2, right2 = st.columns(2)


with left2:

    st.subheader("MQ-135 Gas Response")

    fig_gas = px.line(
        filtered,
        x="chart_time",
        y="gas_raw",
        title="Raw Gas Sensor Response",
        markers=True
    )

    st.plotly_chart(
        fig_gas,
        use_container_width=True
    )


with right2:

    st.subheader("Noise Activity")

    fig_noise = px.line(
        filtered,
        x="chart_time",
        y="noise_index",
        title="Relative Noise Activity",
        markers=True
    )

    st.plotly_chart(
        fig_noise,
        use_container_width=True
    )


# =====================================
# 11. RAW SENSOR DATA
# =====================================

st.divider()

with st.expander("🔍 View Raw Database Readings"):

    display_columns = [
        "id",
        "received_at",
        "location_id",
        "session_id",
        "temperature_c",
        "humidity_pct",
        "gas_raw",
        "noise_index",
        "wifi_rssi",
        "status"
    ]

    st.dataframe(
        filtered[display_columns].sort_values(
            "id",
            ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )


# =====================================
# 12. FOOTER
# =====================================

st.divider()

st.caption(
    "EcoWatch AI | MAES Project | Local Environmental Monitoring"
)

st.caption(
    "Note: MQ-135 readings are relative gas-response values. "
    "Noise readings are relative activity indices, not calibrated dBA."
)