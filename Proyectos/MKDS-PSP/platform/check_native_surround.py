"""Compare decompiled native SurroundProc with the existing translated ARM routine."""
from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / 'build/native-surround'
out.mkdir(parents=True, exist_ok=True)
source = (ROOT / 'upstream/generado/mkds/funcs_046.c').read_text(encoding='utf-8')
routine = source[source.index('void A_0212F3F8('):source.index('void A_0212F59C(')]
(out / 'translated.c').write_text('#include "cpu.h"\n' + routine, encoding='utf-8')
harness = r'''
#include "cpu.h"
#include "native_surround.h"
#include "native_surround_bridge.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>
uint8_t g_main[0x400000], g_itcm[0x8000], g_dtcm[0x4000];
uint32_t g_dtcm_base=0x027E0000;
uint32_t mem_rd16(uint32_t a){uint16_t v;assert(a>=g_dtcm_base && a+2<=g_dtcm_base+0x4000);memcpy(&v,g_dtcm+a-g_dtcm_base,2);return v;}
uint32_t mem_rd32(uint32_t a){uint32_t v;assert(a>=g_dtcm_base && a+4<=g_dtcm_base+0x4000);memcpy(&v,g_dtcm+a-g_dtcm_base,4);return v;}
void mem_wr16(uint32_t a,uint32_t v){uint16_t x=(uint16_t)v;assert(a>=g_dtcm_base && a+2<=g_dtcm_base+0x4000);memcpy(g_dtcm+a-g_dtcm_base,&x,2);}
void mem_wr32(uint32_t a,uint32_t v){assert(a>=g_dtcm_base && a+4<=g_dtcm_base+0x4000);memcpy(g_dtcm+a-g_dtcm_base,&v,4);}
void cpu_tick(Cpu *c){c->ciclos=512;}
void dispatch(Cpu *c,uint32_t t){(void)c;(void)t;abort();}
void A_0212F3F8(Cpu *c);
static uint32_t seed=0x12345678;
static uint32_t next(void){seed=seed*1664525u+1013904223u;return seed;}
int main(void){
 const uint32_t left=0x02010000,right=0x02012000,info=0x02014000;
 const unsigned sizes[]={4,6,8,32,1024,2048,4096};
 int16_t l[2048],r[2048];int32_t hist[2];
 wr32(0x0212F598,32767);
 for(unsigned run=0;run<6000;run++){
  unsigned size=sizes[run%7];
  for(unsigned i=0;i<size/2;i++){
   l[i]=(int16_t)next();r[i]=(int16_t)next();
   if(run%5==0){l[i]=i%2?INT16_MIN:INT16_MAX;r[i]=i%2?INT16_MAX:INT16_MIN;}
   wr16(left+i*2,(uint16_t)l[i]);wr16(right+i*2,(uint16_t)r[i]);
  }
  for(unsigned i=0;i<2;i++){hist[i]=(int16_t)next();wr32(info+24+i*4,(uint32_t)hist[i]);}
  Cpu c={0};c.r[0]=left;c.r[1]=right;c.r[2]=size;c.r[3]=info;
  c.r[13]=0x02018000;c.r[14]=0xFFFF0000;c.ciclos=512;
  A_0212F3F8(&c);
  mkds_surround_native(l,r,size,hist);
  for(unsigned i=0;i<size/2;i++){
   assert((uint16_t)l[i]==rd16(left+i*2));assert((uint16_t)r[i]==rd16(right+i*2));
  }
  for(unsigned i=0;i<2;i++)assert((uint32_t)hist[i]==rd32(info+24+i*4));
 }
 puts("PASS: 6000 differential SurroundProc cases, 4..4096 bytes, random and saturated samples/history");

 static uint8_t before[0x10000], expected[0x10000], dtBefore[0x4000], dtExpected[0x4000];
 for(unsigned run=0;run<2000;run++){
  for(unsigned i=0;i<sizeof before;i++)g_main[0x10000+i]=(uint8_t)(next()>>24);
  for(unsigned i=0;i<sizeof dtBefore;i++)g_dtcm[i]=(uint8_t)(next()>>24);
  for(unsigned i=0;i<2;i++)wr32(info+24+i*4,(uint32_t)(int32_t)(int16_t)next());
  Cpu initial={0};for(unsigned i=0;i<16;i++)initial.r[i]=next();
  initial.r[0]=left;initial.r[1]=right;initial.r[2]=sizes[run%7];initial.r[3]=info;
  initial.r[13]=run%2?0x027E3FF0:0x02018000;initial.r[14]=0xFFFF0000;
  initial.ctl=0x92;initial.q=run%2;initial.ciclos=100000;
  memcpy(before,g_main+0x10000,sizeof before);memcpy(dtBefore,g_dtcm,sizeof dtBefore);
  Cpu reference=initial;A_0212F3F8(&reference);
  memcpy(expected,g_main+0x10000,sizeof expected);memcpy(dtExpected,g_dtcm,sizeof dtExpected);
  memcpy(g_main+0x10000,before,sizeof before);memcpy(g_dtcm,dtBefore,sizeof dtBefore);
  Cpu native=initial;assert(mkds_surround_bridge(&native));
  if(memcmp(&native,&reference,sizeof native)){
   fprintf(stderr,"CPU mismatch case %u size %u cycles %d vs %d\n",run,initial.r[2],native.ciclos,reference.ciclos);
   for(unsigned i=0;i<16;i++)if(native.r[i]!=reference.r[i])fprintf(stderr,"r%u %08x vs %08x\n",i,native.r[i],reference.r[i]);
   abort();
  }
  assert(!memcmp(expected,g_main+0x10000,sizeof expected));assert(!memcmp(dtExpected,g_dtcm,sizeof dtExpected));
  // Rejection must not mutate state or memory.
  initial.r[1]=left;native=initial;assert(!mkds_surround_bridge(&native));assert(!memcmp(&native,&initial,sizeof native));
 }
 puts("PASS: 2000 bridge cases: complete CPU state, stack, RAM/DTCM, overlap fallback");

 Cpu valid={0};valid.r[0]=left;valid.r[1]=right;valid.r[2]=1024;valid.r[3]=info;valid.r[13]=0x027E3FF0;
 wr32(info+24,0);wr32(info+28,0);
 for(unsigned scenario=0;scenario<9;scenario++){
  Cpu bad=valid;
  switch(scenario){
   case 0:bad.r[2]=0;break;case 1:bad.r[2]=5;break;case 2:bad.r[2]=8192;break;
   case 3:bad.r[0]=0x04000000;break;case 4:bad.r[13]=left+40;break;
   case 5:bad.r[1]=right+1;break;case 6:bad.id=1;break;
   case 7:wr32(info+24,32768);break;case 8:wr32(0x0212F598,0);break;
  }
  Cpu original=bad;memcpy(before,g_main+0x10000,sizeof before);memcpy(dtBefore,g_dtcm,sizeof dtBefore);
  assert(!mkds_surround_bridge(&bad));assert(!memcmp(&bad,&original,sizeof bad));
  assert(!memcmp(before,g_main+0x10000,sizeof before));assert(!memcmp(dtBefore,g_dtcm,sizeof dtBefore));
  wr32(info+24,0);
 }
 puts("PASS: unsupported size, alignment, address, stack, CPU, history and literal rejected without mutation");


}
'''
(out / 'check.c').write_text(harness, encoding='utf-8')
tools = Path(os.environ.get('MKDS_PSP_TOOLS', r'C:\Users\Juanpa\Documents\GBATOPSP\tools'))
cc = tools / 'msys64/ucrt64/bin/gcc.exe'
env = os.environ.copy()
env['PATH'] = str(cc.parent) + os.pathsep + env.get('PATH', '')
exe = out / 'check.exe'
subprocess.run([str(cc), '-std=c11', '-O2', '-Wall', '-Wextra', '-Wno-unused-label',
               '-I' + str(ROOT / 'upstream/runtime'), '-I' + str(ROOT / 'platform'),
               str(out / 'check.c'), str(out / 'translated.c'),
               str(ROOT / 'platform/native_surround.c'), str(ROOT / 'platform/native_surround_bridge.c'), '-o', str(exe)], check=True, env=env)
subprocess.run([str(exe)], check=True, env=env)
