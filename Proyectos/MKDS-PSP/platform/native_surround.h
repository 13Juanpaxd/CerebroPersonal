#pragma once
#include <stdint.h>
/* len is even and >= 4; buffers contain len/2 samples, history two s32 values. */
void mkds_surround_native(int16_t *left, int16_t *right, uint32_t len, int32_t history[2]);
