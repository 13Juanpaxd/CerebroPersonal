#ifndef MKDS_PRESENTATION_H
#define MKDS_PRESENTATION_H
#include <stdint.h>
enum { DS_WIDTH=256, DS_HEIGHT=192, PSP_VIEW_WIDTH=360, PSP_VIEW_HEIGHT=270,
       PSP_VIEW_X=60, PSP_VIEW_Y=1 };
/* Runtime video.c emits 0x00RRGGBB; PSP GU_PSM_8888 uses 0xAABBGGRR. */
static inline uint32_t mkds_psp_pixel(uint32_t rgb) {
    return 0xff000000u | ((rgb & 0xffu) << 16) | (rgb & 0xff00u) | ((rgb >> 16) & 0xffu);
}
static inline const uint32_t *mkds_selected_frame(const uint32_t *top,
                                                  const uint32_t *bottom, int lower) {
    return lower ? bottom : top;
}
void mkds_display_init(void);
void mkds_display_draw(const uint32_t *top, const uint32_t *bottom, int lower);
void mkds_display_present(void);
void mkds_display_shutdown(void);
#endif
