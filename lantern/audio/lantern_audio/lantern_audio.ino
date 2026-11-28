// Silent until the button is pressed. While held: energy loop. On release:
// power-down sound, then silence. Pressing during power-down restarts the energy loop.
// Both WAVs are mono 16-bit at RATE; keep them at one rate, since changing I2S
// sample rates at runtime can kill the driver until power is cycled.
// The LED string fades with the sound and flickers while held.
#include <driver/i2s.h>
#include <driver/ledc.h>
#include "energy.h"
#include "powerdown.h"

// MAX98357A BCLK 15, LRC 16, DIN 17, VIN 5V. Button to GND on GPIO 4.
#define PIN_BCLK 15
#define PIN_LRC  16
#define PIN_DIN  17
#define PIN_BTN  4
#define VOL_SHIFT 0   // 0 full, 1 half, 2 quarter
#define RATE     22050

// LED strip: stock controller bypassed. 5V straight to the strip, strip - through a
// logic-level N-MOSFET to ground. GPIO 5 -> 220R -> gate, 10k gate-source.
// The strip's ground and the ESP32 ground meet at the MOSFET source, not on the devkit.
#define PIN_LED   5
#define LED_FREQ  20000       // above hearing
#define FADE_MS   900
// Flicker while held: PULSE_RATE is ms for a full sweep; lower = twitchier.
#define PULSE_MIN  160
#define PULSE_RATE 260

const i2s_port_t PORT = I2S_NUM_0;

// Declared explicitly: Arduino's prototype generator trips over the long header lines.
void i2sStart();

// Debounced, 30 ms.
bool pressed() {
  static bool state = false;
  static uint32_t since = 0;
  bool raw = digitalRead(PIN_BTN) == LOW;
  if (raw == state) since = millis();
  else if (millis() - since >= 30) state = raw;
  return state;
}

// Perceived level 0..255, stepped by elapsed time so the fade rate is constant.
volatile uint8_t ledTarget = 0;
static uint8_t ledLevel = 0;
static uint16_t fadeMs = FADE_MS;
static uint32_t holdUntil = 0;
static bool ledPulse = false;       // flicker while held

void ledWrite(uint8_t level) {
  // cubic gamma correction
  ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, ((uint32_t)level * level * level) >> 14);
  ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
}

// Pick the next flicker jolt.
void flicker(uint32_t now) {
  uint8_t r = random(100);
  if (r < 20) {                                      // deep surge down
    ledTarget = random(PULSE_MIN, PULSE_MIN + 50);
    fadeMs = PULSE_RATE;
  } else if (r < 45) {                               // snap back to full, twice as fast
    ledTarget = 255;
    fadeMs = PULSE_RATE / 2;
  } else {                                           // shimmer just under full
    ledTarget = random(205, 256);
    fadeMs = PULSE_RATE;
  }
  holdUntil = now + random(0, 90);                   // sometimes hold a beat
}

void ledTick() {
  static uint8_t from = 0;
  static uint8_t goal = 0;
  static uint32_t t0 = 0;
  uint32_t now = millis();
  if (ledTarget != goal) { from = ledLevel; goal = ledTarget; t0 = now; }   // new fade
  if (ledLevel == goal) {
    if (ledPulse && (int32_t)(now - holdUntil) >= 0) flicker(now);
    return;
  }
  // level comes from elapsed time, so the duration does not depend on the call rate
  int32_t span = (int32_t)goal - (int32_t)from;
  uint32_t full = (uint32_t)abs(span) * fadeMs / 255;
  uint32_t el = now - t0;
  uint8_t lvl = el >= full ? goal : (uint8_t)((int32_t)from + span * (int32_t)el / (int32_t)full);
  if (lvl != ledLevel) { ledLevel = lvl; ledWrite(lvl); }
}

// Play a clip until it ends (or loops) or until the button state hits stopOn.
// Returns true if cut short.
bool play(const unsigned char *pcm, unsigned int len, bool loopIt, bool stopOn) {
  i2s_zero_dma_buffer(PORT);
  const int16_t *s = (const int16_t *)pcm;
  unsigned int n = len / 2, i = 0;
  int16_t buf[256 * 2];  // stereo frames
  while (true) {
    ledTick();
    if (pressed() == stopOn) {
      i2s_zero_dma_buffer(PORT);
      return true;
    }
    if (i >= n) {
      if (!loopIt) break;
      i = 0;
    }
    unsigned int k = min(256u, n - i);
    for (unsigned int j = 0; j < k; j++) buf[2 * j] = buf[2 * j + 1] = s[i + j] >> VOL_SHIFT;
    i += k;
    size_t w;
    if (i2s_write(PORT, buf, k * 4, &w, portMAX_DELAY) != ESP_OK) {
      // rebuild a dead I2S driver instead of going silent until power-off
      i2s_driver_uninstall(PORT);
      i2sStart();
      break;
    }
  }
  i2s_zero_dma_buffer(PORT);
  return false;
}

void setup() {
  pinMode(PIN_BTN, INPUT_PULLUP);
  randomSeed(esp_random());   // different flicker each power-up

  ledc_timer_config_t lt = {};
  lt.speed_mode = LEDC_LOW_SPEED_MODE;
  lt.timer_num = LEDC_TIMER_0;
  lt.duty_resolution = LEDC_TIMER_10_BIT;
  lt.freq_hz = LED_FREQ;
  lt.clk_cfg = LEDC_AUTO_CLK;
  ledc_timer_config(&lt);
  ledc_channel_config_t lc = {};
  lc.gpio_num = PIN_LED;
  lc.speed_mode = LEDC_LOW_SPEED_MODE;
  lc.channel = LEDC_CHANNEL_0;
  lc.timer_sel = LEDC_TIMER_0;
  lc.duty = 0;
  ledc_channel_config(&lc);

  i2sStart();
}

void i2sStart() {
  i2s_config_t cfg = {};
  cfg.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
  cfg.sample_rate = RATE;
  cfg.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  cfg.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
  cfg.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  cfg.dma_buf_count = 4;
  cfg.dma_buf_len = 128;  // small buffers: fast clip swap
  cfg.tx_desc_auto_clear = true;
  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = PIN_BCLK;
  pins.ws_io_num = PIN_LRC;
  pins.data_out_num = PIN_DIN;
  pins.data_in_num = I2S_PIN_NO_CHANGE;
  i2s_driver_install(PORT, &cfg, 0, NULL);
  i2s_set_pin(PORT, &pins);
}

void loop() {
  static bool alreadyPressed = false;  // set when the power-down clip was cut by a new press
  if (!alreadyPressed) {
    while (!pressed()) { ledTick(); delay(5); }           // finishes any fade-out while idle
    delay(20);  // debounce
  }
  fadeMs = FADE_MS;                                       // charge up under the energy loop
  ledTarget = 255;
  ledPulse = true;                                        // flicker once it reaches full
  play(energy_pcm, energy_len, true, false);              // loops until released
  delay(20);                                              // debounce
  ledPulse = false;                                       // stop flickering, one clean fade out
  fadeMs = FADE_MS;
  ledTarget = 0;                                          // fade down under the power-down
  alreadyPressed = play(powerdown_pcm, powerdown_len, false, true);
  if (alreadyPressed) delay(20);
}
