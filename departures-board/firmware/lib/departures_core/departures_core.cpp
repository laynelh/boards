#include "departures_core.h"

#include <math.h>
#include <string.h>

namespace dep {

const char* const CHARSET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,:;!?'-/&#@>+=%()$";
const char* const FLIP_CHARSET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";

std::string normalizeLine(const std::string& in) {
  std::string out;
  out.reserve(COLS);
  for (char ch : in) {
    if ((int)out.size() == COLS) break;
    if (ch >= 'a' && ch <= 'z') ch = (char)(ch - 'a' + 'A');
    if (ch == '\0' || !strchr(CHARSET, ch)) ch = ' ';
    out.push_back(ch);
  }
  out.resize(COLS, ' ');
  return out;
}

Grid::Grid() {
  for (auto& r : rows) r.assign(COLS, ' ');
}

bool Grid::operator==(const Grid& o) const {
  for (int r = 0; r < ROWS; ++r)
    if (rows[r] != o.rows[r]) return false;
  return true;
}

uint8_t changedRows(const Grid& a, const Grid& b) {
  uint8_t m = 0;
  for (int r = 0; r < ROWS; ++r)
    if (a.rows[r] != b.rows[r]) m |= (uint8_t)(1u << r);
  return m;
}

int changedTiles(const std::string& from, const std::string& to) {
  int n = 0;
  for (int c = 0; c < COLS; ++c)
    if (from[c] != to[c]) ++n;
  return n;
}

std::vector<std::string> flipFrames(const std::string& from, const std::string& to, int frames, Rng& rng) {
  std::vector<std::string> out;
  const int nflip = (int)strlen(FLIP_CHARSET);
  for (int f = 0; f < frames; ++f) {
    std::string s = from;
    for (int c = 0; c < COLS; ++c) {
      if (from[c] == to[c]) continue;
      char ch;
      do {
        ch = FLIP_CHARSET[rng.below(nflip)];
      } while (ch == to[c] || (f > 0 && ch == out.back()[c]));
      s[c] = ch;
    }
    out.push_back(s);
  }
  out.push_back(to);
  return out;
}

bool inQuietHours(int m, int start, int end) {
  if (start == end) return false;
  if (start < end) return m >= start && m < end;
  return m >= start || m < end;
}

static int hexval(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

bool parseHexColor(const char* s, uint8_t& r, uint8_t& g, uint8_t& b) {
  if (!s) return false;
  if (*s == '#') ++s;
  if (strlen(s) != 6) return false;
  int v[6];
  for (int i = 0; i < 6; ++i)
    if ((v[i] = hexval(s[i])) < 0) return false;
  r = (uint8_t)(v[0] * 16 + v[1]);
  g = (uint8_t)(v[2] * 16 + v[3]);
  b = (uint8_t)(v[4] * 16 + v[5]);
  return true;
}

uint8_t ledBrightness(int adcRaw, int capPercent) {
  if (adcRaw < 0) adcRaw = 0;
  if (adcRaw > 4095) adcRaw = 4095;
  if (capPercent < 0) capPercent = 0;
  if (capPercent > 100) capPercent = 100;
  const int cap = 255 * capPercent / 100;
  const int floor_ = cap < 6 ? cap : 6;
  // perceptual-ish: square-root response so a dim room still gets visible steps
  const double x = sqrt(adcRaw / 4095.0);
  int v = floor_ + (int)lround(x * (cap - floor_));
  if (v > cap) v = cap;
  return (uint8_t)v;
}

void synthClack(int16_t* out, size_t n, uint32_t sr, uint32_t seed, int16_t peak) {
  Rng rng(seed);
  const double twoPi = 6.283185307179586;
  // three layers: a sharp noise tick, a short resonant "plastic" ring, and a soft low thump
  const double fRing = 2100.0 + rng.below(400);   // vary slightly per clack
  const double fThump = 170.0 + rng.below(40);
  double maxAbs = 1e-9;
  std::vector<double> tmp(n);
  for (size_t i = 0; i < n; ++i) {
    const double t = (double)i / sr;
    const double noise = ((int)(rng.next() & 0xFFFF) - 32768) / 32768.0;
    const double tick = noise * exp(-t / 0.0012);
    const double ring = sin(twoPi * fRing * t) * exp(-t / 0.006) * 0.55;
    const double thump = sin(twoPi * fThump * t) * exp(-t / 0.018) * 0.45;
    const double attack = t < 0.0004 ? t / 0.0004 : 1.0;
    tmp[i] = attack * (tick + ring + thump);
    if (fabs(tmp[i]) > maxAbs) maxAbs = fabs(tmp[i]);
  }
  for (size_t i = 0; i < n; ++i) out[i] = (int16_t)lround(tmp[i] / maxAbs * peak);
}

}  // namespace dep
