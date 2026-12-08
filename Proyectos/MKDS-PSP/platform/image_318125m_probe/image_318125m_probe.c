#include <pspkernel.h>
#include <pspdebug.h>
#include <pspsysmem.h>
#include <stdio.h>
#include <stdint.h>

PSP_MODULE_INFO("MKDS Image 31.8125M Probe", 0, 1, 0);
PSP_MAIN_THREAD_ATTR(THREAD_ATTR_USER | THREAD_ATTR_VFPU);
PSP_HEAP_SIZE_KB(1024);

#define REPORT "ms0:/PSP/GAME/MKDS_IMAGE_31_8125M_PROBE/report.txt"
#define STATIC_BSS_BYTES 14062184u
#define PAGE_BYTES 4096u

extern const volatile uint8_t mkds_payload_start[];
extern const volatile uint8_t mkds_payload_end[];
static volatile uint8_t resident_bss[STATIC_BSS_BYTES];
static volatile int running = 1;

static void log_stage(const char *stage, uint32_t checksum) {
    FILE *f = fopen(REPORT, "a");
    if (!f) return;
    fprintf(f, "%s: free=%u max=%u payload=%u bss=%u checksum=%08X\n", stage,
            (unsigned)sceKernelTotalFreeMemSize(),
            (unsigned)sceKernelMaxFreeMemSize(),
            (unsigned)(mkds_payload_end - mkds_payload_start),
            (unsigned)STATIC_BSS_BYTES, (unsigned)checksum);
    fclose(f);
}

static int on_exit(int a, int b, void *p) {
    (void)a; (void)b; (void)p;
    running = 0;
    return 0;
}

static int callback_thread(SceSize args, void *argp) {
    (void)args; (void)argp;
    SceUID cb = sceKernelCreateCallback("Image 31.8125M Exit", on_exit, NULL);
    if (cb >= 0) sceKernelRegisterExitCallback(cb);
    for (;;) sceKernelSleepThreadCB();
    return 0;
}

int main(void) {
    pspDebugScreenInit();
    log_stage("main entered; 31.8125 MiB initialized ELF loaded", 0);

    SceUID thread = sceKernelCreateThread("Image 31.8125M Callback", callback_thread,
                                          0x11, 0x1000, THREAD_ATTR_USER, NULL);
    int callback_result = thread < 0 ? (int)thread : sceKernelStartThread(thread, 0, NULL);

    pspDebugScreenPrintf("MKDS 31.8125 MiB IMAGE PROBE\n\n");
    pspDebugScreenPrintf("31.8125 MiB initialized payload\n");
    pspDebugScreenPrintf("~13.4 MiB static BSS\n");
    pspDebugScreenPrintf("Callback thread: %d\n", callback_result);
    pspDebugScreenPrintf("Checking payload and touching BSS...\n");

    uint32_t checksum = 2166136261u;
    uint32_t payload_size = (uint32_t)(mkds_payload_end - mkds_payload_start);
    for (uint32_t i = 0; i < payload_size; i += PAGE_BYTES)
        checksum = (checksum ^ mkds_payload_start[i]) * 16777619u;
    for (unsigned i = 0; i < STATIC_BSS_BYTES; i += PAGE_BYTES)
        resident_bss[i] = (uint8_t)(i >> 12);
    log_stage("payload sampled; BSS pages touched", checksum);

    pspDebugScreenPrintf("\nImage loaded and checked. HOME exits.\n");
    while (running) sceKernelDelayThreadCB(100000);
    log_stage("HOME callback received", checksum);
    sceKernelExitGame();
    return 0;
}
