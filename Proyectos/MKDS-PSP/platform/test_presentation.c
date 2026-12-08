#include "presentation.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    assert(mkds_psp_pixel(0xff0000)==0xff0000ffu);
    assert(mkds_psp_pixel(0x00ff00)==0xff00ff00u);
    assert(mkds_psp_pixel(0x0000ff)==0xffff0000u);
    assert(mkds_psp_pixel(0xffffff)==0xffffffffu);
    uint32_t top[1]={1},bottom[1]={2};
    assert(mkds_selected_frame(top,bottom,0)==top);
    assert(mkds_selected_frame(top,bottom,1)==bottom);
    assert(PSP_VIEW_WIDTH*3==PSP_VIEW_HEIGHT*4);
    assert(PSP_VIEW_X*2+PSP_VIEW_WIDTH==480);
    assert(PSP_VIEW_Y*2+PSP_VIEW_HEIGHT==272);
    puts("PASS: RGB conversion, screen selection, centered 4:3 viewport");
    return 0;
}
