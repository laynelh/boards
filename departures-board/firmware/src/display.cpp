#include "display.h"

#include <GxEPD2_BW.h>
#include <SPI.h>
#include <U8g2_for_Adafruit_GFX.h>

#include "config.h"

using namespace dep;

// Check the class name against the GxEPD2 release you build with (src/gdey/GxEPD2_750_GDEY075T7.h).
static GxEPD2_BW<GxEPD2_750_GDEY075T7, GxEPD2_750_GDEY075T7::HEIGHT> epd(
    GxEPD2_750_GDEY075T7(PIN_EPD_CS, PIN_EPD_DC, PIN_EPD_RST, PIN_EPD_BUSY));
static U8G2_FOR_ADAFRUIT_GFX u8f;

namespace display {

void begin() {
  SPI.begin(PIN_EPD_SCK, -1, PIN_EPD_MOSI, PIN_EPD_CS);   // GxEPD2's own SPI.begin() then becomes a no-op
  epd.init(115200, true, 2, false);
  epd.setRotation(0);
  u8f.begin(epd);
  u8f.setFont(u8g2_font_logisoso42_tr);   // condensed bold, ~42 px cap height
  u8f.setFontMode(1);
  u8f.setForegroundColor(GxEPD_WHITE);
  u8f.setBackgroundColor(GxEPD_BLACK);
}

static void drawTile(int r, int c, char ch) {
  const int x = tileX(c), y = tileY(r);
  epd.fillRoundRect(x, y, TILE_W, TILE_H, 3, GxEPD_BLACK);
  if (ch != ' ') {
    char s[2] = {ch, 0};
    const int w = u8f.getUTF8Width(s);
    const int asc = u8f.getFontAscent();
    u8f.drawUTF8(x + (TILE_W - w) / 2, y + (TILE_H + asc) / 2, s);
  }
  epd.drawFastHLine(x, y + TILE_H / 2, TILE_W, GxEPD_WHITE);   // the split between the two flaps
}

static void drawRowContent(int r, const std::string& text) {
  epd.fillRect(0, r * BAND_H, epd.width(), BAND_H, GxEPD_WHITE);
  for (int c = 0; c < COLS; ++c) drawTile(r, c, text[c]);
}

void drawAll(const Grid& g) {
  epd.setFullWindow();
  epd.firstPage();
  do {
    epd.fillScreen(GxEPD_WHITE);
    for (int r = 0; r < ROWS; ++r) drawRowContent(r, g.rows[r]);
  } while (epd.nextPage());
}

void drawRow(int r, const std::string& text) {
  // UC8179 partial windows are 8-px aligned in x; a full-width band per row avoids that limit entirely
  epd.setPartialWindow(0, r * BAND_H, epd.width(), BAND_H);
  epd.firstPage();
  do {
    drawRowContent(r, text);
  } while (epd.nextPage());
}

}  // namespace display
