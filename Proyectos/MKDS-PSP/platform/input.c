#include "input.h"
#include <string.h>
void mkds_input_init(MkdsInput *s) {
    memset(s, 0, sizeof(*s));
    s->keyinput = 0x3ff;
    s->keyxy = 3;
}
void mkds_input_update(MkdsInput *s, uint32_t buttons) {
    const uint32_t combo = PAD_SELECT | PAD_R;
    if (!s->combo_latched && (buttons & combo) == combo) {
        s->bottom_screen = !s->bottom_screen;
        s->combo_latched = 1;
    }
    /* Consume the entire chord until BOTH keys have been released. */
    if (s->combo_latched) {
        if (!(buttons & combo)) s->combo_latched = 0;
        buttons &= ~combo;
    }
    s->keyinput = 0x3ff;
    s->keyxy = 3;
    static const uint32_t masks[10] = {
        PAD_CROSS, PAD_CIRCLE, PAD_SELECT, PAD_START,
        PAD_RIGHT, PAD_LEFT, PAD_UP, PAD_DOWN, PAD_R, PAD_L
    };
    for (unsigned i=0; i<10; ++i)
        if (buttons & masks[i]) s->keyinput &= (uint16_t)~(1u << i);
    if (buttons & PAD_TRIANGLE) s->keyxy &= (uint16_t)~1u;
    if (buttons & PAD_SQUARE) s->keyxy &= (uint16_t)~2u;
    s->touch_down = s->touch_x = s->touch_y = 0;
}
