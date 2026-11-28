// Host-side tests for lib/departures_core. Build and run with `make test` in firmware/.
#include <assert.h>
#include <stdio.h>
#include <string.h>

#include <set>

#include "departures_core.h"

using namespace dep;

static int checks = 0;
#define CHECK(x)                                                         \
  do {                                                                   \
    ++checks;                                                            \
    if (!(x)) {                                                          \
      fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #x);       \
      return 1;                                                          \
    }                                                                    \
  } while (0)

int main() {
  // normalizeLine
  CHECK(normalizeLine("Layne  New York   Home") == "LAYNE  NEW YORK   HOME");
  CHECK(normalizeLine("").size() == (size_t)COLS);
  CHECK(normalizeLine("abc~{}") == std::string("ABC") + std::string(19, ' '));
  CHECK(normalizeLine(std::string(40, 'x')) == std::string(22, 'X'));
  CHECK(normalizeLine("IN AIR > CASHRS")[7] == '>');

  // grid diff
  Grid a, b;
  CHECK(a == b);
  b.setRow(3, "LUCY");
  CHECK(changedRows(a, b) == (1 << 3));
  CHECK(changedTiles(a.rows[3], b.rows[3]) == 4);

  // flip frames: count, final, unchanged tiles stay, flipping tiles never show the final char early
  Rng rng(42);
  std::string from = normalizeLine("ADAM   PARK CITY  HOME");
  std::string to = normalizeLine("ADAM   AIRPORT    AWAY");
  for (int frames = 1; frames <= 3; ++frames) {
    auto f = flipFrames(from, to, frames, rng);
    CHECK((int)f.size() == frames + 1);
    CHECK(f.back() == to);
    for (int i = 0; i < frames; ++i)
      for (int c = 0; c < COLS; ++c) {
        if (from[c] == to[c]) CHECK(f[i][c] == from[c]);
        else CHECK(f[i][c] != to[c] && strchr(FLIP_CHARSET, f[i][c]));
        if (i > 0 && from[c] != to[c]) CHECK(f[i][c] != f[i - 1][c]);
      }
  }

  // quiet hours 22:00 -> 07:00 wraps midnight
  CHECK(inQuietHours(23 * 60, 22 * 60, 7 * 60));
  CHECK(inQuietHours(0, 22 * 60, 7 * 60));
  CHECK(inQuietHours(6 * 60 + 59, 22 * 60, 7 * 60));
  CHECK(!inQuietHours(7 * 60, 22 * 60, 7 * 60));
  CHECK(!inQuietHours(12 * 60, 22 * 60, 7 * 60));
  CHECK(inQuietHours(13 * 60, 12 * 60, 14 * 60));
  CHECK(!inQuietHours(13 * 60, 0, 0));

  // colours
  uint8_t r, g, bl;
  CHECK(parseHexColor("#ff6048", r, g, bl) && r == 0xff && g == 0x60 && bl == 0x48);
  CHECK(parseHexColor("A078FF", r, g, bl) && r == 0xa0 && bl == 0xff);
  CHECK(!parseHexColor("#ff60", r, g, bl));
  CHECK(!parseHexColor("#gg0000", r, g, bl));
  CHECK(!parseHexColor(nullptr, r, g, bl));

  // LED brightness: capped at 25 %, monotonic, floor in the dark
  int prev = -1;
  for (int raw = 0; raw <= 4095; raw += 15) {
    int v = ledBrightness(raw, 25);
    CHECK(v <= 63 && v >= prev);
    prev = v;
  }
  CHECK(ledBrightness(0, 25) == 6);
  CHECK(ledBrightness(4095, 25) == 63);
  CHECK(ledBrightness(99999, 25) == 63);

  // clack: right peak, decays to near silence, varies with seed
  int16_t s1[1280], s2[1280];
  synthClack(s1, 1280, 16000, 1, 12000);
  synthClack(s2, 1280, 16000, 2, 12000);
  int peak = 0, tail = 0;
  for (int i = 0; i < 1280; ++i) peak = abs(s1[i]) > peak ? abs(s1[i]) : peak;
  for (int i = 1100; i < 1280; ++i) tail = abs(s1[i]) > tail ? abs(s1[i]) : tail;
  CHECK(peak == 12000);
  CHECK(tail < 600);
  CHECK(memcmp(s1, s2, sizeof s1) != 0);

  printf("departures_core: %d checks passed\n", checks);
  return 0;
}
