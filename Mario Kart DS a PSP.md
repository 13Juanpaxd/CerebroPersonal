---
title: Mario Kart DS a PSP
date: 2026-12-02
tags:
  - psp
  - mario-kart-ds
  - port-nativo
  - recompilacion
status: en-progreso
---

> Copia portable del codigo preparada el 7 de diciembre de 2026: [Codigo actual y traslado a otra PC](./Proyectos/MKDS-PSP/CONTINUAR-EN-OTRA-PC.md). Incluye fuentes modificadas, pruebas, licencias y regeneracion desde la ROM propia; no incluye ROM ni binarios del juego.


# Mario Kart DS a PSP

Actualización documental: **2 de diciembre de 2026**. Última preparación de código documentada: 28 de noviembre. Este documento resume la continuidad del proyecto; el [[Mario Kart DS a PSP - Historial|historial completo]] conserva las notas anteriores, incluidos diagnósticos posteriormente superados.

## Objetivo y alcance

Crear por etapas un port nativo para la **PSP-3000** del usuario, desde su propia ROM de Mario Kart DS. El código del juego se compila a MIPS para PSP, con una capa de compatibilidad para los servicios DS. La meta no es construir un emulador general de Nintendo DS.

Mostrar normalmente la pantalla superior y alternar a la inferior con una combinación de botones. La prueba independiente validó **SELECT + R**, pendiente de confirmar como control definitivo dentro del juego. Eliminar dependencias táctiles mediante navegación y acciones reales con botones; mantener el lápiz levantado no resuelve por sí solo todos los menús. Cargar y descargar recursos de pistas desde almacenamiento según se necesiten.

**Todavía no hay un juego jugable en PSP:** no se han validado un menú navegable, una carrera ni audio audible completo. Tener una descompilación o una versión PC/Android funcional no elimina el trabajo de plataforma, memoria y gráficos.

## Estado confirmado y estado pendiente

| Componente | Evidencia y límite |
| --- | --- |
| Controles y presentación | Demo física: botones, cambio de pantalla y salida HOME funcionan. Las imágenes de esa demo eran sintéticas. |
| Arranque del runtime | ARM9 estático y ARM7 residente ya arrancan y ambos avanzan; los antiguos bloqueos de módulos y fibras tienen correcciones verificadas. |
| Comunicación ARM9/ARM7 | El vaciado acotado de interrupciones permitió consumir FIFO IPC: 137 palabras leídas por ARM7 y 39 recibidas por ARM9 en la prueba correspondiente. |
| Imagen real del juego | Se obtuvo el logo Nintendo y copyright. Eso no demuestra que el menú o la carrera funcionen. |
| Primera sustitución por C descompilado | `SurroundProc`: **716 llamadas y 716 retornos nativos, cero fallbacks**, comprobados en PSP. No equivale a validar toda la salida de sonido. |
| Último obstáculo observado en hardware | Falta de despacho de `0x0219E824`, correspondiente a `RunNicknameScene` del overlay europeo 1. La función existe; faltaba disponer de su código en el runtime. |
| Última solución preparada | Overlay 1 dividido en 54 PRX y una caché de ocho módulos con protección de llamadas activas. Compilado, comprobado localmente y copiado a la PSP en la Última preparación conocida. **Sin resultado físico confirmado todavía.** |

La unidad E: no estuvo disponible durante esta actualización documental. No se ha atribuido un resultado nuevo a esa compilación.

## Ubicaci?n y reproducción

- [Proyecto de trabajo](../ROMSREA/mkds-psp/).
- [Estado técnico e historial de hardware](../ROMSREA/mkds-psp/hardware-reports/static-arm9-arm7-status.md).
- [Evaluaci?n de las fuentes Ronyx e integración nativa](../ROMSREA/mkds-psp/hardware-reports/ronyx-native-source-assessment.md).
- [Salida local para copiar a PSP](../ROMSREA/mkds-psp/dist/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/).
- Destino habitual en Memory Stick: `E:/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC/`.

PSPDev y MSYS2 ya están configurados mediante las herramientas locales de GBATOPSP. No reinstalarlos para continuar. Ejecutar desde el proyecto:

```powershell
python build.py test
python platform/check_native_surround.py
python platform/check_overlay_chunks.py
python build.py psp-game
```

Para regenerar los fragmentos del overlay: `python platform/build_overlay_chunks.py`. Requiere los objetos y las listas de importación generadas; `python build.py psp-overlays` permite reconstruir esa base cuando haga falta. No sustituir la caché por los overlays monolíticos sin revisar memoria y vida de las llamadas.

ROM utilizada: **EUR AMCP revisión 0**, 33.554.432 bytes. SHA-1: `ce97d9b43f0d3ca0d48b781983e8a16f6393378f`. La versión PC probada por el usuario funciona con su ROM. No se necesita solicitar otra región para la prueba actual; verificar identidad y símbolos antes de mezclar builds o regiones.

## Arquitectura actual

- **20.136 funciones ARM9** traducidas y enlazadas estáticamente al EBOOT; **3.526 funciones ARM7** en el módulo residente `mkds7_base.prx`, de aproximadamente 4,26 MB de archivo.
- Fibras del runtime original adaptadas con hilos y semáforos PSP. Presupuesto normal de turno: 512; las operaciones IPC lo acortan a 200.
- ROM paginada en almacenamiento, sin cargar todo el archivo en RAM. Descompresión ARM9 directamente en su destino y lectura ARM7 al destino para evitar duplicaciones temporales.
- Presentación PSP mediante GU; el motor de vídeo DS sigue realizando trabajo importante por software.
- Lectura no bloqueante de controles con `sceCtrlPeekBufferPositive`; salida HOME independiente del progreso del bucle DS.
- Diagnóstico actual: watchdog de **60 segundos**, muestras cada dos segundos. El render ordinario espera 0,5 segundos desde el final del render anterior; una captura solicitada por el juego fuerza la composición.
- Imagen de ambas pantallas en `mkds-screens.ppm`, 256 → 384, si cambia, como máximo una vez cada diez segundos. No copiar estos datos del juego al vault.

La RAM principal DS modelada es de 4 MiB. Esa cifra no es el presupuesto del port: el código MIPS generado, pilas, heaps, buffers gráficos, módulos y asignaciones temporales también ocupan RAM. Importa tanto el total libre como el mayor bloque contiguo. Cargar pistas bajo demanda ayuda con recursos, pero no resuelve automáticamente la residencia de código.

## Trabajo realizado y conclusiones

1. **Plataforma básica.** Se preparó el entorno de ingeniería inversa y compilación, se identificó la ROM y se validaron botones, dos pantallas y HOME en una aplicación pequeña. La base recompilada local procede de DS-Kart-Recompiled, commit `a4a9dc6908ab8b8cfd012a7ef56786b80c883ed6`.
2. **Arranque y memoria.** Los primeros EBOOT dieron errores de inicio o pantalla negra sin HOME. Se aislaron tamaños de ELF, carga estática, heaps newlib y residencia de PRX. Se redujeron copias temporales y se consolidó ARM9 estático más un PRX ARM7. Las pruebas antiguas de carga están en el historial, no describen el estado actual.
3. **Vida de los módulos.** Retornar de la entrada de un PRX residente terminaba pasando por la salida de crt0 y cerraba el juego. Se cambió por `sceKernelExitDeleteThread(result)` para terminar Únicamente el hilo inicial y mantener el módulo residente, con heaps explícitos.
4. **Planificador.** La fibra del hilo principal no estaba marcada como iniciada; se intentaba arrancar un hilo que ya existía antes de señalizar al compañero. Marcar `started=1` permitió avanzar a ambas CPU sin esos errores. El ensayo de turnos 4096 empeoró el reparto y se volvió a 512.
5. **Interrupciones e IPC.** Había FIFO pendiente aunque IE/IF indicaban interrupción. Entregar sólo la de menor bit y reactivar VBlank dejaba IPC sin atender. Se a?adi? vaciado de hasta 32 interrupciones por llamada, deteniéndose si la máscara no cambia. Los timers agrupan desbordamientos en IF; Halt/IntrWait ceden al compañero listo tras atender IRQ.
6. **Progreso lento y vídeo.** Borrar VRAM tardó unos 30 segundos: no era un bloqueo definitivo. Un perfil posterior encontró 59,512 segundos de render dentro de una prueba de 60. Limitar frecuencia usando la hora anterior al dibujado no dejaba descanso suficiente. Programar desde el final redujo el tiempo medido a 26,072 segundos y permitió leer unos 808 KB de ROM. Es un ajuste diagnóstico, no el objetivo de fluidez final.
7. **Audio descompilado.** Los símbolos identificaron `SurroundProc` en ARM9 `0x0212F3F8`. La entrada normal de 1024 bytes no demostraba un bucle infinito ni una longitud corrupta. Se integró su implementación C con un puente comprobable y fallback.
8. **Resultado físico nativo.** Se verificaron 716 llamadas/retornos nativos y cero fallback; la lectura alcanzó unos 1001 KB y apareció la función ausente del overlay 1 antes de 36 segundos. La Última llamada midió 833 microsegundos; el máximo observado de 1.336.301 incluye esperas y ejecución de otra fibra, por lo que no es una medida pura de velocidad de la rutina.
9. **Siguiente barrera: overlays.** `0x0219E824` es `RunNicknameScene`, clave Thumb `0x0219E825`, firma `0xB089B530`. Se preparó un cargador fragmentado para disponer de ese código sin cargar el overlay completo ni liberar módulos con retornos pendientes.

## Código nativo ya integrado

[Implementación SurroundProc](../ROMSREA/mkds-psp/platform/native_surround.c), [puente](../ROMSREA/mkds-psp/platform/native_surround_bridge.c), [comprobaciones](../ROMSREA/mkds-psp/platform/check_native_surround.py) y [licencia preservada](../ROMSREA/mkds-psp/platform/native_surround.LICENSE).

El puente sólo acepta ARM9 y la dirección esperada; valida RAM canónica `0x02000000..0x02400000`, alineación, no solapamiento, longitudes pares de 4 a 4096 bytes, historial de audio, pila RAM/DTCM y literal esperado. Si no se cumplen las condiciones, utiliza la función traducida sin modificar previamente el estado.

Se contrastaron 6000 casos diferenciales de audio y 2000 casos de CPU y pila RAM/DTCM, además de rechazos. Conserva registros, flags y escrituras observables. La rutina nativa hace el trabajo acotado y cede después si agotó el turno: no intercala exactamente los ticks internos de la función traducida. Esa diferencia temporal debe tenerse presente al ampliar sustituciones.

## Último paquete preparado: overlay 1 por partes

[Cargador](../ROMSREA/mkds-psp/platform/overlay_chunks.c), [generador](../ROMSREA/mkds-psp/platform/build_overlay_chunks.py), [pruebas](../ROMSREA/mkds-psp/platform/check_overlay_chunks.py) e [informe de tamaños](../ROMSREA/mkds-psp/build/overlay-chunks/report.json).

- 1618 entradas de funciones repartidas en **54 PRX**; Índice ordenado por dirección, firma de instrucciones y módulo. Cabecera `0x3143564F`, versión 1, registros de 12 bytes little-endian.
- Caché LRU de **ocho** módulos. Cada llamada conserva una referencia durante toda su ejecución, incluidas llamadas anidadas y suspensiones de fibras. Sólo se descarga un módulo con contador activo cero.
- Si los ocho están ocupados, se registra el rechazo; no se libera código con una pila pendiente. Un inicio de resultado incierto mantiene el módulo residente para evitar descargar código potencialmente activo.
- Heap de 16 KiB e hilo inicial con pila de 16 KiB por fragmento. Entrada termina Únicamente su hilo; `module_stop` exportado devuelve cero.
- Espera de registro de hasta tres segundos después de que vuelva `sceKernelStartModule`. **Ese límite no protege un bloqueo dentro de la llamada del kernel.**
- Sólo cubre overlay 1. No están resueltos todavía los overlays 0 y 3 ni toda la semántica de datos/BSS al cambiar overlay.

El overlay 1 completo necesitaba 2.865.048 bytes residentes antes de heap y temporales, frente a un mayor bloque libre observado de 2.848.512. La estrategia fragmentada estima 1.791.468 bytes para los ocho mayores residentes con heaps y 265.062 para el archivo temporal mayor: **2.056.530 bytes** combinados. El presupuesto de compilación quedó en 2,2 MB. Son estimaciones; falta medir fragmentación y overhead del kernel en hardware.

Pruebas locales: acierto de caché, llamadas anidadas, todos los módulos activos, expulsión inactiva, firmas incorrectas, direcciones inválidas e Índice mal formado; comprobación de Índices y ausencia de símbolos sin resolver. Las pruebas usan un kernel PSP simulado: no certifican que la PSP cargue físicamente estos PRX.

Último despliegue conocido: **58 archivos** —EBOOT, ARM7 PRX, Índice, LEEME y 54 fragmentos— copiados y verificados por SHA-256. EBOOT:

```text
BFB244087EA41A99E3B709896852FF7BDF578A2F415BDB63FFEAD456B233AA8F
```

[Copia local del EBOOT anterior](../ROMSREA/mkds-psp/build/overlay-chunks/previous-EBOOT.PBP). No borrar informes o reemplazar binarios antes de recoger la evidencia de su ejecución.

## Repositorios: qué sirve y qué se ha reutilizado

Los estados siguientes corresponden a las revisiones investigadas, no a una nueva consulta del estado remoto de hoy.

| Repositorio | Utilidad y decisión |
| --- | --- |
| [AlonsoTlol/DS-Kart-Recompiled](https://github.com/AlonsoTlol/DS-Kart-Recompiled) | Base efectiva del port: recompilación a C y runtime PC adaptado a PSP. La prueba PC del usuario funciona. No genera por sí sola un backend PSP completo. |
| [RonyxDumb/mkds](https://github.com/RonyxDumb/mkds) | Fuente descompilada y símbolos USA/EUR. Revisión local `4837cbcc00cb30b9efc6c3ba003478f00b2124e9`: README indicaba 11.498/11.498 funciones coincidentes y 99,83 % de bytes. Se reutilizó SurroundProc con licencia MIT; símbolos permitieron identificar la escena de nickname. “100 % de funciones” no significa port PSP terminado ni 100 % de bytes. |
| [RonyxDumb/mkds-android](https://github.com/RonyxDumb/mkds-android) | Revisión `cb48cb48025e3394f8446f5041dde0911ffd397c`. Referencia concreta de compilación del C descompilado, servicios de sonido sin ARM7 original, acceso a archivos, overlays y pantalla. OpenGL ES 3 y APIs Android requieren adaptación a GU/PSP. |
| [XorTroll/mkds-re](https://github.com/XorTroll/mkds-re) | Formatos, estructuras, guardados y herramientas de ingeniería inversa específicos del juego. Referencia, no motor PSP completo. |
| [RetroPortingToolKit/ndsrecomp](https://github.com/RetroPortingToolKit/ndsrecomp) | Referencia experimental para recompilación, dos CPU, memoria y código dinámico. Revisar licencias por componente antes de reutilizar; no asumir que todo comparte licencia MIT. |
| [ai-tdd-labs/mkds-decomp](https://github.com/ai-tdd-labs/mkds-decomp) | Comparaci?n secundaria de organización y símbolos; no es la fuente de la sustitución nativa implementada. |
| [IbrahimIrfan/pspoke](https://github.com/IbrahimIrfan/pspoke) | Referencia de port DS a PSP y distribución de pantalla. Código GPL-3.0: no copiarlo al proyecto MIT sin resolver compatibilidad. Es para Pokémon, no una solución gráfica ya probada para MKDS. |

Copias Ronyx: [Android](../ROMSREA/mkds-psp/build-oz/mkds-android/) y [descompilación](../ROMSREA/mkds-psp/build-oz/mkds-decomp-ronyx/). Referencia anterior: [fuente pspoke](./Referencias/pspoke-Fuente/).

En Android interesa estudiar `port/platform/sound.c`, `card.c`, `overlay.c`, `frame.c`, `tools/portify.py` y `port/CMakeLists.txt`. Su memoria usa mapeo de direcciones DS fijas; no trasladar ese `mmap` literalmente a PSP. Compartir tamaño de puntero de 32 bits no elimina direcciones absolutas, registros DS o diferencias de hardware. Su manejo de overlays enlazados y reinicio de datos/BSS es una referencia semántica, no la política de memoria actual de PSP.

## Siguientes pasos, en orden

1. **Probar el paquete fragmentado actual en PSP-3000 durante unos 60 segundos.** Antes de preparar otro, recoger informe, imagen y hash de la versión. Buscar `CHUNK load`, `ready`, `evict`, contadores activos, memoria y la Última dirección. No hay una prueba física nueva confirmada para este paquete.
2. **Resolver el primer fallo medido.** Si falla un PRX, registrar fase y error del kernel; si los ocho módulos están activos, analizar el grafo de llamadas y reagrupar funciones, no forzar su descarga. Si no coincide firma/dirección, comprobar región, Thumb y overlay cargado. Un timeout después de StartModule no demuestra que StartModule está protegido.
3. **Completar la escena inicial y llegar a un menú real.** Verificar RunNicknameScene y adaptar nickname/confirmaciones a botones. No fingir que la escena terminó ni saltar llamadas desconocidas para aparentar progreso.
4. **Extender overlays cuando lo pida el juego.** Incorporar 0 y 3 y conservar inicialización de datos/BSS, direcciones reutilizadas y vidas de las llamadas. Cargar recursos desde ROM bajo demanda, liberando los que ya no se usan.
5. **Atacar el coste gráfico con medición.** El render por software consume gran parte de la prueba. Avanzar hacia GU empezando por pantallas 2D y después 3D, preservando capturas y efectos que el juego necesita. El límite diagnóstico de unos 2 Hz no es el objetivo final.
6. **Migrar más componentes a C nativo de forma incremental.** Usar Ronyx para funciones identificadas y verificables; comprobar resultados y estado de CPU/memoria. Considerar sustituir servicios ARM7 de sonido por implementación PSP cuando exista una ruta contrastable. No cambiar toda la arquitectura de golpe.
7. **Hitos jugables.** Menú navegable sólo con botones → selección de personaje/pista → una pista en contrarreloj/carrera → audio, guardado, estabilidad y rendimiento. Medir memoria y tiempo por cuadro antes de ampliar contenido.

Mantener pruebas cortas y con una hipótesis concreta. Pedir varios minutos sólo si un punto ya observado lo requiere y explicar qué se espera ver. No volver a probar una compilación idéntica sin una razón. El usuario permite cambios directos en E:, pero primero preservar la evidencia de la ejecución anterior. Las demos antiguas se pueden archivar o retirar de la PSP una vez conservados fuente e informes; no borrar ROM, partidas ni el paquete activo por rutina.

## Evidencia para continuar sin el chat

- [Última prueba física: SurroundProc y función de overlay ausente](../ROMSREA/mkds-psp/hardware-reports/psp3000-native-surround716-overlay1-missing.txt).
- [Correcci?n física del planificador](../ROMSREA/mkds-psp/hardware-reports/psp3000-fiber-fixed-arm9-progress-10s.txt).
- [Correcci?n IPC](../ROMSREA/mkds-psp/hardware-reports/psp3000-irq-drain-ipc-fixed-50s.txt).
- [Perfil anterior de vídeo](../ROMSREA/mkds-psp/hardware-reports/psp3000-profile-video59512ms-60s.txt) y [perfil después del ajuste](../ROMSREA/mkds-psp/hardware-reports/psp3000-afterdraw-video26072ms-60s.txt).
- [Imagen real alcanzada](../ROMSREA/mkds-psp/hardware-reports/psp3000-screens-300s.png).
- [Reglas técnicas de módulos residentes](../ROMSREA/mkds-psp/.github/instructions/psp-resident-modules.instructions.md).
- [[Mario Kart DS a PSP - Historial|Historial anterior completo]], incluidas pruebas de carga estática y módulos que llevaron a la arquitectura actual.

Mantener en este vault documentación y enlaces. Las ROM, recursos extraídos, binarios derivados, partidas y logs físicos permanecen fuera del vault y de copias redistribuibles. Las licencias de herramientas y código reutilizado no cubren los datos comerciales del juego.
