#ifndef MKDS_PSP_INPUT_H
#define MKDS_PSP_INPUT_H
#include <stdint.h>
/* Native PSP button masks, kept independent of the SDK for host tests. */
enum { PAD_SELECT=1, PAD_START=8, PAD_UP=0x10, PAD_RIGHT=0x20,
       PAD_DOWN=0x40, PAD_LEFT=0x80, PAD_L=0x100, PAD_R=0x200,
       PAD_TRIANGLE=0x1000, PAD_CIRCLE=0x2000, PAD_CROSS=0x4000,
       PAD_SQUARE=0x8000 };
typedef struct {
    uint16_t keyinput, keyxy;
    int bottom_screen;
    int touch_down, touch_x, touch_y;
    int combo_latched;
} MkdsInput;
void mkds_input_init(MkdsInput *state);
void mkds_input_update(MkdsInput *state, uint32_t buttons);
#endif
