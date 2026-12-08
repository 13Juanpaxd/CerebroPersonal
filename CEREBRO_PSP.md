# Cerebro PSP: continuidad de proyectos

> Copia portable del codigo preparada el 7 de diciembre de 2026: [Codigo actual y traslado a otra PC](./Proyectos/MKDS-PSP/CONTINUAR-EN-OTRA-PC.md). Incluye fuentes modificadas, pruebas, licencias y regeneracion desde la ROM propia; no incluye ROM ni binarios del juego.


> Última actualización: 3 de noviembre de 2026.  Este documento está pensado
> para abrirse como bóveda de Obsidian y permitir que una sesión nueva retome
> el trabajo sin depender del historial del chat.

## Índice

- [[#Reglas para los proyectos]]
- [[#Proyecto 1 GBA a PSP]]
- [[#Proyecto 2 PS2RC y Freekstyle]]
- [[Mario Kart DS a PSP]]
- [[#Método para investigar un port nuevo de PS2 a PSP]]
- [[#Desarrollo general para PSP]]
- [[#Estado para retomar la próxima sesión]]

## Proyecto 3: Mario Kart DS a PSP — estado al 2 de diciembre de 2026

La continuidad completa está en [[Mario Kart DS a PSP]]; las notas anteriores se
conservan en [[Mario Kart DS a PSP - Historial]]. El objetivo es un port nativo
para PSP-3000, pantalla superior por defecto, alternancia con botones y sin
acciones táctiles obligatorias.

Confirmado en hardware: ARM9 estático y ARM7 residente avanzan, IPC funciona,
se obtuvo imagen del arranque y la rutina C nativa SurroundProc complet? 716
llamadas y retornos sin fallback. **Todavía no hay menú ni carrera jugables.**

El Último bloqueo físico fue RunNicknameScene del overlay 1. Se prepararon
54 módulos peque?os con caché de ocho y referencias que impiden descargar
código activo. El paquete fue compilado y copiado a la PSP, pero **falta su
resultado físico**. La pr?xima acci?n es una prueba de 60 segundos, recoger
los eventos CHUNK y memoria y resolver el primer fallo observado antes de
extender overlays o migrar más código.

Las fuentes Ronyx de Android y la descompilación ya están revisadas localmente;
se aprovech? código de audio con licencia preservada. El resumen de lo ?til,
revisiones, rutas, comandos y plan hasta una primera pista está en la nota
principal. Esta actualización documental no presupone una nueva prueba ni
una unidad E: disponible.

## Reglas para los proyectos

Los repositorios y las copias de referencia contienen solamente código,
scripts, documentación y recursos redistribuibles. Nunca añadir ni compartir:

- BIOS de GBA, ROMs, ISOs, archivos extraídos de discos, EBOOT generados desde
  un juego comercial, partidas ni registros de una consola del usuario.
- Herramientas propietarias o una instalación completa de PSPDev/MSYS2.

El usuario usa una PSP física PSP-2000 con CFW y la prueba real es la fuente
de verdad. PPSSPP no siempre ejecuta los EBOOT de estos proyectos, por sus
suposiciones distintas sobre memoria, módulos y rutas de PSP.

### Mapa local original

| Recurso | Ruta original | Copia de referencia en esta bóveda |
| --- | --- | --- |
| Empaquetador GBA | `C:/Users/Juanpa/Documents/GBATOPSP` | [GBATOPSP-Fuente](./Referencias/GBATOPSP-Fuente/) |
| Recompilador PS2RC | `C:/Users/Juanpa/Documents/PS2RC` | [PS2RC-Fuente](./Referencias/PS2RC-Fuente/) |
| Este cerebro | `C:/Users/Juanpa/Documents/Cerebrito` | este archivo |

Las dos copias de `Referencias/` omiten SDK, directorios de trabajo, ISOs,
ROMs, BIOS y archivos extraídos. Pueden conservar módulos auxiliares que sus
proyectos fuente necesitan para compilar. Son una instantánea del código en la
fecha indicada, incluidas las modificaciones sin commit de Freekstyle.

---

## Proyecto 1: GBA a PSP

### Objetivo

Crear desde Windows una carpeta instalable en `PSP/GAME/<TITULO>/` que incluye
un `EBOOT.PBP`, el emulador gpSP Kai adaptado, una ROM GBA elegida localmente,
un BIOS proporcionado por la persona usuaria y recursos visuales del XMB. No
hay que instalar gpSP aparte en la PSP.

El código de la interfaz está en
[`src/GbaToPsp`](./Referencias/GBATOPSP-Fuente/src/GbaToPsp/), la adaptación
del emulador y sus scripts están en
[`native`](./Referencias/GBATOPSP-Fuente/native/), y la guía técnica original
es [`GUIA.md`](./Referencias/GBATOPSP-Fuente/GUIA.md).

### Flujo de uso terminado

1. Abrir `Abrir GBA a PSP.cmd` con doble clic.
2. Elegir título, ROM `.gba`, BIOS GBA propio de exactamente 16 KiB y carpeta
   de salida.
3. Elegir de forma opcional `ICON0.PNG`, `PIC0.PNG`, `PIC1.PNG`, `ICON1.PMF`
   y música MP3/AT3.
4. La aplicación normaliza las imágenes y convierte el MP3 a `SND0.AT3`.
5. Copiar **la carpeta completa**, no únicamente `EBOOT.PBP`, a `PSP/GAME/`.

La distribución compacta para usuarios finales se preparó aparte como
`GBATOPSPV1`; antes de republicar hay que revisar que no haya BIOS, ROMs,
EBOOTs de prueba ni SDK dentro.

### Funciones implementadas

- UI gráfica Windows para crear los paquetes y previsualizar las imágenes.
- Un EBOOT por juego con ROM, BIOS y gpSP Kai empaquetados.
- Pantalla de carga propia a 480 x 272: `CREDITOS gpSP KAI PSPDev.png`.
- Recursos de XMB: `ICON0.PNG` 144 x 80, `PIC0.PNG` 310 x 180, `PIC1.PNG`
  480 x 272. El programa ajusta PNG válidos a esos tamaños.
- Música automática: MP3 se convierte al perfil aceptado por XMB,
  ATRAC3 LP4, joint stereo, 44.1 kHz, 66 kbps, tramas de 192 bytes, máximo
  55 segundos y 500000 bytes. El convertidor de referencia está bajo
  [`SONIDO`](./Referencias/GBATOPSP-Fuente/SONIDO/).
- Inicio 16:9 por defecto, sin filtro ni frameskip.
- Menú de gpSP con `SELECT + START`; `L`/`R` alternan pestañas de ajustes,
  save states y controles.
- Atajos: `SELECT + L` guarda un estado, `SELECT + R` carga. Incluye avance
  rápido, asignación básica de botones y rapid fire de A/B.
- Cruceta y analógico se pueden apagar por separado. Ambos están activos por
  defecto; esto permite jugar con analógico cuando la cruceta física falla.
- Guardado normal de la ROM en `GBA/SAV/game.sav`.

### Problemas conocidos y decisiones

| Tema | Estado / solución aplicada |
| --- | --- |
| `Could not find executable ms0:` en PPSSPP | Los EBOOT de este empaquetado pueden fallar en PPSSPP y sí arrancar en PSP física. Verificar primero en hardware. |
| Primera pantalla de carga | Se mantuvo la pantalla propia mientras carga ROM y recursos, para evitar la pantalla temporal del emulador. |
| Guardado nativo | Se corrigió la ruta a `GBA/SAV/game.sav`. En las pruebas posteriores del usuario, guardado y velocidad quedaron correctos. |
| Save states | Hubo fallos al cargar y un crash en iteraciones anteriores. No declarar esta función validada sin una prueba nueva de guardar, cerrar EBOOT y cargar en PSP física. |
| Música XMB sin sonido | El problema fue el perfil de AT3. Usar la conversión automática y validar el RIFF/perfil anterior. |
| Tamaño del paquete | ROM y BIOS se deben conservar una sola vez en la carpeta del juego; evitar duplicarlos dentro del PBP y fuera. |

### Compilación de desarrollo

Requisitos: .NET SDK 9, PSPDev, MSYS2 y código fuente de gpSP Kai. El script
[`native/build-gpsp-windows.ps1`](./Referencias/GBATOPSP-Fuente/native/build-gpsp-windows.ps1)
genera `native/build/gpsp_bundle.elf`, que está excluido de Git. La interfaz
se compila con:

```powershell
dotnet build src/GbaToPsp/GbaToPsp.csproj -c Release
```

No subir `vendor/` con una copia ajena sin revisar licencia, `tools/`,
`native/build/`, `out/`, BIOS ni ROMs.

---

## Proyecto 2: PS2RC y Freekstyle

### Qué es PS2RC

PS2RC es un recompilador estático: toma localmente un ISO de PS2 de propiedad
del usuario, traduce el ejecutable MIPS R5900 a C, añade un runtime que modela
componentes PS2 y construye una carpeta de PSP. La base de referencia es el
repositorio de SandstoneDev. El soporte publicado por el proyecto no implica
que otro juego sea portable: cada juego necesita un *pack* específico.

El código de base está en [PS2RC-Fuente](./Referencias/PS2RC-Fuente/). El
pack experimental de este trabajo está en
[`games/SLES-50753_v1.00`](./Referencias/PS2RC-Fuente/games/SLES-50753_v1.00/).

### Objetivo actual

Investigar **Freekstyle PAL**, serial `SLES-50753`, versión `1.00`, ejecutable
`SLES_507.53`. El ISO y los recursos extraídos permanecen fuera de esta
bóveda. La huella verificada del ELF fue:

```text
Tamaño: 1,354,088 bytes
SHA-256: 4F12189B803FA650A08C9137FA369B64662BAC2F75DACF37E37A4563768A11FD
```

La PSP de prueba es una PSP-2000 de 64 MB, firmware 6.61/CFW, a 333 MHz.

### Estado alcanzado

El port **no es jugable todavía**. El progreso real es:

1. El ISO fue reconocido y el ELF se tradujo y compiló.
2. El arranque, IOP, servicios CD/DVD, lectura de archivos y VU0 llegan a
   ejecutarse sin el error inicial de salida inmediata.
3. Carga recursos de inicio, incluidos `ENGLISH.DAT`, paletas, fuentes y
   `SPLASH1.LSC`.
4. Las esperas de DMA GIF ya no bloquean el flujo gracias al hook
   `freekstyle_gif_wait`.
5. El runtime se mantiene ejecutando durante más de diez minutos; el cuello
   actual es el bucle de renderizado PS2. Antes no había pantalla gráfica.
6. Se añadió un backend PSP GE mínimo: presenta un fondo oscuro con marco
   azul/naranja y una barra animada en cada `sceGsSyncV`. Su finalidad es
   confirmar que se controla la pantalla PSP y preparar el sitio donde irá el
   decodificador de GIF. **No son aún gráficos de Freekstyle.**

El resultado para copiar a la consola se genera en:

```text
C:/Users/Juanpa/Documents/PS2RC/work/tooling/freekstyle_psp_ready/
```

### Archivos modificados y razón

| Archivo | Cambio |
| --- | --- |
| `games/SLES-50753_v1.00/pack.toml` | Identidad del disco, mapa de memoria, fuentes locales y recursos mínimos a incluir. Excluye `FE4.TRK`, pista de 64 MB no necesaria en esta fase. |
| `games/SLES-50753_v1.00/hooks.def` | Hooks de SDK, IOP/CD, `freekstyle_gif_wait`, transformación GIF y normalización VU0. |
| `games/SLES-50753_v1.00/src/pack_main.c` | Emulación local de comandos CD/SIF y hooks que permiten continuar el arranque. |
| `games/SLES-50753_v1.00/src/freekstyle_ge.c` | Backend GE PSP nuevo: doble buffer 480 x 272, presentación por VBlank y cuadro visual provisional. |
| `hle/core/hle.h`, `hle/core/hle_sce.c` | Nuevo callback opcional `hle_pack_vsync()` invocado después de `sceGsSyncV`; permite que un pack presente su propio frame. |
| `hle/core/hle_mmio.c` | Ajustes previos para señalización de DMA GS. |
| `runtime/r5900_rt.h`, `ps2rc/vu/macro.py`, `ps2rc/vu/micro_gen*.py` | Soporte de VU0 que Freekstyle requiere: `VRSQRT`, `FTOI` y máscara correcta de `MR32`. |
| `ps2rc/iop/irx.py`, `hle/psp/hle_psp.c`, `mk/build.sh` | Correcciones previas para IRX, segmento ELF vacío y caché de banderas de compilación. |

### Diagnóstico del último registro antes del backend GE

El registro copiado desde la PSP terminaba por límite de tiempo del host, no
por un crash:

```text
host time limit reached
result=boot_incomplete end=limit code=0
```

Antes alcanzó aproximadamente 7697 frames virtuales y cargó los recursos
iniciales. Los hot loops `00100a18` y `00100b98` corresponden a sondeos DMA
VIF/GIF, coherentes con falta de renderer. La línea
`Freekstyle GIF vertex transform skipped (no PSP renderer yet)` es esperada
en la compilación anterior y debe desaparecer o evolucionar cuando se empiece
a decodificar paquetes GIF.

### Compilar y preparar una prueba

Estas rutas son específicas del equipo de Juanpa. Requieren PSPDev, MSYS2 y
Python 3.12 ya instalados. No usar la salida como material para distribuir:

```powershell
cmd.exe /d /s /c '"C:\msys64\usr\bin\bash.exe" -lc "export PATH=/c/Users/Juanpa/Documents/PS2RC/work/tooling/bin:/c/Users/Juanpa/Documents/GBATOPSP/tools/pspdev/bin:$PATH; export PSPDEV=/c/Users/Juanpa/Documents/GBATOPSP/tools/pspdev; export TMP=/tmp TEMP=/tmp TMPDIR=/tmp; export PS2RC_WORK=C:/Users/Juanpa/Documents/PS2RC/work; export PS2RC_DISC=/c/Users/Juanpa/Documents/PS2RC/work/freekstyle/disc; export BDIR=/c/Users/Juanpa/Documents/PS2RC/work/tooling/freekstyle_psp; cd /c/Users/Juanpa/Documents/PS2RC; bash mk/build.sh --pack SLES-50753_v1.00 psp 1"'
```

Después, crear el resultado instalable:

```powershell
$env:PS2RC_WORK='C:\Users\Juanpa\Documents\PS2RC\work'
$env:PS2RC_DISC='C:\Users\Juanpa\Documents\PS2RC\work\freekstyle\disc'
& 'C:\Users\Juanpa\AppData\Local\Programs\Python\Python312\python.exe' 'C:\Users\Juanpa\Documents\PS2RC\ps2rc\pipeline\stage.py' --pack SLES-50753_v1.00 --out 'C:\Users\Juanpa\Documents\PS2RC\work\tooling\freekstyle_psp_ready' --eboot 'C:\Users\Juanpa\Documents\PS2RC\work\freekstyle\psp\EBOOT.PBP' --prx 'C:\Users\Juanpa\Documents\PS2RC\work\tooling\psp_exc\ps2rc_exc.prx'
```

Copiar la carpeta completa `freekstyle_psp_ready` a `PSP/GAME/` de la PSP.
Después de ejecutar, copiar de vuelta esa carpeta al área `ISOS/` local para
leer `session.log`. No copiar el ISO ni archivos de juego a esta bóveda.

### Próximo trabajo técnico: GIF → GE

1. Confirmar visualmente el marco y barra provisionales del backend GE. Revisar
   que `session.log` incluya `Freekstyle GE: PSP frame presentation enabled`.
2. Instrumentar `freekstyle_gif_wait` para registrar dirección, `qwc`, tag y
   una muestra acotada de los GIFtags que llegan al DMA.
3. Implementar un lector seguro de GIFtag: `NLOOP`, `EOP`, `FLG`, `NREG` y su
   lista de registros. Registrar primero los paquetes `PACKED` y `REGLIST`.
4. Traducir registros GS esenciales: `PRIM`, `RGBAQ`, `XYZ2`, `UV`,
   `TEX0`, `TEXA`, `FRAME`, `ZBUF`, `SCISSOR`, `XYOFFSET` y `TEST`.
5. Convertir primitivas al formato `sceGuDrawArray`. Empezar con sprites y
   triángulos sin textura; después texturas, CLUT y z-buffer.
6. Sólo cuando haya pantalla de menú estable, investigar entradas, transiciones
   y gameplay. Cada avance debe quedar probado en PSP física y documentado con
   el registro resultante.

No volver a acelerar artificialmente el loop ni convertir las esperas en
retornos vacíos sin validar que el juego progresa. Esos atajos produjeron
bucles y comportamientos engañosos en pruebas previas.

---

## Método para investigar un port nuevo de PS2 a PSP

1. **Identificar el disco.** Extraer `SYSTEM.CNF`, obtener serial, versión,
   ejecutable de arranque, tamaño y SHA-256. Un pack debe rechazar revisiones
   diferentes.
2. **Separar datos y código.** Mantener ISO, extracción, traducción generada,
   logs y salida en directorios ignorados. El pack publicado sólo contiene
   reglas, hooks y código propio.
3. **Crear un pack mínimo.** Declarar memoria, ELF, recursos de arranque y
   salida. Compilar una vez antes de añadir hooks complejos.
4. **Resolver el arranque en orden.** Reset/IOP → SIF/RPC → CD/DVD → memory
   card → pad → carga de archivos → VU/DMA → render.
5. **Usar los logs como evidencia.** Registrar sólo hitos, argumentos y
   errores útiles. Limitar logs dentro de loops: escribir miles de líneas hace
   más lenta la PSP y oculta el problema.
6. **Un hook sustituye una función que ya se entendió.** Anotar dirección,
   motivo, argumentos, efectos y evidencia de prueba. No usar un hook para
   ocultar un crash sin saber qué contrato debe cumplir.
7. **Construir y probar en pasos cortos.** Una modificación, una compilación,
   una prueba física, un `session.log`. Conservar el último estado que arrancó.
8. **Renderizar por capas.** Presentación GE → GIFtag → estado GS → primitivas
   sólidas → texturas → efectos → rendimiento.
9. **Medir memoria y tiempo.** PSP-2000/3000 ofrece 64 MB; evitar duplicar
   texturas, música o datos de disco. Usar buffers fijos y doble buffer GE.
10. **Documentar límites.** «Arranca», «menú visible» y «jugable» son hitos
    distintos. No presentarlos como equivalentes.

---

## Desarrollo general para PSP

### Estructura útil

- Un EBOOT de homebrew suele contener `PARAM.SFO`, `ICON0.PNG`, imágenes XMB,
  opcionalmente `ICON1.PMF` y `SND0.AT3`, además del ejecutable.
- Si el programa necesita datos grandes, ponerlos junto al EBOOT en su carpeta
  `PSP/GAME/<APP>/` y abrirlos con rutas relativas de PSP. Probar rutas reales
  de `ms0:/` en consola física.
- La pantalla PSP es 480 x 272. Para GE, una superficie 5650 con stride 512 y
  doble buffer consume aproximadamente 544 KiB.
- `sceGuInit`, `sceGuStart`, `sceGuFinish`, `sceGuSync` y
  `sceDisplaySetFrameBuf` forman una base mínima de presentación. El comando
  GE no debe usar memoria temporal antes de terminar y sincronizar el trabajo.

### Audio e imágenes de XMB

- No basta cambiar extensión: PNG debe ser PNG y AT3 debe contener el perfil
  que XMB acepta.
- Convertir y validar el audio como parte del empaquetado, igual que imágenes.
- Para música de XMB, conservar un límite de duración/tamaño y metadatos RIFF
  correctos. Si no se oye, comprobar primero códec, bitrate, sample rate,
  frames y bloques `fact`/`smpl`.

### Rendimiento y depuración

- Primero corregir funcionalidad; después perfiles de rendimiento. Cambiar
  clocks o frameskip sin medición puede degradar el modo normal.
- El log debe incluir versión/pack, etapa actual, archivos abiertos, contadores
  de frames y la razón de cada salida.
- En PSP física, copiar el directorio entero de la aplicación de vuelta al PC,
  incluyendo `session.log`, configuración y saves de prueba. No modificar el
  original hasta guardar una copia.

### Herramientas y referencias

- PSPDev y PSPSDK: toolchain y librerías de PSP.
- gpSP Kai: emulador usado como base del empaquetador GBA.
- PS2RC: recompilador estático y ejemplo de runtime PS2→PSP.
- `pspbuild`: conversión de audio para recursos del XMB.
- PPSSPP: útil para inspección rápida, pero no reemplaza una prueba física de
  homebrew con módulos especiales o mapeos de memoria.

---

## Estado para retomar la próxima sesión

1. Preguntar o comprobar si la PSP muestra el marco GE provisional de
   Freekstyle.
2. Si existe una carpeta nueva copiada desde PSP en `PS2RC/ISOS/`, abrir su
   `session.log` y buscar `Freekstyle GE`, errores, última carga de recurso y
   `result=`.
3. Mantener el paquete Freekstyle como experimento: aún no afirmar que existe
   menú, controles funcionales ni gameplay.
4. Si el backend GE inicia bien, instrumentar los paquetes GIF y continuar el
   plan «GIF → GE» de arriba. Si no inicia, revisar orden de
   `hle_pack_boot_init`, disponibilidad de `libpspgu` y cualquier error que
   aparezca en el registro.
5. Para GBA a PSP, conservar la rama/release estable y sólo retomar los save
   states tras reproducir el fallo con una ROM de prueba y una PSP física.

## Comprobaciones antes de publicar

```powershell
git status --ignored
git diff --check
```

Revisar manualmente que no se hayan añadido contenido de juegos, BIOS,
compilados generados, credenciales ni instalaciones de herramientas.

---

## Bitácora: Freekstyle PSP — 7 de noviembre de 2026

### Propósito y límites

Se está investigando un port experimental de la edición PAL de Freekstyle
(`SLES-50753`, versión 1.00) a PSP mediante PS2RC. El ISO, sus archivos
extraídos, EBOOTs de prueba y logs son datos privados del usuario: viven bajo
`C:/Users/Juanpa/Documents/PS2RC/work/` o `ISOS/` y no se publican. El pack
publicable contiene sólo reglas, hooks y código propio.

La consola de validación es una PSP-2000 con CFW 6.61 y 64 MB de RAM. PPSSPP
no es criterio de éxito para este EBOOT; cada cambio se confirma en hardware y
se analiza con el `session.log` devuelto por el usuario.

### Estado comprobado

| Hito | Estado | Evidencia |
| --- | --- | --- |
| Carga del ELF, IOP, CD/DVD y memory card | Funciona | El log registra módulos IRX, servidor CD y tarjeta virtual de 8 MB. |
| Frecuencia PSP | Funciona | PSP-2000 opera a CPU 333 MHz y bus 166 MHz. |
| Padman y controles | Funciona | Enlaces RPC `0x80000100` y `0x80000101`; los botones de PSP aparecen en el log. |
| VU0 | Funciona para el arranque | Hito `first VCALLMS run by the Freekstyle VU0 module`. |
| Splash de apertura | Visible | `SPLASH1.LSC` se predecodifica desde el disco propio a `images/SPLASH1.rgba` y se presenta por GE. |
| Progresión desde splash | Funciona | Tras Cross el juego alcanza la carga de `SXDATA/OPENING/EAS_PAL.FLM`. |
| Vídeo FLM | Pendiente | Se añadió el archivo requerido al stage. Falta implementar o adaptar reproducción/salto de FLM. |
| Menú y gameplay | Pendiente | Aún no se han renderizado primitivas/texturas GS completas ni probado navegación de menú. |

### Cambios realizados en esta sesión

1. Se corrigieron los dos sondeos DMA de libdma mediante los hooks
   `freekstyle_dma_idle_single` (`0x001009e0`) y
   `freekstyle_dma_idle_all` (`0x00100b60`). Ambos reportan DMA ya completado,
   porque la capa PSP consume esas transferencias de forma síncrona.
2. Se mantuvo `freekstyle_gif_wait` para completar el envío GIF sin entrar en
   un sondeo MMIO inexistente en el modelo PSP compacto.
3. Se añadió un padman nativo en `pack_main.c`. El código original de
   `scePadInit` y `scePadPortOpen` sigue ejecutándose para crear su estado
   local; los RPC de IOP `0x80000100/101` suministran los dos frames de 128 B
   por puerto.
4. El frame del mando ahora reproduce el contrato observado en la referencia:
   contador, estado estable, tabla de modos, actuadores, presiones y paso de
   digital (`0x41`) a analógico (`0x73`) al recibir `SetMainMode` (comando 6).
5. Se sintetizan dos señales por VBlank: fin de DMA VIF (`0x0024dbe0`) y tick
   de actualización de frontend (`0x0024dd38`). Sin ellas el juego quedaba en
   los bucles `0x001936e0` y `0x001938cc`.
6. Se usó la referencia local `freekstyle-native-reference` para entender el
   formato de padman, `.LSC` y `.FLM`. Su herramienta `lsc2raw` produjo el
   sustituto de `SPLASH1.LSC` con cabecera `FSLR`, ancho 512, alto 448 y RGBA
   en el orden que consume el backend PSP.
7. El stage declara ahora toda `SXDATA/OPENING/*` y todo `SXDATA/FEND/*`.
   Esto incluye `EAS_PAL.FLM` e `INTROPAL.FLM`, evitando una prueba adicional
   por cada recurso de apertura faltante. La salida completa de frontend es
   `work/tooling/freekstyle_psp_frontend_full/` (~62.5 MB).

### Archivos que definen el port actual

| Archivo | Responsabilidad |
| --- | --- |
| `games/SLES-50753_v1.00/pack.toml` | Identidad, memoria, stage mínimo y recursos de arranque. |
| `games/SLES-50753_v1.00/hooks.def` | Direcciones de SDK, pad, DMA, GIF y cámara sustituidas. |
| `games/SLES-50753_v1.00/src/pack_main.c` | CD/SIF, padman, VBlank, VU0 y contratos específicos de Freekstyle. |
| `games/SLES-50753_v1.00/src/freekstyle_ge.c` | Presentación GE PSP, lector parcial de GIF y presentación del splash predecodificado. |
| `ps2rc/pipeline/stage.py` | Admite `[stage].assets`; valida destinos relativos antes de copiar recursos generados desde el disco del usuario. |

### Compilar y stage actual

La traducción a usar es `work/freekstyle/trans_vftoi` y el directorio de build
es `work/tooling/freekstyle_psp_vftoi`. Compilar con:

```powershell
cmd.exe /d /s /c '"C:\msys64\usr\bin\bash.exe" -lc "export PATH=/c/Users/Juanpa/Documents/PS2RC/work/tooling/bin:/c/Users/Juanpa/Documents/GBATOPSP/tools/pspdev/bin:/usr/bin:$PATH; export PSPDEV=/c/Users/Juanpa/Documents/GBATOPSP/tools/pspdev; export TMP=/tmp TEMP=/tmp TMPDIR=/tmp; export PS2RC_WORK=C:/Users/Juanpa/Documents/PS2RC/work; export PS2RC_DISC=/c/Users/Juanpa/Documents/PS2RC/work/freekstyle/disc; export TRANS=C:/Users/Juanpa/Documents/PS2RC/work/freekstyle/trans_vftoi; export BDIR=/c/Users/Juanpa/Documents/PS2RC/work/tooling/freekstyle_psp_vftoi; cd /c/Users/Juanpa/Documents/PS2RC; bash mk/build.sh --pack SLES-50753_v1.00 psp 1"'
```

Preparar una carpeta completa de frontend para la PSP:

```powershell
$env:PS2RC_WORK='C:\Users\Juanpa\Documents\PS2RC\work'
$env:PS2RC_DISC='C:\Users\Juanpa\Documents\PS2RC\work\freekstyle\disc'
& 'C:\Users\Juanpa\AppData\Local\Programs\Python\Python312\python.exe' 'C:\Users\Juanpa\Documents\PS2RC\ps2rc\pipeline\stage.py' --pack SLES-50753_v1.00 --out 'C:\Users\Juanpa\Documents\PS2RC\work\tooling\freekstyle_psp_frontend_full' --eboot 'C:\Users\Juanpa\Documents\PS2RC\work\freekstyle\psp\EBOOT.PBP' --prx 'C:\Users\Juanpa\Documents\PS2RC\work\tooling\psp_exc\ps2rc_exc.prx'
```

Copiar la carpeta completa a `PSP/GAME/`, ejecutar, y devolver esa misma
carpeta bajo `PS2RC/ISOS/` para inspeccionar el nuevo `session.log`.

### Próximos pasos, en orden

1. Probar la salida `freekstyle_psp_frontend_full`. El log de la prueba con
   `EAS_PAL.FLM` disponible confirma su lectura y después se detiene en
   `0x001abb10`, esperando el reproductor de película.
2. Adaptar el demux de FLM de la referencia para PSP o implementar un salto
   correcto que preserve el estado de la máquina de juego. Los FLM son MPEG-2
   de 512 x 448 con audio VAGM; no inventar un éxito de lectura sin completar
   la señal/estado que espera el juego.
3. Al llegar al menú, convertir las pantallas LSC necesarias desde los datos
   privados del disco a recursos FSLR, asociarlos por nombre y presentarlos.
4. Sustituir la presentación estática por render GS progresivo: GIFtag,
   estado GS, sprites/triángulos, texturas y CLUT. El backend actual sólo
   entiende algunos uploads PSMCT32 y no es aún un renderer de Freekstyle.
5. Después de un menú visible, ampliar stage de forma incremental según los
   archivos que el log pida. Nunca usar comodines amplios para vídeos: por
   ejemplo `INTROPAL.FLM` mide aproximadamente 45.7 MB y no se necesita para
   el siguiente punto de investigación.

### Limpieza segura

- Conservar: `freekstyle_psp_vftoi`, `psp_exc`, `bin`,
  `freekstyle-native-reference` y sólo una salida de prueba activa.
- Se pueden regenerar: `freekstyle_psp`, `freekstyle_psp_ready` y directorios
  de salida anteriores; no contienen código fuente canónico.
- Evitar subir o copiar a `Referencias/`: ISO, `disc/`, `trans*/`, `EBOOT.PBP`,
  `ps2rc.elf`, `session.log`, tarjetas virtuales y vídeos/imagenes extraídos.
- Las carpetas `.edge-icon`, `Cache`, `Code Cache`, `GPUCache`, `Crashpad` y
  `__pycache__` dentro de copias de referencia son cachés reemplazables, no
  parte del código fuente. Se pueden eliminar con el programa que las creó
  cerrado.

---

## Actualización: 9 de noviembre de 2026 — entrada y siguiente prueba

### Resultado de `freekstyle_psp_frontend_full_v2`

El registro de la PSP completó el arranque, leyó `ENGLISH.DAT`, fuentes,
paletas y `SPLASH1.LSC`, y mostró el splash mediante GE durante casi cien
segundos. No hubo cierre inesperado: la salida fue solicitada desde HOME.

El hook de `sceDmaSend` de VIF (`0x001011a0`,
`freekstyle_dma_submit`) eliminó el bloqueo anterior tras el primer botón.
El estado actual se mantiene en el frontend; la rutina más activa
`0x0012ee58` reinicializa estructuras de la pantalla y no es por sí misma
el bloqueo DMA.

El log registra muestras de PSP como `4000` (Cross) y `0008` (Start), pero
esa línea procede de la capa de PSP y no demostraba que el binario de PS2 las
recibiera. La implementación de libpad de PS2SDK confirma que Freekstyle usa
padman nuevo: dos bloques de 128 bytes, con `frame` en `+88`, `length` en
`+96` y `state/reqState` en `+112/+113`.

### Cambio actual: trazado de `scePadRead`

En `games/SLES-50753_v1.00/hooks.def`, el gancho de `0x00112798` ahora es
`freekstyle_pad_read`. Su implementación en
`games/SLES-50753_v1.00/src/pack_main.c` crea el paquete DualShock analógico
de 32 bytes desde `hle_plat_pad_read`, lo copia al destino de Freekstyle y
emite `Freekstyle padRead:` sólo cuando cambian los botones. Así se prueba el
paquete recibido por el juego, no sólo la lectura del mando PSP.

No duplicar el hook con `scePadRead`: dos nombres para `0x00112798` producen
dos definiciones de `fn_00112798` y el enlazador falla. La compilación correcta
del 9 de noviembre terminó con `EBOOT.PBP` de 10,255,508 bytes.

### Prueba preparada

La carpeta completa para `PSP/GAME/` es:

```text
C:/Users/Juanpa/Documents/PS2RC/work/tooling/freekstyle_psp_input_trace/
```

Contiene EBOOT, `ps2rc_exc.prx`, configuración, `discmap.txt`, `FEND` y
`OPENING`: 62.5 MB. Mantenerla íntegra para esta prueba.

### Pasos de prueba y lectura del resultado

1. Copiar `freekstyle_psp_input_trace` a `ms0:/PSP/GAME/`.
2. En el splash, pulsar Cross, Start, una dirección y Circle; esperar de dos
   a cinco segundos entre cada uno.
3. Salir por HOME y devolver la carpeta completa a `PS2RC/ISOS/`.
4. En `session.log`, buscar `Freekstyle padRead: buttons 4000` para Cross y
   `Freekstyle padRead: buttons 0008` para Start, seguidos de un nuevo
   `Freekstyle CD:`.

| Evidencia | Acción siguiente |
| --- | --- |
| `padRead` y un recurso nuevo | Investigar ese recurso y continuar renderer o FLM según su nombre. |
| Muestras `pad:` sin `padRead` | Localizar la ruta de entrada real del frontend. |
| `padRead` sin cambio de estado | Inspeccionar la máquina de splash e implementar un salto controlado. |
| Espera de `.FLM` | Adaptar el demux MPEG-2/VAGM o devolver correctamente el estado de película terminada. |

### Trabajo pendiente hasta menú y gameplay

1. Confirmar que el frontend recibe controles y abandona el splash.
2. Completar o saltar correctamente las secuencias FLM.
3. Predecodificar y asociar las pantallas LSC requeridas como FSLR.
4. Ampliar `freekstyle_ge.c` para sprites, texturas, CLUT y primitivas GS.
5. Tras un menú navegable, incluir sólo los datos de pista que pida el log y
   trabajar VIF/VU, audio y render de carrera.

Antes de cada build, confirmar que cada dirección aparece una vez en
`hooks.def`; después ejecutar:

```powershell
git -C C:\Users\Juanpa\Documents\PS2RC diff --check
```


