// FSR 402 bench test: prints the squeeze sensor reading at 115200.
// Works on the Pro Micro or an ESP32 / ESP32-S3.
//
// Wiring: FSR leg A -> FSR_PWR, leg B -> FSR_SIG, 4.7k from FSR_SIG to GND.
// FSR has no polarity.

#if defined(ARDUINO_ARCH_ESP32)
const int FSR_PWR = 5;
#if defined(CONFIG_IDF_TARGET_ESP32)
const int FSR_SIG = 34;       // ADC1
#else
const int FSR_SIG = 4;        // ADC1
#endif
const float VREF_MV = 3300;
const int ADC_MAX = 4095;
#else                         // Pro Micro
const int FSR_PWR = 7;        // D7
const int FSR_SIG = A0;
const float VREF_MV = 5000;   // 3300 on battery power
const int ADC_MAX = 1023;
#endif

const float R_FIXED = 4700;   // FSR_SIG to GND

void setup() {
  Serial.begin(115200);
  while (!Serial && millis() < 3000) {}   // wait for USB
  pinMode(FSR_PWR, OUTPUT);
  digitalWrite(FSR_PWR, HIGH);
  Serial.println(F("FSR test: press the sensor"));
}

void loop() {
  long sum = 0;
  for (int i = 0; i < 16; i++) sum += analogRead(FSR_SIG);   // average
  float raw = sum / 16.0;
  float mv = raw * VREF_MV / ADC_MAX;
  if (raw / ADC_MAX > 2800.0 / 4095.0){   // 68 % of full scale
    Serial.print("Activate ring");
  }else{
    Serial.print("Ring Off");
  }
  Serial.print("  raw=");
  Serial.println((int)raw);
  delay(50);
}
