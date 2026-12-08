TARGET = mkds_image_31875m_probe
OBJS = image_31875m_probe.o embedded_payload.o
CFLAGS = -O2 -G0 -Wall -Wextra -std=c11 -fno-lto
EXTRA_TARGETS = EBOOT.PBP
PSP_EBOOT_TITLE = MKDS PSP Image 31.875M Probe
PSPSDK = $(shell psp-config --pspsdk-path)
include $(PSPSDK)/lib/build.mak

embedded_payload.o: embedded_payload.S ../../build/image_31875m_probe/payload.bin
