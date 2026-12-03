# Preparar y usar GBA a PSP en Windows

Esta guia deja el proyecto listo para que despues se abra con doble clic y se genere un EBOOT desde la interfaz. Los archivos personales se mantienen fuera del repositorio.

## Requisitos

- Windows 10 u 11, Git y [.NET SDK 9](https://dotnet.microsoft.com/download/dotnet/9.0).
- El SDK de PSP con `psp-gcc`, `psp-strip`, PSPSDK, `kubridge` y `systemctrl`. PSPDev recomienda instalarlo en WSL para Windows; consulta su [guia oficial](https://pspdev.github.io/installation/windows.html).
- Para usar el script incluido tal como esta, deja una instalacion MSYS2 en `tools/msys64` y la raiz de PSPDev en `tools/pspdev`. Debe existir `tools/pspdev/bin/psp-strip.exe`.

El script de compilacion crea temporalmente una union `C:\msys64` hacia `tools/msys64`, porque las herramientas de PSPDev esperan esa ruta. No instala ni descarga herramientas por su cuenta.

## Preparacion unica

Abre PowerShell en la carpeta del proyecto y ejecuta estos pasos. El primero descarga solo el codigo fuente de gpSP.

```powershell
git clone https://github.com/PSP-Archive/unofficial-gpSP-kai.git vendor/gpsp-kai
powershell -ExecutionPolicy Bypass -File native/build-gpsp-windows.ps1
dotnet build src/GbaToPsp/GbaToPsp.csproj -c Release
```

El segundo comando aplica [native/gpsp-kai.patch](native/gpsp-kai.patch), incorpora el cargador del paquete y deja el ELF en `native/build/gpsp_bundle.elf`. No subas `vendor/`, `tools/`, `native/build/` ni `out/`: ya estan excluidos por [.gitignore](.gitignore).

Si usas PSPDev desde WSL en lugar de MSYS2, adapta el script de compilacion a esa instalacion o compila el mismo codigo con `PSPDEV` apuntando a tu SDK; la aplicacion de Windows solo necesita despues `native/build/gpsp_bundle.elf`.

## Crear un juego

1. Guarda el BIOS de GBA que extraiste de tu propio hardware fuera de esta carpeta. Debe medir exactamente 16 KiB.
2. Abre [Abrir GBA a PSP.cmd](Abrir%20GBA%20a%20PSP.cmd). Si la interfaz aun no esta compilada, el iniciador la compila una vez.
3. Selecciona la ROM `.gba`, el BIOS externo, el titulo y la carpeta de salida. Puedes elegir `ICON0.PNG`, `PIC0.PNG`, `PIC1.PNG`, `ICON1.PMF` y `SND0.AT3`; son opcionales.
   Las casillas **Activar boton HOME** y **Salida TV (PSP-2000)** agregan los modulos respectivos solo cuando los necesitas.
4. Pulsa **Crear EBOOT.PBP**. Copia la carpeta creada dentro de `out/PSP/GAME/` a `PSP/GAME/` en la consola.

Las imagenes deben ser PNG reales. Algunos sitios descargan WebP con una extension `.png`; renombrarlos no los convierte y la aplicacion mostrara un error que indica el archivo afectado.

## Controles dentro del juego

| Accion | Control |
| --- | --- |
| Abrir ajustes | `SELECT + START` a la vez |
| Cambiar pestaña | `L` y `R` |
| Elegir ajuste | Cruceta arriba y abajo |
| Cambiar valor | Cruceta izquierda y derecha |
| Guardar estado rapido | `SELECT + L` |
| Cargar estado rapido | `START + R` |
| Guardar y volver | `START`, `SELECT` o cuadrado |

La primera pestaña incluye **Avance rapido**. La segunda permite guardar y cargar save states por ranura. La tercera cambia los botones de accion y rapid fire A/B; el analogico y la cruceta quedan siempre como direcciones.

Los valores nuevos se guardan en la carpeta del juego que crea el EBOOT. En un paquete nuevo los valores son sin frameskip, filtro apagado, 4:3 y 333 MHz.

## Cruceta y analogico

La pestana **CONTROLES** ofrece dos interruptores independientes: **Cruceta**
y **Analogico**. Ambos empiezan activados. Desactiva la cruceta si tiene
pulsaciones defectuosas; el analogico seguira moviendo al personaje y
navegando las tres pestanas del menu rapido.

El guardado nativo de la ROM se escribe automaticamente en `GBA/SAV/game.sav`
al siguiente ciclo de emulacion despues de que el juego guarda.

## Para publicar el codigo

Publica solamente los archivos seguidos por Git. Antes de subir, revisa `git status --ignored`: BIOS, ROMs, copias de gpSP, PSPDev, compilados y EBOOTs deben aparecer como ignorados. No incluyas archivos personales ni material con licencia que no tengas permiso de redistribuir.
