// Departures board: hardware-independent logic (builds on the ESP32 and on a PC for tests).
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string>
#include <vector>

namespace dep {

constexpr int COLS = 22;
constexpr int ROWS = 7;

// Tile geometry on the 800 x 480 panel (pixels). Must match tools/gen_board.py.
constexpr int TILE_X0 = 4, TILE_Y0 = 2;      // top-left of tile (0,0)
constexpr int CELL_W = 36, CELL_H = 68;      // pitch
constexpr int TILE_W = 33, TILE_H = 64;      // drawn tile
constexpr int BAND_H = CELL_H;               // partial-refresh band per row (y = 68 * row)

inline int tileX(int c) { return TILE_X0 + CELL_W * c; }
inline int tileY(int r) { return TILE_Y0 + CELL_H * r; }

// Characters a tile can show. Everything else becomes a blank tile.
extern const char* const CHARSET;
// Characters shown while a tile is "flipping".
extern const char* const FLIP_CHARSET;

// Uppercase, map unsupported characters to ' ', truncate/pad to exactly COLS.
std::string normalizeLine(const std::string& in);

struct Grid {
  std::string rows[ROWS];
  Grid();
  void setRow(int r, const std::string& text) { rows[r] = normalizeLine(text); }
  bool operator==(const Grid& o) const;
};

// Bit r set when row r differs.
uint8_t changedRows(const Grid& a, const Grid& b);
// Number of tiles that differ in one row.
int changedTiles(const std::string& from, const std::string& to);

struct Rng {
  uint32_t s;
  explicit Rng(uint32_t seed) : s(seed ? seed : 0x9E3779B9u) {}
  uint32_t next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
  int below(int n) { return (int)(next() % (uint32_t)n); }
};

// Frames for one row's flip animation: `frames` intermediate strings where every changed tile shows a
// random flip character (never its final character), then the final string. Unchanged tiles stay put.
std::vector<std::string> flipFrames(const std::string& from, const std::string& to, int frames, Rng& rng);

// True if minuteOfDay lies in [start, end), wrapping past midnight when start > end.
bool inQuietHours(int minuteOfDay, int startMinute, int endMinute);

// "#rrggbb" or "rrggbb" -> rgb. Returns false on bad input.
bool parseHexColor(const char* s, uint8_t& r, uint8_t& g, uint8_t& b);

// Row LED brightness 0..255 from a 12-bit light reading, never above capPercent of full scale,
// and never below a small floor so the colours stay readable in a dim room.
uint8_t ledBrightness(int adcRaw, int capPercent);

// Synthesise one split-flap "clack" (mono, signed 16-bit) into out[0..n). Deterministic for a seed.
// Peak amplitude is `peak` (0..32767).
void synthClack(int16_t* out, size_t n, uint32_t sampleRate, uint32_t seed, int16_t peak);

}  // namespace dep
