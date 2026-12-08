# Mario Kart DS hacia PSP â€” trabajo en curso

## Etapa 2 â€” PSP 3000, port nativo

### ValidaciÃ³n en la consola del usuario

El usuario confirmÃ³ que las pantallas alternan y los botones se leen bien en su
PSP 3000. Se recuperÃ³ y conservÃ³ el [informe original de hardware](hardware-reports/psp3000-stage2-18114a805faf.txt):

- ParticiÃ³n libre con la prueba cargada: **51 287 808 bytes (48,91 MiB)**.
- Mayor bloque libre: **51 029 760 bytes (48,67 MiB)**.
- Datos de las dos imÃ¡genes de prueba: 393 216 bytes; textura: 262 144 bytes.
- Buffers de presentaciÃ³n: 1 114 112 bytes de **VRAM**, contabilizados aparte de RAM.

Comparar los 48,91 MiB libres con los 45,84 MiB de secciones del enlace parcial
deja solo unos 3,07 MiB como referencia preliminar. **No es una predicciÃ³n de RAM
libre del juego:** la prueba ya ocupa memoria, el enlace final cambiarÃ¡ tamaÃ±os,
y faltan servicios, pilas, heap, grÃ¡ficos y audio. La mediciÃ³n no prueba que el
juego completo pueda cargarse ni ejecutarse. No se midiÃ³ el rendimiento de carreras.

La siguiente etapa debe reducir o distribuir la residencia del cÃ³digo y conectar
el lector paginado, sin reservar la ROM completa. La carga de overlays deberÃ¡
respetar cuÃ¡les pueden coexistir: no se asumirÃ¡ que siempre hay uno solo activo.
DespuÃ©s se podrÃ¡ comprobar un arranque instrumentado y volver a medir memoria.

Objetivo confirmado por el usuario: **PSP 3000 y port nativo por etapas**.
La ruta elegida traduce ARM/Thumb a C y compila ese C para MIPS; no se estÃ¡
aÃ±adiendo un intÃ©rprete ARM ni adaptando un emulador general de Nintendo DS.
Sigue siendo necesario implementar los servicios de hardware de los que depende el juego.

**Resultado de compilaciÃ³n:** las 80 unidades de C generado compilaron para MIPS
y enlazaron juntas en un objeto reubicable junto con los mÃ³dulos CPU, BIOS y memoria.
No es un EBOOT ejecutable del juego: siguen pendientes servicios del runtime y bibliotecas.

| Grupo | Objetos | Bytes `text` |
|---|---:|---:|
| ARM9 principal y tablas | 53 | 32 141 252 |
| ARM7 | 10 | 3 149 996 |
| Overlay 0 | 6 | 3 788 196 |
| Overlay 1 | 6 | 2 641 676 |
| Overlay 3 | 5 | 1 604 024 |
| Total generado | 80 | 43 325 144 |

Son unos 41,3 MiB de secciones `text` de objetos, no una mediciÃ³n de RAM de ejecuciÃ³n.
El enlace parcial con los tres mÃ³dulos del runtime suma 43 331 607 bytes de `text`,
8 de `data` y 4 735 500 de `bss`: aproximadamente 45,8 MiB antes de muchos servicios,
grÃ¡ficos, audio, pilas y heap. Puede cambiar con enlace final, eliminaciÃ³n de secciones
y carga por mÃ³dulos. No demuestra que quepa ni que arranque.
Los sÃ­mbolos aÃºn sin resolver estÃ¡n en [unresolved-symbols.txt](build/unresolved-symbols.txt).
Incluyen tanto funciones de la biblioteca C como el planificador, E/S y cambios de contexto.

La presentaciÃ³n grÃ¡fica nativa usa `sceGu`, dos buffers 8888 en VRAM (1 114 112
bytes) y una textura RAM de 262 144 bytes. Recibe dos imÃ¡genes DS de 256Ã—192,
selecciona una y la muestra en 360Ã—270, centrada en 480Ã—272, con proporciÃ³n 4:3.
Convierte explÃ­citamente el RGB del runtime a los colores ABGR de PSP.
Los patrones de esta prueba son sintÃ©ticos: no son capturas ni grÃ¡ficos del juego.

El lector [rom_reader.c](platform/rom_reader.c) usa cuatro pÃ¡ginas de 64 KiB,
en lugar de reservar toda la ROM. Se verificaron 1 000 lecturas aleatorias de
70 000 bytes contra el original, ademÃ¡s de EOF, desbordamiento y cruces de pÃ¡gina.
Es una pieza preparada para integrar: todavÃ­a no reemplaza el acceso al cartucho
del runtime. No es seguro compartir una instancia entre hilos sin sincronizaciÃ³n.

### Compilar y comprobar

Desde esta carpeta, en una terminal:

```text
python build.py test
python build.py platform
python build.py generated
python build.py native-audit
```

[build.py](build.py) evita el problema de ejecuciÃ³n de scripts PowerShell que
impidiÃ³ ejecutar el lanzador anterior. No cambia la polÃ­tica de PowerShell.
Usa el PSPDev/MSYS2 ya instalado; `MKDS_PSP_TOOLS` permite seleccionar otra raÃ­z.
La compilaciÃ³n generada es incremental y usa dos procesos. Los resultados son
objetos MIPS, no un ejecutable completo del juego. Al completar escribe
[generated-size.json](build/generated-size.json) y [generated-size.csv](build/generated-size.csv).

### Prueba en la consola

El paquete es [MKDS_PSP_STAGE2_TEST.zip](dist/MKDS_PSP_STAGE2_TEST.zip).
Extrae su carpeta `PSP` en la tarjeta. Abre **MKDS PSP - Platform Stage 2**:

1. Al iniciar deben verse barras roja, verde y azul y el estado SUPERIOR.
2. SELECT + R cambia al tablero de colores de la pantalla INFERIOR.
3. Mantener la combinaciÃ³n no debe provocar cambios repetidos. Suelta ambos para repetir.
4. La cruceta y los botones cambian los registros mostrados. El tÃ¡ctil permanece en cero.
5. HOME debe cerrar la aplicaciÃ³n.

El programa muestra la memoria libre y el mayor bloque de la particiÃ³n y escribe
`platform-report.txt` en el directorio de trabajo si puede abrirlo. Son mediciones
de esta prueba pequeÃ±a, no la memoria disponible despuÃ©s de cargar el juego.
El usuario ya validÃ³ cambios de pantalla y botones en PSP 3000 y proporcionÃ³ el
informe anterior. No se ha probado aquÃ­ en PPSSPP ni se ha ejecutado el juego.

## Estado real

**TodavÃ­a no hay un Mario Kart DS jugable en PSP.** Hay una prueba grÃ¡fica compilada,
controles, lector de ROM paginado y una traducciÃ³n local del juego a C.
No se ha medido rendimiento del juego en PSP ni PPSSPP.

La ROM usada es AMCP revisiÃ³n 0, SHA-256
`d1dd7a96e6c8c912faac2e4accb83682de0f42bac34f1ad5313d6cb78fb8d225`.
El objetivo solicitado es pantalla superior por defecto, alternar a la inferior
mediante una combinaciÃ³n y poder usar los menÃºs sin pantalla tÃ¡ctil.
La combinaciÃ³n inicial de la prueba es SELECT + R; se puede cambiar.

## Lo que ya estÃ¡ hecho

- [platform/input.c](platform/input.c): mapeo PSP a botones DS activos a cero,
  estado de pantalla seleccionada y lÃ¡piz siempre levantado. No depende del SDK.
- SELECT + R alterna una vez; hay que soltar ambos botones para rearmarlo.
  Mientras la combinaciÃ³n estÃ¡ activa y durante su liberaciÃ³n, sus botones se
  consumen; los demÃ¡s, como acelerar, siguen funcionando. Si R ya estaba pulsado
  antes de SELECT, su pulsaciÃ³n anterior ya llegÃ³ al juego: no se promete deshacerla.
- [platform/test_input.c](platform/test_input.c): pruebas de mapeo, combinaciÃ³n,
  liberaciÃ³n y ausencia de contacto tÃ¡ctil para las 65 536 mÃ¡scaras de entrada.
  Pasaron con GCC de Windows y avisos tratados como errores.
- [platform/main.c](platform/main.c): aplicaciÃ³n PSP de diagnÃ³stico con patrones
  y registros de botones; **no representa las pantallas del juego**.
- [build.py](build.py): construye, verifica y empaqueta el diagnÃ³stico.
- TraducciÃ³n ARM9/ARM7 y overlays 0, 1 y 3 generada localmente con el proyecto upstream.
  El overlay 2 no aporta funciones traducidas en esa herramienta.
- Las 80 unidades generadas compiladas; enlace reubicable conjunto verificado.
  El enlace reubicable permite sÃ­mbolos externos pendientes y no es un ejecutable.

## Probar los controles

Copia la carpeta completa [MKDS_CONTROLS_TEST](dist/PSP/GAME/MKDS_CONTROLS_TEST/)
a `PSP/GAME/` de la tarjeta, o abre su EBOOT en PPSSPP.
El nombre visible es **MKDS PSP - Platform Stage 2**.
Se espera pantalla SUPERIOR al iniciar, cambio con SELECT + R y salida con HOME.

| PSP | Nintendo DS |
|---|---|
| Cruceta | Cruceta |
| Cruz | A |
| CÃ­rculo | B |
| TriÃ¡ngulo | X |
| Cuadrado | Y |
| L / R | L / R |
| Start / Select | Start / Select |

Desactivar el lÃ¡piz en este mÃ³dulo no elimina automÃ¡ticamente los elementos
visuales tÃ¡ctiles del juego ni demuestra que todos sus menÃºs puedan recorrerse.
Eso requiere integrar el mÃ³dulo y verificar cada flujo: perfil, selecciÃ³n, carrera,
pausa, resultados y guardado. El micrÃ³fono es otra entrada diferente y no se ha adaptado.

## Base tÃ©cnica y obstÃ¡culos medidos

La copia [upstream/](upstream/) viene de
[AlonsoTlol/DS-Kart-Recompiled](https://github.com/AlonsoTlol/DS-Kart-Recompiled),
commit `a4a9dc6908ab8b8cfd012a7ef56786b80c883ed6`, con licencia MIT conservada.
La herramienta genera C desde la ROM propia; no es una recuperaciÃ³n del cÃ³digo
fuente original. Las afirmaciones de compatibilidad para PC de ese proyecto no
se han verificado aquÃ­.

Su cola SDL reserva ocho estructuras con 256Ã—384 y 1024Ã—1536 pÃ­xeles de 32 bits:
51 MiB solo en esa cola. Hay ademÃ¡s imÃ¡genes HD, memoria DS, ROM y otros datos.
Su capa POSIX pide al menos 8 MiB de pila por hilo. Esa arquitectura debe
rediseÃ±arse; recompilarla sin cambios no demuestra viabilidad en PSP.

La traducciÃ³n local produjo 80 archivos C, unos 234 MB de texto en total.
Este tamaÃ±o es el del cÃ³digo fuente generado, no el consumo de RAM ni el tamaÃ±o
final del ejecutable. El informe de tamaÃ±os de esta etapa registra el resultado MIPS.

## Siguientes hitos y criterios de aceptaciÃ³n

1. Modelo PSP 3000 y ruta nativa confirmados; RAM de la prueba medida en consola.
2. Unidades compiladas y presupuesto inicial medido; falta reducirlo y definir carga por mÃ³dulos.
3. PresentaciÃ³n PSP con patrones validada por el usuario; falta integrar el juego.
4. Sustituir fibras/hilos, reloj, lectura de ROM y guardado por una capa PSP.
5. Llevar el arranque al menÃº con logs y errores visibles; todavÃ­a sin prometer FPS.
6. Integrar grÃ¡ficos y audio dentro del presupuesto, medir primero una carrera.
7. Auditar todos los menÃºs sin lÃ¡piz y adaptar los que realmente lo necesiten.
8. Validar en hardware: controles, guardado, cambios de pantalla y estabilidad.

Para conservar proporciones, una imagen DS 4:3 puede centrarse en PSP con bandas
laterales; estirarla a toda la pantalla serÃ­a una opciÃ³n distinta. La presentaciÃ³n
del juego aÃºn no estÃ¡ integrada en esta prueba.

La primera prueba de compilaciÃ³n con `-Oz` redujo el conjunto de objetos de
43 325 144 a 43 324 620 bytes: 524 bytes (0,0012%). No se adopta como soluciÃ³n
de memoria porque la ganancia es irrelevante. La siguiente reducciÃ³n debe hacerse
por diseÃ±o, separando mÃ³dulos que no se ejecutan a la vez y no eliminando
funciones a ciegas.

El arranque PSP abre `mkds.nds` junto al EBOOT, lee el encabezado y las secciones ARM necesarias para iniciar, y conecta la tarjeta DS al lector paginado de `platform/rom_reader.c`. La ROM completa no se copia a RAM; la cache estatica ocupa 128 KiB. El trayecto compila, pero aun necesita validacion en la consola.

## Prueba fisica de cache de ROM

La carpeta [MKDS_ROM_CACHE_TEST](dist/PSP/GAME/MKDS_ROM_CACHE_TEST/) contiene una aplicacion PSP independiente. Copia `mkds.nds` junto a `EBOOT.PBP` en la Memory Stick y ejecutala. Esa prueba usa una cache de 256 KiB y no carga la ROM entera.

La prueba se ejecuto en una PSP 3000: ROM abierta, 512 paginas leidas, checksum `8100EFE9`, 51 706 624 bytes libres antes y despues. Informe: `hardware-reports/psp3000-rom-cache-a33a3fee5144878c.txt`.

La capa del runtime compila con el SDK PSP, incluida la ventana, presentacion, controles y lector de ROM. PSP limita el rasterizador a 2048 poligonos, resolucion 1x y 60 Hz, desactivando buffers HD e interpolacion. Audio PSP y red siguen pendientes.

`python build.py psp-core` compila catorce objetos del runtime y enlaza de forma relocatable el runtime junto con los 63 objetos residentes (`mkds` y `mkds7`). El runtime ocupa cerca de 107 KB de texto y 11,4 MiB de BSS. Este objetivo es solo el enlace de comprobacion; `python build.py psp-game` produce el EBOOT diagnostico.

`python build.py psp-overlays` genera tres PRX PSP separados y `MKDS_CORE.exp`/`MKDS_CORE_exports.o` para exportar sus dependencias desde el modulo residente. Cada PRX inicializa sus punteros a la RAM DS y registra su tabla de despacho al arrancar. Las secciones a cargar medidas con `psp-size` son: O0, 3 913 648 bytes de texto; O1, 2 768 412; O3, 1 728 448. El PRX mayor deja alrededor de 430 KB segun el presupuesto inferior basado en la medicion de RAM de la PSP, antes de sobrecarga del cargador y otras asignaciones. El archivo PRX de O0 mide 6,25 MB en la tarjeta, pero no se copia entero a RAM.

`python build.py psp-game` enlaza el runtime y el codigo recompilado residente como ELF estatico de usuario, conserva las exportaciones `MKDS_CORE` para los PRX y empaqueta el resultado como [EBOOT.PBP](dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/EBOOT.PBP). El EBOOT PRX anterior ocupaba 51,6 MB en tarjeta, mas que el mayor bloque libre medido (51,45 MB); el nuevo PBP mide 35,6 MB, aunque sus secciones cargadas siguen ocupando unos 47,6 MB de RAM. La carpeta incluye los tres PRX y la copia local del ROM como `mkds.nds`; al ejecutarlo, `mkds-native-report.txt` registra memoria al abrir el ROM y despues de cargar ARM9/ARM7. Si el runtime llega a codigo de overlay, `fallos.txt` y `faltan.txt` guardan el punto donde se detuvo. Es una compilacion diagnostica: todavia no existe el cargador que conecte automaticamente esos PRX al cambiar de overlay, asi que no es una partida jugable.

### Traza de arranque para PSP

El EBOOT instrumentado escribe el reporte de forma absoluta en `ms0:/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/mkds-native-report.txt` e intenta mostrar cada etapa en pantalla. TambiÃ©n abre `mkds.nds` desde esa ruta absoluta para no depender del directorio de trabajo de PSP. Las marcas cubren entrada a `main`, callback de HOME, lectura de ROM, preparacion del runtime, inicializacion de pantalla, creacion de las fibras, entrada a ARM9, inicio de ARM7 y primer fotograma DS. La traza no prueba que una etapa haya terminado salvo que aparezca su marca; el reporte puede quedar incompleto si el proceso se bloquea o se cierra.

La carga del ARM9 se redujo a un Ãºnico buffer temporal del tamaÃ±o de su secciÃ³n comprimida: el ARM9 descomprimido se escribe directamente en la RAM DS emulada, y ARM7 se lee directamente allÃ­. La comparaciÃ³n local del resultado con el decodificador de referencia produjo exactamente 1 536 984 bytes iguales. La PSP aÃºn debe validar este trayecto.

La PSP debe probar la carpeta `dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/` completa. Despues de volver a conectar la tarjeta, conservar `mkds-native-report.txt` si se creo y anotar la ultima etapa visible. Si la pantalla queda negra y HOME sigue sin responder, apagar la consola solo como ya se hizo en intentos previos; no inferir la causa a partir del negro. Esta version instrumentada todavia requiere prueba fisica.

El build desplegado para la siguiente prueba mide 35 605 688 bytes y su SHA-256 es `3D0F211C27723299E016339735CCB7494C63A46233F0C6A27ADF09C1B94822BE`. Se verifico que coincide con `E:\PSP\GAME\MKDS_NATIVE_DIAGNOSTIC\EBOOT.PBP`; incluye el loader ARM9 de destino directo y el reporte con ruta `ms0:`. Aun no se ha iniciado en la consola.

La tabla real del ROM tiene cuatro overlays ARM9: 0, 1 y 2 comparten `0x021804E0`; el 3 empieza en `0x021B7BA0`. El 2 solo ocupa 32 bytes y no genero funciones traducidas. Los PRX disponibles corresponden a 0, 1 y 3. La carga automatica al cruzar limites de overlay sigue pendiente.

La descarga segura requiere mas que detectar que cambio el overlay: `runtime/hilos.c` conserva cada hilo DS en una pila/fibra propia y `runtime/ds.c` puede suspenderlo durante una llamada traducida. Si una fibra queda dentro de un PRX, descargarlo invalidaria su codigo y retorno. Ademas, el margen inferior medido solo deja unos 430 KiB despues de cargar O0, asi que no se pueden mantener los tres PRX residentes con el presupuesto actual. El gestor debe reconocer cuando ya no hay pilas activas en el modulo antes de reutilizar esa memoria, o cambiar el modelo de ejecucion/memoria. No se debe descargar un modulo solo porque el ROM escribio otro overlay en la misma direccion.

La auditoria de BSS tampoco muestra un bloque facil que se pueda quitar: el runtime reserva los 4 MiB del mapa principal DS y el motor 3D usa unos 4,1 MiB para sus listas y buffers. El mapa principal se direcciona con espejos para todo el espacio `0x02000000â€“0x023FFFFF`; reducirlo exige comprobar y cambiar cada ruta de lectura/escritura, no solo limitar la carga inicial del ARM9. Por eso, el siguiente ahorro grande debe venir de reducir o paginar el codigo recompilado residente, con una regla de vida segura para las fibras, no de truncar RAM DS o el limite de poligonos.

Aun no hay EBOOT del juego ni prueba fisica de estos PRX. Los informes reproducibles estan en [build/psp-core-size.json](build/psp-core-size.json) y [build/psp-overlays.json](build/psp-overlays.json). La ROM permanece en la Memory Stick y se lee por paginas; los datos de pista pueden seguir esa misma estrategia, cuidando la RAM de trabajo DS de 4 MiB.
No publiques las carpetas `extraido`, `generado`, los objetos derivados ni los
recursos del juego como si fueran cÃ³digo propio de la capa PSP. La licencia MIT
de upstream no cambia la titularidad de los datos derivados de la ROM.

## Estado de diagnostico de heap (14-11-2026)

El PSP volvio a negro con HOME sin responder y no aparecio ningun reporte. El EBOOT probado era el build instrumentado anterior. Se confirmo en el PSPSDK que, si el modulo no declara heap, newlib reserva el bloque libre maximo menos 512 KiB al inicializar `sbrk`; esa reserva podia consumir casi todo el margen de este EBOOT. No queda demostrado que esa sea la causa del bloqueo.

El EBOOT ahora fija `PSP_HEAP_SIZE_KB(1024)`, igual que la prueba de plataforma que funciono. `python build.py psp-game` y `python build.py test` pasaron. El build mide 35 605 704 bytes y SHA-256 `1893FBAD03E09C694E3E0077C6C1F7387AF0C0A16086924391E2D1BDD395457C`; se copio a E: y certutil confirmo que el hash de origen y destino coincide. El usuario aun debe probar este build. Con 1 MiB de heap, el margen estimado para cargar O0 sigue siendo negativo; carga automatica de overlays y juego funcional siguen pendientes.

## Diagnostico de carga grande y HOME

El build con heap newlib de 1 MiB se probo en PSP (EBOOT SHA-256 `1893FBAD03E09C694E3E0077C6C1F7387AF0C0A16086924391E2D1BDD395457C`), pero repitio negro/HOME sin respuesta y no escribio `mkds-native-report.txt`. El ajuste de heap no resolvio el sintoma y no se debe presentar como causa confirmada.

Se agrego `python build.py psp-memory-probe`, una aplicacion independiente de 149 740 bytes en `dist/PSP/GAME/MKDS_MEMORY_PROBE/`. Reserva 45 MiB despues de abrir el reporte y arrancar el callback HOME, registra RAM y espera el boton HOME. Se instalo en E: con SHA-256 `29048B7C45ED7E4E60A1AFE01CC70CABB281E20A5F2FEAC2D40CB03D247804E3`. No reemplaza ni modifica la carpeta del juego. Este probe aproxima el consumo residente+heap del EBOOT grande; su resultado separara presion general de memoria/atencion HOME del problema especifico del arranque del juego.

Resultado del probe en PSP-3000 (14 nov 2026): pudo reservar 45 MiB, quedando 4 786 432 bytes libres y un bloque mayor de 4 528 384 bytes; HOME ejecuto el callback y la app salio normalmente. El log rotula por error la reserva como "46 MiB"; el valor registrado, 47 185 920 bytes, corresponde a 45 MiB. Esto reduce la probabilidad de que la presion general de memoria o los callbacks HOME, por si solos, expliquen el cuelgue del EBOOT del juego. En la ejecucion posterior del juego no aparecio `mkds-native-report.txt` en `MKDS_NATIVE_DIAGNOSTIC`; el EBOOT de E: coincide por SHA-256 con el build local `1893FBAD03E09C694E3E0077C6C1F7387AF0C0A16086924391E2D1BDD395457C`. Falta aislar si el fallo sucede al cargar/inicializar la imagen estatica o dentro del arranque del runtime.

Para aislar la carga, se agrego `python build.py psp-static-load-probe`. El ELF tiene 143 524 bytes de texto, 3 984 de datos y 47 211 676 de BSS (47 359 184 bytes en total), cercano a las secciones residentes del juego. Toca una pagina por cada 4 KiB, registra las etapas en `report.txt` y espera HOME. Esta app separada se copio a `E:/PSP/GAME/MKDS_STATIC_LOAD_PROBE/`; SHA-256 del PBP: `0E7784A278084973DC1E7065DB7952836E38DED07838E896AB509291E53A23EF`. Ejecutarla y revisar `report.txt` al reconectar la tarjeta permitira distinguir carga/uso de una imagen estatica grande de un fallo especifico del codigo del juego.

Resultado en hardware: el static-load probe escribio `main entered`, `static pages touched` y `HOME callback received`, con ~4.79 MB libres. El PSP-3000 pudo cargar el ELF y tocar el BSS grande; la presion del BSS por si sola queda descartada como explicacion suficiente. El juego tiene ademas ~35.6 MB de segmentos inicializados. Se agrego `python build.py psp-image-load-probe`, que crea un ELF/PBP sintetico con payload inicializado y BSS del mismo orden: PBP 35 605 920 bytes frente a 35 605 704 del juego; secciones text/data/BSS 35 603 868 / 11 989 616 bytes frente a 35 603 656 / 11 963 860. El probe se instalo en `E:/PSP/GAME/MKDS_IMAGE_LOAD_PROBE/`, SHA-256 `018FBCE0FF510BD27D13AEF9791E3B1B2F7724B7A99BEAE656AD8EEA48BC8D1E`. Su `report.txt` diferencia entrada, lectura muestreada del payload, BSS tocado y salida HOME. El proximo paso de hardware es ejecutarlo y revisar el reporte tras reconectar la tarjeta.

Resultado del `MKDS_IMAGE_LOAD_PROBE` en hardware: pantalla negra y HOME no respondio; no se creo `report.txt`. No demuestra aun si falla el segmento inicializado grande o su carga desde el PBP, pero junto al static probe estrecha el problema a la imagen inicializada/arranque del modulo o al guardado temprano del reporte. Se construyo localmente y luego se probo `python build.py psp-image-16m-probe`: 16 MiB de payload inicializado y ~29.3 MiB de BSS, con ocupacion total cercana a la del juego. El PBP mide 16 926 960 bytes, SHA-256 `77DFFAF5360D9B4112A04C887C6F7C43EC21F6074A85E3D2184DA47330CBC510`. Resultado: `main entered`, payload leido con checksum `76EFDDC5`, paginas BSS tocadas y HOME callback recibido; RAM libre 4 556 544 bytes al entrar y 4 552 448 despues de tocar BSS. La prueba de 35.6 MB no habia creado reporte, por lo que el tamaÃ±o umbral ahora queda entre 16 y 35 MiB bajo huella total parecida.

Resultado PSP-3000 del probe de 24 MiB: `report.txt` confirma `main entered`, payload muestreado con checksum `6FD97DC5`, paginas BSS tocadas y HOME recibido. RAM libre 4 556 544 bytes al entrar y 4 552 448 despues de tocar BSS. Por tanto, 24 MiB inicializados funcionan bajo la misma presion total aproximada; el probe de 35.6 MB sigue sin reporte. Esto reduce el intervalo investigado a 24-35 MiB, sin confirmar que sea un limite fijo del cargador.

Resultado del probe de 29 MiB en PSP-3000: `report.txt` confirma entrada a `main`, payload muestreado con checksum `961381C5`, paginas BSS tocadas y HOME callback recibido. RAM libre: 4 556 544 bytes al entrar y 4 552 448 despues de tocar BSS. Los probes de 16, 24 y 29 MiB inicializados funcionan; el de 35.46 MB no genero reporte. El intervalo medido queda entre 29 MiB (30 408 704 bytes) y 35 456 148 bytes; es una correlacion con el tamano/estructura inicializada, no aun un limite probado del cargador.

Resultado del probe de 31 MiB en hardware: `report.txt` confirma entrada, payload muestreado con checksum `EE8DE9C5`, BSS tocado y HOME callback recibido. RAM libre: 4 556 544 bytes al entrar y 4 552 448 despues de tocar BSS. Por tanto, 31 MiB inicializados tambien funcionan; la diferencia frente al probe fallido de 35.46 MB persiste en un rango estrecho de carga/estructura del ELF.

Resultado del probe de 32 MiB: pantalla negra/HOME sin respuesta y no se creo `report.txt`; el hash de E: coincide con el PBP construido. El probe de 31 MiB si registro `main` y HOME. Resultado del probe de 31.5 MiB: `report.txt` confirma entrada, payload muestreado con checksum `B17E83C5`, BSS tocado y HOME callback recibido. RAM libre: 4 556 288 bytes al entrar y 4 552 192 despues de tocar BSS. La diferencia de RAM de 256 bytes respecto a los probes de MiB enteros viene de la alineacion del ELF.

Resultado del probe de 31.75 MiB: arranco, leyo payload con checksum `5F9650C5`, toco BSS y recibio HOME callback. RAM libre 4 556 288 bytes al entrar y 4 552 192 tras tocar BSS. La prueba de 32 MiB no habia generado reporte, asi que el siguiente umbral investigado queda entre 31.75 y 32 MiB.

Siguiente prueba local, no copiada a E:: `python build.py psp-image-31m875-probe`, payload de 31.875 MiB con BSS ajustado a ocupacion similar. PBP en `dist/PSP/GAME/MKDS_IMAGE_31_875M_PROBE/`, 33 573 140 bytes, SHA-256 `A97742B74AA9C610BE5BA96CD9E66681686616495061FF89DD6920E2F9C28EDF`. Secciones en `build/image_31875m_probe/report.json`. Si inicia, el intervalo baja a 31.875-32 MiB; si falla, a 31.75-31.875 MiB.

Actualizacion tras revisar E: el probe de 31.875 MiB sigue sin `report.txt`; el EBOOT tiene el hash esperado, por lo que esa ejecucion no alcanzo las etapas instrumentadas. Se construyo localmente, sin copiarlo a la PSP, el siguiente punto medio: `python build.py psp-image-31m8125-probe`. Payload 31.8125 MiB; PBP de 33 507 604 bytes, SHA-256 `7EF019E504659CDE055837E2594953C8ED38E88C5B09B30F27FF1B38BD20FB42`; secciones text/data/BSS: 33 501 564 / 3 984 / 14 087 940 bytes. El destino local es `dist/PSP/GAME/MKDS_IMAGE_31_8125M_PROBE/`; se verifico que aun no existe esa carpeta en E:. Copia esa carpeta y ejecuta el probe. Si pasa, el rango observado sera 31.8125-31.875 MiB; si falla, 31.75-31.8125 MiB. El resultado sigue siendo correlacional y puede depender del layout ELF/PBP.

Resultado PSP-3000 del probe de 31.8125 MiB: `report.txt` registra entrada, lectura del payload (checksum `54358C05`), BSS tocado y callback HOME; RAM libre 4 556 288 bytes al entrar y 4 552 192 tras tocar BSS. El EBOOT de E: coincide con el build local (SHA-256 `7EF019E504659CDE055837E2594953C8ED38E88C5B09B30F27FF1B38BD20FB42`). Al comparar las cabeceras ELF, el segmento LOAD de solo lectura/ejecuciÃ³n que contiene `.rodata` mide `0x1FF3188` (31.95 MiB aprox.) en el probe exitoso; el probe fallido de 31.875 MiB mide `0x2003188`, apenas por encima de 32 MiB. El ELF real del juego concentra sus datos/cÃ³digo inicializados en un solo LOAD de `0x21F30F0` (35.6 MB). La evidencia apunta con fuerza a un problema al cargar un Ãºnico segmento inicializado que cruza el umbral de 32 MiB, mÃ¡s que a RAM total/BSS: no es todavÃ­a prueba de una regla universal del firmware, ya que tambiÃ©n intervienen layout y direcciones del ELF.

ImplicaciÃ³n para corregir el port: el EBOOT no debe llevar los ~35.6 MB en un Ãºnico segmento inicializado. Hay que dejar un EBOOT/bootstrap pequeÃ±o y separar el cÃ³digo recompilado en PRX/mÃ³dulos cargables menores, manteniendo cada segmento por debajo del umbral observado y descargando/paginando mÃ³dulos con seguridad respecto a las fibras ARM9. Reducir solo el heap o el BSS no arregla este caso; el PSP ya demostrÃ³ que puede tocar un BSS grande y conservar ~4.5 MB libres. PrÃ³ximo trabajo: auditar cÃ³mo el linker agrega el cÃ³digo generado a `.rodata`, diseÃ±ar grupos de PRX bajo el umbral y probar primero un mÃ³dulo dividido mÃ­nimo antes de migrar el core.

Auditoria local para orientar el split: los objetos residentes generados suman 35 291 224 bytes de texto: grupo `mkds` 32 141 228 bytes y `mkds7` 3 149 996. El corte por CPU parece prometedor para mantener cada carga por debajo de 32 MiB, pero no es un cambio aplicado: `mkds7` importa funciones del runtime/CPU y sÃ­mbolos de arranque (`dispatch7`, `g_main`), y el runtime tambien necesita entrar al codigo generado. Hay que diseÃ±ar exportaciones y orden/bootstrap de modulos antes de convertir esos grupos en PRX. Los overlays O0/O1/O3 ya son PRX separados, pero su carga y descarga segura sigue pendiente; la estimacion indica margen muy estrecho tras cargar O0.


## Modularizacion del EBOOT PSP (14-11-2026)

Se implemento localmente el primer split del core residente para evitar el segmento inicializado R-E de 35.6 MB que cruzaba el umbral observado en el PSP. `cpu.c` ahora acepta las tablas ARM9/ARM7 en tiempo de ejecucion; cada PRX base las registra al iniciarse. Las tablas de overlays viven en el runtime, no en el modulo ARM9. `main_mkds.c` carga `mkds_base.prx` y `mkds7_base.prx` desde la carpeta del juego antes de arrancar DS; los errores de carga y arranque quedan registrados en `mkds-native-report.txt`.

`python build.py psp-game` compila el EBOOT y ambos PRX. El EBOOT PBP local mide 310 920 bytes; sus secciones ELF son text/data/BSS = 303 776 / 5 084 / 11 963 868 bytes. El segmento R-E del EBOOT en `readelf -l` mide `0x4A2A0`. El PRX ARM9 tiene un segmento cargable R-E de `0x1EC4CC0` (32 263 360 bytes), y ARM7 uno de `0x31ECB8` (3 271 864 bytes); ambos quedan bajo `0x2000000` (32 MiB). Los dos PRX registran sus imports contra los 36 simbolos `MKDS_CORE` exportados por el EBOOT; comprobacion local de simbolos sin faltantes. PBP magic/offsets validados. `python build.py test` pasa y `python build.py psp-overlays` sigue compilando.

Carpeta local para la siguiente prueba fisica: `dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/`. Archivos: EBOOT.PBP (SHA-256 `337FBD590FBFDB03CF63B841C39EE5179060BDA83CD199AF2C996B66E80766CF`), mkds_base.prx (SHA-256 `61A60A4D104EE6805AD50289E57F332E196E1899FE24D14863A4373AB741C411`) y mkds7_base.prx (SHA-256 `E7E5CC5745AD0EBCF67B132F7C3DDD26F49EF88443E77D4505EC9C80030F3BA5`). Este build no se ha copiado a E: ni se ha probado en PSP. La carga PRX, su pico temporal de memoria y el arranque fisico quedan pendientes; aunque el total residente estimado se parece al build anterior, el margen tras cargar O0 es muy pequeno. Los PRX de overlays no se copian con este build porque aun dependen de exports estaticos que se deben adaptar al nuevo reparto; la carga/descarga automatica sigue pendiente.

### Prueba fisica del split PRX: fallo de memoria al cargar ARM9

La ejecucion reportada el 14-11-2026 alcanzo la apertura de `mkds.nds` (32 MiB), conecto el lector ARM9/ARM7 paginado y despues fallo en `sceKernelLoadModule` al cargar `mkds_base.prx`, con codigo `0x800200D9` (`SCE_KERNEL_ERROR_MEMBLOCK_ALLOC_FAILED`). El reporte de la tarjeta midio 39 877 120 bytes libres y bloque contiguo maximo de 39 614 976 antes de intentar el modulo; la seccion inicializada ARM9 mide 32 263 360 bytes, pero el PRX en disco mide 47 271 798 bytes. E: y el build local tienen hashes identicos, asi que se probo exactamente el build esperado. Esto apunta a un pico de asignacion temporal del cargador mayor que la RAM disponible (aunque el segmento final quepa); no es un fallo de lectura de ROM ni de arranque del EBOOT. El siguiente cambio sera dividir el codigo ARM9 y su tabla de despacho en varios PRX pequenos y registrar varias tablas residentes, midiendo tambien el pico acumulado antes de pedir otra prueba fisica.

### Build mult modulo listo para la siguiente prueba PSP

El 18-11-2026 se cambio la traduccion de llamadas entre funciones para resolverlas por `dispatch`/`dispatch7` en vez de generar llamadas C directas; esto elimina dependencias ELF entre grupos. ARM9 se reparte ahora en cinco PRX y el runtime registra hasta ocho tablas por CPU. `python build.py psp-game` compila el EBOOT y todos los PRX; `python build.py test` pasa. Los segmentos inicializados ARM9 quedan en torno a 6.6 MiB por modulo; ARM7, 3.33 MiB. El mayor archivo ARM9 ocupa 10.78 MiB. La carpeta `dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/` ya contiene EBOOT.PBP, los cinco `mkds_base_00..04.prx`, `mkds7_base.prx` y `mkds.nds`; se elimino el PRX ARM9 monolitico anterior de esa carpeta. No se ha escrito a E: ni se ha probado este build en hardware. Con 39.88 MiB libres observados al iniciar, la secuencia de carga tiene un margen teÃ³rico estrecho de pocos MiB si el cargador libera su buffer temporal antes de mapear el segmento; el pico real y el costo de rendimiento de los dispatchers siguen sin validar. Para la prueba, copiar el contenido de esta carpeta local sobre el directorio del juego en la Memory Stick, reemplazando EBOOT y PRX viejos y quitando `mkds_base.prx` antiguo.

#### Diagnostico del primer build de cinco PRX y ajuste de heap

La prueba fÃ­sica del build de cinco mÃ³dulos llegÃ³ a `mkds_base_01.prx` y fallÃ³ con `0x800200D9`; el reporte mostrÃ³ 1,028,096 bytes libres y bloque mÃ¡ximo de 524,288. El PRX `mkds_base_00` sÃ­ cargÃ³ antes. Su segmento medido en ELF es 6,656,404 bytes, asÃ­ que la caÃ­da observada de casi 39 MiB no la explica su cÃ³digo mapeado. El EBOOT limitaba newlib a 1 MiB, pero los PRX no declaraban `PSP_HEAP_SIZE_KB`; la explicaciÃ³n mÃ¡s probable es que el heap predeterminado del primer mÃ³dulo consumiera la mayor parte de la RAM.

El build local nuevo fija `PSP_HEAP_SIZE_KB(64)` en cada PRX base y registra la RAM libre despuÃ©s de cada mÃ³dulo ARM9 y ARM7. `python build.py psp-game` terminÃ³ y `python build.py test` pasa. El build aÃºn no se ha copiado ni probado en PSP; la hipÃ³tesis del heap queda pendiente de confirmar con esos nuevos valores por mÃ³dulo. El staging que debes copiar ahora es `dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/`, que incluye EBOOT.PBP, `mkds_base_00.prx` a `_04.prx`, `mkds7_base.prx` y `mkds.nds`.

