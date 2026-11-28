#pragma once
#include <stdint.h>

namespace leds {
void begin();
void setRowColor(int row, uint8_t r, uint8_t g, uint8_t b);
void setEnabled(bool on);   // quiet hours turn them off
void tick();                // call often: follows the light sensor
int lightRaw();             // last smoothed light reading (0..4095)
}  // namespace leds
