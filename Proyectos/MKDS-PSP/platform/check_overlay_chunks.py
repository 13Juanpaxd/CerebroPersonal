"""Exercise the real cache with mocked PSP module calls, not real module execution."""
from pathlib import Path
import os
import subprocess
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'build/overlay-cache-check'
out.mkdir(parents=True,exist_ok=True)
(out/'pspkernel.h').write_text('''#pragma once
typedef int SceUID;
int sceKernelLoadModule(const char *,int,void *);
int sceKernelStartModule(int,unsigned,void *,int *,void *);
int sceKernelStopModule(int,unsigned,void *,int *,void *);
int sceKernelUnloadModule(int);
int sceKernelDelayThread(unsigned);
''')
(out/'test.c').write_text(r'''
#include "overlay_chunks.h"
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
uint8_t g_main[0x400000],g_itcm[0x8000],g_dtcm[0x4000];uint32_t g_dtcm_base=0x027e0000;
uint32_t mem_rd16(uint32_t a){(void)a;abort();}
uint32_t mem_rd32(uint32_t a){(void)a;abort();}
void mem_wr32(uint32_t a,uint32_t v){(void)a;(void)v;abort();}
void mkds_psp_etapa(const char *s){(void)s;}
static void fn(Cpu *c){(void)c;}
static FuncEntryOv tables[9];static int unloads,last_unload=-1,loads;
int sceKernelLoadModule(const char *p,int flags,void *opt){unsigned id;(void)flags;(void)opt;assert(sscanf(p,"ovc_%u.prx",&id)==1 && id<9);++loads;return 100+(int)id;}
int sceKernelStartModule(int m,unsigned n,void *p,int *s,void *opt){(void)n;(void)p;(void)opt;*s=0;return psp_overlay_chunk_register((unsigned)m-100,&tables[m-100],1);}
int sceKernelStopModule(int m,unsigned n,void *p,int *s,void *opt){(void)m;(void)n;(void)p;(void)opt;*s=0;return 0;}
int sceKernelUnloadModule(int m){++unloads;last_unload=m-100;return 0;}
int sceKernelDelayThread(unsigned t){(void)t;return 0;}
int main(void){
 FILE *f=fopen("overlay-chunks.idx","wb");assert(f);uint32_t h[]={0x3143564f,1,9};assert(fwrite(h,sizeof h,1,f)==1);
 for(unsigned i=0;i<9;i++){
  tables[i]=(FuncEntryOv){0x02001001+i*4,fn,0x12340000+i};
  uint32_t e[]={tables[i].key,tables[i].firma,i};assert(fwrite(e,sizeof e,1,f)==1);
  wr32_9(tables[i].key&~1u,tables[i].firma);
 }fclose(f);
 assert(psp_overlay_chunk_register(0,tables,1)==-1);
 int handles[9];
 for(unsigned i=0;i<8;i++)assert(psp_overlay_chunk_acquire(tables[i].key,&handles[i])==fn);
 int hit;assert(psp_overlay_chunk_acquire(tables[0].key,&hit)==fn);assert(hit==handles[0] && loads==8);
 assert(!psp_overlay_chunk_acquire(tables[8].key,&handles[8]) && unloads==0);
 psp_overlay_chunk_release(handles[0]); // Nested reference still pins module 0.
 assert(!psp_overlay_chunk_acquire(tables[8].key,&handles[8]) && unloads==0);
 psp_overlay_chunk_release(hit);
 assert(psp_overlay_chunk_acquire(tables[8].key,&handles[8])==fn);
 assert(unloads==1 && last_unload==0 && loads==9);
 for(unsigned i=1;i<9;i++)psp_overlay_chunk_release(handles[i]);
 wr32_9(tables[1].key&~1u,0xabcdef01);assert(!psp_overlay_chunk_acquire(tables[1].key,&hit));
 assert(!psp_overlay_chunk_acquire(0x04000000,&hit));
 f=fopen("overlay-chunks.idx","wb");assert(f);fputc(0,f);fclose(f);
 assert(!psp_overlay_chunk_acquire(tables[0].key,&hit));
 puts("PASS: cache hits, nested pins, no active eviction, inactive eviction, signature checks, malformed index");
}
''')
tools=Path(os.environ.get('MKDS_PSP_TOOLS',r'C:\Users\Juanpa\Documents\GBATOPSP\tools'))
cc=tools/'msys64/ucrt64/bin/gcc.exe'
env=os.environ.copy();env['PATH']=str(cc.parent)+os.pathsep+env.get('PATH','')
exe=out/'check.exe'
subprocess.run([str(cc),'-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(out),
 '-I'+str(ROOT/'upstream/runtime'),'-I'+str(ROOT/'platform'),str(out/'test.c'),
 str(ROOT/'platform/overlay_chunks.c'),'-o',str(exe)],check=True,env=env)
subprocess.run([str(exe)],cwd=out,check=True,env=env)
