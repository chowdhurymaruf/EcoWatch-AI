
#include <WiFi.h>
#include "secrets.h"
#include <PubSubClient.h>

// ==================================
// ECOWATCH AI - MQTT CONNECTION TEST
// ==================================

// MQTT BROKER
const int MQTT_PORT = 1883;

// MQTT TOPIC
const char* MQTT_TOPIC =
  "ecowatch/ECOWATCH_01/telemetry";

// Objects
WiFiClient espClient;
PubSubClient client(espClient);

// Timing
unsigned long lastPublish = 0;
unsigned long lastReconnectAttempt = 0;

int messageCount = 0;

// ==================================
// WIFI CONNECTION
// ==================================

void connectWiFi() {

  Serial.println();
  Serial.print("Connecting to WiFi: ");
  Serial.println(WIFI_SSID);

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int attempts = 0;

  while (WiFi.status() != WL_CONNECTED &&
         attempts < 40) {

    delay(500);
    Serial.print(".");

    attempts++;
  }

  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {

    Serial.println("WiFi connected!");

    Serial.print("ESP32 IP: ");
    Serial.println(WiFi.localIP());

  } else {

    Serial.println("WiFi connection failed!");
  }
}

// ==================================
// MQTT CONNECTION
// ==================================

bool connectMQTT() {

  Serial.println("Connecting to MQTT broker...");

  String clientID = "EcoWatchAI-";
  clientID += WiFi.macAddress();

  if (client.connect(
        clientID.c_str(),
        MQTT_USER,
        MQTT_PASSWORD)) {

    Serial.println("MQTT CONNECTED!");

    return true;

  } else {

    Serial.print("MQTT connection failed. State: ");
    Serial.println(client.state());

    return false;
  }
}

// ==================================
// PUBLISH TEST MESSAGE
// ==================================

void publishMessage() {

  messageCount++;

  char payload[180];

  snprintf(
    payload,
    sizeof(payload),
    "{\"device_id\":\"ECOWATCH_01\","
    "\"message\":\"EcoWatch AI online\","
    "\"counter\":%d}",
    messageCount
  );

  bool success = client.publish(
    MQTT_TOPIC,
    payload
  );

  if (success) {

    Serial.println("MQTT MESSAGE PUBLISHED!");

    Serial.print("Topic: ");
    Serial.println(MQTT_TOPIC);

    Serial.print("Payload: ");
    Serial.println(payload);

  } else {

    Serial.println("MQTT publish failed!");
  }
}

// ==================================
// SETUP
// ==================================

void setup() {

  Serial.begin(9600);

  delay(1000);

  Serial.println();
  Serial.println("==============================");
  Serial.println("   ECOWATCH AI MQTT TEST");
  Serial.println("==============================");

  connectWiFi();

  client.setServer(MQTT_SERVER, MQTT_PORT);

  if (WiFi.status() == WL_CONNECTED) {
    connectMQTT();
  }
}

// ==================================
// MAIN LOOP
// ==================================

void loop() {

  if (WiFi.status() != WL_CONNECTED) {

    if (millis() - lastReconnectAttempt > 5000) {

      lastReconnectAttempt = millis();

      connectWiFi();
    }

    return;
  }

  if (!client.connected()) {

    if (millis() - lastReconnectAttempt > 5000) {

      lastReconnectAttempt = millis();

      connectMQTT();
    }

    return;
  }

  client.loop();

  if (millis() - lastPublish >= 5000) {

    lastPublish = millis();

    publishMessage();
  }
}
