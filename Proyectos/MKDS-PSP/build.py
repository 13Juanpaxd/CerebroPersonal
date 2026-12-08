"""Build with the installed PSP toolchain, without PowerShell script policy changes."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import struct
import zipfile

ROOT = Path(__file__).resolve().parent
TOOLS = Path(os.environ.get('MKDS_PSP_TOOLS', r'C:\Users\Juanpa\Documents\GBATOPSP\tools'))
BASH = TOOLS / 'msys64/usr/bin/bash.exe'

def msys(path):
    p = str(path.resolve()).replace('\\', '/')
    return '/' + p[0].lower() + p[2:] if len(p)>1 and p[1]==':' else p

def run(command, capture=False):
    prefix = 'export PSPDEV=/pspdev; export PATH=/usr/bin:/pspdev/bin:$PATH; cd ' + shlex.quote(msys(ROOT)) + '; '
    return subprocess.run([str(BASH), '-lc', prefix + command], check=True,
                          text=True, capture_output=capture)

def generated():
    run('make -f Makefile.generated -j2')
    result = run('psp-size build/generated/*/*.o', capture=True)
    rows=[]
    for line in result.stdout.splitlines()[1:]:
        parts=line.split()
        if len(parts)!=6: raise ValueError(line)
        rows.append(dict(object=parts[5], text=int(parts[0]), data=int(parts[1]), bss=int(parts[2])))
    if len(rows)!=len(list((ROOT/'upstream/generado').glob('*/*.c'))):
        raise RuntimeError('Object count does not match generated source count')
    totals={key:sum(r[key] for r in rows) for key in ('text','data','bss')}
    report=dict(target='PSP 3000', route='native static recompilation', objects=len(rows),
                totals=totals, limitation='Object sections only, not a linked executable or total runtime RAM.', modules={})
    for row in rows:
        group=Path(row['object']).parent.name
        module=report['modules'].setdefault(group,dict(text=0,data=0,bss=0,objects=0))
        module['objects']+=1
        for key in ('text','data','bss'): module[key]+=row[key]
    (ROOT/'build/generated-size.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    with (ROOT/'build/generated-size.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['object','text','data','bss']); w.writeheader(); w.writerows(rows)
    print(json.dumps(report,indent=2))

def platform():
    run('make -C platform PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev -j2')
    dest=ROOT/'dist/PSP/GAME/MKDS_CONTROLS_TEST'
    dest.mkdir(parents=True,exist_ok=True)
    shutil.copy2(ROOT/'platform/EBOOT.PBP',dest/'EBOOT.PBP')
    pbp=(dest/'EBOOT.PBP').read_bytes()
    if pbp[:4]!=b'\0PBP': raise RuntimeError('Invalid PBP header')
    offsets=struct.unpack_from('<8I',pbp,8)
    if list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp): raise RuntimeError('Invalid PBP offsets')
    sfo=pbp[offsets[0]:offsets[1]]
    if b'MKDS PSP - Platform Stage 2\0' not in sfo: raise RuntimeError('Stale EBOOT title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF': raise RuntimeError('Missing executable')
    with zipfile.ZipFile(ROOT/'dist/MKDS_PSP_STAGE2_TEST.zip','w',zipfile.ZIP_DEFLATED) as archive:
        archive.write(dest/'EBOOT.PBP','PSP/GAME/MKDS_CONTROLS_TEST/EBOOT.PBP')
        archive.writestr('LEEME.txt','Prueba de plataforma nativa para PSP 3000, NO es Mario Kart DS.\n'
            'Copiar PSP/GAME/MKDS_CONTROLS_TEST a la tarjeta.\n'
            'Superior: barras RGB. Inferior: tablero de colores. SELECT+R alterna.\n'
            'Soltar ambos botones antes de alternar otra vez. HOME sale.\n'
            'El informe platform-report.txt se escribe al arrancar en el directorio de trabajo.\n')
    print('Platform test (not the game):',dest)

def tests():
    compiler=TOOLS/'msys64/ucrt64/bin/gcc.exe'
    env=os.environ.copy()
    env['PATH']=str(compiler.parent)+os.pathsep+env.get('PATH','')
    cases=[('input',['input.c','test_input.c']),
           ('presentation',['test_presentation.c']),
           ('rom_reader',['rom_reader.c','test_rom_reader.c'])]
    roms=([Path(os.environ['MKDS_PSP_ROM'])] if os.environ.get('MKDS_PSP_ROM') else list(ROOT.parent.glob('*.nds')))
    if len(roms)!=1: raise RuntimeError('Expected exactly one .nds in the ROMSREA folder')
    for name,sources in cases:
        exe=ROOT/'platform'/('test_'+name+'.exe')
        subprocess.run([str(compiler),'-std=c11','-Wall','-Wextra','-Werror',*sources,'-o',str(exe)],
                       cwd=ROOT/'platform',env=env,check=True)
        arguments=[str(exe)]+([str(roms[0])] if name=='rom_reader' else [])
        subprocess.run(arguments,cwd=ROOT/'platform',env=env,check=True)

def native_audit():
    generated()
    run('make -f Makefile.generated runtime -j2')
    run('psp-ld -r build/generated/*/*.o build/runtime-probe/*.o -o build/native-partial.o')
    symbols=run('psp-nm -u build/native-partial.o',capture=True).stdout
    (ROOT/'build/unresolved-symbols.txt').write_text(symbols,encoding='utf-8')
    size=run('psp-size build/native-partial.o',capture=True).stdout
    (ROOT/'build/native-partial-size.txt').write_text(size,encoding='utf-8')
    print(size)
    print('Relocatable link only: remaining runtime/libc symbols are listed; this is not runnable.')

def psp_core():
    run('make -f Makefile.generated -j2')
    run('make -f Makefile.psp-core PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev -j2')
    core_objects=sorted((ROOT/'build/psp-core').glob('*.o'))
    result = run('psp-size '+' '.join(shlex.quote(p.relative_to(ROOT).as_posix()) for p in core_objects), capture=True)
    rows=[]
    for line in result.stdout.splitlines()[1:]:
        parts=line.split()
        if len(parts) != 6: raise ValueError(line)
        rows.append(dict(object=parts[5], text=int(parts[0]), data=int(parts[1]), bss=int(parts[2])))
    totals={key:sum(r[key] for r in rows) for key in ('text','data','bss')}
    report=dict(target='PSP 3000', objects=len(rows), totals=totals,
                limitation='Resident PSP runtime and game code link relocatably. Overlay PRXs build and register their dispatch tables at module start, but boundary-triggered load/unload, a runnable game EBOOT, scheduler runtime validation, PSP audio, and hardware execution remain.', rows=rows)
    generated_path=ROOT/'build/generated-size.json'
    hardware_path=ROOT/'hardware-reports/psp3000-rom-cache-a33a3fee5144878c.txt'
    if generated_path.is_file() and hardware_path.is_file():
        generated_report=json.loads(generated_path.read_text(encoding='utf-8'))
        modules=generated_report['modules']
        resident_text=modules['mkds']['text']+modules['mkds7']['text']
        overlay_sizes={name:mod['text'] for name,mod in modules.items() if name.startswith('mkds_o')}
        free_match=re.search(r'^Free before: (\d+)$',hardware_path.read_text(encoding='utf-8'),re.M)
        if free_match and overlay_sizes:
            measured_free=int(free_match.group(1))
            runtime_footprint=totals['text']+totals['data']+totals['bss']
            resident_estimate=runtime_footprint+resident_text
            largest_name,largest_size=max(overlay_sizes.items(),key=lambda pair:pair[1])
            actual_overlay_path=ROOT/'build/psp-overlays.json'
            dynamic_load={}
            if actual_overlay_path.is_file():
                dynamic=json.loads(actual_overlay_path.read_text(encoding='utf-8'))
                modules=dynamic.get('modules',[])
                if modules:
                    actual=max(modules,key=lambda m:m.get('load_text_bytes',0)+
                               m.get('load_data_bytes',0)+m.get('load_bss_bytes',0))
                    load_bytes=actual['load_text_bytes']+actual['load_data_bytes']+actual['load_bss_bytes']
                    dynamic_load=dict(largest_prx=actual['group'],
                        largest_prx_text_bytes=actual['load_text_bytes'],
                        largest_prx_data_bytes=actual['load_data_bytes'],
                        largest_prx_bss_bytes=actual['load_bss_bytes'],
                        estimated_margin_after_prx_bytes=measured_free-resident_estimate-load_bytes)
            report['memory_budget']=dict(measured_free_bytes=measured_free,
                resident_generated_text_bytes=resident_text,
                runtime_sections_bytes=runtime_footprint,
                estimated_resident_bytes=resident_estimate,
                free_before_one_overlay_bytes=measured_free-resident_estimate,
                largest_overlay=largest_name,largest_overlay_text_bytes=largest_size,
                estimated_margin_with_largest_overlay_bytes=measured_free-resident_estimate-largest_size,
                caveat='Lower-bound section sum only; excludes PSP loader/module overhead and runtime allocations.')
            if dynamic_load:
                report['memory_budget']['dynamic_prx_load_estimate']=dynamic_load
    generated_objects=sorted((ROOT/'build/generated').glob('*/*.o'))
    generated_sources=list((ROOT/'upstream/generado').glob('*/*.c'))
    if len(generated_objects)==len(generated_sources) and generated_objects:
        # Measure the real inter-module surface before attempting runtime overlay loading.
        # These are relocatable links only; they deliberately leave symbols from resident
        # code and the PSP runtime unresolved so we can classify what a loader must bind.
        overlay_groups=sorted({p.parent.name for p in generated_objects
                               if p.parent.name.startswith('mkds_o')})
        if overlay_groups:
            resident_objects=core_objects+[p for p in generated_objects
                if p.parent.name in ('mkds','mkds7')]
            resident_nm=run('psp-nm -g --defined-only '+' '.join(
                shlex.quote(p.relative_to(ROOT).as_posix()) for p in resident_objects),capture=True).stdout
            resident_defined={line.split()[-1] for line in resident_nm.splitlines()
                              if line.split() and line.split()[-1] != '0'}
            overlay_audit={}
            for group in overlay_groups:
                group_objects=[p for p in generated_objects if p.parent.name==group]
                temp=ROOT/'build/psp-core'/f'{group}-audit.o'
                try:
                    run('psp-ld -r '+' '.join(shlex.quote(p.relative_to(ROOT).as_posix())
                        for p in group_objects)+' -o '+shlex.quote(temp.relative_to(ROOT).as_posix()))
                    undefined=run('psp-nm -u '+shlex.quote(temp.relative_to(ROOT).as_posix()),
                                  capture=True).stdout
                    size_line=run('psp-size '+shlex.quote(temp.relative_to(ROOT).as_posix()),
                                  capture=True).stdout.splitlines()[1].split()
                    imports=sorted({line.split()[-1] for line in undefined.splitlines()
                                    if line.split()})
                    resident_imports=[symbol for symbol in imports if symbol in resident_defined]
                    module_local=[symbol for symbol in imports
                                  if symbol in ('g_overlay_main','g_overlay_dtcm_base')]
                    external=[symbol for symbol in imports
                              if symbol not in resident_defined and symbol not in module_local]
                    def categories(symbols):
                        return dict(generated_A=sum(s.startswith('A_') for s in symbols),
                                    generated_T=sum(s.startswith('T_') for s in symbols),
                                    runtime_or_other=sum(not s.startswith(('A_','T_')) for s in symbols))
                    overlay_audit[group]=dict(text_bytes=int(size_line[0]),
                        unresolved_after_group_link=len(imports),
                        imports_available_from_resident=len(resident_imports),
                        module_local_pointer_symbols=len(module_local),
                        imports_missing_from_resident=len(external),
                        missing_categories=categories(external),
                        missing_examples=external[:24])
                finally:
                    temp.unlink(missing_ok=True)
            report['overlay_import_audit']=dict(
                meaning='Per-overlay relocatable links; missing imports need explicit inter-module binding before overlays can be unloaded.',
                groups=overlay_audit)
        partial=ROOT/'build/psp-core/game-partial.o'
        partial.unlink(missing_ok=True)
        try:
            resident_generated_objects=[p for p in generated_objects
                if p.parent.name in ('mkds','mkds7')]
            inputs=core_objects+resident_generated_objects
            run('psp-ld -r '+' '.join(shlex.quote(p.relative_to(ROOT).as_posix()) for p in inputs)+
                ' -o '+shlex.quote(partial.relative_to(ROOT).as_posix()))
            partial_arg=shlex.quote(partial.relative_to(ROOT).as_posix())
            size_line=run('psp-size '+partial_arg,capture=True).stdout.splitlines()[1].split()
            unresolved=run('psp-nm -u '+partial_arg,capture=True).stdout.splitlines()
            symbols=sorted({line.split()[-1] for line in unresolved if line.split()})
            report['relocatable_integration_link']=dict(text=int(size_line[0]),data=int(size_line[1]),
                bss=int(size_line[2]),unresolved_symbols=symbols,
                generated_objects=len(resident_generated_objects),
                caveat='Only PSP core and resident mkds/mkds7 objects are linked here; the three mkds_o* groups are built separately by python build.py psp-overlays. Remaining undefined names are PSP SDK/libc imports. This is not a runnable ELF/PBP.')
        finally:
            partial.unlink(missing_ok=True)
    else:
        report['relocatable_integration_link']='Skipped: generated PSP object set is incomplete; run python build.py generated first.'
    (ROOT/'build/psp-core-size.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

def psp_overlays():
    """Build each translated DS overlay as a separate PSP PRX module."""
    run('make -f Makefile.generated -j2')
    run('make -f Makefile.psp-core PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev -j2')
    generated_objects=sorted((ROOT/'build/generated').glob('*/*.o'))
    resident_objects=sorted((ROOT/'build/psp-core').glob('*.o'))+[p for p in generated_objects
        if p.parent.name in ('mkds','mkds7')]
    if len(generated_objects)!=len(list((ROOT/'upstream/generado').glob('*/*.c'))):
        raise RuntimeError('Generated object set is incomplete')
    resident_nm=run('psp-nm -g --defined-only '+' '.join(
        shlex.quote(p.relative_to(ROOT).as_posix()) for p in resident_objects),capture=True).stdout
    resident_symbols={line.split()[-1]:line.split()[-2] for line in resident_nm.splitlines()
                      if len(line.split()) >= 3}
    groups=sorted({p.parent.name for p in generated_objects if p.parent.name.startswith('mkds_o')})
    output=ROOT/'build/psp-overlays'
    results=[]
    all_imports=set()
    for group in groups:
        objects=[p for p in generated_objects if p.parent.name==group]
        audit=ROOT/'build/psp-core'/f'{group}-prx-audit.o'
        try:
            run('psp-ld -r '+' '.join(shlex.quote(p.relative_to(ROOT).as_posix())
                for p in objects)+' -o '+shlex.quote(audit.relative_to(ROOT).as_posix()))
            undefined=run('psp-nm -u '+shlex.quote(audit.relative_to(ROOT).as_posix()),
                          capture=True).stdout
            imports=sorted({line.split()[-1] for line in undefined.splitlines()
                            if line.split() and line.split()[-1] in resident_symbols})
        finally:
            audit.unlink(missing_ok=True)
        for accessor in ('psp_overlay_get_main','psp_overlay_get_dtcm_base',
                         'cpu_overlay_register'):
            if accessor not in resident_symbols:
                raise RuntimeError(f'Missing resident overlay accessor: {accessor}')
            imports.append(accessor)
        imports=sorted(set(imports))
        all_imports.update(imports)
        module_dir=output/group
        module_dir.mkdir(parents=True,exist_ok=True)
        module='MKDS_CORE'
        imports_text=['PSP_BEGIN_EXPORTS',f'PSP_EXPORT_START({module}, 0, 0x0001)']
        imports_text += [f'PSP_EXPORT_{"FUNC" if resident_symbols[symbol].upper() in ("T", "W") else "VAR"}_HASH({symbol})'
                         for symbol in imports]
        imports_text += ['PSP_EXPORT_END','PSP_END_EXPORTS','']
        (module_dir/'imports.exp').write_text('\n'.join(imports_text),encoding='ascii')
        (module_dir/'exports.exp').write_text(
            'PSP_BEGIN_EXPORTS\nPSP_EXPORT_START(syslib, 0, 0x8000)\n'
            'PSP_EXPORT_FUNC_HASH(module_start)\nPSP_EXPORT_VAR_HASH(module_info)\n'
            'PSP_EXPORT_END\nPSP_END_EXPORTS\n',encoding='ascii')
        overlay_id=group.rsplit('_o',1)[1]
        slot={'0':0,'1':1,'3':2}.get(overlay_id)
        if slot is None:
            raise RuntimeError(f'Unexpected overlay ID: {group}')
        (module_dir/'entry.c').write_text(
            '#include <pspkernel.h>\n#include <stdint.h>\n#include "funcs.h"\n'
            'PSP_MODULE_INFO("'+group+'", 0, 1, 0);\n'
            'PSP_HEAP_SIZE_KB(64);\n'
            'uint8_t *g_overlay_main;\nuint32_t *g_overlay_dtcm_base;\n'
            'extern uint8_t *psp_overlay_get_main(void);\n'
            'extern uint32_t *psp_overlay_get_dtcm_base(void);\n'
            'extern int cpu_overlay_register(size_t, const FuncEntryOv *, const size_t *);\n'
            f'extern const FuncEntryOv g_funcs_o{overlay_id}[];\n'
            f'extern const size_t g_nfuncs_o{overlay_id};\n'
            'int main(void) { g_overlay_main = psp_overlay_get_main(); '
            'g_overlay_dtcm_base = psp_overlay_get_dtcm_base(); '
            f'int result = (g_overlay_main && g_overlay_dtcm_base) ? '
            f'cpu_overlay_register({slot}, g_funcs_o{overlay_id}, &g_nfuncs_o{overlay_id}) : -1; '
            'sceKernelExitDeleteThread(result); return result; }\n',encoding='ascii')
        relative_objects=['../../'+p.relative_to(ROOT/'build').as_posix() for p in objects]
        makefile=(f'TARGET = {group}\nOBJS = entry.o exports.o MKDS_CORE.o '+' '.join(relative_objects)+'\n'
            'BUILD_PRX = 1\nPRX_EXPORTS = exports.exp\nCFLAGS = -O2 -G0 -fno-lto -DMKDS_DYNAMIC_OVERLAY\n'
            'INCDIR = ../../../upstream/runtime ../../../upstream/generado/'+group+' ../../../upstream/generado/mkds\n'
            'ASFLAGS = -I$(PSPSDK)/include\nPSPSDK=$(shell psp-config --pspsdk-path)\n'
            'include $(PSPSDK)/lib/build.mak\n')
        (module_dir/'Makefile').write_text(makefile,encoding='ascii')
        rel=module_dir.relative_to(ROOT).as_posix()
        run('cd '+shlex.quote(rel)+' && psp-build-exports -s imports.exp')
        run('make -C '+shlex.quote(rel)+' PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
        prx=module_dir/f'{group}.prx'
        elf=module_dir/f'{group}.elf'
        size_fields=run('psp-size '+shlex.quote(elf.relative_to(ROOT).as_posix()),
                        capture=True).stdout.splitlines()[1].split()
        results.append(dict(group=group,prx=prx.relative_to(ROOT).as_posix(),
            prx_bytes=prx.stat().st_size,resident_symbol_imports=len(imports),
            load_text_bytes=int(size_fields[0]),load_data_bytes=int(size_fields[1]),
            load_bss_bytes=int(size_fields[2]),
            entry=f'registers dispatch table slot {slot} at module start'))
    core_exports=['PSP_BEGIN_EXPORTS',
        'PSP_EXPORT_START(syslib, 0, 0x8000)',
        'PSP_EXPORT_FUNC_HASH(module_start)',
        'PSP_EXPORT_VAR_HASH(module_info)',
        'PSP_EXPORT_END',
        'PSP_EXPORT_START(MKDS_CORE, 0, 0x0001)']
    core_exports += [f'PSP_EXPORT_{"FUNC" if resident_symbols[symbol].upper() in ("T", "W") else "VAR"}_HASH({symbol})'
                     for symbol in sorted(all_imports)]
    core_exports += ['PSP_EXPORT_END','PSP_END_EXPORTS','']
    export_file=output/'MKDS_CORE.exp'
    export_file.write_text('\n'.join(core_exports),encoding='ascii')
    export_c=output/'MKDS_CORE_exports.c'
    export_object=output/'MKDS_CORE_exports.o'
    run('psp-build-exports -b '+shlex.quote(export_file.relative_to(ROOT).as_posix())+
        ' > '+shlex.quote(export_c.relative_to(ROOT).as_posix()))
    run('psp-gcc -O2 -G0 -fno-lto -I/pspdev/psp/sdk/include -c '+
        shlex.quote(export_c.relative_to(ROOT).as_posix())+' -o '+
        shlex.quote(export_object.relative_to(ROOT).as_posix()))
    report=dict(target='PSP 3000',kind='separate PRX overlay build proof',
        limitation='PRX files import from the generated MKDS_CORE export list, now linked into the native EBOOT. Automatic DS overlay boundary loading and active-fiber-safe unloading remain unimplemented.',
        required_core_exports=export_file.relative_to(ROOT).as_posix(),
        core_export_object=export_object.relative_to(ROOT).as_posix(),
        imported_symbol_count=len(all_imports),modules=results)
    (ROOT/'build/psp-overlays.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

def psp_base_modules():
    """Build the resident ARM9 and ARM7 translations as separate PSP PRXs."""
    run('make -f Makefile.psp-core PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev -j2')
    cflags='-Os -G0 -std=c11 -fno-lto -ffunction-sections -fdata-sections -DMKDS_DYNAMIC_OVERLAY'
    run('make -f Makefile.generated BUILD_ROOT=build/generated-prx CFLAGS='+
        shlex.quote(cflags)+' -j2')
    generated_root=ROOT/'build/generated-prx/generated'
    runtime_objects=sorted((ROOT/'build/psp-core').glob('*.o'))
    runtime_nm=run('psp-nm -g --defined-only '+' '.join(
        shlex.quote(p.relative_to(ROOT).as_posix()) for p in runtime_objects),capture=True).stdout
    runtime_symbols={line.split()[-1]:line.split()[-2] for line in runtime_nm.splitlines()
                     if len(line.split())>=3}
    output=ROOT/'build/psp-base-modules'
    output.mkdir(parents=True,exist_ok=True)
    results=[]
    all_imports=set()
    module_specs=[]
    arm9_dir=generated_root/'mkds'
    arm9_objects=sorted(arm9_dir.glob('funcs_*.o'))
    # Consolidate all resident ARM9 code into one PRX. PSP testing shows the
    # second sceKernelStartModule call stalls even when the first PRX succeeds.
    bins=[{'objects':[],'bytes':0}]
    object_sizes={}
    for obj in arm9_objects:
        object_sizes[obj]=int(run('psp-size '+shlex.quote(obj.relative_to(ROOT).as_posix()),
                                  capture=True).stdout.splitlines()[1].split()[0])
    for obj in sorted(arm9_objects,key=lambda p:object_sizes[p],reverse=True):
        target=min(bins,key=lambda b:b['bytes'])
        target['objects'].append(obj)
        target['bytes']+=object_sizes[obj]
    table_lines=(ROOT/'upstream/generado/mkds/tabla.c').read_text(encoding='utf-8').splitlines()
    table_entries={}
    for line in table_lines:
        match=re.search(r'\{\s*0x[0-9A-Fa-f]+u,\s*([A-Za-z0-9_]+)\s*\}',line)
        if match: table_entries[match.group(1)]=line
    assigned=set()
    for index,bucket in enumerate(bins):
        owned=set()
        for obj in bucket['objects']:
            nm=run('psp-nm -g --defined-only '+shlex.quote(obj.relative_to(ROOT).as_posix()),
                   capture=True).stdout
            owned.update(line.split()[-1] for line in nm.splitlines() if line.split())
        entries=[table_entries[name] for name in table_entries if name in owned]
        assigned.update(name for name in table_entries if name in owned)
        if not entries: raise RuntimeError(f'ARM9 PRX partition {index} has no dispatch entries')
        module_specs.append((f'mkds_base_{index:02d}','mkds','g_funcs','g_nfuncs',
            'cpu_register_arm9',bucket['objects'],entries))
    if assigned!=set(table_entries):
        raise RuntimeError(f'Unassigned ARM9 dispatch functions: {sorted(set(table_entries)-assigned)[:8]}')
    module_specs.append(('mkds7_base','mkds7','g_funcs7','g_nfuncs7','cpu_register_arm7',
        sorted((generated_root/'mkds7').glob('*.o')),None))
    for group,source_group,table,count,register,objects,entries in module_specs:
        if not objects:
            raise RuntimeError(f'No generated PSP objects found for {source_group}')
        audit=output/f'{group}-audit.o'
        try:
            run('psp-ld -r '+' '.join(shlex.quote(p.relative_to(ROOT).as_posix())
                for p in objects)+' -o '+shlex.quote(audit.relative_to(ROOT).as_posix()))
            undefined=run('psp-nm -u '+shlex.quote(audit.relative_to(ROOT).as_posix()),
                          capture=True).stdout
            imports=sorted({line.split()[-1] for line in undefined.splitlines()
                            if line.split() and line.split()[-1] in runtime_symbols})
        finally:
            audit.unlink(missing_ok=True)
        imports.extend(('psp_overlay_get_main','psp_overlay_get_dtcm_base','psp_overlay_get_trucos','mkds_psp_etapa',register))
        imports=sorted(set(imports))
        missing=[symbol for symbol in imports if symbol not in runtime_symbols]
        if missing:
            raise RuntimeError(f'{group} requires missing runtime exports: {missing}')
        all_imports.update(imports)
        module_dir=output/group
        module_dir.mkdir(parents=True,exist_ok=True)
        import_lines=['PSP_BEGIN_EXPORTS','PSP_EXPORT_START(MKDS_CORE, 0, 0x0001)']
        import_lines += [f'PSP_EXPORT_{"FUNC" if runtime_symbols[s].upper() in ("T","W") else "VAR"}_HASH({s})'
                         for s in imports]
        import_lines += ['PSP_EXPORT_END','PSP_END_EXPORTS','']
        (module_dir/'imports.exp').write_text('\n'.join(import_lines),encoding='ascii')
        (module_dir/'exports.exp').write_text(
            'PSP_BEGIN_EXPORTS\nPSP_EXPORT_START(syslib, 0, 0x8000)\n'
            'PSP_EXPORT_FUNC_HASH(module_start)\nPSP_EXPORT_VAR_HASH(module_info)\n'
            'PSP_EXPORT_END\nPSP_END_EXPORTS\n',encoding='ascii')
        entry=(
            '#include <pspkernel.h>\n#include <stdint.h>\n#include <stdio.h>\n#include "funcs.h"\n'
            f'PSP_MODULE_INFO("{group}", 0, 1, 0);\n'
            'PSP_HEAP_SIZE_KB(64);\n'
            'uint8_t *g_overlay_main;\nuint32_t *g_overlay_dtcm_base;\n'
            'extern uint8_t *psp_overlay_get_main(void);\n'
            'extern uint32_t *psp_overlay_get_dtcm_base(void);\n'
            'extern uint32_t *psp_overlay_get_trucos(void);\n'
            'extern void mkds_psp_etapa(const char *);\n'
            'uint32_t *g_overlay_trucos;\n'
            f'extern int {register}(const FuncEntry *, const size_t *);\n'
            f'extern const FuncEntry {table}[];\nextern const size_t {count};\n'
            f'int main(void) {{ char etapa[112]; '
            f'snprintf(etapa, sizeof etapa, "PRX {group}: entry start"); mkds_psp_etapa(etapa); '
            'g_overlay_main=psp_overlay_get_main(); '
            'g_overlay_dtcm_base=psp_overlay_get_dtcm_base(); '
            'g_overlay_trucos=psp_overlay_get_trucos(); '
            f'snprintf(etapa, sizeof etapa, "PRX {group}: getters %s", '
            '(g_overlay_main && g_overlay_dtcm_base && g_overlay_trucos) ? "OK" : "NULL"); '
            'mkds_psp_etapa(etapa); '
            'if (!(g_overlay_main && g_overlay_dtcm_base && g_overlay_trucos)) return -1; '
            f'snprintf(etapa, sizeof etapa, "PRX {group}: register begin count=%u", (unsigned){count}); '
            'mkds_psp_etapa(etapa); '
            f'int resultado = {register}({table}, &{count}); '
            f'snprintf(etapa, sizeof etapa, "PRX {group}: register result=%d", resultado); '
            'mkds_psp_etapa(etapa); '
            '// Do not return through PRX crt0: its exit path calls ExitGame.\n'
            'mkds_psp_etapa("PRX: registro terminado; solo sale el hilo, modulo residente"); '
            'sceKernelExitDeleteThread(resultado); return resultado; }\n')
        (module_dir/'entry.c').write_text(entry,encoding='ascii')
        rel_objects=['../../generated-prx/generated/'+source_group+'/'+p.name for p in objects]
        if entries is not None:
            (module_dir/'table.c').write_text('#include "funcs.h"\nconst FuncEntry g_funcs[] = {\n'+
                '\n'.join(entries)+'\n};\nconst size_t g_nfuncs = sizeof g_funcs / sizeof g_funcs[0];\n',encoding='utf-8')
            rel_objects.append('table.o')
        makefile=(f'TARGET = {group}\nOBJS = entry.o exports.o MKDS_CORE.o '+' '.join(rel_objects)+'\n'
            'BUILD_PRX = 1\nPRX_EXPORTS = exports.exp\n'
            'CFLAGS = -O2 -G0 -fno-lto -DMKDS_DYNAMIC_OVERLAY\n'
            'INCDIR = ../../../upstream/runtime ../../../upstream/generado/'+source_group+' ../../../upstream/generado/mkds\n'
            'ASFLAGS = -I$(PSPSDK)/include\nPSPSDK=$(shell psp-config --pspsdk-path)\n'
            'include $(PSPSDK)/lib/build.mak\n')
        (module_dir/'Makefile').write_text(makefile,encoding='ascii')
        rel=module_dir.relative_to(ROOT).as_posix()
        run('cd '+shlex.quote(rel)+' && psp-build-exports -s imports.exp')
        run('make -C '+shlex.quote(rel)+' PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev -j2')
        elf=module_dir/f'{group}.elf'
        prx=module_dir/f'{group}.prx'
        fields=run('psp-size '+shlex.quote(elf.relative_to(ROOT).as_posix()),
                   capture=True).stdout.splitlines()[1].split()
        text_bytes,data_bytes,bss_bytes=map(int,fields[:3])
        if text_bytes+data_bytes >= 32*1024*1024:
            raise RuntimeError(f'{group} PRX initialized section exceeds 32 MiB: {text_bytes+data_bytes}')
        results.append(dict(group=group,elf=elf.relative_to(ROOT).as_posix(),
            prx=prx.relative_to(ROOT).as_posix(),prx_bytes=prx.stat().st_size,
            imports=len(imports),text_bytes=text_bytes,data_bytes=data_bytes,
            bss_bytes=bss_bytes,initialized_bytes=text_bytes+data_bytes,
            under_32_mib=True))
    chunk_imports=ROOT/'build/overlay-chunks/imports.json'
    if chunk_imports.is_file():
        all_imports.update(json.loads(chunk_imports.read_text()))
        missing=all_imports-runtime_symbols.keys()
        if missing:
            raise RuntimeError(f'Missing overlay chunk runtime exports: {sorted(missing)}')
    core_lines=['PSP_BEGIN_EXPORTS','PSP_EXPORT_START(syslib, 0, 0x8000)',
        'PSP_EXPORT_FUNC_HASH(module_start)','PSP_EXPORT_VAR_HASH(module_info)',
        'PSP_EXPORT_END','PSP_EXPORT_START(MKDS_CORE, 0, 0x0001)']
    core_lines += [f'PSP_EXPORT_{"FUNC" if runtime_symbols[s].upper() in ("T","W") else "VAR"}_HASH({s})'
                   for s in sorted(all_imports)]
    core_lines += ['PSP_EXPORT_END','PSP_END_EXPORTS','']
    export_file=output/'MKDS_CORE.exp'
    export_file.write_text('\n'.join(core_lines),encoding='ascii')
    export_c=output/'MKDS_CORE_exports.c'
    export_o=output/'MKDS_CORE_exports.o'
    run('psp-build-exports -b '+shlex.quote(export_file.relative_to(ROOT).as_posix())+
        ' > '+shlex.quote(export_c.relative_to(ROOT).as_posix()))
    run('psp-gcc -O2 -G0 -fno-lto -I/pspdev/psp/sdk/include -c '+
        shlex.quote(export_c.relative_to(ROOT).as_posix())+' -o '+
        shlex.quote(export_o.relative_to(ROOT).as_posix()))
    # A normal EBOOT is not a PRX and does not export its own module_start.
    # Give it only the MKDS_CORE library required by the single ARM7 PRX.
    eboot_exp=output/'MKDS_CORE_EBOOT.exp'
    eboot_exp.write_text('\n'.join(['PSP_BEGIN_EXPORTS',
        'PSP_EXPORT_START(MKDS_CORE, 0, 0x0001)']+
        [f'PSP_EXPORT_{"FUNC" if runtime_symbols[s].upper() in ("T", "W") else "VAR"}_HASH({s})'
         for s in sorted(all_imports)]+['PSP_EXPORT_END','PSP_END_EXPORTS','']),encoding='ascii')
    eboot_c=output/'MKDS_CORE_EBOOT_exports.c'
    eboot_o=output/'MKDS_CORE_EBOOT_exports.o'
    run('psp-build-exports -b '+shlex.quote(eboot_exp.relative_to(ROOT).as_posix())+
        ' > '+shlex.quote(eboot_c.relative_to(ROOT).as_posix()))
    run('psp-gcc -O2 -G0 -fno-lto -I/pspdev/psp/sdk/include -c '+
        shlex.quote(eboot_c.relative_to(ROOT).as_posix())+' -o '+
        shlex.quote(eboot_o.relative_to(ROOT).as_posix()))
    report=dict(target='PSP-3000',kind='single-PRX ARM9 resident CPU module plus ARM7 module',modules=results,
        runtime_imports=sorted(all_imports),runtime_export=export_file.relative_to(ROOT).as_posix(),
        limitation='All resident ARM9 translated functions share one PRX below the 32 MiB initialized-segment limit, avoiding sequential ARM9 module starts. ARM7 remains separate and is not started by the current diagnostic EBOOT.')
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

def psp_game():
    """Build an EBOOT with static ARM9 and a single-load ARM7 registration probe."""
    generated()
    psp_core()
    psp_base_modules()
    build_dir=ROOT/'build/psp-game'
    build_dir.mkdir(parents=True,exist_ok=True)
    run('make -f Makefile.psp-game PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev '
        'PSP_EBOOT=build/psp-game/EBOOT.PBP -j2')
    eboot=build_dir/'EBOOT.PBP'
    elf=build_dir/'mkds_native_diagnostic.elf'
    if not eboot.is_file() or not elf.is_file():
        raise RuntimeError('PSP EBOOT link did not produce both EBOOT.PBP and the resident ELF')
    fields=run('psp-size '+shlex.quote(elf.relative_to(ROOT).as_posix()),capture=True).stdout.splitlines()[1].split()
    text_bytes,data_bytes,bss_bytes=map(int,fields[:3])
    if text_bytes+data_bytes >= 32*1024*1024:
        raise RuntimeError(f'EBOOT initialized section exceeds 32 MiB: {text_bytes+data_bytes}')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid PSP EBOOT.PBP header or section offsets')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('PSP EBOOT does not contain its ELF executable')
    dist=ROOT/'dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC'
    dist.mkdir(parents=True,exist_ok=True)
    for stale in ('mkds_o0.prx','mkds_o1.prx','mkds_o3.prx','mkds_base.prx',
                  'mkds_base_00.prx','mkds_base_01.prx','mkds_base_02.prx',
                  'mkds_base_03.prx','mkds_base_04.prx','mkds7_base.prx'):
        (dist/stale).unlink(missing_ok=True)
    arm7_prx=ROOT/'build/psp-base-modules/mkds7_base/mkds7_base.prx'
    if not arm7_prx.is_file():
        raise RuntimeError('The ARM7 registration probe needs mkds7_base.prx')
    shutil.copy2(eboot,dist/'EBOOT.PBP')
    shutil.copy2(arm7_prx,dist/'mkds7_base.prx')
    chunk_report=ROOT/'build/overlay-chunks/report.json'
    if chunk_report.is_file():
        chunk_info=json.loads(chunk_report.read_text())
        shutil.copy2(ROOT/'build/overlay-chunks/overlay-chunks.idx',dist/'overlay-chunks.idx')
        for chunk in chunk_info['chunks']:
            shutil.copy2(ROOT/chunk['prx'],dist/Path(chunk['prx']).name)
    (dist/'LEEME.txt').write_text(
        'DIAGNOSTICO TEMPORAL; NO inicia el juego.\n\n'
        'ARM9 esta enlazado en EBOOT.PBP; mkds7_base.prx se carga como unico '
        'modulo para registrar ARM7. Inicializa firmware, partida, pantalla, graficos '
        'y fibras; ejecuta las CPUs DS traducidas durante un maximo de 60 segundos. '
        'Registra llamadas, fotogramas, huellas de pantalla, registros ARM9/ARM7, IPC y turnos cada 2 segundos; '
        'puede salir antes ante codigo faltante. '
        'Carga experimental de partes de overlay 1, si esta presente overlay-chunks.idx; aun no es jugable.\n\n'
        'Reporte: mkds-native-report.txt. ROM propia: mkds.nds.\n',
        encoding='utf-8')
    rom_candidates=([Path(os.environ['MKDS_PSP_ROM'])] if os.environ.get('MKDS_PSP_ROM') else sorted((ROOT.parent).glob('*.nds')))
    rom_staged=False
    if len(rom_candidates)==1:
        shutil.copy2(rom_candidates[0],dist/'mkds.nds')
        rom_staged=True
    report=dict(target='PSP 3000',kind='statically linked ARM9 EBOOT load diagnostic',
        eboot=eboot.relative_to(ROOT).as_posix(),eboot_bytes=eboot.stat().st_size,
        runtime_elf=elf.relative_to(ROOT).as_posix(),runtime_elf_bytes=elf.stat().st_size,
        core_export_object=(ROOT/'build/psp-base-modules/MKDS_CORE_EBOOT_exports.o').relative_to(ROOT).as_posix(),
        resident_sections=dict(text=text_bytes,data=data_bytes,bss=bss_bytes,
                               initialized=text_bytes+data_bytes),
        staged_folder=dist.relative_to(ROOT).as_posix(),rom_staged=rom_staged,
        arm7_prx=arm7_prx.relative_to(ROOT).as_posix(),arm7_prx_bytes=arm7_prx.stat().st_size,
        limitation='Static ARM9 plus resident ARM7 PRX. Executes translated CPUs with 512-cycle PSP turns, a 60-second diagnostic watchdog and 2-second IPC, scheduler, register, dispatch, frame and sampled image-hash readings. Experimental overlay-1 chunk cache when installed; not a playable build.')
    (build_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

def psp_memory_probe():
    """Build a small PSP app that reserves near-game-sized RAM and checks HOME."""
    run('make -C platform/memory_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    dest=ROOT/'dist/PSP/GAME/MKDS_MEMORY_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/memory_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba de memoria PSP independiente; NO es Mario Kart DS.\n'
        'Registra RAM y solicita un bloque de 45 MiB, luego espera HOME.\n'
        'Despues de volver a conectar la tarjeta, revisar report.txt.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid memory-probe PBP')
    if b'MKDS PSP Memory Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected memory-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing memory-probe ELF')
    print('PSP memory probe:',dest,'bytes:',eboot.stat().st_size)

def psp_static_load_probe():
    """Build a game-sized static ELF/BSS probe to isolate PSP load behavior."""
    run('make -C platform/static_load_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    dest=ROOT/'dist/PSP/GAME/MKDS_STATIC_LOAD_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/static_load_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba de carga ELF estatico para PSP; NO es Mario Kart DS.\n'
        'Reserva 45 MiB como BSS estatico, toca las paginas y espera HOME.\n'
        'Despues de volver a conectar la tarjeta, revisar report.txt.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid static-load-probe PBP')
    if b'MKDS PSP Static Load Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected static-load-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing static-load-probe ELF')
    print('PSP static ELF load probe:',dest,'bytes:',eboot.stat().st_size)

def psp_image_load_probe():
    """Build a PBP with game-sized initialized ELF data and static BSS."""
    payload_dir=ROOT/'build/image_load_probe'
    payload_dir.mkdir(parents=True,exist_ok=True)
    payload=payload_dir/'resident_payload.bin'
    payload_bytes=35_456_148
    pattern=bytes(range(256))
    with payload.open('wb') as f:
        chunk=pattern*4096
        for _ in range(payload_bytes//len(chunk)):
            f.write(chunk)
        remaining=payload_bytes%len(chunk)
        f.write((pattern*((remaining+len(pattern)-1)//len(pattern)))[:remaining])
    run('make -C platform/image_load_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    size=run('psp-size platform/image_load_probe/mkds_image_load_probe.elf',capture=True)
    fields=size.stdout.splitlines()[1].split()
    sections=dict(text=int(fields[0]),data=int(fields[1]),bss=int(fields[2]))
    dest=ROOT/'dist/PSP/GAME/MKDS_IMAGE_LOAD_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/image_load_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba de carga ELF con datos inicializados; NO es Mario Kart DS.\n'
        'Incluye un payload de ~35.5 MiB y ~11.4 MiB de BSS estatico.\n'
        'Espera HOME y, al reconectar la tarjeta, revisar report.txt.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid image-load-probe PBP')
    if b'MKDS PSP Image Load Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected image-load-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing image-load-probe ELF')
    report=dict(payload_bytes=payload_bytes,sections=sections,eboot_bytes=eboot.stat().st_size,
                target_sections={'text_plus_data':35_603_656,'bss':11_963_860})
    (payload_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PSP initialized image load probe:',dest,'bytes:',eboot.stat().st_size,'sections:',sections)

def psp_image_16m_probe():
    """Build a 16 MiB initialized-segment probe with game-like total RAM use."""
    payload_dir=ROOT/'build/image_16m_probe'
    payload_dir.mkdir(parents=True,exist_ok=True)
    payload=payload_dir/'payload.bin'
    payload_bytes=16*1024*1024
    pattern=bytes(range(256))
    with payload.open('wb') as f:
        chunk=pattern*4096
        for _ in range(payload_bytes//len(chunk)):
            f.write(chunk)
        remainder=payload_bytes%len(chunk)
        f.write((pattern*((remainder+len(pattern)-1)//len(pattern)))[:remainder])
    run('make -C platform/image_16m_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    size=run('psp-size platform/image_16m_probe/mkds_image_16m_probe.elf',capture=True)
    fields=size.stdout.splitlines()[1].split()
    sections=dict(text=int(fields[0]),data=int(fields[1]),bss=int(fields[2]))
    dest=ROOT/'dist/PSP/GAME/MKDS_IMAGE_16M_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/image_16m_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba intermedia de carga ELF para PSP; NO es Mario Kart DS.\n'
        'Incluye 16 MiB de datos inicializados y BSS estatico grande.\n'
        'Esperar HOME y revisar report.txt tras reconectar la tarjeta.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid 16M image-probe PBP')
    if b'MKDS PSP Image 16M Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected 16M image-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing 16M image-probe ELF')
    report=dict(payload_bytes=payload_bytes,sections=sections,eboot_bytes=eboot.stat().st_size)
    (payload_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PSP 16 MiB image probe:',dest,'bytes:',eboot.stat().st_size,'sections:',sections)

def psp_image_24m_probe():
    """Build a 24 MiB initialized-segment probe with game-like total RAM use."""
    payload_dir=ROOT/'build/image_24m_probe'
    payload_dir.mkdir(parents=True,exist_ok=True)
    payload=payload_dir/'payload.bin'
    payload_bytes=24*1024*1024
    pattern=bytes(range(256))
    with payload.open('wb') as f:
        chunk=pattern*4096
        for _ in range(payload_bytes//len(chunk)):
            f.write(chunk)
        remainder=payload_bytes%len(chunk)
        f.write((pattern*((remainder+len(pattern)-1)//len(pattern)))[:remainder])
    run('make -C platform/image_24m_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    size=run('psp-size platform/image_24m_probe/mkds_image_24m_probe.elf',capture=True)
    fields=size.stdout.splitlines()[1].split()
    sections=dict(text=int(fields[0]),data=int(fields[1]),bss=int(fields[2]))
    dest=ROOT/'dist/PSP/GAME/MKDS_IMAGE_24M_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/image_24m_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba intermedia de carga ELF para PSP; NO es Mario Kart DS.\n'
        'Incluye 24 MiB de datos inicializados y BSS estatico grande.\n'
        'Esperar HOME y revisar report.txt tras reconectar la tarjeta.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid 24M image-probe PBP')
    if b'MKDS PSP Image 24M Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected 24M image-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing 24M image-probe ELF')
    report=dict(payload_bytes=payload_bytes,sections=sections,eboot_bytes=eboot.stat().st_size)
    (payload_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PSP 24 MiB image probe:',dest,'bytes:',eboot.stat().st_size,'sections:',sections)

def psp_image_29m_probe():
    """Build a 29 MiB initialized-segment probe with game-like total RAM use."""
    payload_dir=ROOT/'build/image_29m_probe'
    payload_dir.mkdir(parents=True,exist_ok=True)
    payload=payload_dir/'payload.bin'
    payload_bytes=29*1024*1024
    pattern=bytes(range(256))
    with payload.open('wb') as f:
        chunk=pattern*4096
        for _ in range(payload_bytes//len(chunk)):
            f.write(chunk)
        remainder=payload_bytes%len(chunk)
        f.write((pattern*((remainder+len(pattern)-1)//len(pattern)))[:remainder])
    run('make -C platform/image_29m_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    size=run('psp-size platform/image_29m_probe/mkds_image_29m_probe.elf',capture=True)
    fields=size.stdout.splitlines()[1].split()
    sections=dict(text=int(fields[0]),data=int(fields[1]),bss=int(fields[2]))
    dest=ROOT/'dist/PSP/GAME/MKDS_IMAGE_29M_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/image_29m_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba intermedia de carga ELF para PSP; NO es Mario Kart DS.\n'
        'Incluye 29 MiB de datos inicializados y BSS estatico grande.\n'
        'Esperar HOME y revisar report.txt tras reconectar la tarjeta.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid 29M image-probe PBP')
    if b'MKDS PSP Image 29M Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected 29M image-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing 29M image-probe ELF')
    report=dict(payload_bytes=payload_bytes,sections=sections,eboot_bytes=eboot.stat().st_size)
    (payload_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PSP 29 MiB image probe:',dest,'bytes:',eboot.stat().st_size,'sections:',sections)

def psp_image_31m_probe():
    """Build a 31 MiB initialized-segment probe with game-like total RAM use."""
    payload_dir=ROOT/'build/image_31m_probe'
    payload_dir.mkdir(parents=True,exist_ok=True)
    payload=payload_dir/'payload.bin'
    payload_bytes=31*1024*1024
    pattern=bytes(range(256))
    with payload.open('wb') as f:
        chunk=pattern*4096
        for _ in range(payload_bytes//len(chunk)):
            f.write(chunk)
        remainder=payload_bytes%len(chunk)
        f.write((pattern*((remainder+len(pattern)-1)//len(pattern)))[:remainder])
    run('make -C platform/image_31m_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    size=run('psp-size platform/image_31m_probe/mkds_image_31m_probe.elf',capture=True)
    fields=size.stdout.splitlines()[1].split()
    sections=dict(text=int(fields[0]),data=int(fields[1]),bss=int(fields[2]))
    dest=ROOT/'dist/PSP/GAME/MKDS_IMAGE_31M_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/image_31m_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba intermedia de carga ELF para PSP; NO es Mario Kart DS.\n'
        'Incluye 31 MiB de datos inicializados y BSS estatico grande.\n'
        'Esperar HOME y revisar report.txt tras reconectar la tarjeta.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid 31M image-probe PBP')
    if b'MKDS PSP Image 31M Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected 31M image-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing 31M image-probe ELF')
    report=dict(payload_bytes=payload_bytes,sections=sections,eboot_bytes=eboot.stat().st_size)
    (payload_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PSP 31 MiB image probe:',dest,'bytes:',eboot.stat().st_size,'sections:',sections)

def psp_image_32m_probe():
    """Build a 32 MiB initialized-segment probe with game-like total RAM use."""
    payload_dir=ROOT/'build/image_32m_probe'
    payload_dir.mkdir(parents=True,exist_ok=True)
    payload=payload_dir/'payload.bin'
    payload_bytes=32*1024*1024
    pattern=bytes(range(256))
    with payload.open('wb') as f:
        chunk=pattern*4096
        for _ in range(payload_bytes//len(chunk)):
            f.write(chunk)
        remainder=payload_bytes%len(chunk)
        f.write((pattern*((remainder+len(pattern)-1)//len(pattern)))[:remainder])
    run('make -C platform/image_32m_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    size=run('psp-size platform/image_32m_probe/mkds_image_32m_probe.elf',capture=True)
    fields=size.stdout.splitlines()[1].split()
    sections=dict(text=int(fields[0]),data=int(fields[1]),bss=int(fields[2]))
    dest=ROOT/'dist/PSP/GAME/MKDS_IMAGE_32M_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/image_32m_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba intermedia de carga ELF para PSP; NO es Mario Kart DS.\n'
        'Incluye 32 MiB de datos inicializados y BSS estatico grande.\n'
        'Esperar HOME y revisar report.txt tras reconectar la tarjeta.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid 32M image-probe PBP')
    if b'MKDS PSP Image 32M Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected 32M image-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing 32M image-probe ELF')
    report=dict(payload_bytes=payload_bytes,sections=sections,eboot_bytes=eboot.stat().st_size)
    (payload_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PSP 32 MiB image probe:',dest,'bytes:',eboot.stat().st_size,'sections:',sections)

def psp_image_315m_probe():
    """Build a 31.5 MiB initialized-segment probe with game-like total RAM use."""
    payload_dir=ROOT/'build/image_315m_probe'
    payload_dir.mkdir(parents=True,exist_ok=True)
    payload=payload_dir/'payload.bin'
    payload_bytes=31*1024*1024 + 512*1024
    pattern=bytes(range(256))
    with payload.open('wb') as f:
        chunk=pattern*4096
        for _ in range(payload_bytes//len(chunk)):
            f.write(chunk)
        remainder=payload_bytes%len(chunk)
        f.write((pattern*((remainder+len(pattern)-1)//len(pattern)))[:remainder])
    run('make -C platform/image_315m_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    size=run('psp-size platform/image_315m_probe/mkds_image_315m_probe.elf',capture=True)
    fields=size.stdout.splitlines()[1].split()
    sections=dict(text=int(fields[0]),data=int(fields[1]),bss=int(fields[2]))
    dest=ROOT/'dist/PSP/GAME/MKDS_IMAGE_31_5M_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/image_315m_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba intermedia de carga ELF para PSP; NO es Mario Kart DS.\n'
        'Incluye 31.5 MiB de datos inicializados y BSS estatico grande.\n'
        'Esperar HOME y revisar report.txt tras reconectar la tarjeta.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid 31.5M image-probe PBP')
    if b'MKDS PSP Image 31.5M Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected 31.5M image-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing 31.5M image-probe ELF')
    report=dict(payload_bytes=payload_bytes,sections=sections,eboot_bytes=eboot.stat().st_size)
    (payload_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PSP 31.5 MiB image probe:',dest,'bytes:',eboot.stat().st_size,'sections:',sections)

def psp_image_3175m_probe():
    """Build a 31.75 MiB initialized-segment probe with game-like total RAM use."""
    payload_dir=ROOT/'build/image_3175m_probe'
    payload_dir.mkdir(parents=True,exist_ok=True)
    payload=payload_dir/'payload.bin'
    payload_bytes=31*1024*1024 + 3*256*1024
    pattern=bytes(range(256))
    with payload.open('wb') as f:
        chunk=pattern*4096
        for _ in range(payload_bytes//len(chunk)):
            f.write(chunk)
        remainder=payload_bytes%len(chunk)
        f.write((pattern*((remainder+len(pattern)-1)//len(pattern)))[:remainder])
    run('make -C platform/image_3175m_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    size=run('psp-size platform/image_3175m_probe/mkds_image_3175m_probe.elf',capture=True)
    fields=size.stdout.splitlines()[1].split()
    sections=dict(text=int(fields[0]),data=int(fields[1]),bss=int(fields[2]))
    dest=ROOT/'dist/PSP/GAME/MKDS_IMAGE_31_75M_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/image_3175m_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba intermedia de carga ELF para PSP; NO es Mario Kart DS.\n'
        'Incluye 31.75 MiB de datos inicializados y BSS estatico grande.\n'
        'Esperar HOME y revisar report.txt tras reconectar la tarjeta.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid 31.75M image-probe PBP')
    if b'MKDS PSP Image 31.75M Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected 31.75M image-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing 31.75M image-probe ELF')
    report=dict(payload_bytes=payload_bytes,sections=sections,eboot_bytes=eboot.stat().st_size)
    (payload_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PSP 31.75 MiB image probe:',dest,'bytes:',eboot.stat().st_size,'sections:',sections)

def psp_image_31875m_probe():
    """Build a 31.875 MiB initialized-segment probe with game-like total RAM use."""
    payload_dir=ROOT/'build/image_31875m_probe'
    payload_dir.mkdir(parents=True,exist_ok=True)
    payload=payload_dir/'payload.bin'
    payload_bytes=31*1024*1024 + 7*128*1024
    pattern=bytes(range(256))
    with payload.open('wb') as f:
        chunk=pattern*4096
        for _ in range(payload_bytes//len(chunk)):
            f.write(chunk)
        remainder=payload_bytes%len(chunk)
        f.write((pattern*((remainder+len(pattern)-1)//len(pattern)))[:remainder])
    run('make -C platform/image_31875m_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    size=run('psp-size platform/image_31875m_probe/mkds_image_31875m_probe.elf',capture=True)
    fields=size.stdout.splitlines()[1].split()
    sections=dict(text=int(fields[0]),data=int(fields[1]),bss=int(fields[2]))
    dest=ROOT/'dist/PSP/GAME/MKDS_IMAGE_31_875M_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/image_31875m_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba intermedia de carga ELF para PSP; NO es Mario Kart DS.\n'
        'Incluye 31.875 MiB de datos inicializados y BSS estatico grande.\n'
        'Esperar HOME y revisar report.txt tras reconectar la tarjeta.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid 31.875M image-probe PBP')
    if b'MKDS PSP Image 31.875M Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected 31.875M image-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing 31.875M image-probe ELF')
    report=dict(payload_bytes=payload_bytes,sections=sections,eboot_bytes=eboot.stat().st_size)
    (payload_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PSP 31.875 MiB image probe:',dest,'bytes:',eboot.stat().st_size,'sections:',sections)

def psp_image_318125m_probe():
    """Build a 31.8125 MiB initialized-segment probe with game-like RAM use."""
    payload_dir=ROOT/'build/image_318125m_probe'
    payload_dir.mkdir(parents=True,exist_ok=True)
    payload=payload_dir/'payload.bin'
    payload_bytes=31*1024*1024 + 13*64*1024
    pattern=bytes(range(256))
    with payload.open('wb') as f:
        chunk=pattern*4096
        for _ in range(payload_bytes//len(chunk)):
            f.write(chunk)
        remainder=payload_bytes%len(chunk)
        f.write((pattern*((remainder+len(pattern)-1)//len(pattern)))[:remainder])
    run('make -C platform/image_318125m_probe PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev')
    size=run('psp-size platform/image_318125m_probe/mkds_image_318125m_probe.elf',capture=True)
    fields=size.stdout.splitlines()[1].split()
    sections=dict(text=int(fields[0]),data=int(fields[1]),bss=int(fields[2]))
    dest=ROOT/'dist/PSP/GAME/MKDS_IMAGE_31_8125M_PROBE'
    dest.mkdir(parents=True,exist_ok=True)
    eboot=ROOT/'platform/image_318125m_probe/EBOOT.PBP'
    shutil.copy2(eboot,dest/'EBOOT.PBP')
    (dest/'README.txt').write_text(
        'Prueba intermedia de carga ELF para PSP; NO es Mario Kart DS.\n'
        'Incluye 31.8125 MiB de datos inicializados y BSS estatico grande.\n'
        'Esperar HOME y revisar report.txt tras reconectar la tarjeta.\n',encoding='utf-8')
    pbp=eboot.read_bytes()
    offsets=struct.unpack_from('<8I',pbp,8)
    if pbp[:4]!=b'\0PBP' or list(offsets)!=sorted(offsets) or offsets[-1]>len(pbp):
        raise RuntimeError('Invalid 31.8125M image-probe PBP')
    if b'MKDS PSP Image 31.8125M Probe\0' not in pbp[offsets[0]:offsets[1]]:
        raise RuntimeError('Unexpected 31.8125M image-probe title')
    if pbp[offsets[6]:offsets[6]+4]!=b'\x7fELF':
        raise RuntimeError('Missing 31.8125M image-probe ELF')
    report=dict(payload_bytes=payload_bytes,sections=sections,eboot_bytes=eboot.stat().st_size)
    (payload_dir/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PSP 31.8125 MiB image probe:',dest,'bytes:',eboot.stat().st_size,'sections:',sections)

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('target',choices=['platform','generated','test','native-audit','psp-core','psp-overlays','psp-base-modules','psp-game','psp-memory-probe','psp-static-load-probe','psp-image-load-probe','psp-image-16m-probe','psp-image-24m-probe','psp-image-29m-probe','psp-image-31m-probe','psp-image-32m-probe','psp-image-31m5-probe','psp-image-31m75-probe','psp-image-31m875-probe','psp-image-31m8125-probe'])
    args=parser.parse_args()
    if not BASH.is_file(): raise SystemExit(f'Missing MSYS2: {BASH}')
    {'platform':platform,'generated':generated,'test':tests,'native-audit':native_audit,'psp-core':psp_core,'psp-overlays':psp_overlays,'psp-base-modules':psp_base_modules,'psp-game':psp_game,'psp-memory-probe':psp_memory_probe,'psp-static-load-probe':psp_static_load_probe,'psp-image-load-probe':psp_image_load_probe,'psp-image-16m-probe':psp_image_16m_probe,'psp-image-24m-probe':psp_image_24m_probe,'psp-image-29m-probe':psp_image_29m_probe,'psp-image-31m-probe':psp_image_31m_probe,'psp-image-32m-probe':psp_image_32m_probe,'psp-image-31m5-probe':psp_image_315m_probe,'psp-image-31m75-probe':psp_image_3175m_probe,'psp-image-31m875-probe':psp_image_31875m_probe,'psp-image-31m8125-probe':psp_image_318125m_probe}[args.target]()
