#include "buttons.h"

#include <Arduino.h>

#include "config.h"

namespace {
struct Btn {
  int pin;
  bool down = false;
  bool raw = false;
  uint32_t changed = 0;
};
Btn a{PIN_BTN_A}, b{PIN_BTN_B};
uint32_t bothSince = 0;
bool bothFired = false;
bool suppress = false;   // after a two-button hold, swallow the releases

// returns true on a debounced release
bool update(Btn& x) {
  const bool r = digitalRead(x.pin) == LOW;
  const uint32_t now = millis();
  if (r != x.raw) {
    x.raw = r;
    x.changed = now;
  }
  if (now - x.changed > 30 && x.down != x.raw) {
    x.down = x.raw;
    return !x.down;
  }
  return false;
}
}  // namespace

namespace buttons {

void begin() {
  pinMode(PIN_BTN_A, INPUT_PULLUP);   // 100 nF on the board does hardware debouncing too
  pinMode(PIN_BTN_B, INPUT_PULLUP);
}

Event poll() {
  const bool relA = update(a), relB = update(b);
  const uint32_t now = millis();
  if (a.down && b.down) {
    if (!bothSince) bothSince = now;
    if (!bothFired && now - bothSince >= BOTH_BUTTONS_HOLD_MS) {
      bothFired = true;
      suppress = true;
      return HOLD_BOTH;
    }
    return NONE;
  }
  bothSince = 0;
  bothFired = false;
  if (suppress) {
    if (!a.down && !b.down) suppress = false;
    return NONE;
  }
  if (relA && !b.down) return PRESS_A;
  if (relB && !a.down) return PRESS_B;
  return NONE;
}

}  // namespace buttons
