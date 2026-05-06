#define RELAY1 7
#define RELAY2 8

String inputString = "";

void setup() {
  Serial.begin(115200);

  pinMode(RELAY1, OUTPUT);
  pinMode(RELAY2, OUTPUT);
  pinMode(LED_BUILTIN, OUTPUT);
}

void loop() {
  while (Serial.available() > 0) {
    char inChar = Serial.read();

    if (inChar == '\n') {

      inputString.trim();

      Serial.print("Received: ");
      Serial.println(inputString);

      handleCommand(inputString);

      inputString = "";

    } else {
      inputString += inChar;
    }
  }
}


void blinkLED(int timeDelay, uint8_t times) {
  for (int i = 0; i < times; i++) {
    digitalWrite(LED_BUILTIN, HIGH);
    delay(timeDelay);
    digitalWrite(LED_BUILTIN, LOW);
    delay(timeDelay);
  }
}

void handleCommand(String cmd) {

  cmd.trim();

  int commaIndex = cmd.indexOf(',');

  if (commaIndex == -1) {
    Serial.println("INVALID FORMAT");
    return;
  }

  String floor6 = cmd.substring(0, commaIndex);
  String floor7 = cmd.substring(commaIndex + 1);

  floor6.trim();
  floor7.trim();

  // FLOOR 6
  if (floor6 == "1") {
    digitalWrite(RELAY1, HIGH);
    blinkLED(1000, 5); //For test ONLY
    Serial.println("FLOOR 6 , ON");
  } else {
    digitalWrite(RELAY1, LOW);
    Serial.println("FLOOR 6 , OFF");
  }

  // FLOOR 7
  if (floor7 == "1") {
    digitalWrite(RELAY2, HIGH);
    blinkLED(500, 10);
    Serial.println("FLOOR 7 , ON");
  } else {
    digitalWrite(RELAY2, LOW);
    Serial.println("FLOOR 7 , OFF");
  }
}