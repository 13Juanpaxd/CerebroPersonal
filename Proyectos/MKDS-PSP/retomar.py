"""Portable entry point. Private ROM and toolchain remain outside this repository."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ROM_SHA1 = 'ce97d9b43f0d3ca0d48b781983e8a16f6393378f'

def call(*args, cwd=ROOT):
    subprocess.run([sys.executable, *map(str, args)], cwd=cwd, check=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['doctor', 'regenerar', 'verificar-generado', 'test', 'compilar'])
    p.add_argument('--rom', type=Path, default=os.environ.get('MKDS_PSP_ROM'))
    p.add_argument('--tools', type=Path, default=os.environ.get('MKDS_PSP_TOOLS'))
    a = p.parse_args()
    if a.tools:
        os.environ['MKDS_PSP_TOOLS'] = str(a.tools.resolve())
    if a.rom:
        a.rom = a.rom.resolve()
        if not a.rom.is_file():
            p.error('ROM file not found')
        if hashlib.sha1(a.rom.read_bytes()).hexdigest() != ROM_SHA1:
            p.error('ROM differs from the validated EUR AMCP rev0 baseline')
        os.environ['MKDS_PSP_ROM'] = str(a.rom)
    if a.action == 'doctor':
        print('Python:', sys.version)
        print('Project:', ROOT)
        print('ROM:', 'SHA1 verified' if a.rom else 'not configured')
        if not a.tools:
            p.error('Set --tools or MKDS_PSP_TOOLS to the tools folder containing msys64')
        required = ['msys64/usr/bin/bash.exe', 'msys64/ucrt64/bin/gcc.exe',
                    'msys64/pspdev/bin/psp-gcc.exe']
        missing = []
        for rel in required:
            ok = (a.tools / rel).is_file()
            print(('OK ' if ok else 'MISSING ')+rel)
            if not ok:
                missing.append(rel)
        if missing:
            p.error('Toolchain layout differs; check PSPDEV=/pspdev in build.py')
        import build
        print(build.run('psp-gcc --version; make --version; gcc --version', capture=True).stdout)
        return
    if a.action == 'regenerar':
        if not a.rom:
            p.error('--rom or MKDS_PSP_ROM is required')
        if os.environ.get('VIEJO7'):
            p.error('Unset VIEJO7 to reproduce the current baseline')
        call(ROOT/'upstream/tools/nds_rom.py', a.rom, ROOT/'upstream/extraido')
        call(ROOT/'upstream/tools/traducir_mkds.py')
        a.action = 'verificar-generado'
    if a.action == 'verificar-generado':
        expected = json.loads((ROOT/'generated-expected.json').read_text())
        bad = [name for name, sha in expected.items()
               if not (ROOT/name).is_file() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != sha]
        extra = [str(f.relative_to(ROOT)) for f in (ROOT/'upstream/generado').rglob('*')
                 if f.is_file() and f.relative_to(ROOT).as_posix() not in expected]
        if bad or extra:
            print('Changed or missing:', *bad, sep='\n')
            print('Unexpected:', *extra, sep='\n')
            raise SystemExit('Generated baseline mismatch: investigate before hardware testing')
        print('Generated baseline verified:', len(expected), 'files')
        return
    if not a.tools:
        p.error('--tools or MKDS_PSP_TOOLS is required')
    if not a.rom:
        p.error('--rom or MKDS_PSP_ROM is required')
    call(ROOT/'retomar.py', 'verificar-generado')
    call(ROOT/'build.py', 'test')
    call(ROOT/'platform/check_native_surround.py')
    call(ROOT/'platform/check_overlay_chunks.py')
    if a.action == 'compilar':
        # Core objects are needed by the overlay import audit on a clean checkout.
        call(ROOT/'build.py', 'generated')
        call(ROOT/'build.py', 'psp-core')
        call(ROOT/'build.py', 'psp-overlays')
        call(ROOT/'platform/build_overlay_chunks.py')
        call(ROOT/'build.py', 'psp-game')
        print('Local output:', ROOT/'dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC')
        print('This diagnostic is not a playable port. No deployment was performed.')

if __name__ == '__main__':
    main()
