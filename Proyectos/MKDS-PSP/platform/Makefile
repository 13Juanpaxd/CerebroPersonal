TARGET = mkds_controls_test
OBJS = main.o input.o presentation.o rom_reader.o
CFLAGS = -O2 -G0 -Wall -Wextra -std=c11
CXXFLAGS = $(CFLAGS)
ASFLAGS = $(CFLAGS)
LDFLAGS = -fno-lto
LIBS = -lpspgu
EXTRA_TARGETS = EBOOT.PBP
PSP_EBOOT_TITLE = MKDS PSP - Platform Stage 2
PSPSDK = $(shell psp-config --pspsdk-path)
include $(PSPSDK)/lib/build.mak

PARAM.SFO: Makefile
input.o: input.h
main.o: input.h presentation.h
presentation.o: presentation.h
rom_reader.o: rom_reader.h
