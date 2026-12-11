#include <Arduino.h>

const int ACTUATOR_PIN = 9;
const unsigned long INTERVAL_MS = 3000;

bool state = false;
bool running = false;
unsigned long lastToggle = 0;

void setActuator(bool on) {
  if (on == state) return;
  state = on;
  digitalWrite(ACTUATOR_PIN, on ? HIGH : LOW);
  Serial.println(on ? "ON" : "OFF");
}

void setup() {
  pinMode(ACTUATOR_PIN, OUTPUT);
  digitalWrite(ACTUATOR_PIN, LOW);
  Serial.begin(115200);
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == 'S') {                 // Python says: cameras are recording
      running = true;
      lastToggle = millis();
      setActuator(true);
    } else if (c == 'X') {          // Python says: stop
      running = false;
      setActuator(false);
    }
  }

  if (running && millis() - lastToggle >= INTERVAL_MS) {
    lastToggle = millis();
    setActuator(!state);
  }
}