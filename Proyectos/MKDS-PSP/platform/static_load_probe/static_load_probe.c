#include <pspkernel.h>
#include <pspdebug.h>
#include <pspsysmem.h>
#include <stdio.h>
#include <stdint.h>

PSP_MODULE_INFO("MKDS Static Load Probe", 0, 1, 0);
PSP_MAIN_THREAD_ATTR(THREAD_ATTR_USER | THREAD_ATTR_VFPU);
PSP_HEAP_SIZE_KB(1024);

#define REPORT "ms0:/PSP/GAME/MKDS_STATIC_LOAD_PROBE/report.txt"
#define STATIC_BYTES (45u * 1024u * 1024u)
#define PAGE_BYTES 4096u

/* Exercise a game-sized ELF BSS, matching the resident image's RAM footprint. */
static volatile uint8_t resident_image[STATIC_BYTES];
static volatile int running = 1;

static void log_stage(const char *stage) {
    FILE *f = fopen(REPORT, "a");
    if (!f) return;
    fprintf(f, "%s: free=%u max=%u bss=%u\n", stage,
            (unsigned)sceKernelTotalFreeMemSize(),
            (unsigned)sceKernelMaxFreeMemSize(), (unsigned)STATIC_BYTES);
    fclose(f);
}

static int on_exit(int a, int b, void *p) {
    (void)a; (void)b; (void)p;
    running = 0;
    return 0;
}

static int callback_thread(SceSize args, void *argp) {
    (void)args; (void)argp;
    SceUID cb = sceKernelCreateCallback("Static Probe Exit", on_exit, NULL);
    if (cb >= 0) sceKernelRegisterExitCallback(cb);
    for (;;) sceKernelSleepThreadCB();
    return 0;
}

int main(void) {
    pspDebugScreenInit();
    log_stage("main entered; static ELF loaded");

    SceUID thread = sceKernelCreateThread("Static Probe Callback", callback_thread,
                                          0x11, 0x1000, THREAD_ATTR_USER, NULL);
    int callback_result = thread < 0 ? (int)thread : sceKernelStartThread(thread, 0, NULL);

    pspDebugScreenPrintf("MKDS STATIC ELF LOAD PROBE\n\n");
    pspDebugScreenPrintf("45 MiB static BSS + 1 MiB heap\n");
    pspDebugScreenPrintf("Callback thread: %d\n", callback_result);
    pspDebugScreenPrintf("Touching one byte per 4 KiB page...\n");

    for (unsigned i = 0; i < STATIC_BYTES; i += PAGE_BYTES)
        resident_image[i] = (uint8_t)(i >> 12);
    log_stage("static pages touched");

    pspDebugScreenPrintf("\nStatic pages touched. HOME exits.\n");
    pspDebugScreenPrintf("report.txt records entry, RAM and HOME.\n");
    while (running) sceKernelDelayThreadCB(100000);
    log_stage("HOME callback received");
    sceKernelExitGame();
    return 0;
}
