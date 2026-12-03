---
title: Mario Kart DS a PSP - Historial
date: 2026-11-13
tags:
  - psp
  - mario-kart-ds
  - port-nativo
  - recompilacion
status: en-progreso
---

> Archivo histórico conservado el 2 de diciembre de 2026. Contiene estados sucesivos y diagnósticos ya superados. Para el estado vigente y los siguientes pasos, consultar [[Mario Kart DS a PSP]].


# Mario Kart DS a PSP

> Nota de continuidad del proyecto. Proyecto nativo para PSP-3000; no es un plan para ejecutar un emulador de DS.

Relacionado: [[CEREBRO_PSP]] · carpeta de trabajo: `C:/Users/Juanpa/Documents/ROMSREA/mkds-psp/` · vault: `C:/Users/Juanpa/Documents/Cerebrito/`.

## Objetivo acordado

Portear por etapas Mario Kart DS a una PSP-3000 como aplicación nativa: código del juego recompilado para MIPS/PSP y una capa que implemente los servicios de Nintendo DS que el juego necesita. No se busca un emulador general.

- Mostrar la pantalla superior del DS normalmente, usando la pantalla PSP.
- Cambiar a la pantalla inferior con una combinación de botones.
- Poder jugar y recorrer menús con la cruceta y botones; no requerir stylus ni acciones táctiles.
- La memoria limitada del DS (8 MiB) es un dato de diseño, pero no garantiza que la traducción quepa: las representaciones y buffers de PSP pueden ocupar más que los originales.
- El usuario tiene una PSP-3000 y prueba allí los EBOOT. La prueba física manda sobre PPSSPP.

La combinación SELECT + R ya se ensayó en la aplicación de controles. Es provisional y debe integrarse con cuidado porque R también se puede mapear al botón DS.

## Estado comprobado

**No hay todavía una versión jugable de Mario Kart DS en la PSP.** Se confirmó en hardware una aplicación pequeña de diagnóstico de plataforma, controles y presentación. El EBOOT de juego se ha iniciado en la PSP, pero queda la pantalla negra y HOME no responde; todavía no se conoce la causa. No afirmar que sea un problema de RAM sin aislar el arranque.

| Componente o intento | Evidencia y límite |
| --- | --- |
| PSP-3000, pantalla/entrada | El usuario ejecutó `MKDS_CONTROLS_TEST`: las dos pantallas de patrón alternan y los botones se leen. Esta app independiente no contiene las pantallas reales del juego. |
| Salida HOME | HOME funcionó en la prueba independiente. En los intentos del EBOOT de juego el usuario informó que HOME no respondía y tuvo que apagar la consola. Eso apunta a un bloqueo/arranque incompleto, pero no identifica el punto exacto. |
| Carga del EBOOT | Un empaquetado PRX grande dio “imposible iniciar el juego”. El PBP ELF estático de ~35,6 MB sí llegó a iniciarse, pero dio pantalla negra. |
| ROM paginada | Una prueba independiente leyó 512 páginas en PSP-3000 y verificó el checksum `8100EFE9`, con 51 706 624 bytes libres antes y después. Esto valida esa prueba de lectura, no la ruta del juego completo. |
| Traducción del juego | Se generaron y compilaron 80 unidades C para MIPS (ARM9, ARM7 y overlays 0, 1, 3). El enlace reubicable no equivale a un juego enlazado y funcional. |
| Gráficos del juego, audio, carrera | No validados en la PSP con el juego. La salida gráfica de prueba usa patrones sintéticos; el runtime real aún no muestra el juego. |

El PBP instrumentado más reciente está en `dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/EBOOT.PBP` (35 605 528 bytes; SHA-256 `AA7C2DF57C4AD60361CD776D968A0F48ECC832662C594559F8AE1AAADC7D0F9D`). El informe de compilación lo marca como ejecución en hardware “sin validar”. El usuario probó una versión estática anterior y observó negro; esta versión añade diagnóstico y aún no se ha probado en la consola. No asumir que está en la tarjeta E: ni que exista un log de esta versión.

### Progreso posterior: instrumentación del arranque

Se añadió a `upstream/runtime/main_mkds.c`, `upstream/runtime/ds.c` y `upstream/runtime/ventana_psp.c` una traza de etapa que escribe `mkds-native-report.txt` junto al EBOOT e intenta mostrar las etapas en la pantalla PSP. Las marcas cubren entrada a `main`, si pudo iniciar el hilo callback HOME, apertura/carga de ROM, preparación del runtime, inicialización de pantalla, fibras, entrada ARM9, comienzo ARM7 y primer fotograma DS. Si se corta, la última marca acota dónde se detuvo; no identifica automáticamente la causa. La etapa de fallo de creación de fibras también termina la aplicación ordenadamente.

La prueba automatizada pasó (controles, presentación y lector paginado) y `python build.py psp-game` compiló el paquete PSP. El primer build instrumentado fue de 35 605 528 bytes y se verificaron en él las cadenas de diagnóstico. **Ese build sí se probó en la PSP y quedó negro; no creó reporte en la carpeta instalada.**

### Evidencia de la prueba posterior en PSP y optimización de carga

El usuario volvió a ejecutar la versión instrumentada y reportó pantalla negra y HOME sin respuesta. E: contiene un `EBOOT.PBP` cuyo SHA-256 coincide exactamente con el anterior build instrumentado (`AA7C2DF57C4AD60361CD776D968A0F48ECC832662C594559F8AE1AAADC7D0F9D`), por lo que sí se probó ese archivo. No apareció `mkds-native-report.txt`, `fallos.txt` ni `faltan.txt` en el directorio instalado o en las búsquedas realizadas en la tarjeta; no se puede concluir que el proceso no entró a `main`, porque la ruta del log anterior era relativa y dependía del directorio de trabajo.

La revisión del loader halló una causa de presión de memoria plausible, aún no confirmada en hardware: el ARM9 comprimido tiene 947 484 bytes y se expande a 1 536 984. La implementación previa podía mantener simultáneamente copias comprimidas, ARM7, un buffer destino y el buffer descomprimido; su pico superaba 3,5 MiB. A la vez, el EBOOT residente ocupa aproximadamente 47,6 MB de secciones, dejando poco espacio dinámico. El código del juego no declaraba `PSP_HEAP_SIZE_KB`; PSPSDK newlib reserva por defecto el bloque libre máximo menos 512 KiB al inicializar el heap. Son hechos del código y del SDK, pero no prueban que la pantalla negra la cause el heap.

Se modificó el loader PSP para descomprimir ARM9 directamente en `g_main` (RAM DS emulada), leer ARM7 directamente a su destino, reportar errores de asignación/descompresión, y usar rutas explícitas `ms0:/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/` para ROM y log. La comparación local del algoritmo fue byte-a-byte idéntica al decodificador Python para los 1 536 984 bytes de ARM9; reserva temporalmente solo el buffer comprimido de 947 484 bytes. `python build.py test` y `python build.py psp-game` pasaron. El EBOOT nuevo tiene 35 605 688 bytes, SHA-256 `3D0F211C27723299E016339735CCB7494C63A46233F0C6A27ADF09C1B94822BE`, y se copió a E junto al LEEME actualizado; se verificó que el hash instalado coincide. Este build aún no se ha ejecutado en la consola. La carga automática de overlays sigue sin existir.

## ROM propia y límites de manejo

- Identificación usada por el proyecto: Mario Kart DS europeo, revisión AMCP rev. 0.
- SHA-256 registrado: `d1dd7a96e6c8c912faac2e4accb83682de0f42bac34f1ad5313d6cb78fb8d225`.
- La copia de trabajo de la ROM se mantiene fuera de este vault, en el entorno del proyecto/tarjeta del usuario. **No copiar ROM, código generado desde la ROM, assets, EBOOT del juego ni partidas a Obsidian o a referencias compartidas.**
- Documentación, código original de herramientas, scripts e informes de medición sí se pueden conservar. Ver reglas generales en [[CEREBRO_PSP]].

## Proyecto local y reproducción

Directorio del proyecto: `C:/Users/Juanpa/Documents/ROMSREA/mkds-psp/`. La base local procede de [AlonsoTlol/DS-Kart-Recompiled](https://github.com/AlonsoTlol/DS-Kart-Recompiled), commit `a4a9dc6908ab8b8cfd012a7ef56786b80c883ed6`, con su licencia MIT preservada. La recompilación convierte código máquina de la ROM propia a C; **no recupera el código fuente original**.

Comandos desde el directorio del proyecto, usando PSPDev/MSYS2 ya configurado:

```powershell
python build.py test
python build.py platform
python build.py generated
python build.py native-audit
python build.py psp-core
python build.py psp-overlays
python build.py psp-game
```

Salidas de diagnóstico útiles: `build/psp-game/report.json`, `build/psp-core-size.json`, `build/psp-overlays.json`, `hardware-reports/` y `dist/PSP/GAME/`. Los binarios en `dist/` son artefactos locales de prueba; no ponerlos en el vault.

### Tamaño y presupuesto de memoria

El informe `build/psp-game/report.json` del ELF estático registra:

- PBP: 35 603 768 bytes; ELF: 37 377 496 bytes.
- Secciones residentes: `text` 35 596 652; `data` 5 068; `bss` 11 963 860 bytes, total aproximado **47,57 MB decimales** antes de allocations dinámicas y servicios del sistema.
- La medición de prueba independiente reportó 51 287 808 bytes libres en su contexto. Restar ambos números sugiere un margen teórico de unos 3,72 MB, pero no es una medición simultánea del juego cargado ni incluye heap, pilas, módulos u overhead. No concluye que la pantalla negra se deba a memoria.
- Los PRX de overlays son módulos cargables y no se incluyen todos simultáneamente en el ELF residente. Una estimación previa para O0 dejó unos 430 KB de margen inferior antes de overhead y otras asignaciones: situación estrecha, aún por medir correctamente.
- El DS direcciona 4 MiB de RAM principal emulada; el runtime también reserva buffers grandes del motor 3D. Cargar datos de pista bajo demanda puede ayudar con datos de archivos, pero no soluciona por sí solo la residencia de código, la RAM emulada o buffers de renderizado.

### Piezas que sí existen en el árbol

- `platform/input.c`: traducción de botones, stylus inactivo y selección de pantalla. SELECT + R cambia una vez y se rearma al soltar.
- `platform/presentation.c`: ruta PSP con `sceGu`, dos buffers en VRAM (1 114 112 bytes reportados) y textura RAM de 262 144 bytes; recibe dos imágenes DS sintéticas de 256×192 y presenta una escalada.
- `platform/rom_reader.c`: caché paginada de cuatro páginas de 64 KiB. La ROM se conserva en almacenamiento; la caché no equivale a una carga completa del ROM. La prueba funcional del lector ya se verificó, pero el acceso todavía debe integrarse y validarse desde el arranque real.
- `platform/main.c`: aplicación PSP de diagnóstico de plataforma, no el juego.
- `runtime/` y `upstream/runtime/`: runtime DS y código base upstream adaptado. Consultar el README local para estado fino y rutas.
- Hay unidades recompiladas ARM9, ARM7 y overlays 0, 1 y 3. El overlay 2 tiene una entrada de 32 bytes y la herramienta no generó funciones para él.

### Bloqueo técnico principal

El juego tiene código de overlays ARM9 que ocupa regiones DS reutilizadas. O0, O1 y O3 se construyen como PRX separados. No basta con cargar uno y descargarlo cuando el juego cambia de región: el planificador mantiene hilos/fibras DS con pilas propias, y una fibra puede estar suspendida dentro del código del PRX. Descargar ese módulo invalidaría la instrucción/retorno de esa fibra. El cargador necesita saber que ninguna pila activa usa el módulo antes de liberarlo, o adoptar otra estrategia de código/memoria.

Antes de reintentar optimizaciones especulativas, el siguiente hito es localizar de forma observable el último paso alcanzado por la aplicación en hardware: arranque mínimo, log relativo junto al EBOOT, marcas visibles de etapa y prueba de HOME desde cada etapa. Luego medir memoria real con el módulo residente y overlay. La causa de la pantalla negra debe quedar separada de los problemas posteriores de overlays.

## Pruebas de controles y alcance táctil

La prueba de plataforma confirma el mapeo básico y el cambio de imagen sintética. El lápiz DS permanece levantado, pero eso **no elimina automáticamente** los menús o flujos que dependan de tocar la pantalla. Hay que revisar en el juego compilado: perfiles, selección de copa/pista, carrera, pausa, resultados y guardado. En Mario Kart DS muchos controles de juego usan cruceta/botones; eso no prueba que toda la navegación sea accesible sin pantalla táctil. Micrófono y otros periféricos son problemas separados.

## Repositorios investigados

| Repositorio | Qué aporta al proyecto | Qué no aporta / cautela |
| --- | --- | --- |
| [DS-Kart-Recompiled](https://github.com/AlonsoTlol/DS-Kart-Recompiled) | Es la base usada localmente. Recompila código del juego a C y trae un runtime para ejecutarlo en PC. El usuario probó su versión PC con su ROM y confirmó que funciona. MIT para el código del proyecto. | Su ejecutable de PC no es un port PSP terminado; hay que portar/implementar el runtime y servicios de DS para PSP. MIT no cubre ROM, marca ni assets de Nintendo. |
| [ndsrecomp](https://github.com/RetroPortingToolKit/ndsrecomp) | Recompilador estático ARM7/ARM9 y runtime de DS; valioso para estudiar planificación de dos CPU, memoria, hardware y código copiado a RAM. Mario Kart aparece como experimento de conectividad local. | Estado pre-alpha/experimental; no es una compilación PSP lista para usar. Revisar la licencia de cada componente y release: el código actual menciona PolyForm Noncommercial en partes, además de subdirectorios/terceros con términos distintos; no mezclar código sin auditoría. |
| [mkds-re](https://github.com/XorTroll/mkds-re) | Referencia específica de formatos, estructuras, guardado, herramientas y trabajo de ingeniería inversa de Mario Kart DS; puede aclarar comportamiento y datos del formato. | No es una descompilación completa ni un motor nativo PSP. La licencia del código de herramienta no concede derechos sobre el juego. |
| [RonyxDumb/mkds](https://github.com/RonyxDumb/mkds) | Proyecto de descompilación que busca reconstruir el binario de las versiones USA/EU; útil para nombres, funciones y entender módulos del juego. | “Matching decomp” reconstruye código que vuelve a enlazar de forma equivalente, no convierte el juego automáticamente en una aplicación PSP. El progreso publicado para EU es alto, pero no es un runtime portable terminado. |
| [ai-tdd-labs/mkds-decomp](https://github.com/ai-tdd-labs/mkds-decomp) | Otra línea de descompilación desde cero, útil para comparar símbolos, organización y avances. | El reporte de progreso consultado era limitado y para partes del ARM9; no confundirlo con juego completo o port. |
| [pspoke](https://github.com/IbrahimIrfan/pspoke) | Referencia más cercana al objetivo: recompilación nativa de juegos DS a PSP-2000/3000, capas PSP, memoria, hilos, audio, render y layouts de pantalla. README reporta pruebas en PSP-3001 y cerca de 30 fps para títulos compatibles. La opción de una pantalla usa SELECT + △ y R selecciona pantalla; muestra que el layout se puede separar de la lógica del juego. | Está hecho para Pokémon Platinum/SoulSilver, con juegos y herramientas diferentes. No significa que el runtime gráfico de MKDS ya funcione. Declara GPL-3.0; no copiar su código al proyecto MIT sin decidir explícitamente cómo cumplir licencias y compatibilidad. La pantalla táctil se maneja con cursor, así que tampoco prueba el objetivo sin táctil de MKDS. |

### Fuente local de `pspoke`

Se hizo una copia shallow/sparse de código y documentación, sin submódulos ni toolchain: `C:/Users/Juanpa/Documents/Cerebrito/Referencias/pspoke-Fuente/`. No se descargaron ROMs ni se ejecutó su build. El README requiere Linux/macOS o WSL2 no probado, descarga alrededor de 1 GB de fuentes de decompilación y PSPDEV, así que no conviene arrancar una compilación completa desde Windows para esta investigación.

Prioridad de lectura: README y `docs/INSTALL.md`, `docs/DEVELOPING.md`; luego código de `port/` para ventanas, render PSP, entrada, audio, hilos, memoria y overlays. Tomar ideas de diseño y contrastar contra necesidades de Mario Kart, no portar ciegamente una implementación para Pokémon.

## Licencias y límites

- Mantener la licencia MIT y avisos del upstream `DS-Kart-Recompiled` al modificarlo.
- El código original de los repositorios no incluye permiso sobre ROM, gráficos, música, nombres ni otras obras de Nintendo. Mantener el dump propio fuera de cualquier repo/vault compartido.
- `pspoke` usa GPLv3 y puede incorporar partes con licencias propias/derivadas. Usarlo como lectura técnica es distinto de copiar archivos a un proyecto MIT.
- Revisar el `LICENSE` de cada repositorio y las licencias por subdirectorio antes de reutilizar código de `ndsrecomp` u otros proyectos.

## Próximos pasos propuestos

1. Reproducir en PSP un EBOOT mínimo y validar entrada/salida HOME; añadir marcas de etapa visibles para no depender solo de un archivo de log que quizá no llegue a crearse.
2. Confirmar en la tarjeta la versión exacta del EBOOT y ROM que se está probando; registrar versión/hash del EBOOT, fecha, resultado y logs.
3. Medir memoria en hardware durante cada etapa del arranque y al cargar un overlay, con allocations, bloques libres y código cargado reportados por separado.
4. Integrar el lector paginado en la ruta efectiva del juego; cargar datos grandes (pistas/recursos) según necesidad solo tras verificar qué buffers DS exige mantener activos.
5. Implementar carga y descarga segura de overlays considerando fibras suspendidas y puntos de retorno.
6. Alcanzar una pantalla del juego o menú con estado de CPU/ROM observado; de ahí avanzar por separado con input, gráficos, audio y carrera.
7. Auditar los menús reales y hacerlos navegables con cruceta/botones; stylus inactivo no es suficiente para cumplir el objetivo.

No considerar un hito listo por compilar: registrar compilación, lanzamiento en PSP, salida visible, controles y estabilidad como evidencias separadas.

## Referencias primarias

- [Repositorio DS-Kart-Recompiled](https://github.com/AlonsoTlol/DS-Kart-Recompiled)
- [Repositorio ndsrecomp](https://github.com/RetroPortingToolKit/ndsrecomp)
- [XorTroll/mkds-re](https://github.com/XorTroll/mkds-re)
- [RonyxDumb/mkds](https://github.com/RonyxDumb/mkds)
- [ai-tdd-labs/mkds-decomp](https://github.com/ai-tdd-labs/mkds-decomp)
- [pspoke: código, documentación y licencia](https://github.com/IbrahimIrfan/pspoke)

### Prueba siguiente: heap newlib acotado

El ultimo intento del usuario quedo negro, HOME no respondio y la tarjeta no contenia reporte. La revision del PSPSDK oficial confirma que, sin `PSP_HEAP_SIZE_KB`, newlib reserva al primer `sbrk` el bloque libre mayor menos 512 KiB (ver [PSPSDK glue.c](https://github.com/pspdev/pspsdk/blob/master/src/libcglue/glue.c#L3342-L3374)). Esto es una causa plausible de presion de memoria, no un diagnostico confirmado.

Se declaro `PSP_HEAP_SIZE_KB(1024)` en el EBOOT de juego, como en la prueba de plataforma funcional. `python build.py psp-game` y `python build.py test` pasaron. El archivo instalado en E: coincide por SHA-256 con el build local: `1893FBAD03E09C694E3E0077C6C1F7387AF0C0A16086924391E2D1BDD395457C` (35 605 704 bytes). Esta version todavia requiere prueba fisica. El heap de 1 MiB debe validarse con las asignaciones reales; el margen actual aun no alcanza para cargar el PRX O0 mas grande y el port no es jugable.

### Aislamiento posterior: consumo grande y HOME

El usuario ejecuto el EBOOT nuevo con heap de 1 MiB (hash `1893FBAD03E09C694E3E0077C6C1F7387AF0C0A16086924391E2D1BDD395457C`); persistieron pantalla negra y bloqueo de HOME, y no se creo el reporte. La hipotesis del heap queda sin confirmar y no explica por si sola el sintoma.

Se construyo e instalo en E: una app separada `MKDS_MEMORY_PROBE`, build repetible con `python build.py psp-memory-probe`. Abre `report.txt`, crea el callback de HOME y solicita una reserva de 45 MiB, cercana a las secciones residentes + heap del EBOOT de juego. Muestra el resultado y queda esperando HOME; al salir registra `HOME callback received`. EBOOT de prueba: 149 740 bytes, SHA-256 `29048B7C45ED7E4E60A1AFE01CC70CABB281E20A5F2FEAC2D40CB03D247804E3`. Su carpeta no reemplaza la del juego. El resultado en hardware permitira distinguir un problema general con esa presion de memoria de un bloqueo particular del EBOOT/arranque DS.

### Resultado y prueba de carga estatica (14 nov 2026)

El PSP-3000 escribio las tres etapas de `MKDS_MEMORY_PROBE`: al entrar habia 51 976 448 bytes libres; la reserva de 45 MiB tuvo exito y dejo 4 786 432 bytes libres (bloque mayor 4 528 384); al pulsar HOME se recibio el callback y la app salio. El log rotula por error la reserva como "46 MiB", pero 47 185 920 bytes son 45 MiB. Esto hace menos probable que la presion general de memoria o el mecanismo de callback, por si solos, expliquen el cuelgue del EBOOT de juego.

En el ultimo intento del juego, la carpeta `E:/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/` no contiene `mkds-native-report.txt`; su `EBOOT.PBP` tiene SHA-256 `1893FBAD03E09C694E3E0077C6C1F7387AF0C0A16086924391E2D1BDD395457C`, igual al build local. El codigo abre/escribe ese reporte al comienzo de `main`, antes de cargar la ROM o iniciar el runtime DS. La ausencia del archivo deja como posibilidades un bloqueo antes de `main` (carga/arranque del ELF) o que el reporte no llegue a escribirse; todavia no localiza un punto interno del juego.

Se construyo e instalo en carpeta separada `E:/PSP/GAME/MKDS_STATIC_LOAD_PROBE/` una prueba con un ELF de 47 359 184 bytes entre texto, datos y BSS, comparable con los 47 MB residentes del juego. Mantiene 45 MiB como BSS estatico, toca cada pagina de 4 KiB, registra entrada/paginas tocadas/HOME en `report.txt` y espera HOME. Build: `python build.py psp-static-load-probe`. PBP de 149 560 bytes, SHA-256 `0E7784A278084973DC1E7065DB7952836E38DED07838E896AB509291E53A23EF`. La siguiente prueba de hardware es ejecutar esta app una vez y reconectar la tarjeta para leer `report.txt`; no reemplaza ni altera el EBOOT del juego.

El usuario ejecuto el static-load probe: `report.txt` contiene `main entered; static ELF loaded`, `static pages touched` y `HOME callback received`. La RAM libre fue 4 790 784 bytes al entrar y 4 786 688 tras tocar 45 MiB; HOME funciono. Esto comprueba carga/uso de un BSS estatico grande y el callback en el mismo nivel de presion de RAM. No prueba aun la carga de los 35.6 MB de contenido inicializado del EBOOT del juego.

Para cubrir esa diferencia se construyo `python build.py psp-image-load-probe`: payload sintetico no-cero de 35 456 148 bytes en `.rodata` y BSS estatico de 11 963 860 bytes. El PBP mide 35 605 920 bytes, solo 216 bytes mas que el del juego; las secciones text+data son 35 603 868 bytes frente a 35 603 656, y BSS 11 989 616 frente a 11 963 860. Build validado sin warnings. Copiado a `E:/PSP/GAME/MKDS_IMAGE_LOAD_PROBE/`, SHA-256 `018FBCE0FF510BD27D13AEF9791E3B1B2F7724B7A99BEAE656AD8EEA48BC8D1E`. Esta prueba lee una muestra de cada pagina de payload, toca paginas de BSS y registra HOME. Al probarla en PSP se podra separar la carga de un segmento inicializado grande del codigo especifico de Mario Kart DS.

Resultado fisico del image-load probe: pantalla negra y HOME sin respuesta; no existe `E:/PSP/GAME/MKDS_IMAGE_LOAD_PROBE/report.txt`. Por tanto, no tenemos confirmacion de que haya entrado a `main`. La prueba no identifica por si sola si el problema es la carga de datos inicializados grandes, el arranque del modulo o la apertura del log.

El usuario probo `MKDS_IMAGE_16M_PROBE`: `report.txt` confirma entrada a `main`, payload muestreado con checksum `76EFDDC5`, BSS tocado y callback HOME recibido. RAM libre: 4 556 544 bytes al entrar y 4 552 448 despues de tocar BSS. Esta version con 16 MiB inicializados arranca y sale correctamente; el probe de 35.6 MB no habia creado reporte. Esto acota el umbral posible a 16-35 MiB de datos inicializados manteniendo huella total similar, pero no demuestra aun que el tamaño sea la unica variable.

El usuario ejecuto `MKDS_IMAGE_24M_PROBE`: `report.txt` confirma entrada, checksum de payload `6FD97DC5`, BSS tocado y callback HOME recibido. RAM libre 4 556 544 bytes al entrar y 4 552 448 al terminar el toque de paginas. 24 MiB inicializados funcionan con ocupacion total cercana a las pruebas de 16 MiB y a la imagen residente del juego; el probe de ~35.6 MB inicializados no genero reporte. El posible umbral queda ahora entre 24 y 35 MiB, condicionado a que el unico factor relevante sea el tamano del segmento.

El usuario probo `MKDS_IMAGE_29M_PROBE`: `report.txt` confirma entrada a `main`, payload muestreado con checksum `961381C5`, BSS tocado y callback HOME recibido. RAM libre: 4 556 544 bytes al entrar y 4 552 448 despues de tocar BSS. Los probes de 16, 24 y 29 MiB inicializados funcionan; el de 35.46 MB no genero reporte. El intervalo observado es 29 MiB (30 408 704 bytes) a 35 456 148 bytes, pero la causa aun puede incluir la estructura del ELF/PBP y no un limite simple de tamano.

El usuario probo `MKDS_IMAGE_31M_PROBE`: `report.txt` registra entrada a `main`, payload con checksum `EE8DE9C5`, BSS tocado y callback HOME recibido. RAM libre 4 556 544 bytes al entrar, 4 552 448 tras tocar BSS. Asi, 16/24/29/31 MiB inicializados funcionan; el de 35.46 MB sigue sin reporte. La diferencia puede ser tamaño o disposicion del ELF/PBP, y se mantiene como hipotesis, no causa confirmada.

El usuario probo `MKDS_IMAGE_32M_PROBE`: pantalla negra/HOME sin respuesta, sin `report.txt`; SHA-256 de E: coincide con el build. El 31 MiB previo habia arrancado y respondido a HOME. Esto estrecha el intervalo observado a 31-32 MiB inicializados, manteniendo huella total parecida; la causa puede seguir dependiendo del layout ELF/PBP.

El usuario probo `MKDS_IMAGE_31_5M_PROBE`: `report.txt` registra entrada a main, checksum `B17E83C5`, payload muestreado, BSS tocado y callback HOME. RAM libre: 4 556 288 bytes al entrar y 4 552 192 despues de tocar BSS. La diferencia de 256 bytes respecto a pruebas enteras se debe a alineacion ELF. El probe de 32 MiB no escribio reporte y bloqueo HOME; el intervalo se estrecha a 31.5-32 MiB, pero podria reflejar layout/limites de carga y no solo cantidad.

El usuario probo `MKDS_IMAGE_31_75M_PROBE`: entrada a main, payload muestreado con checksum `5F9650C5`, BSS tocado y callback HOME recibido. RAM libre: 4 556 288 bytes al entrar y 4 552 192 al tocar BSS. El probe de 32 MiB no habia generado reporte; ahora el intervalo posible se estrecha a 31.75-32 MiB, sujeto a diferencias de layout del ELF.

Siguiente prueba local, no copiada a E:: `python build.py psp-image-31m875-probe`, payload de 31.875 MiB y BSS ajustado a ocupacion total similar. PBP `dist/PSP/GAME/MKDS_IMAGE_31_875M_PROBE/EBOOT.PBP`, 33 573 140 bytes, SHA-256 `A97742B74AA9C610BE5BA96CD9E66681686616495061FF89DD6920E2F9C28EDF`; informe de secciones en `build/image_31875m_probe/report.json`. Si inicia, intervalo 31.875-32 MiB; si falla, 31.75-31.875 MiB.

### Actualizacion: probe de 31.875 MiB no reporto; siguiente prueba local

Al revisar E: no se encontro `report.txt` en `MKDS_IMAGE_31_875M_PROBE`; el PBP tiene el SHA-256 esperado `A97742B74AA9C610BE5BA96CD9E66681686616495061FF89DD6920E2F9C28EDF`. La ejecucion no alcanzo las etapas instrumentadas (o no pudo escribir el reporte), asi que no se cuenta como aprobada. El probe que si esta confirmado como funcional sigue siendo el de 31.75 MiB.

Se construyo localmente, sin copiar a E:, `python build.py psp-image-31m8125-probe`, con payload de 31.8125 MiB. PBP: `dist/PSP/GAME/MKDS_IMAGE_31_8125M_PROBE/EBOOT.PBP`, 33 507 604 bytes, SHA-256 `7EF019E504659CDE055837E2594953C8ED38E88C5B09B30F27FF1B38BD20FB42`. Secciones text/data/BSS: 33 501 564 / 3 984 / 14 087 940 bytes; informe `build/image_318125m_probe/report.json`. Se comprobo que su carpeta aun no esta en E:. Copiar la carpeta completa `MKDS_IMAGE_31_8125M_PROBE` a `PSP/GAME/` y ejecutar para distinguir los intervalos 31.75-31.8125 y 31.8125-31.875 MiB. Esto acota una correlacion con tamano/layout ELF, no confirma por si solo un limite universal del cargador.

### Hallazgo principal: el ELF cruza un límite de segmento cercano a 32 MiB

Resultado físico de `MKDS_IMAGE_31_8125M_PROBE`: `report.txt` registra `main entered`, payload muestreado (checksum `54358C05`), BSS tocado y `HOME callback received`; RAM libre 4 556 288 bytes al entrar y 4 552 192 después. SHA-256 del EBOOT en E: coincide con el build: `7EF019E504659CDE055837E2594953C8ED38E88C5B09B30F27FF1B38BD20FB42`.

La comparación de program headers ELF muestra una correlación muy precisa: el LOAD R-E del probe exitoso mide `0x1FF3188`, por debajo de 32 MiB; el del probe fallido de 31.875 MiB mide `0x2003188`, justo por encima. El ELF real del juego tiene un LOAD R-E de `0x21F30F0` (35.6 MB), pues el linker pone el código/datos generados y `.rodata` en ese único segmento. El BSS probe sí funciona, y los probes exitosos conservan ~4.5 MB libres, así que la hipótesis principal ya no es falta de RAM total: parece ser la carga/disposición de un segmento inicializado mayor de 32 MiB. Es evidencia fuerte del límite práctico en este PSP/configuración, pero aún no demuestra una regla universal del firmware; el layout/direcciones ELF también podrían contribuir.

La corrección de arquitectura es un EBOOT pequeño que cargue el core como varios PRX/módulos menores que el tamaño crítico, o pagine grupos de código desde almacenamiento. No basta con bajar heap/BSS. Para el juego real, el gestor debe descargar módulos solo cuando ninguna fibra/hilo DS permanezca ejecutando o retornando dentro de ellos. Siguiente trabajo: encontrar en el linker/build la entrada agregada a `.rodata`, agrupar la salida recompilada en módulos menores y validar un split mínimo con una prueba PSP antes de portar todo el core. Todavía no se ha implementado ni probado esa reparación.

Auditoria del siguiente corte posible: `build/generated-size.json` reporta 32 141 228 bytes de texto para objetos residentes `mkds` y 3 149 996 para `mkds7` (35 291 224 en total). Separarlos por CPU podria dejar cada LOAD bajo el cruce observado de 32 MiB. Sin embargo, la prueba de enlace relocatable muestra que `mkds7` referencia runtime/CPU y nombres como `dispatch7` y `g_main`; el runtime tambien necesita llamar a codigo generado. Por tanto, separar requiere export/import de simbolos y un bootstrap/orden de carga que resuelva dependencias, no basta con cambiar el Makefile. No se hizo ese cambio todavia. Los PRX de overlays O0/O1/O3 ya existen, pero gestionarlos durante el juego sigue pendiente y O0 deja margen de RAM muy reducido.


## Avance: EBOOT con base ARM9/ARM7 en PRX (14-11-2026)

Se implemento localmente el primer split para evitar el segmento inicializado R-E del juego que media 35.6 MB y cruzaba el umbral observado. El runtime ya registra tablas ARM9/ARM7 al cargar cada modulo; las tablas de overlays ahora pertenecen a `cpu.c`. Antes de `ds_arranca`, `main_mkds.c` carga `mkds_base.prx` y `mkds7_base.prx`; fallos de `sceKernelLoadModule` o `sceKernelStartModule` quedan en `mkds-native-report.txt`.

El EBOOT PBP mide 310 920 bytes y sus secciones text/data/BSS son 303 776 / 5 084 / 11 963 868 bytes. El segmento inicializado R-E del ARM9 PRX mide `0x1EC4CC0` (32 263 360 bytes), el del ARM7 `0x31ECB8` (3 271 864 bytes); ambos estan debajo de `0x2000000` (32 MiB). Se validaron los 36 imports `MKDS_CORE` usados por los modulos, los offsets/magic del PBP, `python build.py test` y la compilacion de overlays.

El build esta solo en `ROMSREA/mkds-psp/dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/`; no se escribio en E: ni se ha probado en PSP. EBOOT SHA-256 `337FBD590FBFDB03CF63B841C39EE5179060BDA83CD199AF2C996B66E80766CF`; ARM9 PRX `61A60A4D104EE6805AD50289E57F332E196E1899FE24D14863A4373AB741C411`; ARM7 PRX `E7E5CC5745AD0EBCF67B132F7C3DDD26F49EF88443E77D4505EC9C80030F3BA5`. Hay que probar en hardware la carga de ambos modulos, especialmente por su memoria temporal y el poco margen que quedara para overlays. Los PRX de overlays no se incluyen en este build porque aun importan simbolos como si el core siguiera estatico; adaptar exports/imports y su carga segura es el siguiente paso tras validar este arranque dividido.

## Prueba física: `sceKernelLoadModule` no puede asignar el PRX ARM9

La prueba del 14-11-2026 abrió `mkds.nds` (32 MiB), conectó el lector paginado ARM9/ARM7 y falló al cargar `mkds_base.prx`: `sceKernelLoadModule` devolvió `0x800200D9`, que PSPSDK define como `SCE_KERNEL_ERROR_MEMBLOCK_ALLOC_FAILED`. La PSP reportó 39 877 120 bytes libres y un bloque contiguo máximo de 39 614 976 bytes. La sección inicializada del PRX mide 32 263 360 bytes, pero el archivo completo mide 47 271 798 bytes. EBOOT y ambos PRX de E: coinciden por SHA-256 con el build local; no se probó una copia vieja.

La evidencia sitúa el fallo en la asignación del módulo (no en la ROM ni en el arranque del EBOOT). El segmento cargable cabe en el mayor bloque libre, pero el cargador puede requerir una asignación temporal adicional basada en el archivo/relocaciones; la causa inmediata es el pico de memoria durante `LoadModule`. Próximo trabajo: dividir ARM9 y su tabla de despacho entre varios PRX mucho menores, ampliar el registro ARM9 para varias tablas y calcular el pico `residentes previos + módulo temporal` antes de solicitar otra prueba física. No copiar este build fallido a la PSP.

## Build multimódulo ARM9 preparado (18-11-2026)

Para quitar referencias directas entre PRX, `recomp.py` ahora emite llamadas a funciones traducidas mediante `dispatch` o `dispatch7`. El runtime guarda hasta ocho tablas por CPU. `build.py psp-base-modules` divide las funciones ARM9 en cinco grupos, genera una tabla de despacho parcial para cada uno y conserva ARM7 como otro módulo. Los seis PRX enlazan sin símbolos traducidos sin resolver; los segmentos inicializados de ARM9 miden ~6.6 MiB cada uno y el mayor archivo mide 10.78 MiB. `python build.py psp-game` produjo EBOOT.PBP y staging; `python build.py test` pasó los tres grupos de pruebas locales.

La carpeta actual para la prueba es `C:/Users/Juanpa/Documents/ROMSREA/mkds-psp/dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC`. Incluye EBOOT.PBP, `mkds_base_00.prx` a `mkds_base_04.prx`, `mkds7_base.prx` y `mkds.nds`; ya no contiene el antiguo `mkds_base.prx`. No se ha copiado nada a E: ni se ha probado físicamente. Con la lectura de memoria previa (39.88 MiB libres), el mayor buffer de archivo durante la carga podría caber si se libera antes de mapear el segmento, pero queda poco margen y aún hay que medirlo en la consola. El despacho indirecto puede bajar rendimiento; todavía no hemos medido FPS ni juego real.

Hashes SHA-256 del staging: EBOOT.PBP `739153EE42F25A7EA1E98249603A03C63C47F703BAEAA3EADF5B6FE9CD6788FD`; `mkds_base_00.prx` `6764F08D1C1E6EAB5F0F0A040FD5A7FDB3B4B5217D7B471AD05203E41EA8DF8D`; `_01` `FF08CDA9AE6B4711F03CA6BF688BCEDA38C542961E0F7DCA44EFD8CEE14A15DF`; `_02` `F09E64713DD4E9ADDB82B4DCD4A0DE8757877ADB2FA5CFE4CD735675B38957E8`; `_03` `1C8FA3E0A417420325D340BC70E666F22E906CD12E2C9F0DD8AD90F153FEC38F`; `_04` `DD94E65B00F262685B810B3ACD79A0D41B97CF235D7CC006A51626650176993B`; `mkds7_base.prx` `3BA707FBBFAB7D2333FD32C23037C1EACA54AD7B016387A7DD24D806781D8D24`.

## Fallo segundo PRX y corrección del heap (18-11-2026)

Revisé E: después de probar el build de cinco módulos. Los hashes de EBOOT y los seis PRX coinciden con el staging local. El arranque llegó a `mkds_base_01.prx`: `mkds_base_00` cargó, y al pedir el segundo módulo `sceKernelLoadModule` devolvió `0x800200D9`. La RAM cayó de 39 856 384 bytes antes del primer PRX a 1 028 096 al fallar el segundo: diferencia de 38 828 288 bytes. El segmento completo medido de `mkds_base_00` en el ELF es 6 656 404 bytes; por sí solo no explica la caída.

La causa probable es que cada PRX estaba usando el heap newlib predeterminado, que podía crecer hasta consumir casi toda la memoria. El EBOOT ya fija su propio heap a 1 MiB; ahora `build.py` agrega `PSP_HEAP_SIZE_KB(64)` a los seis PRX base. `main_mkds.c` también escribe memoria libre y bloque máximo después de cargar cada PRX, para localizar el uso real. `python build.py psp-game` y `python build.py test` terminaron bien. El staging actualizado está local en `C:/Users/Juanpa/Documents/ROMSREA/mkds-psp/dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC`; no se ha copiado a E: ni probado en hardware. La próxima ejecución confirmará si el límite de heap corrige la carga y dará mediciones entre módulos.

## Repositorios nativos RonyxDumb y componente C verificado (28-11-2026)

Revisados y clonados `RonyxDumb/mkds-android` y `RonyxDumb/mkds`. El README de la descompilación declara 11.498/11.498 funciones, con 99,83 % de bytes emparejados: el porcentaje de funciones no significa un port PSP completo. La ROM local coincide con la EUR que requiere Android (SHA-1 ce97d9b43f0d3ca0d48b781983e8a16f6393378f).

Android aporta C del juego preparado para compilador moderno y ejemplos de sustitución de sonido ARM7, archivos, overlays y composición de una pantalla. Sus APIs OpenGL ES y mmap de direcciones DS requieren adaptación a GU y al mapa de memoria de PSP. Es mejor aprovechar componentes verificables y migrar gradualmente que intentar enlazar todo sin resolver esos accesos.

La función que aparecía en las trazas como 0x0212F3F8 se llama SurroundProc. Su C se adaptó de la fuente MIT, con licencia y procedencia, y pasó 6.000 comparaciones de buffers e historial contra la rutina ARM traducida. Compiló para PSP en 356 bytes de texto. Todavía no está enlazada al EBOOT: falta el puente de memoria/ABI y validación de estado del procesador.

La última prueba física, con pausa después de dibujar, bajó el tiempo acumulado de vídeo de 59,5 a 26,1 segundos y avanzó hasta 808 KB de ROM en 60 segundos; 350 llamadas MIX retornaron y las colas IPC quedaron vacías. Sigue sin demostrarse jugabilidad.

Detalles y siguientes pasos: [evaluación de fuentes nativas](../ROMSREA/mkds-psp/hardware-reports/ronyx-native-source-assessment.md). Se conserva el EBOOT probado de E:; no se requiere repetir la misma prueba mientras se construye el adaptador.

### Integración inicial de C nativo (28-11-2026)

SurroundProc ya está enlazada al EBOOT mediante un adaptador con validación de memoria/ABI y respaldo automático a la rutina traducida si no cumple los rangos soportados. Pasaron 6000 casos de audio, 2000 de registros/banderas/pila/memoria y los rechazos de entradas inválidas. El cambio temporal es que una llamada nativa acotada termina antes de ceder el turno; falta validar ese comportamiento en la PSP física. El reporte incluye contadores native/fallback. Próxima prueba: 60 segundos, sin afirmar aún mejora de rendimiento ni jugabilidad.

### Prueba física de C nativo y nuevo límite de overlays

La PSP ejecutó 716 llamadas a SurroundProc por la ruta nativa, sin fallback, y leyó 1001 KB de ROM. El siguiente fallo es código no registrado en 0x0219E824: los símbolos EUR lo identifican como RunNicknameScene de overlay 1. No hace falta cambiar ROM. La versión local ya coincide con la europea esperada.

Se reconstruyeron los PRX overlay con heap explícito de 64 KB y salida del hilo de registro mediante sceKernelExitDeleteThread. El overlay 1 completo requiere 2.865.048 bytes residentes antes de heap/carga, frente a un mayor bloque medido de 2.848.512 bytes, y su archivo PRX mide 4.205.174 bytes. No se copió a E: ni se intenta cargar sin resolver memoria. Siguiente paso: carga por unidades necesarias o reducir residentes, manteniendo código activo y tablas válidas. No es útil repetir el mismo EBOOT todavía.

### Carga por partes de overlay 1 preparada

Se construyeron 54 módulos pequeños para las 1618 funciones/entradas de overlay 1 y un índice por dirección/firma. Una caché de ocho módulos mantiene referencias durante llamadas anidadas y cambios de fibra, y sólo descarga módulos sin llamadas activas. Las pruebas locales con kernel PSP simulado confirman esas reglas y el rechazo de firmas e índices inválidos; no sustituyen la prueba de carga real.

Las ocho partes mayores con sus heaps requieren 1.791.468 bytes; el mayor archivo temporal mide 265.062 bytes. Total estimado: 2.056.530 bytes, frente a unos 2,9 MB libres previamente medidos. Falta validar asignaciones y carga física. La siguiente prueba de 60 segundos intenta ejecutar RunNicknameScene; no salta esa pantalla y todavía no carga overlays 0/3 por partes. El informe detallado sigue en [evaluación de fuentes nativas](../ROMSREA/mkds-psp/hardware-reports/ronyx-native-source-assessment.md).

La prueba del cargador quedó copiada a E: con 54 partes, índice, ARM7 PRX y EBOOT; 58 archivos verificados por SHA-256. Falta la primera prueba física de 60 segundos.
