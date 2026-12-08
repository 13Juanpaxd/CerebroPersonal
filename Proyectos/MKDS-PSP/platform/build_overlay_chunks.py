"""Build bounded overlay-1 PRXs plus a signature-keyed disk index; no ROM data copied."""
from pathlib import Path
import json
import re
import shutil
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build

build.run('make -f Makefile.generated -j2')

out = ROOT / 'build/overlay-chunks'
out.mkdir(parents=True, exist_ok=True)
def write(path, text):
    if not path.exists() or path.read_text() != text:
        path.write_text(text)
group = ROOT / 'upstream/generado/mkds_o1'
table_text = (group / 'tabla.c').read_text()
entries = [(int(a,16), name, int(sig,16)) for a,name,sig in re.findall(
    r'\{0x([0-9A-Fa-f]+)u, (\w+), 0x([0-9A-Fa-f]+)u\}', table_text)]
bodies = {}
for path in sorted(group.glob('funcs_*.c')):
    text = path.read_text()
    matches = list(re.finditer(r'^void (\w+)\(Cpu \*c\) \{', text, re.M))
    for i,m in enumerate(matches):
        bodies[m[1]] = text[m.start():matches[i+1].start() if i+1<len(matches) else len(text)]
symbols = build.run('psp-nm -S --defined-only build/generated/mkds_o1/funcs_*.o', capture=True).stdout
sizes = {p[3]:int(p[1],16) for line in symbols.splitlines() if len(p:=line.split())==4 and p[2]=='T'}
bins = []
for entry in entries:
    size = sizes[entry[1]]
    if size > 128*1024:
        raise RuntimeError(f'Individual function too large for bounded cache: {entry[1]} ({size})')
    if not bins or bins[-1]['estimate']+size > 48*1024:
        bins.append(dict(estimate=0,entries=[]))
    bins[-1]['estimate'] += size
    bins[-1]['entries'].append(entry)
imports = sorted(set(re.findall(r'PSP_EXPORT_FUNC_HASH\((\w+)\)',
    (ROOT/'build/psp-overlays/mkds_o1/imports.exp').read_text())) - {'cpu_overlay_register'} |
    {'psp_overlay_chunk_register','psp_overlay_get_trucos'})
(out/'imports.json').write_text(json.dumps(imports,indent=2))
records=[]
results=[]
for number,chunk in enumerate(bins):
    folder=out/f'ovc_{number:03d}'
    folder.mkdir(exist_ok=True)
    table='const FuncEntryOv chunk_table[] = {\n'+''.join(
        f'{{0x{key:08X}u,{name},0x{sig:08X}u}},\n' for key,name,sig in chunk['entries'])+'};\n'
    write(folder/'code.c','#include "funcs.h"\n'+''.join(bodies[e[1]] for e in chunk['entries'])+table)
    write(folder/'entry.c',
        '#include <pspkernel.h>\n#include "funcs.h"\n'
        f'PSP_MODULE_INFO("ovc_{number:03d}",0,1,0);\n'
        'PSP_HEAP_SIZE_KB(16);\nPSP_MAIN_THREAD_STACK_SIZE_KB(16);\n'
        'uint8_t *g_overlay_main; uint32_t *g_overlay_dtcm_base,*g_overlay_trucos;\n'
        'extern uint8_t *psp_overlay_get_main(void);\n'
        'extern uint32_t *psp_overlay_get_dtcm_base(void),*psp_overlay_get_trucos(void);\n'
        'extern int psp_overlay_chunk_register(unsigned,const FuncEntryOv *,unsigned);\n'
        'extern const FuncEntryOv chunk_table[];\n'
        'int module_stop(SceSize n,void *p){(void)n;(void)p;return 0;}\n'
        'int main(void){g_overlay_main=psp_overlay_get_main();'
        'g_overlay_dtcm_base=psp_overlay_get_dtcm_base();g_overlay_trucos=psp_overlay_get_trucos();'
        f'int result=psp_overlay_chunk_register({number},chunk_table,{len(chunk["entries"])});'
        'sceKernelExitDeleteThread(result);return result;}\n')
    write(folder/'imports.exp','PSP_BEGIN_EXPORTS\nPSP_EXPORT_START(MKDS_CORE,0,0x0001)\n'+
        ''.join(f'PSP_EXPORT_FUNC_HASH({s})\n' for s in imports)+'PSP_EXPORT_END\nPSP_END_EXPORTS\n')
    write(folder/'exports.exp','PSP_BEGIN_EXPORTS\nPSP_EXPORT_START(syslib,0,0x8000)\n'
        'PSP_EXPORT_FUNC_HASH(module_start)\nPSP_EXPORT_FUNC_HASH(module_stop)\n'
        'PSP_EXPORT_VAR_HASH(module_info)\nPSP_EXPORT_END\nPSP_END_EXPORTS\n')
    write(folder/'Makefile',f'TARGET = ovc_{number:03d}\nOBJS = entry.o code.o exports.o MKDS_CORE.o\n'
        'BUILD_PRX = 1\nPRX_EXPORTS = exports.exp\nCFLAGS = -Os -G0 -std=c11 -fno-lto -DMKDS_DYNAMIC_OVERLAY\n'
        'INCDIR = ../../../upstream/runtime ../../../upstream/generado/mkds_o1\n'
        'ASFLAGS = -I$(PSPSDK)/include\nPSPSDK=$(shell psp-config --pspsdk-path)\n'
        'include $(PSPSDK)/lib/build.mak\n')
    rel=folder.relative_to(ROOT).as_posix()
    build.run(f'cd {rel} && psp-build-exports -s imports.exp && make PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev -j2')
    fields=build.run(f'psp-size {rel}/ovc_{number:03d}.elf',capture=True).stdout.splitlines()[1].split()
    resident=sum(int(x) for x in fields[:3])
    prx=folder/f'ovc_{number:03d}.prx'
    results.append(dict(id=number,functions=len(chunk['entries']),resident=resident,file_bytes=prx.stat().st_size,
                        prx=prx.relative_to(ROOT).as_posix()))
    records.extend((key,sig,number) for key,_,sig in chunk['entries'])
records.sort()
(out/'overlay-chunks.idx').write_bytes(struct.pack('<III',0x3143564F,1,len(records))+
    b''.join(struct.pack('<III',*r) for r in records))
worst_resident=sum(sorted((m['resident']+16*1024 for m in results),reverse=True)[:8])
worst_file=max(m['file_bytes'] for m in results)
if worst_resident+worst_file > 2200000:
    raise RuntimeError('Cache + largest transient PRX exceeds 2.2 MB budget (physical free ~2.9 MB)')
report=dict(overlay=1,functions=len(entries),chunks=results,
            eight_largest_with_heaps=worst_resident,largest_file=worst_file,
            limitation='Eight pinned LRU modules; refuses eviction of active code. Hardware validation required.')
(out/'report.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='chunks'},indent=2))
print(f'Built {len(results)} overlay-1 chunks')
