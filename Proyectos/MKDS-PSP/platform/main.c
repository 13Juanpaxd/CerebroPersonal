#include <pspkernel.h>
#include <pspctrl.h>
#include <pspdebug.h>
#include <pspdisplay.h>
#include <pspsysmem.h>
#include <stdio.h>
#include "input.h"
#include "presentation.h"
PSP_MODULE_INFO("MKDS PSP Platform Test", 0, 0, 2);
PSP_MAIN_THREAD_ATTR(THREAD_ATTR_USER | THREAD_ATTR_VFPU);
PSP_HEAP_SIZE_KB(1024);
static volatile int running=1;
static uint32_t top[DS_WIDTH*DS_HEIGHT],bottom[DS_WIDTH*DS_HEIGHT];
static int on_exit(int a, int b, void *p) { (void)a; (void)b; (void)p; running=0; return 0; }
static int callbacks(SceSize n, void *p) {
    (void)n; (void)p;
    sceKernelRegisterExitCallback(sceKernelCreateCallback("Exit", on_exit, 0));
    sceKernelSleepThreadCB(); return 0;
}
int main(void) {
    int thread=sceKernelCreateThread("Callbacks", callbacks, 0x11, 4096, 0, 0);
    if(thread>=0) sceKernelStartThread(thread, 0, 0);
    mkds_display_init();
    sceCtrlSetSamplingCycle(0);
    sceCtrlSetSamplingMode(PSP_CTRL_MODE_DIGITAL);
    MkdsInput input; mkds_input_init(&input);
    unsigned free_memory=sceKernelTotalFreeMemSize();
    unsigned max_block=sceKernelMaxFreeMemSize();
    FILE *log=fopen("platform-report.txt","w");
    if(log) {
        fprintf(log,"MKDS PSP stage 2 platform test. Not the game.\nFree partition bytes: %u\nLargest block: %u\nStatic test images: %u\nTexture: 262144 bytes\nGU framebuffer VRAM: 1114112 bytes\n",
            free_memory,max_block,(unsigned)(sizeof(top)+sizeof(bottom)));
        fclose(log);
    }
    for(int y=0;y<DS_HEIGHT;y++) for(int x=0;x<DS_WIDTH;x++) {
        int i=y*DS_WIDTH+x;
        int grid=(x%32==0 || y%32==0);
        top[i]=grid?0xffffff:((x<85)?0xff0000:(x<170)?0x00ff00:0x0000ff);
        bottom[i]=grid?0xffffff:(((x/16+y/16)%2)?0x802080:0x208080);
    }
    while(running) {
        SceCtrlData pad; sceCtrlReadBufferPositive(&pad,1);
        mkds_input_update(&input,pad.Buttons);
        mkds_display_draw(top,bottom,input.bottom_screen);
        pspDebugScreenSetXY(0,0);
        pspDebugScreenPrintf("MKDS PSP - ETAPA 2 / PATRONES DE PRUEBA\n");
        pspDebugScreenPrintf("NO ejecuta Mario Kart DS.\n");
        pspDebugScreenPrintf("Pantalla seleccionada: %-10s\n",input.bottom_screen?"INFERIOR":"SUPERIOR");
        pspDebugScreenPrintf("SELECT + R: alternar (soltar ambos para repetir)\n\n");
        pspDebugScreenPrintf("Cruceta = cruceta DS    X = A    Circulo = B\n");
        pspDebugScreenPrintf("Triangulo = X    Cuadrado = Y    L/R = L/R\n");
        pspDebugScreenPrintf("START/SELECT = START/SELECT\n\n");
        pspDebugScreenPrintf("DS KEYINPUT: %03X   KEYXY: %X\n",input.keyinput,input.keyxy);
        pspDebugScreenPrintf("Tactil: desactivado (%d)\n\n",input.touch_down);
        pspDebugScreenPrintf("RAM libre: %u KiB  Bloque: %u KiB\n",free_memory/1024,max_block/1024);
        pspDebugScreenPrintf("HOME: salir\n");
        mkds_display_present();
    }
    mkds_display_shutdown();
    sceKernelExitGame(); return 0;
}
