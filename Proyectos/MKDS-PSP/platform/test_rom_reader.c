#include "rom_reader.h"
#include <assert.h>
#include <string.h>
static MkdsRom rom;
static unsigned char got[70000],expected[70000];
int main(int argc,char **argv) {
    assert(argc==2);
    assert(mkds_rom_open(&rom,argv[1])==0 && rom.size>=sizeof(got));
    FILE *reference=fopen(argv[1],"rb"); assert(reference);
    uint32_t state=12345;
    for(unsigned i=0;i<1000;i++) {
        state=state*1664525u+1013904223u;
        uint32_t offset=state%(rom.size-sizeof(got)+1);
        assert(!fseek(reference,(long)offset,SEEK_SET));
        assert(fread(expected,1,sizeof(expected),reference)==sizeof(expected));
        assert(!mkds_rom_read(&rom,offset,got,sizeof(got)));
        assert(!memcmp(expected,got,sizeof(got)));
    }
    assert(!mkds_rom_read(&rom,rom.size,NULL,0));
    assert(mkds_rom_read(&rom,rom.size,got,1)==-1);
    assert(mkds_rom_read(&rom,UINT32_MAX,got,2)==-1);
    assert(mkds_rom_read(&rom,0,NULL,1)==-1);
    assert(mkds_rom_read_callback(&rom,1234,got,64)==64);
    assert(!mkds_rom_read(&rom,1234,expected,64));
    assert(!memcmp(got,expected,64));
    assert(mkds_rom_read_callback(NULL,0,got,1)==0);
    fclose(reference); mkds_rom_close(&rom);
    assert(mkds_rom_read(&rom,0,got,1)==-1);
    puts("PASS: 1000 random 70KB reads, page crossings, eviction, EOF and invalid ranges");
    return 0;
}
