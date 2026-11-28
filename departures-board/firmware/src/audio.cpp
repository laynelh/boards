#include "audio.h"

#include <Arduino.h>
#include <departures_core.h>
#include <driver/i2s.h>

#include "config.h"

// Clacks are synthesised at boot (lib/departures_core synthClack), a few variants so repeats don't sound
// identical. To use a recorded sample instead, replace kVariants with a 16 kHz mono int16 array.
namespace {
constexpr int kVariants = 4;
constexpr int kClackLen = AUDIO_RATE * CLACK_MS / 1000;
int16_t* clacks[kVariants];
QueueHandle_t queue;
volatile bool muted = false;

struct Job {
  uint16_t count;
  uint16_t spreadMs;
};

void ampOn(bool on) { digitalWrite(PIN_AMP_SD, on ? HIGH : LOW); }

void task(void*) {
  // mix buffer for one job: up to ~1.2 s of audio
  const int maxLen = AUDIO_RATE * 12 / 10;
  int32_t* mix = (int32_t*)ps_malloc(maxLen * sizeof(int32_t));
  int16_t* out = (int16_t*)malloc(256 * 2 * sizeof(int16_t));
  dep::Rng rng(esp_random());
  Job job;
  for (;;) {
    if (xQueueReceive(queue, &job, portMAX_DELAY) != pdTRUE) continue;
    if (muted || job.count == 0) continue;
    const int spread = AUDIO_RATE * job.spreadMs / 1000;
    const int len = min(maxLen, spread + kClackLen);
    memset(mix, 0, len * sizeof(int32_t));
    for (int k = 0; k < job.count; ++k) {
      const int start = job.count == 1 ? 0 : (spread * k / job.count) + rng.below(AUDIO_RATE / 200 + 1);
      const int16_t* s = clacks[rng.below(kVariants)];
      for (int i = 0; i < kClackLen && start + i < len; ++i) mix[start + i] += s[i];
    }
    ampOn(true);
    delay(2);
    for (int i = 0; i < len; i += 256) {
      const int n = min(256, len - i);
      for (int j = 0; j < n; ++j) {
        int32_t v = mix[i + j];
        v = v > 32767 ? 32767 : (v < -32768 ? -32768 : v);
        out[2 * j] = out[2 * j + 1] = (int16_t)v;     // same sample on L and R
      }
      size_t written;
      i2s_write(I2S_NUM_0, out, n * 2 * sizeof(int16_t), &written, portMAX_DELAY);
    }
    i2s_zero_dma_buffer(I2S_NUM_0);
    if (uxQueueMessagesWaiting(queue) == 0) {
      delay(60);
      ampOn(false);
    }
  }
}
}  // namespace

namespace audio {

void begin() {
  pinMode(PIN_AMP_SD, OUTPUT);
  ampOn(false);
  const int16_t peak = (int16_t)((int32_t)VOLUME_SAFE_PEAK * VOLUME_PERCENT / 100);
  for (int v = 0; v < kVariants; ++v) {
    clacks[v] = (int16_t*)malloc(kClackLen * sizeof(int16_t));
    dep::synthClack(clacks[v], kClackLen, AUDIO_RATE, 1234 + v * 7919, peak);
  }
  i2s_config_t cfg = {};
  cfg.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
  cfg.sample_rate = AUDIO_RATE;
  cfg.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  cfg.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
  cfg.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  cfg.dma_buf_count = 6;
  cfg.dma_buf_len = 256;
  cfg.tx_desc_auto_clear = true;
  i2s_driver_install(I2S_NUM_0, &cfg, 0, nullptr);
  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = PIN_I2S_BCLK;
  pins.ws_io_num = PIN_I2S_LRCLK;
  pins.data_out_num = PIN_I2S_DIN;
  pins.data_in_num = I2S_PIN_NO_CHANGE;
  i2s_set_pin(I2S_NUM_0, &pins);
  queue = xQueueCreate(16, sizeof(Job));
  xTaskCreatePinnedToCore(task, "audio", 4096, nullptr, 3, nullptr, 0);
}

void clack(int count, int spreadMs) {
  if (muted || count <= 0) return;
  Job j{(uint16_t)min(count, 22), (uint16_t)spreadMs};
  xQueueSend(queue, &j, 0);
}

void setMuted(bool m) { muted = m; }

}  // namespace audio
