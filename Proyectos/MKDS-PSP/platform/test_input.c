#include "input.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    MkdsInput s;
    mkds_input_init(&s);
    assert(!s.bottom_screen && s.keyinput == 0x3ff && s.keyxy == 3);
    mkds_input_update(&s, PAD_CROSS | PAD_UP | PAD_L | PAD_TRIANGLE);
    assert(!(s.keyinput & 1) && !(s.keyinput & (1<<6)) && !(s.keyinput & (1<<9)));
    assert(s.keyxy == 2);
    mkds_input_update(&s, PAD_SELECT | PAD_R | PAD_CROSS);
    assert(s.bottom_screen && (s.keyinput & (1<<2)) && (s.keyinput & (1<<8)));
    assert(!(s.keyinput & 1));
    for (int i=0; i<120; ++i) mkds_input_update(&s, PAD_SELECT | PAD_R);
    assert(s.bottom_screen);
    mkds_input_update(&s, PAD_R);
    assert(s.keyinput & (1<<8));
    mkds_input_update(&s, PAD_SELECT | PAD_R);
    assert(s.bottom_screen); /* Cannot retrigger without full release. */
    mkds_input_update(&s, 0);
    mkds_input_update(&s, PAD_SELECT | PAD_R);
    assert(!s.bottom_screen);
    for (unsigned b=0; b<65536; ++b) {
        mkds_input_update(&s, b);
        assert(!s.touch_down && !s.touch_x && !s.touch_y);
    }
    puts("PASS: button mapping, chord suppression, release latch, touch disabled");
    return 0;
}
