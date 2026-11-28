#pragma once
#include <stdint.h>

namespace audio {
void begin();
// Queue `count` clacks, spread over roughly `spreadMs` (non-blocking).
void clack(int count, int spreadMs = 300);
void setMuted(bool muted);
}  // namespace audio
