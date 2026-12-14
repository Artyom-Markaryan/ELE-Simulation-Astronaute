#include <WiFi.h>
#include "secrets.h"
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <LiquidCrystal_I2C.h>
#include <Wire.h>

// À changer pour le réseau WiFi du Cégep
const char* WIFI_SSID = SECRETS_WIFI_SSID;    // char* est +/- l'équivalent de String en C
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
const int MPU_I2C_ADDRESS = 0x68;
const int BUTTON_PIN = 23;
const int RGB_LED_R_PIN = 14;
const int RGB_LED_G_PIN = 26;
const int RGB_LED_B_PIN = 25;

void setRGBLEDColor(int red, int green, int blue) {
  // La logique est inversée pour une DEL RGB avec une anode commune
  analogWrite(RGB_LED_R_PIN,   255 - red);
  analogWrite(RGB_LED_G_PIN, 255 - green);
  analogWrite(RGB_LED_B_PIN,  255 - blue);
}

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

  // ----- Gyroscope MPU6050 -----
  Wire.begin();
  Wire.beginTransmission(MPU_I2C_ADDRESS);
  Wire.write(0x6B);
  Wire.write(0x00);
  Wire.endTransmission(true);

  // ----- GPIO pins -----

  pinMode(BUTTON_PIN, INPUT_PULLUP);    // BUTTON_PIN -> GND, il y a une résistance Ω interne, pas besoin de connexions supplémentaires

  pinMode(RGB_LED_R_PIN, OUTPUT);
  pinMode(RGB_LED_G_PIN, OUTPUT);
  pinMode(RGB_LED_B_PIN, OUTPUT);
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
  Wire.beginTransmission(MPU_I2C_ADDRESS);
  Wire.write(0x3B);
  Wire.endTransmission(false);

  Wire.requestFrom(MPU_I2C_ADDRESS, 6, true);

  int16_t rawAccX = Wire.read() << 8 | Wire.read();
  int16_t rawAccY = Wire.read() << 8 | Wire.read();
  int16_t rawAccZ = Wire.read() << 8 | Wire.read();

  float accX = rawAccX / 16384.0;
  float accY = rawAccY / 16384.0;
  float accZ = rawAccZ / 16384.0;

  float roll = atan2(accY, accZ) * 180.0 / PI;

  if (WiFi.status() == WL_CONNECTED) {
    if (roll >= 30.0 || roll <= -30.0) {
      String direction = "";
      if (roll >= 30.0) {
        direction = "left";
      }
      else if (roll <= -30.0) {
        direction = "right";
      }

      HTTPClient http;

      http.begin(FLASK_SERVER_URL + "/active-simulation/move-spaceship");
      http.addHeader("Content-Type", "application/json");

      String json = "{\"direction\": \"" + direction + "\"}";
      http.PUT(json);

      http.end();
    }
  }

  // ----- Bouton -----
  if (digitalRead(BUTTON_PIN) == LOW) {    // Active LOW
    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;

      http.begin(FLASK_SERVER_URL + "/active-simulation/sync-thrusters");
      http.addHeader("Content-Type", "application/json");

      String json = "{\"activate\": true}";
      http.PUT(json);

      http.end();
    }
  }

  // ----- DEL RGB -----
  if (astronautSimulationCopy.gravityForce > 1 && astronautSimulationCopy.landingOutcome.indexOf("LANDED") == -1) {
    setRGBLEDColor(240, 0, 20);      // ROUGE CRAMOISI L'atterrissage est dangereux
  } else if (astronautSimulationCopy.gravityForce == 1 || astronautSimulationCopy.landingOutcome.indexOf("LANDED") != -1) {
    setRGBLEDColor(0, 200, 50);      // VERT VERDOYANT L'atterrissage est sécuritaire
  } else {
    setRGBLEDColor(0, 205, 209);     // SARCELLE La simulation d'astronaute n'est pas en cours
  }

  delay(250);
}
