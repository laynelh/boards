#include "leds.h"

#include <Adafruit_NeoPixel.h>
#include <departures_core.h>

#include "config.h"

namespace {
Adafruit_NeoPixel strip(dep::ROWS, PIN_LED_DATA, NEO_GRB + NEO_KHZ800);
uint8_t rgb[dep::ROWS][3] = {{0xff, 0x60, 0x48}, {0xff, 0xaa, 0x28}, {0x78, 0xe6, 0xa0}, {0x5a, 0xb4, 0xff},
                             {0xa0, 0x78, 0xff}, {0xff, 0xe2, 0xbe}, {0xff, 0xd2, 0x7a}};
bool enabled = true;
float smooth = 2000;
uint8_t lastBrightness = 255;
bool dirty = true;
uint32_t lastSample = 0;

void show() {
  const uint8_t br = enabled ? dep::ledBrightness((int)smooth, LED_CAP_PERCENT) : 0;
  if (!dirty && br == lastBrightness) return;
  for (int r = 0; r < dep::ROWS; ++r)
    strip.setPixelColor(r, (rgb[r][0] * br) / 255, (rgb[r][1] * br) / 255, (rgb[r][2] * br) / 255);
  strip.show();
  lastBrightness = br;
  dirty = false;
}
}  // namespace

namespace leds {

void begin() {
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_LIGHT, ADC_11db);
  smooth = analogRead(PIN_LIGHT);
  strip.begin();
  show();
}

void setRowColor(int row, uint8_t r, uint8_t g, uint8_t b) {
  if (row < 0 || row >= dep::ROWS) return;
  rgb[row][0] = r; rgb[row][1] = g; rgb[row][2] = b;
  dirty = true;
  show();
}

void setEnabled(bool on) {
  if (on != enabled) dirty = true;
  enabled = on;
  show();
}

void tick() {
  if (millis() - lastSample < 200) return;
  lastSample = millis();
  smooth += (analogRead(PIN_LIGHT) - smooth) * 0.1f;   // ~2 s time constant
  show();
}

int lightRaw() { return (int)smooth; }

}  // namespace leds
