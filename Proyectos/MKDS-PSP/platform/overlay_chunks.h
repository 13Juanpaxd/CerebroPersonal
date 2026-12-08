#pragma once
#include "cpu.h"
int psp_overlay_chunk_register(unsigned id, const FuncEntryOv *table, unsigned count);
Func psp_overlay_chunk_acquire(uint32_t key, int *handle);
void psp_overlay_chunk_release(int handle);
