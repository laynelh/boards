// Departures board: pins and behaviour. Pins match hardware/scripts/design.py.
#pragma once

// ---- e-paper (GDEY075T7, UC8179) on SPI
#define PIN_EPD_SCK   12
#define PIN_EPD_MOSI  11
#define PIN_EPD_CS    10
#define PIN_EPD_DC     9
#define PIN_EPD_RST   14
#define PIN_EPD_BUSY  13

// ---- audio (MAX98357A)
#define PIN_I2S_BCLK   4
#define PIN_I2S_LRCLK  5
#define PIN_I2S_DIN    6
#define PIN_AMP_SD     7      // high = on (left channel), low = shutdown

// ---- row LEDs, buttons, light sensor
#define PIN_LED_DATA  38
#define PIN_BTN_A     15
#define PIN_BTN_B     16
#define PIN_LIGHT      1      // ADC1, ALS-PT19 to 3V3 with 10k to GND

// ---- behaviour
#define DEVICE_NAME          "departures"            // MQTT client id / topic root
#define MQTT_TOPIC_ROOT      "departures"
#define TIMEZONE             "EST5EDT,M3.2.0,M11.1.0" // POSIX TZ string
#define NTP_SERVER           "pool.ntp.org"

#define QUIET_START_MIN      (22 * 60)   // 10 pm
#define QUIET_END_MIN        (7 * 60)    // 7 am
// What to do with updates during quiet hours: 0 = redraw silently right away, 1 = hold until quiet hours end
#define QUIET_DEFER_UPDATES  0

#define NIGHTLY_FULL_REFRESH_MIN (3 * 60)  // full refresh at 3 am to clear ghosting

#define FLIP_FRAMES_MIN      2       // random letters shown before the final one
#define FLIP_FRAMES_MAX      3
#define ROW_STAGGER_MS       150

#define LED_CAP_PERCENT      25      // never brighter than this
#define VOLUME_PERCENT       35      // clack loudness, percent of the safe maximum
#define VOLUME_SAFE_PEAK     16000   // ~-6 dBFS: keeps the 1 W speaker inside its rating at 9 dB gain

#define BOTH_BUTTONS_HOLD_MS 2000    // hold A+B this long to show network info
#define INFO_SCREEN_MS       10000

#define AUDIO_RATE           16000
#define CLACK_MS             80
