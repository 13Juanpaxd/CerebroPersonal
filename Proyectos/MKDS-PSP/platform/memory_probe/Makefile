TARGET = mkds_memory_probe
OBJS = memory_probe.o
CFLAGS = -O2 -G0 -Wall -Wextra -std=c11 -fno-lto
EXTRA_TARGETS = EBOOT.PBP
PSP_EBOOT_TITLE = MKDS PSP Memory Probe
PSPSDK = $(shell psp-config --pspsdk-path)
include $(PSPSDK)/lib/build.mak
