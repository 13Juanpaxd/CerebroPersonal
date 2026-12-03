# GBA a PSP

Herramienta de Windows para crear un `EBOOT.PBP` de PSP con una copia local de
un juego GBA. El resultado se instala como una carpeta completa en
`PSP/GAME/<JUEGO>/`; no hace falta instalar gpSP por separado.

Para compartir una version lista para usuarios finales, consulta la carpeta
`../GBATOPSPV1/`, que incluye la interfaz para Windows, los recursos necesarios
y el convertidor de MP3 integrado.

## Uso rapido

1. Sigue una vez la preparacion de [GUIA.md](GUIA.md) para compilar el ELF de PSP y la interfaz.
2. Abre [Abrir GBA a PSP.cmd](Abrir%20GBA%20a%20PSP.cmd) con doble clic.
3. Elige la ROM `.gba`, un BIOS GBA propio de 16 KiB y un titulo. Imagenes, PMF y audio son opcionales.
4. Pulsa **Crear EBOOT.PBP** y copia la carpeta creada a `PSP/GAME/` de una PSP con soporte para homebrew.

## Paquete compacto

La ROM, BIOS y recursos se guardan una sola vez junto a `EBOOT.PBP`. Por eso
se debe copiar la carpeta completa generada, no solo el EBOOT. El primer
arranque no extrae archivos: inicia directamente el juego.

El guardado propio del juego se escribe en `GBA/SAV/game.sav`. Si tienes un
paquete antiguo con `GBA/ROM/game.sav`, copia ese archivo a `GBA/SAV/game.sav`
antes de iniciar.

## Audio del menu

El XMB de PSP solo acepta un perfil estricto para `SND0.AT3`:

- ATRAC3 LP4 (`0x0270`), joint stereo, 44.1 kHz y 66 kbps.
- Tramas de 192 bytes y bloques RIFF `fmt`, `fact`, `smpl` y `data`.
- Maximo 55 segundos y 500000 bytes.

La aplicacion valida esas propiedades y rechaza archivos que el XMB podria
mostrar en silencio. Al seleccionar un MP3, lo convierte automaticamente al
perfil correcto y conserva los primeros 55 segundos. Tambien acepta un AT3 ya
preparado. La conversion usa [`pspbuild`](https://github.com/ItsNoHax/pspbuild):

```powershell
pspbuild audio snd0 "C:\musica\tema.mp3" --output "C:\musica\SND0.AT3"
```

## Controles y guardados

- Los juegos nuevos abren en 16:9. Puedes volver a 4:3 desde Ajustes.
- `SELECT + START` abre Ajustes, Estados y Controles. Usa `L` y `R` para cambiar de pestana.
- `SELECT + L` guarda el save state de la ranura actual.
- `SELECT + R` carga el save state de la ranura actual.
- Los estados se guardan como `GBA/SAV/state_0.svs` a `state_9.svs`.
- La Cruceta y el Analogico se pueden activar por separado; ambos vienen activos.

Cada paquete convierte la imagen `CREDITOS gpSP KAI  PSPDev.png` a una textura
PSP y la muestra completa durante la carga de la ROM. La imagen es de
**480 x 272 px**, la resolucion de pantalla de PSP.

## Contenido que no se distribuye

El repositorio no contiene BIOS, ROMs, compilados, PSPDev ni la copia de gpSP.
Selecciona el BIOS desde una carpeta externa al proyecto.

## Referencias

- [gpSP Kai](https://github.com/PSP-Archive/unofficial-gpSP-kai)
- [PSPDev](https://pspdev.github.io/installation/windows.html)
- [pspbuild audio](https://github.com/ItsNoHax/pspbuild/blob/main/docs/AUDIO.md)
