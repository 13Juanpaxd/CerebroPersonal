#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source_dir="$root/vendor/gpsp-kai"

if ! command -v psp-gcc >/dev/null || ! command -v psp-config >/dev/null ||
   ! command -v psp-strip >/dev/null; then
  echo "Falta PSPDev (psp-gcc, psp-config y psp-strip)." >&2
  exit 1
fi
if ! command -v make >/dev/null; then
  echo "Falta make." >&2
  exit 1
fi
if [[ ! -d "$source_dir/.git" ]]; then
  echo "Falta la copia de gpSP Kai en vendor/gpsp-kai." >&2
  exit 1
fi

if git -C "$source_dir" apply --check "$root/native/gpsp-kai.patch"; then
  git -C "$source_dir" apply "$root/native/gpsp-kai.patch"
elif ! git -C "$source_dir" apply --reverse --check "$root/native/gpsp-kai.patch"; then
  echo "El código de gpSP contiene cambios incompatibles con el parche." >&2
  exit 1
fi

cp "$root/native/bootstrap.c" "$source_dir/src/bootstrap.c"
make -C "$source_dir/gpsp" UO_gpSP_kai.elf -j2
mkdir -p "$root/native/build"
psp-strip -o "$root/native/build/gpsp_bundle.elf" "$source_dir/gpsp/UO_gpSP_kai.elf"
if ! grep -aq 'G2PS_BOOTSTRAP_V1' "$root/native/build/gpsp_bundle.elf"; then
  echo "El ejecutable no contiene el arranque G2PS." >&2
  exit 1
fi
echo "ELF creado en native/build/gpsp_bundle.elf"
