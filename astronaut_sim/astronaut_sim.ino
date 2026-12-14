#include <WiFi.h>
#include "secrets.h"
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <LiquidCrystal_I2C.h>

// À changer pour le réseau WiFi du Cégep
const char* WIFI_SSID = SECRETS_WIFI_SSID;    // char* est +/- l'équivalent de String en C++/C
const char* WIFI_PASSWORD = SECRETS_WIFI_PASSWORD;

const String FLASK_SERVER_URL = SECRETS_FLASK_SERVER_URL;
SemaphoreHandle_t httpLock;    // L'équivalent de threading.Lock en Python

struct AstronautSimulation {
  int gravityForce;
  int spaceshipFuel;
  int landingZone_x, landingZone_y;
  int spaceshipLoc_x, spaceshipLoc_y;
  String landingOutcome = "";
};
AstronautSimulation astronautSimulation;

LiquidCrystal_I2C lcd(0x27, 16, 2); 
const int BUTTON_PIN = 23;

void httpThread(void* parameter) {
  HTTPClient http;
  http.setReuse(true);    // Garde la connexion ouverte entre les requêtes

  while (true) {
    if (WiFi.status() == WL_CONNECTED) {
      http.begin(FLASK_SERVER_URL + "/active-simulation/data");
      int httpResponseCode = http.GET();
      
      if (httpResponseCode > 0) {
        String HTTPContent = http.getString();

        JsonDocument json;
        DeserializationError deserializationError = deserializeJson(json, HTTPContent);

        if (!deserializationError) {
          if (xSemaphoreTake(httpLock, portMAX_DELAY) == pdTRUE) {    // Fermer avant écrire
            astronautSimulation.gravityForce = json["gravity_force"];
            astronautSimulation.spaceshipFuel = json["spaceship_fuel"];
            astronautSimulation.landingZone_x = json["landing_zone"]["x"];
            astronautSimulation.landingZone_y = json["landing_zone"]["y"];
            astronautSimulation.spaceshipLoc_x = json["spaceship_loc"]["x"];
            astronautSimulation.spaceshipLoc_y = json["spaceship_loc"]["y"];
            astronautSimulation.landingOutcome = json["landing_outcome"] | "NULL";

            xSemaphoreGive(httpLock);    // Ouvrir une fois terminé
          }
        } else {
          // Le moniteur série a tendance d'être extremement problèmatique pour moi, alors j'évite de l'utiliser
        }
      } else {
        http.end();    // Ferme et réinitialise la connexion uniquement en cas d'erreur
      }
    }
    vTaskDelay(pdMS_TO_TICKS(250));
  }
}

void setup() {
  // ----- Connexion WiFi -----
  WiFi.mode(WIFI_STA);    // Mode Station, pour se connecter à un réseau Wi-Fi existant
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
  }

  // ----- HTTP thread -----
  httpLock = xSemaphoreCreateMutex();

  xTaskCreatePinnedToCore(
    httpThread,      // Fonction du fil
    "HTTPThread",    // Nom du fil
    8192,            // HTTP(S) a besoin d'au moins 8 KB
    NULL,            // Paramètre
    1,               // Priorité du fil
    NULL,            // Handle
    0                // Core ID (0 = Protocol Core, 1 = App Core)
  );

  // ----- Écran LCD -----
  lcd.init();
  lcd.backlight();
  lcd.clear();
  lcd.home();

  // ----- GPIO pins -----

  pinMode(BUTTON_PIN, INPUT_PULLUP);    // BUTTON_PIN -> GND, il y a une résistance Ω interne, pas besoin de connexions supplémentaires
}

void loop() {
  // ----- HTTP thread -----
  AstronautSimulation astronautSimulationCopy;

  if (xSemaphoreTake(httpLock, pdMS_TO_TICKS(10)) == pdTRUE) {    // Fermer avant lire (et attendre 10 ms)
    astronautSimulationCopy = astronautSimulation;
    xSemaphoreGive(httpLock);    // Ouvrir une fois terminé
  }

  // ----- Écran LCD -----
  if (astronautSimulationCopy.landingOutcome == "SIMULATION_IN_PROGRESS") {
    lcd.clear();
    lcd.print("gF{");
    lcd.print(astronautSimulationCopy.gravityForce);
    if (astronautSimulationCopy.gravityForce > 1) {
      lcd.print("!!");
    }
    lcd.print("}sF{");
    lcd.print(astronautSimulationCopy.spaceshipFuel);
    lcd.print("}");
    lcd.setCursor(0, 1);    // Colonne, ligne
    lcd.print("s{");
    lcd.print(astronautSimulationCopy.spaceshipLoc_x);
    lcd.print(",");
    lcd.print(astronautSimulationCopy.spaceshipLoc_y);
    lcd.print("}");
    lcd.print("l{");
    lcd.print(astronautSimulationCopy.landingZone_x);
    lcd.print(",");
    lcd.print(astronautSimulationCopy.landingZone_y);
    lcd.print("}");
  } else if (astronautSimulationCopy.landingOutcome.indexOf("LANDED") != -1) {
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("ATTERRISSAGE");
    lcd.setCursor(0, 1);
    lcd.print("REUSSI!!     (");
    lcd.print(astronautSimulationCopy.landingOutcome.charAt(astronautSimulationCopy.landingOutcome.length() - 1));
    lcd.print(")");
  } else if (astronautSimulationCopy.landingOutcome.indexOf("DAMAGED") != -1) {
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("AYOYE!!");
  } else {
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("Bienvenue a bord,");
    lcd.setCursor(0, 1);
    lcd.print("capitaine!");
  }

  // ----- Gyroscope MPU6050 -----

  // ----- Bouton -----
  if (digitalRead(BUTTON_PIN) == LOW) {    // Active LOW
    HTTPClient http;

    http.begin(FLASK_SERVER_URL + "/active-simulation/sync-thrusters");
    http.addHeader("Content-Type", "application/json");

    String json = "{\"activate\": true}";
    http.PUT(json);

    http.end();
  }

  delay(250);
}
