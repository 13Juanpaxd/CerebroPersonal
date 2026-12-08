# RonyxDumb: aplicación al port PSP (2026-11-28)

## Evidencia y revisiones

- [mkds-android](https://github.com/RonyxDumb/mkds-android), revisión `cb48cb48025e3394f8446f5041dde0911ffd397c`, clonado en [build-oz/mkds-android](../build-oz/mkds-android/).
- [mkds](https://github.com/RonyxDumb/mkds), revisión `4837cbcc00cb30b9efc6c3ba003478f00b2124e9`, clonado en [build-oz/mkds-decomp-ronyx](../build-oz/mkds-decomp-ronyx/).
- El README revisado informa 11.498/11.498 funciones emparejadas y 99,83 % de bytes emparejados, tanto USA como EUR. No equivale a que toda la adaptación a PSP esté hecha.
- La ROM local coincide con la europea requerida por Android: SHA-1 `ce97d9b43f0d3ca0d48b781983e8a16f6393378f` (calculado localmente).

## Qué usar

| Parte | Evidencia en Android | Aplicación PSP |
| --- | --- | --- |
| C nativo del juego | `tools/portify.py`, `port/CMakeLists.txt`, `decomp/` | Compilar componentes con psp-gcc; evita expandir cada operación ARM a Cpu/dispatch. |
| Sonido | `port/platform/sound.c` sustituye el servicio ARM7 y aplica efectos al audio de salida | Referencia para sustituir servicios gradualmente; no llevar el hilo Android ni eliminar efectos sin validar. |
| Overlays | `port/platform/overlay.c` enlaza código y reinicia datos/BSS al cargar | Referencia para preservar reinicialización. Medir presupuesto de PSP antes de enlazar todos. |
| Archivos | `port/platform/card.c` | Aprovechar la separación entre código nativo y datos de ROM; conservar paginación local. |
| Una pantalla | README y `port/platform/frame.c`, render GL | Referencia conceptual. En PSP se mantiene el objetivo de pantalla superior y conmutación por botones, sin táctil. |
| GPU | `port/platform/gl/` usa OpenGL ES | Necesita backend GU; no puede enlazarse directamente como GL ES en PSP. |
| Memoria | `port/platform/hostside/memory.c` reserva direcciones DS con mmap y MAP_FIXED_NOREPLACE | Bloqueador concreto para copia directa: redirigir accesos/punteros al mapa PSP, no desreferenciar 0x02000000 como RAM PSP. |

PSP usa punteros de 32 bits, lo cual encaja con una premisa del juego, pero eso no resuelve el mapa absoluto de memoria ni las APIs de gráficos/OS. La ruta guest de Android arm64 no es necesaria como objetivo PSP.

## Primer componente reutilizado y comprobado

Los símbolos EUR identifican `0x0212F3F8` como `SurroundProc`. Se adaptó exclusivamente esta función de la descompilación MIT en [native_surround.c](../platform/native_surround.c), con tipos de ancho fijo e historial de dos enteros en lugar de la estructura completa de callbacks. Se conserva la [licencia](../platform/native_surround.LICENSE) y revisión de origen.

Validación reproducible: `python platform/check_native_surround.py` extrae nuestra rutina ARM traducida actual como oráculo, ejecuta ambas con iguales buffers/historial y compara las salidas. Pasaron 6.000 casos de 4 a 2.048 bytes, incluyendo saturación y datos pseudoaleatorios. La versión nativa compiló con psp-gcc -O2 -G0: 356 bytes de texto, sin datos ni BSS. Es un objeto MIPS, NO un EBOOT ejecutado ni una medición de rendimiento físico.

Aún no se enlaza ni intercepta la rutina en el EBOOT. El próximo trabajo es un adaptador de memoria y ABI, con validación de rangos, preservación del estado de Cpu y comparación diferencial de los efectos observables. Sólo entonces medir si sustituirla ayuda; el perfil previo indica que el vídeo sigue siendo el coste principal.

## Última prueba PSP

El [reporte con pausa después del dibujo](./psp3000-afterdraw-video26072ms-60s.txt) termina normalmente a los 60 segundos. Vídeo acumulado: 26.072 ms frente a 59.512 ms antes; llamadas MIX: 350 y 350 retornos; FIFO vacía; ROM leída: 808 KB frente a 765 KB. La pausa deja más ejecución a las CPUs, pero no acredita menús ni carrera. Hay ~2,9 MB libres, por lo que no se pueden integrar sistemas grandes sin medir memoria.

No se reemplazó el EBOOT de E: en esta revisión de repositorios. No hace falta otra prueba idéntica mientras se prepara y verifica el adaptador nativo.

## Adaptador nativo integrado para prueba física (28-11-2026)

`platform/native_surround_bridge.c` conecta SurroundProc al despacho ARM9 de PSP en 0x0212F3F8. Comprueba CPU, rango RAM canónico, alineación, longitud de 4 a 4096 bytes, historial de 16 bits, ausencia de solapamientos, pila RAM/DTCM y constante del código. Si no se cumplen las precondiciones, retorna sin mutación y dispatch usa la rutina traducida original.

El puente conserva los registros de retorno observados, banderas, escrituras de pila e historial. La contabilidad cooperativa equivale a la rutina cuando no vence el presupuesto; si vence, la llamada nativa acotada termina antes de ceder, en lugar de ceder en medio del procesamiento. Ésta es una diferencia temporal deliberada pendiente de validar en hardware, no una equivalencia del planificador.

`python platform/check_native_surround.py` pasó 6000 comparaciones de salidas de audio (4..4096 bytes), 2000 comparaciones completas de Cpu y ventanas de memoria/pila en RAM y DTCM, y rechazos de longitudes, direcciones, alineación, pila solapada, ARM7, historial inválido y constante alterada. Las pruebas generales de controles, imagen y paginación pasaron. El EBOOT enlaza ambos objetos nativos y registra native/fallback en PROFILE; no se ha ejecutado todavía en la PSP.

El objetivo de la siguiente prueba de 60 segundos es confirmar hits nativos sin regresión, medir su duración y revisar captura/avance. No implica que todo el juego esté recompilado desde la descompilación ni que se haya completado el port.

## PSP confirma SurroundProc nativo y alcanza overlay 1

El [reporte físico](./psp3000-native-surround716-overlay1-missing.txt) muestra 716 llamadas nativas y 716 retornos, fallback=0. La última duración completa fue 833 us, aunque el máximo incluye esperas/cesiones y llegó a 1.336.301 us; no confundir tiempo de pared con coste puro de cálculo. La lectura llegó a 1001 KB y se detectó falta de código en 0x0219E824 antes de los 36 segundos. No fue salida normal por watchdog de 60 segundos.

Los símbolos EUR identifican 0x0219E824 como RunNicknameScene del overlay 1. Su código está en las fuentes y traducciones locales; lo ausente es su registro/carga en el EBOOT actual. No hace falta otra ROM: la local ya coincide con SHA-1 EUR.

Se corrigió preventivamente el generador de entrada de PRX overlay: heap explícito de 64 KB y sceKernelExitDeleteThread después del registro, conservando el módulo residente en vez de retornar por la ruta CRT de salida global. Los tres overlays recompilaron. Se verificó con objdump que main de overlay 1 llama a sceKernelExitDeleteThread.

La auditoría actual del overlay 1 arroja 2.837.400 bytes text + 1.904 data + 25.744 BSS = 2.865.048 bytes residentes, antes de heap, alineación y memoria temporal de carga; el mayor bloque físico previo fue 2.848.512 bytes. El archivo PRX mide 4.205.174 bytes. No debe copiarse/cargarse entero como siguiente experimento: ni el bloque residente cabe en ese mayor bloque. Próximo trabajo: dividir/cargar únicamente unidades necesarias con gestión de referencias, o liberar memoria residente antes de cargar; no omitir la escena de nombre fingiendo que funcionó.

No se cambió el EBOOT de E: en esta revisión; no pedir otra ejecución idéntica hasta preparar un cargador que respete este presupuesto.

## Cargador experimental por partes de overlay 1

Se añadieron `platform/build_overlay_chunks.py`, `platform/overlay_chunks.c` y su prueba con kernel simulado. El constructor divide las 1618 entradas de overlay 1 en 54 PRX, con índice binario por dirección y firma de instrucciones. Cada PRX publica una tabla ordenada, usa heap y pila de entrada de 16 KB y termina únicamente su hilo de registro; exporta module_stop para descarga posterior.

El despacho ARM9 consulta la caché sólo cuando no encuentra código residente ni un overlay registrado. Cada llamada adquiere una referencia a la parte que ejecutará y la libera al retornar; la referencia persiste durante llamadas anidadas y cambios de fibra. Se permiten ocho partes simultáneas. La expulsión LRU sólo elige partes sin referencias activas; si todas están fijadas, registra la condición y no descarga ninguna. La publicación tiene una espera de hasta tres segundos tras StartModule; ese límite no cubre un bloqueo dentro de la propia llamada del kernel. El watchdog global sigue en 60 segundos.

La prueba `python platform/check_overlay_chunks.py` compila el código real de la caché con funciones PSP simuladas y verifica aciertos, referencias anidadas, rechazo de expulsión activa, expulsión inactiva, firmas, direcciones e índice dañado. No demuestra que LoadModule/StartModule funcionen físicamente. Las pruebas nativas de SurroundProc y las generales también pasan.

La suma de las ocho partes residentes mayores con sus heaps es 1.791.468 bytes; el mayor PRX mide 265.062 bytes. La estimación conservadora de caché más un archivo temporal es 2.056.530 bytes. Se fija un límite de construcción de 2,2 MB, frente a unos 2,9 MB libres medidos previamente; no incluye todo el overhead interno del kernel y se debe confirmar el pico físico. La primera política de 1,8 MB rechazó el conjunto y fue revisada usando estos tamaños medidos.

Sólo se prepara overlay 1; los demás overlays aún no tienen caché por partes. La siguiente prueba debe mostrar CHUNK load/ready, entrada a RunNicknameScene y, si hace falta, CHUNK evict con active=0. No se omite ni se completa artificialmente la pantalla de nombre. El límite de ocho partes activas puede exigir otra partición si una cadena de llamadas fija más de ocho.

Entrega de prueba: EBOOT, ARM7 PRX, índice, LEEME y 54 partes de overlay 1 copiados a E: y verificados por SHA-256 (58 archivos). Se conservó el ejecutable previo localmente para reversión. El EBOOT nuevo tiene SHA-256 BFB244087EA41A99E3B709896852FF7BDF578A2F415BDB63FFEAD456B233AA8F. Pendiente la primera ejecución física del cargador por partes; watchdog de 60 segundos.
