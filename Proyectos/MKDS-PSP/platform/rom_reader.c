#include "rom_reader.h"
#include <string.h>
#include <limits.h>
int mkds_rom_open(MkdsRom *r,const char *path) {
    memset(r,0,sizeof(*r));
    r->file=fopen(path,"rb");
    if(!r->file) return -1;
    if(fseek(r->file,0,SEEK_END)) { mkds_rom_close(r); return -1; }
    long size=ftell(r->file);
    if(size<0 || (unsigned long)size>UINT32_MAX) { mkds_rom_close(r); return -1; }
    r->size=(uint32_t)size; return 0;
}
void mkds_rom_close(MkdsRom *r) {
    if(r->file) fclose(r->file);
    r->file=NULL; r->size=0;
    memset(r->valid,0,sizeof(r->valid));
}
int mkds_rom_read(MkdsRom *r,uint32_t offset,void *out,size_t count) {
    if(!r->file || offset>r->size || count>r->size-offset || (count && !out)) return -1;
    unsigned char *dst=out;
    while(count) {
        uint32_t page=offset/MKDS_ROM_PAGE;
        unsigned slot=MKDS_ROM_SLOTS;
        for(unsigned i=0;i<MKDS_ROM_SLOTS;i++)
            if(r->valid[i] && r->page[i]==page) { slot=i; break; }
        if(slot==MKDS_ROM_SLOTS) {
            slot=r->next++%MKDS_ROM_SLOTS; r->valid[slot]=0;
            uint32_t base=page*MKDS_ROM_PAGE;
            size_t bytes=r->size-base;
            if(bytes>MKDS_ROM_PAGE) bytes=MKDS_ROM_PAGE;
            if(base>LONG_MAX || fseek(r->file,(long)base,SEEK_SET) ||
               fread(r->cache[slot],1,bytes,r->file)!=bytes) return -1;
            r->page[slot]=page; r->valid[slot]=1;
        }
        size_t in_page=offset%MKDS_ROM_PAGE;
        size_t take=MKDS_ROM_PAGE-in_page;
        if(take>count) take=count;
        memcpy(dst,r->cache[slot]+in_page,take);
        dst+=take; offset+=(uint32_t)take; count-=take;
    }
    return 0;
}
size_t mkds_rom_read_callback(void *ctx,uint32_t offset,void *out,size_t count) {
    MkdsRom *r=(MkdsRom *)ctx;
    return r && mkds_rom_read(r,offset,out,count)==0 ? count : 0;
}
