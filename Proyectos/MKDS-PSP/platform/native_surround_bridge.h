#pragma once
#include "cpu.h"
/* Returns zero without mutation when the native fast path cannot handle the call. */
int mkds_surround_bridge(Cpu *c);
