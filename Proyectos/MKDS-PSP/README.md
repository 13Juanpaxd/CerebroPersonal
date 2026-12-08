# Mario Kart DS a PSP-3000: fuentes actuales

Copia portable preparada el **7 de diciembre de 2026** desde el proyecto de trabajo.

- [Continuar en otra PC: requisitos, regeneracion, pruebas y compilacion](CONTINUAR-EN-OTRA-PC.md).
- [Estado del port y siguientes pasos](docs/ESTADO.md).
- [Historial conservado](docs/HISTORIAL.md).
- [Manifiesto de fuentes y revisiones](SOURCE-MANIFEST.json).
- [README anterior, conservado como referencia historica](docs/README-original.md).

Incluye el runtime modificado, plataforma PSP, traductor y pruebas. No incluye ROM,
recursos extraidos, C generado desde el juego, EBOOT, PRX ni el toolchain instalado.
El C generado se reconstruye desde la ROM propia y se compara con 85 huellas.

**No es todavia un juego jugable.** El cargador fragmentado del overlay 1 es el
ultimo cambio preparado y aun requiere resultado de la prueba fisica en PSP.

[Validacion de esta transferencia y compilacion limpia](VALIDACION-TRANSFERENCIA.md).
