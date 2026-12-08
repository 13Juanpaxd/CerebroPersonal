TARGET = mkds_image_3175m_probe
OBJS = image_3175m_probe.o embedded_payload.o
CFLAGS = -O2 -G0 -Wall -Wextra -std=c11 -fno-lto
EXTRA_TARGETS = EBOOT.PBP
PSP_EBOOT_TITLE = MKDS PSP Image 31.75M Probe
PSPSDK = $(shell psp-config --pspsdk-path)
include $(PSPSDK)/lib/build.mak

embedded_payload.o: embedded_payload.S ../../build/image_3175m_probe/payload.bin
