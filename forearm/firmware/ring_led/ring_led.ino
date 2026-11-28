// Ring LED driver. Pro Micro (ATmega32U4) or ESP32 / ESP32-S3.
// Off --2 squeezes--> Idle (dim) --1 squeeze--> Blast, then back to Idle.
// Idle --2 squeezes--> Off.
// Trigger matches fsr_test.ino: above 2800/4095 of full scale.
// D9 = PWM into the 68k/10k/1uF filter, D7 = FSR power, A0 = FSR signal.
// Flash with the power switch OFF.

#if defined(ARDUINO_ARCH_ESP32)           // same pins as fsr_test.ino
const int PIN_FSR_PWR = 5;
#if defined(CONFIG_IDF_TARGET_ESP32)
const int PIN_FSR = 34;
const int PIN_LED = 18;
#else
const int PIN_FSR = 4;
const int PIN_LED = 6;
#endif
const int ADC_MAX = 4095;
const int PWM_MAX = 1023;
#else                                     // Pro Micro
const int PIN_LED = 9;
const int PIN_FSR_PWR = 7;
const int PIN_FSR = A0;
const int ADC_MAX = 1023;
const int PWM_MAX = 255;
#endif

const float TRIGGER = 2800.0 / 4095.0;
const float RELEASE = 0.55;             // hysteresis
const int   BLAST_DUTY = PWM_MAX * 68 / 100;    // 68 % gives ~350 mA at VCC 4 V
const unsigned long FADE_UP_MS = 3000;
const unsigned long FADE_DOWN_MS = 1650;
const unsigned long MAX_ON_MS = 4650;     // Blast length, for heat
const unsigned long DOUBLE_MS = 500;
const float IDLE_LEVEL = 0.25;

enum Mode { OFF, IDLE, BLAST } mode = OFF;
float level = 0;                          // 0..1, brightness is level^3
bool held = false;
int presses = 0;
unsigned long firstPress = 0, blastAt = 0, last = 0;

float readFsr() {                         // 0..1 of full scale, averaged
  long sum = 0;
  for (int i = 0; i < 16; i++) sum += analogRead(PIN_FSR);
  return sum / 16.0 / ADC_MAX;
}

void setLed(float lvl) {
  int duty = (int)(BLAST_DUTY * lvl * lvl * lvl);   // cubic gamma
#if defined(ARDUINO_ARCH_ESP32)
  ledcWrite(PIN_LED, duty);
#else
  analogWrite(PIN_LED, duty);
#endif
  static int n = 0;                       // serial debug 10x a second
  if (++n % 20 == 0) { Serial.print("level="); Serial.print(lvl); Serial.print(" duty="); Serial.println(duty); }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_FSR_PWR, OUTPUT);
  digitalWrite(PIN_FSR_PWR, HIGH);
#if defined(ARDUINO_ARCH_ESP32)
  ledcAttach(PIN_LED, 20000, 10);                     // 20 kHz, 10 bit
  ledcWrite(PIN_LED, 0);
#else
  analogWrite(PIN_LED, 0);
#endif
  last = millis();
}

void loop() {
  unsigned long now = millis();
  float f = readFsr();

  if (!held && f > TRIGGER) {             // a new squeeze starts
    held = true;
    if (presses++ == 0) firstPress = now;
  } else if (held && f < RELEASE) {
    held = false;
  }

  // double squeeze acts at once; a single one waits to rule out a second
  if (presses >= 2 || (presses == 1 && now - firstPress > DOUBLE_MS)) {
    if (presses >= 2 && mode == OFF)       mode = IDLE;
    else if (presses >= 2 && mode == IDLE) mode = OFF;
    else if (mode == IDLE) { mode = BLAST; blastAt = now; }
    presses = 0;
  }
  if (mode == BLAST && now - blastAt > MAX_ON_MS) mode = IDLE;

  float target = mode == BLAST ? 1.0 : mode == IDLE ? IDLE_LEVEL : 0.0;
  float dt = now - last;
  last = now;
  if (level < target) level = min(level + dt / FADE_UP_MS, target);
  else                level = max(level - dt / FADE_DOWN_MS, target);
  setLed(level);
  delay(5);
}
