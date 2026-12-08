#include <pspkernel.h>
#include <pspsysmem.h>
#include <pspdebug.h>
#include <pspiofilemgr.h>
#include <stdio.h>
#include <stdlib.h>

PSP_MODULE_INFO("MKDS Memory Probe", 0, 1, 0);
PSP_MAIN_THREAD_ATTR(THREAD_ATTR_USER | THREAD_ATTR_VFPU);
PSP_HEAP_SIZE_KB(1024);

#define REPORT "ms0:/PSP/GAME/MKDS_MEMORY_PROBE/report.txt"
#define RESERVE_BYTES (45u * 1024u * 1024u)

static volatile int running = 1;
static SceUID reserve_block = -1;

static void report(const char *stage) {
    FILE *f = fopen(REPORT, "a");
    if (!f) return;
    fprintf(f, "%s: free=%u max=%u reserve=%u block=%d\n", stage,
            (unsigned)sceKernelTotalFreeMemSize(),
            (unsigned)sceKernelMaxFreeMemSize(), (unsigned)RESERVE_BYTES,
            (int)reserve_block);
    fclose(f);
}

static int on_exit(int arg1, int arg2, void *argp) {
    (void)arg1; (void)arg2; (void)argp;
    running = 0;
    return 0;
}

static int callback_thread(SceSize args, void *argp) {
    (void)args; (void)argp;
    SceUID cb = sceKernelCreateCallback("Memory Probe Exit", on_exit, NULL);
    if (cb >= 0) sceKernelRegisterExitCallback(cb);
    for (;;) sceKernelSleepThreadCB();
    return 0;
}

int main(void) {
    pspDebugScreenInit();
    sceKernelDelayThread(100000);
    report("main entered");

    SceUID thread = sceKernelCreateThread("Memory Probe Callback", callback_thread,
                                          0x11, 0x1000, THREAD_ATTR_USER, NULL);
    int thread_result = thread < 0 ? (int)thread : sceKernelStartThread(thread, 0, NULL);

    reserve_block = sceKernelAllocPartitionMemory(PSP_MEMORY_PARTITION_USER,
                                                   "MKDS Memory Probe Reserve",
                                                   PSP_SMEM_Low, RESERVE_BYTES, NULL);
    report(reserve_block >= 0 ? "45 MiB reservation succeeded" : "45 MiB reservation failed");

    pspDebugScreenPrintf("MKDS PSP MEMORY PROBE\n\n");
    pspDebugScreenPrintf("This is a diagnostic, not the game.\n");
    pspDebugScreenPrintf("Requested reserve: 45 MiB\n");
    pspDebugScreenPrintf("Reservation result: %d\n", (int)reserve_block);
    pspDebugScreenPrintf("Callback result: %d\n", thread_result);
    pspDebugScreenPrintf("Free RAM: %u KiB\n", (unsigned)(sceKernelTotalFreeMemSize()/1024));
    pspDebugScreenPrintf("Largest block: %u KiB\n\n", (unsigned)(sceKernelMaxFreeMemSize()/1024));
    pspDebugScreenPrintf("Press HOME to exit. report.txt records each stage.\n");

    while (running) sceKernelDelayThread(100000);
    report("HOME callback received");
    if (reserve_block >= 0) sceKernelFreePartitionMemory(reserve_block);
    sceKernelExitGame();
    return 0;
}
