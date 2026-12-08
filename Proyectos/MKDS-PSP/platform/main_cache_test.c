#include <pspkernel.h>
#include <pspctrl.h>
#include <pspdebug.h>
#include <pspsysmem.h>
#include <stdio.h>
#include <stdint.h>
#include "rom_reader.h"

PSP_MODULE_INFO("MKDS PSP ROM Cache Test", 0, 0, 2);
PSP_MAIN_THREAD_ATTR(THREAD_ATTR_USER | THREAD_ATTR_VFPU);
PSP_HEAP_SIZE_KB(1024);

static volatile int running = 1;
static int on_exit(int a, int b, void *p) { (void)a; (void)b; (void)p; running = 0; return 0; }
static int callbacks(SceSize n, void *p) {
    (void)n; (void)p;
    sceKernelRegisterExitCallback(sceKernelCreateCallback("Exit", on_exit, 0));
    sceKernelSleepThreadCB();
    return 0;
}

int main(void) {
    int thread = sceKernelCreateThread("Callbacks", callbacks, 0x11, 4096, 0, 0);
    if (thread >= 0) sceKernelStartThread(thread, 0, 0);
    pspDebugScreenInit();
    sceCtrlSetSamplingCycle(0);
    sceCtrlSetSamplingMode(PSP_CTRL_MODE_DIGITAL);

    static MkdsRom rom;
    int open = mkds_rom_open(&rom, "mkds.nds");
    if (open != 0) open = mkds_rom_open(&rom, "rom/mkds.nds");
    FILE *log = fopen("rom-cache-report.txt", "w");
    unsigned free_before = sceKernelTotalFreeMemSize();
    unsigned max_before = sceKernelMaxFreeMemSize();
    uint8_t block[4096];
    uint32_t checksum = 2166136261u;
    unsigned reads = 0;
    int ok = open == 0;
    if (ok) {
        /* Read every 64 KiB page boundary without retaining the ROM. */
        for (uint32_t off = 0; off < rom.size; off += 65536u) {
            size_t n = rom.size - off;
            if (n > sizeof(block)) n = sizeof(block);
            if (mkds_rom_read_callback(&rom, off, block, n) != n) { ok = 0; break; }
            for (size_t i = 0; i < n; ++i) checksum = (checksum ^ block[i]) * 16777619u;
            reads++;
        }
    }
    unsigned free_after = sceKernelTotalFreeMemSize();
    unsigned max_after = sceKernelMaxFreeMemSize();
    if (log) {
        fprintf(log, "MKDS PSP stage 3 ROM cache test. Not the game.\n");
        fprintf(log, "Open: %s\nROM bytes: %u\nPage cache: %u bytes\nReads: %u\nChecksum: %08X\n",
                ok ? "yes" : "no", (unsigned)rom.size, (unsigned)sizeof(rom.cache), reads, (unsigned)checksum);
        fprintf(log, "Free before: %u\nLargest before: %u\nFree after: %u\nLargest after: %u\n",
                free_before, max_before, free_after, max_after);
        fclose(log);
    }
    while (running) {
        SceCtrlData pad;
        sceCtrlReadBufferPositive(&pad, 1);
        pspDebugScreenSetXY(0, 0);
        pspDebugScreenPrintf("MKDS PSP - ETAPA 3 / CACHE DE ROM\n\n");
        pspDebugScreenPrintf("ROM: %s\n", ok ? "abierta y leida" : "NO encontrada o error");
        pspDebugScreenPrintf("Tamano: %u bytes\nPaginas leidas: %u\nChecksum: %08X\n\n",
                             (unsigned)rom.size, reads, (unsigned)checksum);
        pspDebugScreenPrintf("Cache estatica: %u KiB\nRAM antes: %u KiB\nRAM despues: %u KiB\n\n",
                             (unsigned)(sizeof(rom.cache) / 1024), free_before / 1024, free_after / 1024);
        pspDebugScreenPrintf("Copia mkds.nds junto a EBOOT.PBP\nHOME: salir\n");
        sceKernelDelayThread(100000);
        (void)pad;
    }
    mkds_rom_close(&rom);
    sceKernelExitGame();
    return 0;
}
