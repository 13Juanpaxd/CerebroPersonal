/* Freekstyle PSP display bootstrap.
 *
 * PS2RC's generic GS model does not render GIF packets.  This deliberately
 * small GE backend gives this pack a real PSP frame buffer and a stable place
 * to connect the packet decoder.  Until that decoder exists it presents a
 * restrained diagnostic frame rather than pretending that game graphics are
 * already emulated.
 */
#include "hle.h"

#ifdef __PSP__
#include <pspdisplay.h>
#include <pspgu.h>

#define FS_SCREEN_W 480
#define FS_SCREEN_H 272
#define FS_STRIDE   512
#define FS_FB_BYTES (FS_STRIDE * FS_SCREEN_H * 2)

typedef struct {
    unsigned int color;
    float x, y, z;
} FsVertex;

static unsigned int fs_list[16 * 1024] __attribute__((aligned(16)));
static int fs_started;
static int fs_draw_buffer;
static uint64_t fs_presented_frames;

static void fs_rect(int x, int y, int w, int h, unsigned int color)
{
    FsVertex v[2] = {
        { color, (float)x,     (float)y,     0.0f },
        { color, (float)(x+w), (float)(y+h), 0.0f },
    };
    sceGuDrawArray(GU_SPRITES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D,
                   2, NULL, v);
}

void freekstyle_ge_boot_init(void)
{
    if (fs_started) return;

    sceGuInit();
    sceGuStart(GU_DIRECT, fs_list);
    sceGuDrawBuffer(GU_PSM_5650, (void *)0, FS_STRIDE);
    sceGuDispBuffer(FS_SCREEN_W, FS_SCREEN_H, (void *)FS_FB_BYTES, FS_STRIDE);
    sceGuOffset(2048 - FS_SCREEN_W / 2, 2048 - FS_SCREEN_H / 2);
    sceGuViewport(2048, 2048, FS_SCREEN_W, FS_SCREEN_H);
    sceGuScissor(0, 0, FS_SCREEN_W, FS_SCREEN_H);
    sceGuEnable(GU_SCISSOR_TEST);
    sceGuDisable(GU_DEPTH_TEST);
    sceGuDisable(GU_TEXTURE_2D);
    sceGuFinish();
    sceGuSync(0, 0);
    sceGuDisplay(GU_TRUE);

    fs_started = 1;
    LOG("Freekstyle GE: PSP frame presentation enabled\n");
}

void freekstyle_ge_vsync(void)
{
    if (!fs_started) return;

    sceGuStart(GU_DIRECT, fs_list);
    sceGuDrawBuffer(GU_PSM_5650, (void *)(uintptr_t)(fs_draw_buffer * FS_FB_BYTES), FS_STRIDE);
    sceGuClearColor(0xff120b08);
    sceGuClear(GU_COLOR_BUFFER_BIT);

    /* Temporary visual heartbeat.  Packet decoding will replace these with
     * Freekstyle's actual GIF primitives. */
    fs_rect(0, 0, FS_SCREEN_W, 7, 0xff2cc8ef);
    fs_rect(0, FS_SCREEN_H - 7, FS_SCREEN_W, 7, 0xffe86b2a);
    fs_rect(26, 29, 428, 2, 0xff3a6c80);
    fs_rect(26, 241, 428, 2, 0xff3a6c80);
    fs_rect(26, 29, 2, 214, 0xff3a6c80);
    fs_rect(452, 29, 2, 214, 0xff3a6c80);
    fs_rect(43, 205, (int)(fs_presented_frames % 370), 5, 0xffd7a83b);

    sceGuFinish();
    sceGuSync(0, 0);
    sceDisplaySetFrameBuf((void *)(uintptr_t)(fs_draw_buffer * FS_FB_BYTES), FS_STRIDE,
                         PSP_DISPLAY_PIXEL_FORMAT_565, PSP_DISPLAY_SETBUF_NEXTFRAME);
    fs_draw_buffer ^= 1;
    ++fs_presented_frames;
}

void freekstyle_ge_report(void)
{
    if (fs_started)
        LOG("Freekstyle GE: presented %llu PSP frames\n", (unsigned long long)fs_presented_frames);
}

#else
void freekstyle_ge_boot_init(void) {}
void freekstyle_ge_vsync(void) {}
void freekstyle_ge_report(void) {}
#endif
