#include "presentation.h"
#include <pspgu.h>
#include <pspdisplay.h>
#include <pspdebug.h>
#include <pspkernel.h>
#include <stdint.h>
static unsigned int commands[4096] __attribute__((aligned(16)));
static uint32_t texture[256*256] __attribute__((aligned(16)));
static void *draw_buffer;
typedef struct { unsigned short u,v; short x,y,z; } Vertex;
void mkds_display_init(void) {
    pspDebugScreenInit();
    draw_buffer=0;
    sceGuInit();
    sceGuStart(GU_DIRECT,commands);
    sceGuDrawBuffer(GU_PSM_8888,draw_buffer,512);
    sceGuDispBuffer(480,272,(void *)(512*272*4),512);
    sceGuOffset(2048-240,2048-136);
    sceGuViewport(2048,2048,480,272);
    sceGuScissor(0,0,480,272);
    sceGuEnable(GU_SCISSOR_TEST);
    sceGuDisable(GU_DEPTH_TEST);
    sceGuDisable(GU_CULL_FACE);
    sceGuDisable(GU_BLEND);
    sceGuEnable(GU_TEXTURE_2D);
    sceGuFinish(); sceGuSync(0,0);
    sceDisplayWaitVblankStart(); sceGuDisplay(GU_TRUE);
}
void mkds_display_draw(const uint32_t *top,const uint32_t *bottom,int lower) {
    const uint32_t *src=mkds_selected_frame(top,bottom,lower);
    for(unsigned i=0;i<DS_WIDTH*DS_HEIGHT;i++) texture[i]=mkds_psp_pixel(src[i]);
    sceKernelDcacheWritebackRange(texture,sizeof(texture));
    sceGuStart(GU_DIRECT,commands);
    sceGuClearColor(0xff000000); sceGuClear(GU_COLOR_BUFFER_BIT);
    sceGuTexMode(GU_PSM_8888,0,0,0);
    sceGuTexImage(0,256,256,256,texture);
    sceGuTexFunc(GU_TFX_REPLACE,GU_TCC_RGBA);
    sceGuTexFilter(GU_NEAREST,GU_NEAREST);
    sceGuTexWrap(GU_CLAMP,GU_CLAMP);
    /* Narrow sprites avoid the PSP texture-fetch width limit. */
    for(int x=0;x<256;x+=32) {
        Vertex *v=sceGuGetMemory(2*sizeof(Vertex));
        v[0]=(Vertex){x,0,PSP_VIEW_X+x*PSP_VIEW_WIDTH/256,PSP_VIEW_Y,0};
        v[1]=(Vertex){x+32,192,PSP_VIEW_X+(x+32)*PSP_VIEW_WIDTH/256,PSP_VIEW_Y+PSP_VIEW_HEIGHT,0};
        sceGuDrawArray(GU_SPRITES,GU_TEXTURE_16BIT|GU_VERTEX_16BIT|GU_TRANSFORM_2D,2,0,v);
    }
    sceGuFinish(); sceGuSync(0,0);
    pspDebugScreenSetOffset((int)(uintptr_t)draw_buffer);
}
void mkds_display_present(void) {
    sceDisplayWaitVblankStart(); draw_buffer=sceGuSwapBuffers();
}
void mkds_display_shutdown(void) { sceGuDisplay(GU_FALSE); sceGuTerm(); }
