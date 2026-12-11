
#include <WiFi.h>
#include "secrets.h"

void setup() {

  Serial.begin(9600);

  delay(1000);

  Serial.println();
  Serial.println("==============================");
  Serial.println("   ECOWATCH AI - WIFI TEST");
  Serial.println("==============================");

  WiFi.mode(WIFI_STA);

  Serial.print("Connecting to: ");
  Serial.println(ssid);

  WiFi.begin(ssid, password);

  int attempts = 0;

  while (WiFi.status() != WL_CONNECTED && attempts < 40) {

    delay(500);

    Serial.print(".");

    attempts++;
  }

  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {

    Serial.println("WIFI CONNECTED!");

    Serial.print("IP Address: ");
    Serial.println(WiFi.localIP());

    Serial.print("Signal Strength: ");
    Serial.print(WiFi.RSSI());
    Serial.println(" dBm");

  } else {

    Serial.println("WIFI CONNECTION FAILED!");
    Serial.println("Check SSID and password.");
  }
}

void loop() {

  if (WiFi.status() == WL_CONNECTED) {

    Serial.println("EcoWatch AI WiFi: ONLINE");

  } else {

    Serial.println("EcoWatch AI WiFi: DISCONNECTED");
  }

  delay(5000);
}
