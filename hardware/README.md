# Hardware

The [integrated Arduino sketch](../firmware/EcoWatch_MQTT_Integrated/EcoWatch_MQTT_Integrated.ino) defines these ESP32 signal assignments. The table records the firmware configuration. A complete circuit schematic and assembly photos are still needed.

| Component | Signal | ESP32 GPIO |
| --- | --- | --- |
| MQ-135 gas sensor | Analog output | 35 |
| RBD-2098 microphone module | Analog output | 32 |
| DHT11 | Data | 4 |
| SSD1306 OLED (128 × 64, I²C address `0x3C`) | SDA | 21 |
| SSD1306 OLED | SCL | 22 |
| Red LED | Wi-Fi disconnected | 25 |
| Yellow LED | Wi-Fi connected, MQTT disconnected | 27 |
| Green LED | Wi-Fi and MQTT connected | 26 |

The sketch uses 12-bit analog readings. It averages 10 samples for the gas value and computes the difference between the largest and smallest of 500 microphone samples for the noise index.
