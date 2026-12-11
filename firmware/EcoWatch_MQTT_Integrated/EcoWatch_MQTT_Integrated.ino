
#include <WiFi.h>
#include "secrets.h"
#include <PubSubClient.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <DHT.h>

// ======================================
// ECOWATCH AI - MQTT INTEGRATED V2.0
// ======================================

// MQTT CONFIGURATION
const int MQTT_PORT = 1883;

const char* MQTT_TOPIC =
  "ecowatch/ECOWATCH_01/telemetry";

// MQTT OBJECTS
WiFiClient espClient;
PubSubClient mqtt(espClient);

// SENSOR PINS
#define MQ135_PIN 35
#define MIC_PIN 32
#define DHT_PIN 4
#define DHT_TYPE DHT11

DHT dht(DHT_PIN, DHT_TYPE);

// OLED
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_ADDRESS 0x3C

Adafruit_SSD1306 display(
  SCREEN_WIDTH,
  SCREEN_HEIGHT,
  &Wire,
  -1
);

bool oledReady = false;

// LED PINS
#define RED_LED 25
#define GREEN_LED 26
#define YELLOW_LED 27

// SENSOR DATA
float temperature = NAN;
float humidity = NAN;

int gasValue = 0;
int micAverage = 0;
int micVariation = 0;

bool dhtValid = false;

// TIMERS
unsigned long lastDHT = 0;
unsigned long lastGas = 0;
unsigned long lastMic = 0;
unsigned long lastDisplay = 0;
unsigned long lastPublish = 0;
unsigned long lastSerial = 0;

unsigned long lastWiFiRetry = 0;
unsigned long lastMQTTRetry = 0;

int messageCount = 0;

// ======================================
// WIFI
// ======================================

void startWiFi() {

  Serial.println("Connecting to WiFi...");

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}

// ======================================
// MQTT CONNECTION
// ======================================

void connectMQTT() {

  if (WiFi.status() != WL_CONNECTED) {
    return;
  }

  Serial.println("Connecting to MQTT...");

  String clientID = "ECOWATCH_01-";
  clientID += WiFi.macAddress();

  if (mqtt.connect(
    clientID.c_str(),
    MQTT_USER,
    MQTT_PASSWORD
  )) {

    Serial.println("MQTT CONNECTED!");

  } else {

    Serial.print("MQTT failed: ");
    Serial.println(mqtt.state());
  }
}

// ======================================
// DHT11 - IMPROVED VALIDATION
// ======================================

void readDHT() {

  float h = dht.readHumidity();
  float t = dht.readTemperature();

  bool valid =
    !isnan(h) &&
    !isnan(t) &&
    h >= 20.0 &&
    h <= 90.0 &&
    t >= 0.0 &&
    t <= 50.0;

  if (valid) {

    humidity = h;
    temperature = t;

    dhtValid = true;

  } else {

    dhtValid = false;

    Serial.println("WARNING: Invalid DHT11 reading!");

    Serial.print("Temperature received: ");
    Serial.println(t);

    Serial.print("Humidity received: ");
    Serial.println(h);
  }
}
// ======================================
// MQ135
// ======================================

void readGas() {

  long total = 0;

  for (int i = 0; i < 10; i++) {

    total += analogRead(MQ135_PIN);
    delay(2);
  }

  gasValue = total / 10;
}

// ======================================
// MICROPHONE
// ======================================

void readMicrophone() {

  int minimum = 4095;
  int maximum = 0;

  long total = 0;

  for (int i = 0; i < 500; i++) {

    int value = analogRead(MIC_PIN);

    if (value < minimum) {
      minimum = value;
    }

    if (value > maximum) {
      maximum = value;
    }

    total += value;

    delayMicroseconds(200);
  }

  micAverage = total / 500;

  micVariation = maximum - minimum;
}

// ======================================
// LED STATUS
// ======================================

void updateLEDs() {

  digitalWrite(RED_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
  digitalWrite(YELLOW_LED, LOW);

  if (WiFi.status() != WL_CONNECTED) {

    digitalWrite(RED_LED, HIGH);

  } else if (!mqtt.connected()) {

    digitalWrite(YELLOW_LED, HIGH);

  } else {

    digitalWrite(GREEN_LED, HIGH);
  }
}

// ======================================
// OLED DISPLAY - IMPROVED LAYOUT
// ======================================

void updateOLED() {

  if (!oledReady) {
    return;
  }

  display.clearDisplay();

  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(1);
  display.setTextWrap(false);

  // =========================
  // YELLOW SECTION (0-15)
  // =========================

  display.setCursor(0, 3);
  display.println("ECOWATCH AI");

  display.drawLine(0, 14, 127, 14, SSD1306_WHITE);


  // =========================
  // BLUE SECTION (16-63)
  // =========================

  // Temperature
  display.setCursor(0, 18);
  display.print("Temp: ");

  if (dhtValid) {

    display.print(temperature, 1);
    display.print(" C");

  } else {

    display.print("ERROR");
  }


  // Humidity
  display.setCursor(0, 27);
  display.print("Humidity: ");

  if (dhtValid) {

    display.print(humidity, 1);
    display.print(" %");

  } else {

    display.print("ERROR");
  }


  // Gas
  display.setCursor(0, 36);
  display.print("Gas ADC: ");
  display.print(gasValue);


  // Noise
  display.setCursor(0, 45);
  display.print("Noise P2P: ");
  display.print(micVariation);


  // Connectivity
  display.setCursor(0, 55);

  display.print("WiFi:");
  display.print(
    WiFi.status() == WL_CONNECTED ? "ON " : "OFF "
  );

  display.print("MQTT:");
  display.print(
    mqtt.connected() ? "ON" : "OFF"
  );


  display.display();
}
// ======================================
// MQTT TELEMETRY
// ======================================

void publishTelemetry() {

  if (!mqtt.connected()) {
    return;
  }

  char payload[320];

  if (dhtValid) {

    snprintf(
      payload,
      sizeof(payload),

      "{\"device_id\":\"ECOWATCH_01\","
      "\"location_id\":\"HOME\","
      "\"session_id\":\"HOME_TEST_01\","
      "\"uptime_ms\":%lu,"
      "\"temperature_c\":%.1f,"
      "\"humidity_pct\":%.1f,"
      "\"gas_raw\":%d,"
      "\"noise_index\":%d,"
      "\"wifi_rssi\":%d,"
      "\"dht_valid\":true,"
      "\"status\":\"ONLINE\"}",

      (unsigned long)millis(),
      temperature,
      humidity,
      gasValue,
      micVariation,
      WiFi.RSSI()
    );

  } else {

    snprintf(
      payload,
      sizeof(payload),

      "{\"device_id\":\"ECOWATCH_01\","
      "\"location_id\":\"HOME\","
      "\"session_id\":\"HOME_TEST_01\","
      "\"uptime_ms\":%lu,"
      "\"temperature_c\":null,"
      "\"humidity_pct\":null,"
      "\"gas_raw\":%d,"
      "\"noise_index\":%d,"
      "\"wifi_rssi\":%d,"
      "\"dht_valid\":false,"
      "\"status\":\"ONLINE\"}",

      (unsigned long)millis(),
      gasValue,
      micVariation,
      WiFi.RSSI()
    );
  }

  bool sent = mqtt.publish(
    MQTT_TOPIC,
    payload
  );

  if (sent) {

    messageCount++;

    Serial.println("MQTT TELEMETRY SENT!");

    Serial.println(payload);

  } else {

    Serial.println("MQTT PUBLISH FAILED!");
  }
}

// ======================================
// SERIAL OUTPUT
// ======================================

void printStatus() {

  Serial.println();
  Serial.println("===== ECOWATCH AI =====");

  Serial.print("Temperature: ");
  Serial.println(temperature);

  Serial.print("Humidity: ");
  Serial.println(humidity);

  Serial.print("MQ135 ADC: ");
  Serial.println(gasValue);

  Serial.print("Noise P2P: ");
  Serial.println(micVariation);

  Serial.print("WiFi: ");
  Serial.println(WiFi.status() == WL_CONNECTED ? "YES" : "NO");

  Serial.print("MQTT: ");
  Serial.println(mqtt.connected() ? "YES" : "NO");

  Serial.print("Messages sent: ");
  Serial.println(messageCount);

  Serial.println("=======================");
}

// ======================================
// SETUP
// ======================================

void setup() {

  Serial.begin(9600);

  pinMode(RED_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(YELLOW_LED, OUTPUT);

  analogReadResolution(12);

  analogSetPinAttenuation(MQ135_PIN, ADC_11db);
  analogSetPinAttenuation(MIC_PIN, ADC_11db);

  Wire.begin(21, 22);

  dht.begin();

  oledReady = display.begin(
    SSD1306_SWITCHCAPVCC,
    OLED_ADDRESS
  );

  if (!oledReady) {
    Serial.println("OLED initialization failed!");
  }

  mqtt.setServer(MQTT_SERVER, MQTT_PORT);
  mqtt.setBufferSize(384);

  startWiFi();

  delay(2000);

  readDHT();

  unsigned long now = millis();

  lastDHT = now;
  lastGas = now;
  lastMic = now;
  lastPublish = now;
  lastDisplay = now;
  lastSerial = now;

  Serial.println("ECOWATCH AI V2.0 STARTED");
}

// ======================================
// MAIN LOOP
// ======================================

void loop() {

  unsigned long now = millis();

  // WIFI RECONNECTION
  if (WiFi.status() != WL_CONNECTED) {

    if (now - lastWiFiRetry >= 10000) {

      lastWiFiRetry = now;

      Serial.println("Reconnecting WiFi...");

      WiFi.disconnect();
      WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    }

  } else {

    // MQTT RECONNECTION
    if (!mqtt.connected()) {

      if (now - lastMQTTRetry >= 5000) {

        lastMQTTRetry = now;

        connectMQTT();
      }

    } else {

      mqtt.loop();
    }
  }

  // DHT11
  if (now - lastDHT >= 2500) {

    lastDHT = now;

    readDHT();
  }

  // MQ135
  if (now - lastGas >= 500) {

    lastGas = now;

    readGas();
  }

  // MICROPHONE
  if (now - lastMic >= 500) {

    lastMic = now;

    readMicrophone();
  }

  // MQTT TELEMETRY
  if (now - lastPublish >= 5000) {

    lastPublish = now;

    publishTelemetry();
  }

  // OLED
  if (now - lastDisplay >= 1000) {

    lastDisplay = now;

    updateOLED();
  }

  // SERIAL
  if (now - lastSerial >= 2000) {

    lastSerial = now;

    printStatus();
  }

  updateLEDs();
}
