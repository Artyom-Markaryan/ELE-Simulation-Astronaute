#include <WiFi.h>
#include "secrets.h"

// À changer pour le réseau WiFi du Cégep
const char* WIFI_SSID = SECRETS_WIFI_SSID;
const char* WIFI_PASSWORD = SECRETS_WIFI_PASSWORD;

const int BUTTON_PIN = 23;

int delayTime = 50;

void setup() {
  Serial.begin(115200);

  // Établir une connexion WiFi
  WiFi.mode(WIFI_STA);    // Mode Station, pour se connecter à un réseau Wi-Fi existant
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.println("Connexion à Wi-Fi...");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nConnexion Wi-Fi réussie!");
  Serial.print("Adresse IP: ");
  Serial.println(WiFi.localIP());    // WiFi.localIP() retourne l'adresse IP du ESP32 sur le réseau Wi-Fi

  pinMode(BUTTON_PIN, INPUT_PULLUP);    // BUTTON_PIN -> GND, il y a une résistance Ω interne, pas besoin de connexions supplémentaires
}

void loop() {
  if (digitalRead(BUTTON_PIN) == LOW) {    // Active LOW
    Serial.println("Le bouton est appuyé!");
    delayTime = 250;
  }

  delay(delayTime);
  delayTime = 50;
}
