#pragma once
#include <departures_core.h>

namespace display {
void begin();
// Full refresh of the whole grid (boot, nightly anti-ghosting).
void drawAll(const dep::Grid& g);
// Partial refresh of one row band showing `text` (22 chars).
void drawRow(int row, const std::string& text);
}  // namespace display
