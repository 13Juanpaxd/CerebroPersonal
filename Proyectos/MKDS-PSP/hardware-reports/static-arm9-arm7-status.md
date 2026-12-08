# ARM9 estático y ARM7 PRX: resultado y siguiente prueba

## Evidencia física recibida el 20 de noviembre de 2026

El [reporte conservado](./psp3000-static-arm9-arm7-register-pass.txt) confirma:

- EBOOT inicia y abre la ROM de 33.554.432 bytes mediante el lector paginado.
- ARM9 registra 20.136 funciones desde el EBOOT: resultado 0.
- El único PRX ARM7 carga y `StartModule` retorna con estado 0.
- Los getters del PRX son válidos y registra 3.526 funciones: resultado 0.
- El runtime ve una tabla ARM9 y una ARM7.
- Memoria libre final: 3.554.048 bytes; bloque mayor: 3.050.240 bytes.
- La salida automática está programada; este reporte no demuestra ejecución del juego.

La configuración estática ARM9 más un PRX ARM7 supera la frontera de carga y registro que fallaba con múltiples arranques PRX. La causa interna del bloqueo del segundo arranque sigue sin demostrarse.

## Siguiente prueba: inicialización del runtime

El build siguiente conserva esta distribución e inicializa firmware, partida, pantalla PSP/GU, matrices gráficas, stub de sonido y estructuras de fibras. Registra cada frontera y sale antes de ejecutar las funciones traducidas. La fibra ARM7 se crea pero no se arranca; se elimina al terminar la comprobación. Esto aún no valida cambios de fibra ni el planificador.

Durante este diagnóstico PSP se omite el vigilante de actividad del juego: al no ejecutar CPUs, la falta de actividad sería esperada y podría provocar una salida engañosa. La salida HOME sigue usando su propio hilo.

Siguen pendientes: ejecución traducida y planificador en hardware, carga/descarga segura de overlays, presupuesto de memoria para estos y audio PSP. El margen observado es estrecho: que la RAM DS sea pequeña no implica que el código MIPS recompilado y el runtime quepan holgadamente.

Fuentes: [arranque](../upstream/runtime/main_mkds.c), [runtime DS](../upstream/runtime/ds.c), [compilación](../build.py).

## Resultado INIT y corrección de la vida del PRX

El [reporte INIT](./psp3000-runtime-init-before-prx-thread-fix.txt) termina después de la marca anterior a `ds_arranca`; no contiene la marca de entrada del runtime. No demuestra inicialización de pantalla ni fibras. El EBOOT de la tarjeta coincide con el esperado por SHA-256: `B5BFDD23A1389B7348E4080AD11550B7656F3A4DC5F3D1D2418043E9D5E7EEC4`.

La inspección local del ELF ARM7 muestra `_main` llamando a `exit` cuando retorna `main`; `exit` llama a `_exit`, que, en este binario, llega a `sceKernelExitGame` porque el hook de auto descarga es nulo. Esto aporta una causa concreta de cierre de aplicación tras el registro; no prueba por sí solo todos los bloqueos de pruebas anteriores. La espera de 100 ms tras registrar una tabla no evita ese cierre.

El generador se corrigió para terminar únicamente el hilo de registro con `sceKernelExitDeleteThread(resultado)`, manteniendo código, heap y tabla del PRX residentes. La siguiente prueba conserva el diagnóstico INIT y sus marcas; falta su validación física. El cierre automático correcto debe ocurrir únicamente después de `PRUEBA INIT SUPERADA` o de un error registrado.

## INIT superada en hardware; siguiente frontera de ejecución

El [reporte posterior a la corrección](./psp3000-runtime-init-pass.txt) confirma firmware, partida, pantalla PSP/GU, matrices gráficas, stub de sonido y creación de fibras ARM9/ARM7. Termina con `PRUEBA INIT SUPERADA`; la salida al menú fue programada. Tras terminar solo el hilo del PRX quedan 3.769.344 bytes libres; con la fibra ARM7 creada, 3.703.808 bytes. La prueba aún no ejercitó la transferencia entre fibras ni las CPUs traducidas.

El siguiente build entra en `dispatch` ARM9 y deja que el runtime cambie a ARM7. Un hilo diagnóstico de prioridad 0x18 toma muestras de PC, función y actividad cada dos segundos y solicita salida a los diez segundos. Estas muestras no son un snapshot atómico ni prueban corrección del juego; sirven para localizar avance o atasco. Los fallos del runtime se añaden también al reporte principal. Se fija el directorio `ms0:/PSP/GAME/MKDS_NATIVE_DIAGNOSTIC` para que los diagnósticos y archivos de partida relativos queden junto al EBOOT.

No se cargan overlays. Es esperable que el arranque se detenga si requiere una función de ellos; el objetivo es identificar la siguiente frontera con evidencia física. El límite de tiempo no garantiza recuperación de un fallo del kernel o de corrupción de memoria.

## Primera ejecución traducida en PSP-3000

El [reporte de 10 segundos](./psp3000-exec-first-frame-10s.txt) confirma que ARM9 entró en código traducido, se produjo el primer fotograma DS y comenzó el hilo ARM7. El contador de actividad subió de 212 a 1.954 entre los segundos 2 y 10. La salida ocurrió por el límite programado. No aparecieron archivos nuevos de funciones faltantes ni errores en el reporte. Sin embargo, el valor `func` permaneció constante y el PC registrado fue 0; esos campos no prueban por sí solos avance del juego. Tampoco se registró el contenido visual de las pantallas.

El siguiente build amplía el límite a 30 segundos y registra cada dos segundos: llamadas a `dispatch`/`dispatch7`, fotogramas realmente enviados a PSP y huellas muestreadas de las pantallas superior e inferior. Esto distinguirá si el juego sigue procesando código y si la imagen cambia, sin inferir progreso a partir de un mero acceso a registros. No se han cargado overlays ni implementado audio PSP.

## Resultado de la ejecución de 30 segundos

El [reporte de 30 segundos](./psp3000-exec-arm9-stalled-30s.txt) confirma que ARM9 se mantuvo en 7 llamadas a `dispatch` durante todo el intervalo, mientras ARM7 pasó de 785 a 10.145 llamadas. Se enviaron 1.783 fotogramas, pero las huellas muestreadas de ambas pantallas permanecieron en `3CBE5647`. La aplicación salió al menú por el límite programado. Esto muestra que el planificador y la presentación siguen activos, pero no demuestra progreso de ARM9 ni imagen del juego.

La séptima llamada corresponde al arranque de la rutina de autoload `A_020009E0`, que copia secciones a ITCM/DTCM. El siguiente diagnóstico toma cada segundo `func`, PC, LR y registros R1–R7 de ARM9 durante 10 segundos. Así se distinguirá una copia lenta de un bucle bloqueado antes de cambiar el runtime.

## Registros de ARM9 y siguiente prueba del planificador

El [reporte de registros](./psp3000-exec-arm9-registers-10s.txt) corrige la interpretación anterior: `A_020009E0` sí retornó. ARM9 se quedó después en la función de arranque `A_02000800`, con R1=`02175318`, R2=`021804E0` y LR=`0200088C`. Esos valores corresponden al borrado de BSS que sigue al autoload. R1 no cambió entre los segundos 1 y 10, aunque ARM7 siguió ejecutando funciones y la pantalla se presentó a unos 60 fotogramas por segundo. La causa exacta de la falta de avance aún no está demostrada.

En PSP el presupuesto de turno baja temporalmente de 20.000 a 512 ciclos traducidos. El diagnóstico registra ahora `cpu_tick`, cesiones entre fibras, ciclos restantes y estado de espera de ambos procesadores cada segundo. Esta prueba permite comprobar si ARM7 acapara la ejecución o si ARM9 está detenido por otro motivo. El presupuesto de PC queda intacto.

## Turnos cortos: ARM9 no reanuda

El [reporte con turnos de 512 ciclos](./psp3000-scheduler-512-arm9-starved.txt) muestra que ARM9 llamó a `cpu_tick` y cedió exactamente una vez, sin reanudarse en los 10 segundos. ARM7 llamó a `cpu_tick` 186 veces y trató de ceder 614 veces. `halt9=0`, por lo que la condición de espera de la DS no explica el bloqueo. Ambos procesadores quedaron activos a nivel del runtime, pero los intentos de cesión desde ARM7 no devolvieron el control a ARM9.

La siguiente prueba registra entrada y retorno de `SwitchToFiber`, así como los códigos de `sceKernelSignalSema` y `sceKernelWaitSema`. Esto comprobará si la simulación de fibras mediante hilos/semaforos está fallando o retornando sin bloquear.

## Causa encontrada: el hilo principal ya estaba iniciado

El [reporte de semáforos](./psp3000-fiber-main-not-marked-started.txt) registra 991 errores al intentar iniciar una fibra y ningún retorno de `SwitchToFiber`. La fibra ARM9 se construía alrededor del hilo principal ya activo, pero su campo `started` quedaba en cero. Al ceder ARM7 a ARM9, `SwitchToFiber` llamaba a `sceKernelStartThread` sobre ese hilo activo; la llamada fallaba y retornaba antes de señalar el semáforo de ARM9. Esto explica por qué ARM9 nunca reanudaba.

`ConvertThreadToFiber` marca ahora la fibra del hilo actual como iniciada. La siguiente prueba física comprobará que los dos procesadores avanzan y que los errores de inicio desaparecen. El arranque del juego todavía puede topar con funciones de overlays u otras funciones de hardware sin implementar.

## Ambos procesadores avanzan tras corregir la fibra

El [reporte de 10 segundos con la fibra corregida](./psp3000-fiber-fixed-arm9-progress-10s.txt) confirma `start=0`, `bad=0`, `sigerr=0` y `waiterr=0`. ARM9 llegó de 7 a 5.165 llamadas a funciones traducidas y ARM7 de 1 a 3.120. La huella visual pasó de `3CBE5647` a `893474B8` en ambas pantallas. Esto demuestra que el juego avanza por el arranque y que se presentan datos nuevos, aunque todavía no acredita imagen jugable.

Entre los segundos 7 y 10 ARM9 permaneció en la función traducida `A_0214D05C` con R1 avanzando de `068039A0` a `06813A20`. El llamador le pidió limpiar `0xA4000` bytes de VRAM desde `0x06800000`; por ello es una operación larga, no un bloqueo. La siguiente prueba amplía el límite a 40 segundos y toma muestras cada dos segundos para observar qué sucede cuando termine la limpieza.

## Limpieza de VRAM completada

El [reporte de 40 segundos](./psp3000-vram-clear-finished-40s.txt) muestra que el puntero R1 alcanzó `0689FE80` al segundo 30 y que ARM9 pasó a otras funciones antes del segundo 32: la limpieza de VRAM finalizó. El contador de ARM9 avanzó de 5.165 a 5.260 hasta el segundo 40, mientras ARM7 llegó a 26.795. La huella de las dos pantallas permaneció en `893474B8` después del primer cambio, así que todavía no se observa una imagen distinta del juego. El usuario vio una pantalla blanca y parpadeo de texto diagnóstico.

La función indicada por `Cpu.func` puede ser engañosa tras una interrupción: `entrega` restauraba los registros del procesador, pero retenía el nombre de la función del manejador de IRQ. El siguiente build conserva la función interrumpida y registra la función presente al entrar en `cpu_tick`, para identificar la rutina real después de la limpieza. Además, tras inicializar GU, escribe las mediciones solo al archivo; el texto de depuración ya no competirá con el renderizado de PSP. El nuevo límite es de 50 segundos.

## La espera posterior involucra IPC

El [reporte de 50 segundos](./psp3000-post-vram-ipc-loop-50s.txt) confirma que la función activa tras limpiar VRAM es la rutina Thumb `T_02151288`; su `tickfunc` coincide y los registros se mantienen similares desde el segundo 26. ARM9 ejecutó 5.336 llamadas y ARM7 38.118; las fibras no reportaron errores y la huella de ambas pantallas permaneció en `893474B8`. No se alcanzó una imagen jugable.

La inspección de la rutina muestra varias llamadas a `A_0214D6E8`, que envía palabras mediante IPC FIFO (`0x04000184`/`0x04000188`), y una espera sobre la palabra de estado `0x02180498`. Esto sugiere una respuesta de ARM7 pendiente, pero el reporte todavía no incluye la profundidad ni el contenido de las colas IPC. La siguiente prueba registra ambos extremos de la FIFO, banderas de interrupción, esa palabra de estado y registros de ambos procesadores; así podremos comprobar la hipótesis antes de alterar el protocolo.

## ARM7 recibe la IRQ de FIFO, pero no consume mensajes

El [reporte con colas IPC](./psp3000-ipc-arm7-queue-pending-50s.txt) muestra que hacia los 30 segundos ARM9 ha puesto seis palabras en la FIFO de ARM7. La primera es `8008C004`. ARM7 tiene `IE=00040099`, `IF=00040018` y `IPCFIFOCNT=8400`: el bit 18 (recepción FIFO) está pendiente y habilitado, pero la cola conserva las seis palabras hasta que la prueba termina a los 50 segundos. ARM9 sigue en `T_02151288`, espera `0x02180498=1` y no ha leído datos de la ROM. ARM7 sigue llamando a funciones traducidas, así que aún no sabemos si falla la entrega de su interrupción o el propio manejador. La próxima compilación medirá `IME`, `CPSR`, vector IRQ, entregas de IRQ y lecturas reales de la FIFO.

El [reporte de IRQ](./psp3000-ipc-irq-delivered-no-fifo-read-50s.txt) descarta que ARM7 tenga las interrupciones deshabilitadas: `IME=1`, `CPSR=1F`, vector `037F8534`, `g_sin_irq=0`; se entregaron 2.765 IRQ antes de la salida. No obstante, no hubo ninguna lectura de la FIFO y el bit 18 permaneció pendiente con las seis palabras. Los bits 3 y 4 de temporizador también permanecen pendientes; el manejador ARM7 atiende el bit habilitado menos significativo primero. La siguiente prueba cuenta qué bit tiene prioridad en cada entrega y registra el estado de los temporizadores para comprobar si éstos están dejando sin turno a la FIFO. Aún no se cambia la prioridad del hardware sin esa evidencia.

## Prioridad de IRQ: prueba de drenaje de pendientes

El [reporte de prioridades](./psp3000-irq-priority-fifo-starved-50s.txt) registra 2.723 entregas ARM7: 167 comienzan por temporizador, ninguna por FIFO y 2.556 por otras fuentes. VBlank se repone durante las actualizaciones del reloj/renderizado; el manejador atiende el bit habilitado menos significativo y el runtime regresaba a actualizar hardware tras una sola entrega. Esto puede impedir que alcance la FIFO aunque IME y CPSR permitan IRQ.

La siguiente prueba PSP atiende hasta 32 interrupciones pendientes consecutivas antes de volver a actualizar el hardware. Conserva el orden del manejador del juego y se detiene si no cambia la máscara pendiente, evitando un bucle sin progreso. No fuerza respuestas IPC ni modifica los datos enviados. La confirmación física será que `fifo7` aumente, la cola de seis palabras se consuma y ARM9 supere su espera. El comportamiento de PC queda igual. Las pruebas locales de controles, imagen y paginación pasan; estas no validan la entrega de IRQ en PSP.

## IPC desbloqueado en PSP física

El [reporte con drenaje de IRQ](./psp3000-irq-drain-ipc-fixed-50s.txt) confirma el resultado: ARM7 leyó 137 palabras FIFO, ARM9 recibió 39, ambas colas quedaron vacías y la bandera `0x02180498` pasó a 1. ARM9 abandonó `T_02151288`. No hubo errores de fibras. Todavía no hay imagen jugable ni lecturas de datos de tarjeta.

ARM9 avanzó a `A_0214D018`, una rutina que rellena palabras de memoria con R0 y termina al alcanzar R1 inicial + R2. El llamador indica una limpieza hasta `0x023E0000` (tamaño `0x205C88`, inicio `0x021DA378`); R1 alcanzó `0x022A2918` al segundo 50 y sigue avanzando. No es otra espera IPC. La prueba siguiente conserva el ajuste de IRQ y amplía el límite a 180 segundos para permitir que finalice esta limpieza y observar el siguiente paso. Las muestras permanecen cada 2 segundos.

## Arranque accede a datos de ROM

El [reporte de 180 segundos](./psp3000-ipc-fixed-rom-read-180s.txt) muestra limpiezas completadas, funciones nuevas y 167 KB de datos leídos de tarjeta. Al límite ARM9 sigue en `A_02000934`, con registros cambiantes; las fibras no presentan errores y las colas IPC están vacías. Las pantallas conservan la huella `893474B8`, por lo que aún no hay imagen jugable. La salida corresponde al vigilante de 180 segundos.

La siguiente prueba aumenta únicamente el presupuesto PSP entre ticks de 512 a 4096 para reducir la frecuencia de cambios de hilo y actualizaciones de hardware en bucles de memoria. IPC sigue acortando el presupuesto a 200 y el drenaje limitado de IRQ permanece activo. El límite sigue en 180 segundos. Esto es un ajuste de rendimiento por validar en hardware, no evidencia de que el arranque ya esté completo.

## El presupuesto 4096 no mejora el arranque

El [reporte de turnos 4096](./psp3000-turn4096-truncated-114s.txt) termina a los 114 segundos sin marca final de watchdog. No permite afirmar salida normal ni identificar la causa de interrupción del reporte. ARM9 tuvo intervalos de varios segundos sin aumentar ticks ni avanzar R1 mientras ARM7 siguió activo; no hay errores de semáforos. Aún no se habían leído datos de tarjeta, por lo que este ajuste no demostró mejora sobre 512.

Se restaura el presupuesto probado de 512 y se amplía el watchdog a 300 segundos, conservando el drenaje de IRQ que sí desbloqueó IPC. Se espera poder superar la descompresión observada al final de la prueba anterior de 180 segundos. Todavía no hay cargador de overlays ni evidencia de imagen jugable.

## Lectura de 609 KB y prueba con composición a 15 Hz

El [reporte de cinco minutos](./psp3000-turn512-rom609kb-truncated288s.txt) termina a los 288 segundos sin marca final de watchdog. Hasta ese momento las colas IPC permanecen vacías, no hay errores de fibras y ARM9 leyó 609 KB de tarjeta; hay funciones y registros cambiantes, pero las huellas visuales siguen en `893474B8`. No se acredita salida normal ni imagen jugable.

La siguiente compilación conserva 512 ciclos y 300 segundos, pero compone/presenta las pantallas aproximadamente cada cuatro fotogramas DS (15 Hz). Mantiene `gx_vblank`, actualización de hardware, IRQ, controles y las capturas solicitadas por el juego en su ruta habitual; una captura fuerza composición incluso fuera del intervalo. Esta prueba busca reducir coste de vídeo sin cambiar el reloj de interrupciones. El número de presentaciones ya no debe interpretarse como número de VBlank DS.

## Cambios de imagen y salida normal a 300 segundos

El [reporte con vídeo a 15 Hz](./psp3000-video15hz-new-image-300s.txt) sí incluye FIN PRUEBA EXEC a los 300 segundos, 765 KB leídos y huellas finales distintas: superior `8CA3AFFF`, inferior `02B837BE`. No hay errores de fibras. No se puede identificar la imagen a partir de huellas ni afirmar jugabilidad. ARM9 pasa mucho tiempo en `A_0212F3F8` con CPSR IRQ; la FIFO ARM9 acumula mensajes mientras se ejecuta esa rutina. Es necesario seguir observando antes de atribuirlo a un bloqueo.

La siguiente compilación cambia `sceCtrlReadBufferPositive` por `sceCtrlPeekBufferPositive`: el sondeo de controles de `ventana_mensajes` deja de esperar una muestra nueva del mando. Mantiene el mapeo, la consulta de botones, el reloj hardware, 512 ciclos, composición a 15 Hz y watchdog de 300 segundos. Se busca eliminar una espera del host en el bucle de actualización; su impacto debe medirse en la siguiente prueba física.

## Sondeo sin espera: siguiente diagnóstico visual y de muestras

El [reporte con PeekBuffer](./psp3000-input-peek-765kb-300s.txt) termina normalmente a 300 segundos y conserva 765 KB leídos, sin demostrar aceleración respecto de ReadBuffer. ARM9 permanece largos intervalos en `A_0212F3F8` (procesamiento de muestras de 16 bits) con CPSR IRQ `92`, mientras su cola de entrada alcanza 16 palabras. No se debe forzar la habilitación de IRQ dentro del manejador ni inventar una respuesta IPC.

La siguiente prueba registra las primeras doce entradas a esa rutina (llamador, LR, punteros, tamaño y CPSR). Además guarda `mkds-screens.ppm`, superior e inferior apiladas en una imagen PPM RGB de 256x384, cuando cambia la huella y han pasado al menos diez segundos desde la captura anterior. Sólo usa una fila temporal de 768 bytes y conserva el último par guardado. Esto permitirá identificar la imagen real y comprobar argumentos antes de modificar el procesamiento de muestras. El watchdog permanece en 300 segundos.

## Captura confirma logo Nintendo; próximas pruebas de 60 segundos

La [captura física](./psp3000-screens-300s.png) muestra el logo Nintendo arriba y el texto de derechos abajo. El [reporte de argumentos](./psp3000-mix-1024byte-entry-300s.txt) alcanza 765 KB leídos al segundo 28 y la primera entrada a `A_0212F3F8` entre los segundos 28 y 30. Las doce entradas registradas solicitan 0x400 bytes, alternando dos pares de buffers, con CPSR IRQ; no hay evidencia de tamaño exagerado. La lentitud dentro de esa ruta y la acumulación de FIFO siguen sin resolver.

Se reduce el watchdog de 300 a 60 segundos manteniendo muestras cada dos segundos. La ejecución ya alcanza el punto investigado dentro de ese tiempo; cinco minutos no aportan evidencia necesaria en cada iteración. La captura demuestra imagen de arranque, no menús ni carreras jugables.

## Prueba PSP: coalescer temporizadores atrasados

El procesamiento de muestras recibe bloques de 1024 bytes; no se ha demostrado tamaño inválido ni un bucle infinito. El runtime acumula hasta 16 desbordamientos pendientes por temporizador y los reproduce al limpiar IF; las trazas muestran colas de 14-16 eventos sostenidas durante los intervalos dominados por IRQ. Esto puede contribuir a la saturación, aunque aún no prueba que sea su única causa.

La siguiente compilación PSP elimina la reproducción de eventos históricos: si ocurrieron uno o más desbordamientos desde la actualización anterior, establece el bit IF correspondiente y avanza el contador observado; no crea cola adicional. Mantiene los bits de habilitación, el cálculo temporal, las IRQ y la ruta PC anterior. Conserva capturas y el watchdog de 60 segundos. Validar si disminuyen las entradas de IRQ y la acumulación FIFO, y si se supera la imagen Nintendo; no considerar la hipótesis confirmada hasta la prueba física.

## Temporizadores agrupados: sigue faltando equidad al salir de Halt

El [reporte sin cola de temporizadores](./psp3000-timer-coalesced-60s.txt) termina normalmente a los 60 segundos. `pend` queda en cero, pero ARM9 aún pierde turnos durante intervalos de varios segundos mientras ARM7 sigue avanzando. Se mantienen 765 KB leídos y el logo Nintendo; agrupar desbordamientos no resuelve por sí solo el problema.

En `ds_espera`, una IRQ pendiente permite que `espera_evento` retorne de inmediato sin cambiar de fibra. El bucle ARM7 puede repetir Halt, IRQ y trabajo principal durante muchos eventos antes del siguiente tick. La siguiente prueba añade una cesión PSP al procesador par, si puede ejecutar, después de atender la IRQ de Halt o una iteración de IntrWait. Mantiene los límites de IRQ, no fuerza IRQ con CPSR deshabilitado y no modifica las respuestas IPC. Validar con contadores de switches y avance ARM9 en hardware; el objetivo es reducir los intervalos sin turno, no afirmar aún que se supera Nintendo.

## Halt cede al par: FIFO vacía; medir llamadas completas

El [reporte con cesión tras Halt](./psp3000-halt-yield-60s.txt) termina normalmente a los 60 segundos. Al final ambas colas IPC están vacías, pero siguen 765 KB leídos y ARM9 continúa en la ruta de muestras. No se ha demostrado que supere Nintendo ni que la rutina sea un bucle infinito.

La siguiente compilación mide llamadas y retornos completos de `A_0212F3F8`, duración de la última llamada y máxima (incluyen tiempo cedido a otras fibras), además del tiempo acumulado y máximo de composición de vídeo. Si las llamadas retornan pero se repiten, el problema difiere de una única llamada bloqueada. Estos valores se registran cada dos segundos, sin aumentar el watchdog de 60 segundos.

## Perfil identifica composición casi continua

El [reporte de perfil](./psp3000-profile-video59512ms-60s.txt) confirma 15 llamadas MIX y 15 retornos al terminar. Las duraciones (incluyen cesiones) llegan a 1,62 segundos. El acumulado de composición alcanza 59.512 ms en la prueba de 60 segundos, con un máximo de 1.431 ms. Esto apunta al vídeo como coste dominante en esta ejecución, no a una única llamada MIX infinita.

El limitador anterior tomaba como referencia el frame anterior a componer. Si la composición consumía más de cuatro frames reales, la siguiente actualización volvía a componer enseguida y no dejaba el intervalo libre esperado. La siguiente prueba fija la próxima composición a medio segundo DESPUÉS de terminar la actual (máximo dos composiciones ordinarias por segundo). Mantiene capturas solicitadas por el juego, gx_vblank, reloj e IRQ; una captura forzada puede saltarse la pausa. Se mantiene el perfil para medir si baja videoMs y avanza la ROM. Es una restricción diagnóstica y no el objetivo de FPS del port.
