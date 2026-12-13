const int buttonPin = 23;

int delayTime = 50;

void setup() {
  Serial.begin(115200);

  pinMode(buttonPin, INPUT_PULLUP);    // buttonPin -> GND, il y a une résistance Ω interne, pas besoin de connexions supplémentaires
}

void loop() {
  if (digitalRead(buttonPin) == LOW) {    // Active LOW
    Serial.println("Le bouton est appuyé!");
    delayTime = 250;
  }

  delay(delayTime);
  delayTime = 50;
}
