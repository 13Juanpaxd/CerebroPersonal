# Continuar MKDS-PSP en otra PC

Copia de trabajo del **7 de diciembre de 2026**. Contiene el runtime modificado,
las herramientas de traduccion, la plataforma PSP, pruebas, licencias y notas.
No es un port terminado. La ultima prueba fisica confirmada completo 716 llamadas
nativas SurroundProc; el cargador fragmentado del overlay 1 sigue pendiente de
resultado fisico. No se ha recibido una prueba nueva durante esta transferencia.

## Que abrir primero

1. [Estado, decisiones y siguientes pasos](docs/ESTADO.md).
2. [Historial completo](docs/HISTORIAL.md).
3. [Evaluacion Ronyx y codigo nativo](hardware-reports/ronyx-native-source-assessment.md).
4. [Reglas de modulos, fibras e interrupciones](.github/instructions/psp-resident-modules.instructions.md).

Los enlaces de esas notas a informes fisicos, imagenes y builds historicos son
referencias a evidencia local que no se incluye en GitHub. Sus conclusiones estan
resumidas en las notas. El README original del proyecto conserva estados antiguos;
usar esta guia y la nota principal para decidir el siguiente trabajo.

## Requisitos externos

- Windows y Python 3.12; la copia se verifico con Python 3.12.10.
- Git para obtener este cerebro y, opcionalmente, las referencias.
- PSPDev/MSYS2 con compilador PSP, PSPSDK, make y GCC UCRT64 para las pruebas de host.
  En la maquina original: PSP GCC 15.2.0, GNU Make 4.4.1 y GCC host 16.2.0.
- La ROM propia EUR AMCP revision 0, de 33.554.432 bytes, SHA-1
  `ce97d9b43f0d3ca0d48b781983e8a16f6393378f`.

La ROM y la instalacion de herramientas se trasladan **por separado**, fuera del
repositorio y del vault. Una forma de conservar el entorno que ya funciona es
copiar privadamente la carpeta `tools` original completa. No incluirla en GitHub.
El lanzador actual espera esta estructura bajo la ruta elegida:

```text
tools/
  msys64/usr/bin/bash.exe
  msys64/ucrt64/bin/gcc.exe
  msys64/pspdev/bin/psp-gcc.exe
```

PSPDEV se resuelve como `/pspdev` dentro de MSYS2. Comprobar montajes o enlaces al
trasladar herramientas; copiar un acceso directo roto no equivale a instalar PSPDev.
No se ha probado una instalacion nueva de toolchain en una segunda PC. Una version
distinta puede producir tamanos y hashes de binarios distintos.

## Preparar y comprobar

En PowerShell, abrir esta carpeta y ajustar las dos rutas externas:

```powershell
$env:MKDS_PSP_TOOLS = 'D:\Herramientas\tools'
$env:MKDS_PSP_ROM = 'D:\ROMS-privadas\Mario Kart DS.nds'
python retomar.py doctor
python retomar.py regenerar
python retomar.py test
```

`doctor` comprueba la estructura y consulta las versiones. `regenerar` verifica
la identidad de la ROM, extrae los datos y traduce ARM9, ARM7 y overlays usando
**nuestras herramientas modificadas**. Despues compara 85 archivos con las huellas
de la copia actual: si difieren, detenerse e investigar; no asumir equivalencia.
No se necesita pip para estos scripts: utilizan la biblioteca estandar de Python.

La extraccion y el C generado se crean localmente en `upstream/extraido` y
`upstream/generado`. Estan excluidos por Git. Tampoco se incluyen en esta entrega:
el codigo traducido conserva contenido del juego y se regenera desde la ROM propia.

## Compilar el diagnostico actual

```powershell
python retomar.py compilar
```

La primera compilacion desde cero tarda varios minutos: el flujo actual compila
tambien una variante dinamica para preparar modulos y exportaciones. Las
recompilaciones posteriores reutilizan objetos.

El lanzador verifica el generado y ejecuta pruebas, compilacion de objetos y core,
preparacion de importaciones de overlays, construccion de fragmentos y EBOOT final.
Los PRX monoliticos construidos para obtener importaciones no se deben instalar
como sustituto de los fragmentos. Salida local:

[dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC](dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/).

El build coloca una copia privada de la ROM en esa salida, como `mkds.nds`.
La carpeta `dist` completa esta ignorada por Git. Revisar sus archivos antes de
copiarla a la PSP; el lanzador **no escribe automaticamente en E:**.
Esta compilacion es un diagnostico de unos 60 segundos, no un juego jugable.

## Fuentes y referencias

El [manifiesto de procedencia](SOURCE-MANIFEST.json) identifica cada archivo
copiado y su SHA-256 original. [Huellas del generado](generated-expected.json)
permiten comprobar que se reconstruyo el mismo C, sin distribuir ese C.
La copia de `build.py` tiene dos cambios de portabilidad: pruebas y staging
aceptan la ROM externa indicada por `MKDS_PSP_ROM`. El resto del codigo copiado
conserva sus bytes originales. `retomar.py` y esta guia son nuevos.

La base incluida procede de DS-Kart-Recompiled en
`a4a9dc6908ab8b8cfd012a7ef56786b80c883ed6`; incluye nuestras modificaciones,
no basta con clonar upstream sin ellas. [Licencia de la base](upstream/LICENSE)
y [licencia del componente nativo](platform/native_surround.LICENSE).
Las dependencias de terceros incluidas mantienen sus licencias.

Las dos referencias Ronyx no son necesarias para reconstruir el diagnostico
actual. Para seguir investigando, obtenerlas fuera del vault o en `references`
(ignorado), usando las revisiones estudiadas:

```powershell
git clone https://github.com/RonyxDumb/mkds references/mkds
git -C references/mkds checkout 4837cbcc00cb30b9efc6c3ba003478f00b2124e9
git clone https://github.com/RonyxDumb/mkds-android references/mkds-android
git -C references/mkds-android checkout cb48cb48025e3394f8446f5041dde0911ffd397c
```

## Siguiente tarea de desarrollo

Probar el cargador de 54 fragmentos del overlay 1 en PSP-3000 y recoger eventos
CHUNK, contadores activos, errores y memoria. Si los ocho slots estan activos,
reagrupar llamadas; nunca descargar codigo con una pila pendiente. El objetivo
inmediato es ejecutar RunNicknameScene y llegar al menu con botones. Despues:
overlays restantes, render GU, una pista y audio, con mediciones por etapa.

No subir ROM, recursos extraidos, C traducido, EBOOT/PRX, capturas, partidas ni
logs fisicos. El archivo `.gitignore` protege las rutas habituales; no sustituye
revisar `git status` antes de publicar. Esta entrega no hace commit ni push.

[Validacion de esta transferencia y compilacion limpia](VALIDACION-TRANSFERENCIA.md).
