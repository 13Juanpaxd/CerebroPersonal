#include <stdint.h>

/* Keep desktop-only optional services out of the native PSP runtime. */
volatile uint16_t g_guion_in = 0x3ff, g_guion_xy = 3;
volatile int g_suavizado;

int gl3d_pinta(const void *lista, int n, int tam_pp, const uint8_t *io, int wbuf,
               uint16_t *color, uint8_t *alfa, int an, int al) {
    (void)lista; (void)n; (void)tam_pp; (void)io; (void)wbuf;
    (void)color; (void)alfa; (void)an; (void)al;
    return 0; /* request the existing software rasterizer */
}

void wifi_actualiza(uint64_t ms) { (void)ms; }
void wifi_ds_empieza(uint32_t info) { (void)info; }
int wifi_ds_paso(uint32_t info, uint32_t envio, uint32_t recibe) {
    (void)info; (void)envio; (void)recibe;
    return 0;
}
void wifi_mac(uint8_t *mac) {
    static const uint8_t offline_mac[6] = {0x02, 0x4d, 0x4b, 0x44, 0x53, 0x01};
    for (unsigned i = 0; i < 6; ++i) mac[i] = offline_mac[i];
}
int wifi_orden(uint32_t dir) { (void)dir; return 0; }

void mic_pc_abre(void) { }
void mic_pc_cierra(void) { }
int16_t mic_pc_muestra(void) { return 0; }
