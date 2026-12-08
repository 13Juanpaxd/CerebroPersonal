#include "native_surround_bridge.h"
#include "native_surround.h"

static int main_range(uint32_t a, uint32_t size) {
    return a >= 0x02000000u && a < 0x02400000u && size <= 0x02400000u - a;
}
static int overlap(uint32_t a, uint32_t n, uint32_t b, uint32_t m) {
    return a < b + m && b < a + n;
}

int mkds_surround_bridge(Cpu *c) {
    uint32_t left = c->r[0], right = c->r[1], len = c->r[2];
    uint32_t info = c->r[3], sp = c->r[13];
    if (c->id || len < 4 || len > 4096 || (len & 1) || ((left | right) & 1) ||
        (info & 3) || (sp & 3) || sp < 40 ||
        !main_range(left, len) || !main_range(right, len) || !main_range(info, 32)) return 0;
    uint32_t stack = sp - 40;
    int in_dtcm = stack >= g_dtcm_base && stack - g_dtcm_base <= 0x4000u - 40;
    if (!main_range(stack, 40) && !in_dtcm) return 0;
    // Canonical main RAM only, no aliases, device memory or overlapping operands.
    if (overlap(left,len,right,len) || overlap(left,len,info,32) || overlap(right,len,info,32) ||
        overlap(left,len,stack,40) || overlap(right,len,stack,40) || overlap(info,32,stack,40) ||
        overlap(left,len,g_dtcm_base,0x4000) || overlap(right,len,g_dtcm_base,0x4000) ||
        overlap(info,32,g_dtcm_base,0x4000) || rd32_9(0x0212F598u) != 32767u) return 0;

    int32_t history[2] = {(int32_t)rd32_9(info+24), (int32_t)rd32_9(info+28)};
    if (history[0] < -32768 || history[0] > 32767 || history[1] < -32768 || history[1] > 32767) return 0;
    int16_t saved[2];
    for (unsigned i = 0; i < 2; ++i) {
        int32_t diff = (int16_t)rd16_9(left + len - 4 + i*2) -
                       (int16_t)rd16_9(right + len - 4 + i*2);
        saved[i] = (int16_t)(diff < -32768 ? -32768 : diff > 32767 ? 32767 : diff);
    }
    // Reproduce the translated callee's stack writes and volatile return state.
    for (unsigned i = 0; i < 7; ++i) wr32_9(sp - 32 + i*4, c->r[4+i]);
    wr32_9(sp - 4, c->r[14]);
    wr16_9(stack, (uint16_t)saved[0]);
    wr16_9(stack + 2, (uint16_t)saved[1]);
    mkds_surround_native((int16_t *)(void *)(g_main + left - 0x02000000u),
                         (int16_t *)(void *)(g_main + right - 0x02000000u), len, history);
    wr32_9(info+24, (uint32_t)history[0]);
    wr32_9(info+28, (uint32_t)history[1]);
    c->r[0] = info + 4;
    c->r[1] = (uint32_t)(int32_t)saved[1];
    c->r[2] = stack;
    c->r[12] = (uint32_t)-32768;
    c->n = 0; c->z = 1; c->c = 1; c->v = 0;
    c->func = 0x0212F3F8u;
    // Bounded native work completes before yielding; keep cooperative accounting.
    c->ciclos -= len == 4 ? 4 : (int32_t)(len/2 + 1);
    if (c->ciclos < 0) cpu_tick(c);
    return 1;
}
