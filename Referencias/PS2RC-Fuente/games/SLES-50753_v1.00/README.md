# Freekstyle PAL v1.00 (`SLES-50753`)

> Estado: investigacion inicial. Este pack identifica una sola revision del
> disco y permite comenzar el analisis; aun no produce un juego ejecutable en
> PSP.

## Disco admitido

| Campo | Valor |
| --- | --- |
| Region | PAL |
| `SYSTEM.CNF` | `BOOT2 = cdrom0:\\SLES_507.53;1` |
| Version | `1.00` |
| Ejecutable | `SLES_507.53` |
| Tamano del ELF | 1,354,088 bytes |
| SHA-256 del ELF | `4F12189B803FA650A08C9137FA369B64662BAC2F75DACF37E37A4563768A11FD` |

El limite de codigo en `pack.toml` es un resultado heuristico del censo de
instrucciones. Debe validarse contra ejecuciones de PCSX2 antes de traducir o
compilar una version para PSP.

## Lo que falta

- descubrir y validar las funciones del ejecutable;
- identificar las bibliotecas Sony y los modulos IOP que usa el juego;
- implementar los limites de renderizado, audio, lectura de pistas y guardado;
- encontrar un bucle principal comprobable en el host;
- medir memoria y rendimiento en una PSP con 64 MB.

No incluya la ISO, archivos extraidos, codigo C generado ni un EBOOT construido
desde el juego en un commit, release o repositorio publico. El usuario genera esos
archivos localmente desde su propio disco.

Based on PS2RC by SandstoneDev
https://github.com/SandstoneDev/PS2RC
Community: https://discord.gg/wV8x46ZTDu
