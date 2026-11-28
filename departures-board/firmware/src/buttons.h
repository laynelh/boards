#pragma once

namespace buttons {
enum Event { NONE, PRESS_A, PRESS_B, HOLD_BOTH };
void begin();
Event poll();   // call often from loop()
}  // namespace buttons
