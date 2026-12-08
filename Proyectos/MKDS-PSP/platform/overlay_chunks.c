#include "overlay_chunks.h"
#include <pspkernel.h>
#include <stdio.h>
#include <string.h>

/* Pinned entries remain resident across nested dispatch and fiber switches. */
#define CACHE_SLOTS 8
typedef struct {
    unsigned id, count, active, stamp;
    SceUID module;
    const FuncEntryOv *table;
} Chunk;
static Chunk cache[CACHE_SLOTS];
static unsigned clock_stamp;
static int loading = -1;
extern void mkds_psp_etapa(const char *);

int psp_overlay_chunk_register(unsigned id, const FuncEntryOv *table, unsigned count) {
    if (loading < 0 || cache[loading].id != id || !table || !count) return -1;
    cache[loading].table = table;
    __sync_synchronize();
    cache[loading].count = count;
    return 0;
}

static Func lookup(const Chunk *c, uint32_t key, uint32_t signature) {
    unsigned lo = 0, hi = c->count;
    while (lo < hi) {
        unsigned mid = lo + (hi-lo)/2;
        if (c->table[mid].key < key) lo = mid+1; else hi = mid;
    }
    return lo < c->count && c->table[lo].key == key && c->table[lo].firma == signature ? c->table[lo].fn : NULL;
}

static int find_chunk(uint32_t key, uint32_t signature, unsigned *id) {
    FILE *f = fopen("overlay-chunks.idx", "rb");
    if (!f) return 0;
    uint32_t header[3], entry[3];
    int found = 0;
    if (fread(header,sizeof header,1,f) != 1 || header[0] != 0x3143564Fu ||
        header[1] != 1 || header[2] > 100000) { fclose(f); return 0; }
    uint32_t lo = 0, hi = header[2];
    while (lo < hi) {
        uint32_t mid = lo + (hi-lo)/2;
        if (fseek(f,12+(long)mid*12,SEEK_SET) || fread(entry,sizeof entry,1,f) != 1) break;
        if (entry[0] < key) lo = mid+1; else hi = mid;
    }
    if (fseek(f,12+(long)lo*12,SEEK_SET) == 0) {
        while (lo++ < header[2] && fread(entry,sizeof entry,1,f) == 1 && entry[0] == key) {
            if (entry[1] == signature && entry[2] < 4096) { *id=entry[2]; found=1; break; }
        }
    }
    fclose(f);
    return found;
}

static int load_chunk(unsigned id) {
    int slot = -1;
    for (int i=0;i<CACHE_SLOTS;i++) {
        if (!cache[i].module) { slot=i; break; }
        if (!cache[i].active && (slot<0 || cache[i].stamp < cache[slot].stamp)) slot=i;
    }
    if (slot < 0 || loading >= 0) { mkds_psp_etapa("CHUNK: todas las partes fijadas por llamadas activas"); return -1; }
    Chunk *c=&cache[slot];
    char log[160], path[48];
    if (c->module) {
        snprintf(log,sizeof log,"CHUNK evict id=%u active=%u",c->id,c->active);
        mkds_psp_etapa(log);
        int status=0;
        int result=sceKernelStopModule(c->module,0,NULL,&status,NULL);
        if (result<0 || sceKernelUnloadModule(c->module)<0) {
            mkds_psp_etapa("CHUNK: no se pudo descargar parte inactiva"); return -1;
        }
        memset(c,0,sizeof *c);
    }
    snprintf(path,sizeof path,"ovc_%03u.prx",id);
    snprintf(log,sizeof log,"CHUNK load id=%u slot=%d file=%s",id,slot,path);
    mkds_psp_etapa(log);
    SceUID module=sceKernelLoadModule(path,0,NULL);
    if (module<0) {
        snprintf(log,sizeof log,"CHUNK LoadModule fallo=%08X",(unsigned)module);mkds_psp_etapa(log);return -1;
    }
    c->id=id; c->module=module; loading=slot;
    int status=0;
    int result=sceKernelStartModule(module,0,NULL,&status,NULL);
    for (unsigned n=0;result>=0 && n<3000 && !c->count;n++) sceKernelDelayThread(1000);
    // Entry publishes the table immediately before ExitDeleteThread.
    sceKernelDelayThread(20000);
    loading=-1;
    if (result<0 || !c->count) {
        snprintf(log,sizeof log,"CHUNK registro fallo id=%u start=%08X",id,(unsigned)result);mkds_psp_etapa(log);
        // Keep possibly running code resident on an uncertain start result.
        c->active=1; return -1;
    }
    snprintf(log,sizeof log,"CHUNK ready id=%u funcs=%u",id,c->count);mkds_psp_etapa(log);
    return slot;
}

Func psp_overlay_chunk_acquire(uint32_t key, int *handle) {
    *handle=-1;
    uint32_t a=key&~1u;
    if (a<0x02000000u || a>0x023FFFFCu) return NULL;
    uint32_t signature=rd16_9(a)|(rd16_9(a+2)<<16);
    for (int i=0;i<CACHE_SLOTS;i++) {
        Func f=lookup(&cache[i],key,signature);
        if (f) { ++cache[i].active;cache[i].stamp=++clock_stamp;*handle=i;return f; }
    }
    unsigned id;
    if (!find_chunk(key,signature,&id)) return NULL;
    int slot=load_chunk(id);
    if (slot<0) return NULL;
    Func f=lookup(&cache[slot],key,signature);
    if (f) { ++cache[slot].active;cache[slot].stamp=++clock_stamp;*handle=slot; }
    return f;
}

void psp_overlay_chunk_release(int handle) {
    if (handle>=0 && handle<CACHE_SLOTS && cache[handle].active) --cache[handle].active;
}
