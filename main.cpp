#include <Arduino.h>

const int ACTUATOR_PIN = 13;   // 13 = built-in LED, good for testing. Change to 7 when wiring the actuator.
bool state = false;

void setActuator(bool on) {
  if (on == state) return;
  state = on;
  digitalWrite(ACTUATOR_PIN, on ? HIGH : LOW);
  Serial.println(on ? "ON" : "OFF");
}

void setup() {
  pinMode(ACTUATOR_PIN, OUTPUT);
  Serial.begin(115200);
}

void loop() {
  setActuator(true);
  delay(3000);
  setActuator(false);
  delay(3000);
}