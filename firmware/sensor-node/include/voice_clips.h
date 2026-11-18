#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define VOICE_SAMPLE_RATE_HZ 16000
#define VOICE_CLIP_COUNT     12

typedef struct {
    const int16_t *samples;
    uint32_t sample_count;
} voice_clip_t;

extern const voice_clip_t VOICE_CLIPS[VOICE_CLIP_COUNT];

#ifdef __cplusplus
}
#endif
