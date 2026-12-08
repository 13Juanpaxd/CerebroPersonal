#ifndef MKDS_ROM_READER_H
#define MKDS_ROM_READER_H
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#define MKDS_ROM_PAGE 65536u
#ifdef __PSP__
#define MKDS_ROM_SLOTS 2u
#else
#define MKDS_ROM_SLOTS 4u
#endif
typedef struct {
    FILE *file;
    uint32_t size, page[MKDS_ROM_SLOTS];
    unsigned next;
    unsigned char valid[MKDS_ROM_SLOTS];
    unsigned char cache[MKDS_ROM_SLOTS][MKDS_ROM_PAGE];
} MkdsRom;
/* Caller-owned, not thread safe. Use a static instance, not a small PSP stack. */
int mkds_rom_open(MkdsRom *rom, const char *path);
int mkds_rom_read(MkdsRom *rom, uint32_t offset, void *out, size_t count);
/* Adaptador para runtime/ds.h: devuelve bytes copiados o 0 al fallar. */
size_t mkds_rom_read_callback(void *ctx, uint32_t offset, void *out, size_t count);
void mkds_rom_close(MkdsRom *rom);
#endif
