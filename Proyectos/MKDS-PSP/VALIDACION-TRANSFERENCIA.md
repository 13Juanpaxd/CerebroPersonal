# Validacion de la copia portable

Fecha: 7 de diciembre de 2026. Comprobaciones realizadas en esta PC, en una
carpeta temporal separada del proyecto original y del repositorio del cerebro.
Esto no sustituye probar la instalacion de herramientas en la PC de destino.

| Comprobacion | Resultado |
| --- | --- |
| Fuentes copiadas frente a SHA-256 originales | Coinciden, salvo los dos cambios de ruta ROM documentados en build.py. README original conservado. |
| Regeneracion desde ROM EUR propia | 85 de 85 archivos coinciden exactamente con el generado del proyecto actual. |
| Controles y presentacion | Pruebas aprobadas. |
| ROM paginada | 1000 lecturas aleatorias de 70 KB, limites, EOF y eviction aprobados. |
| Audio C nativo | 6000 casos diferenciales aprobados. |
| Puente nativo | 2000 casos de CPU/pila RAM-DTCM y rechazos sin mutacion aprobados. |
| Cache overlay | Aciertos, referencias anidadas, no descarga activa, firmas e indices invalidos aprobados con kernel simulado. |
| Sintaxis de scripts Python | Aprobada. |
| Exclusiones Git | Comprobadas para ROM, extraido, generado, ejecutables, EBOOT y referencias locales. |
| Compilacion limpia PSP | APROBADA: regeneracion, 80 unidades, runtime, modulos, 54 fragmentos y EBOOT final; salida 0. |

Entorno utilizado: Windows, Python 3.12.10, PSP GCC 15.2.0, GNU Make 4.4.1,
GCC host 16.2.0 y la instalacion PSPDev/MSYS2 existente. No se reinstalo ni se
incluyo el toolchain en el cerebro. No se copio ningun resultado a la PSP.

Los informes de pruebas anteriores en hardware no se incluyen como archivos
fisicos; sus conclusiones estan documentadas en [el estado](docs/ESTADO.md).
El cargador fragmentado sigue pendiente de confirmacion fisica, aunque compile.

## Resultado final de compilacion

EBOOT local: 33002424 bytes. SHA-256:

```text
BFB244087EA41A99E3B709896852FF7BDF578A2F415BDB63FFEAD456B233AA8F
```

ARM7 PRX: 4.256.790 bytes. Overlay 1: 54 fragmentos. Los artefactos y la ROM
permanecen en la carpeta temporal de comprobacion, fuera del cerebro.
No se instalaron ni probaron fisicamente estos nuevos binarios.
