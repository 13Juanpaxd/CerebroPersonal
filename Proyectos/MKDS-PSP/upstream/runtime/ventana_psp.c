#include "video.h"
#include "input.h"
#include "presentation.h"
#include <pspctrl.h>
#include <pspkernel.h>
#include <stdint.h>
#include <stdio.h>

#define PSP_FRAME_PIXELS (256u * 192u)
volatile uint16_t g_keyinput = 0x3ff;
volatile uint16_t g_keyxy = 3;
volatile int g_lapiz, g_lapiz_x, g_lapiz_y;

static MkdsInput psp_input;
static uint32_t intermedia_dummy;
volatile uint32_t g_psp_present_count, g_psp_top_hash, g_psp_bottom_hash;
static volatile int psp_exit_requested;

static void psp_captura(const uint32_t *top, const uint32_t *bottom) {
    FILE *f = fopen("mkds-screens.ppm", "wb");
    if (!f) return;
    fprintf(f, "P6\n256 384\n255\n");
    unsigned char row[256 * 3];
    for (unsigned y = 0; y < 384; ++y) {
        const uint32_t *pixels = y < 192 ? top + y * 256 : bottom + (y - 192) * 256;
        for (unsigned x = 0; x < 256; ++x) {
            row[x * 3] = (unsigned char)(pixels[x] >> 16);
            row[x * 3 + 1] = (unsigned char)(pixels[x] >> 8);
            row[x * 3 + 2] = (unsigned char)pixels[x];
        }
        if (fwrite(row, 1, sizeof row, f) != sizeof row) break;
    }
    fclose(f);
}

static int psp_on_exit(int arg1, int arg2, void *argp) {
    (void)arg1;
    (void)arg2;
    (void)argp;
    psp_exit_requested = 1;
    /* The DS emulation loop may be stuck before ventana_mensajes(); exit here
       as well so HOME remains usable even when the emulated frame stops. */
    sceKernelExitGame();
    return 0;
}

static int psp_callback_thread(SceSize args, void *argp) {
    (void)args;
    (void)argp;
    sceKernelRegisterExitCallback(sceKernelCreateCallback("MKDS Exit", psp_on_exit, NULL));
    for (;;) sceKernelSleepThreadCB();
    return 0;
}

int ventana_registra_salida(void) {
    SceUID thread = sceKernelCreateThread("MKDS Callback", psp_callback_thread,
                                          0x11, 0x1000, 0, NULL);
    if (thread < 0) return 0;
    if (sceKernelStartThread(thread, 0, NULL) < 0) {
        sceKernelDeleteThread(thread);
        return 0;
    }
    return 1;
}

void ventana_inicia(void) {
    mkds_input_init(&psp_input);
    sceCtrlSetSamplingCycle(0);
    sceCtrlSetSamplingMode(PSP_CTRL_MODE_ANALOG);
    mkds_display_init();
}

static void psp_presenta(const uint32_t *top, const uint32_t *bottom) {
    uint32_t top_hash = 2166136261u, bottom_hash = 2166136261u;
    for (unsigned i = 0; i < PSP_FRAME_PIXELS; i += 193) {
        top_hash = (top_hash ^ top[i]) * 16777619u;
        bottom_hash = (bottom_hash ^ bottom[i]) * 16777619u;
    }
    g_psp_top_hash = top_hash;
    g_psp_bottom_hash = bottom_hash;
    static uint64_t last_capture;
    static uint32_t saved_top, saved_bottom;
    uint64_t now = sceKernelGetSystemTimeWide();
    if ((!last_capture || now - last_capture >= 10000000u) &&
        (!last_capture || top_hash != saved_top || bottom_hash != saved_bottom)) {
        psp_captura(top, bottom);
        last_capture = now;
        saved_top = top_hash; saved_bottom = bottom_hash;
    }
    g_psp_present_count++;
    mkds_display_draw(top, bottom, psp_input.bottom_screen);
    mkds_display_present();
}

void ventana_muestra(const uint32_t *top, const uint32_t *bottom) {
    psp_presenta(top, bottom);
}

void ventana_muestra_en(const uint32_t *top, const uint32_t *bottom, int64_t ts) {
    (void)ts;
    psp_presenta(top, bottom);
}

uint32_t *ventana_reserva_intermedia(void) { return &intermedia_dummy; }

void ventana_publica_intermedia(int64_t ts) {
    (void)ts;
}

int64_t ventana_reloj(void) { return (int64_t)sceKernelGetSystemTimeWide(); }

void ventana_mensajes(void) {
    if (psp_exit_requested) sceKernelExitGame();
    SceCtrlData pad;
    // Polling hardware must not wait for the PSP controller's next sample:
    // actualiza() can call this while either translated CPU is running.
    if (sceCtrlPeekBufferPositive(&pad, 1) > 0) {
        mkds_input_update(&psp_input, pad.Buttons);
        g_keyinput = psp_input.keyinput;
        g_keyxy = psp_input.keyxy;
    }
    g_lapiz = g_lapiz_x = g_lapiz_y = 0;
}

void ventana_titulo_fps(int fps, int fps3d) { (void)fps; (void)fps3d; }
void ventana_guarda_bmp(const char *ruta) { (void)ruta; }
