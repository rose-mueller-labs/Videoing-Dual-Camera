#include <Arduino.h>

// �␘f␀��␀f␞f`␆␆␆��␀`␆␆␆␘␆`␆x␆��␀␘␆�␀␆␆`␆␆␆��␀��␀��␀��␀~

const int ACTUATOR_PIN = 28;
bool state = false;

void setActuator(bool on) {
  if (on == state) return;
  state = on;
  digitalWrite(ACTUATOR_PIN, on ? HIGH : LOW);
  Serial.println(on ? "ON\0\r\n" : "OFF\0\r\n");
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