# Resolve-WebM-Exporter
Script en Python que exporta desde DaVinci Resolve a WebM con canal alfa, y también a otros códecs, usando FFmpeg.

Me dí cuenta de que no había ningún plugin gratuito que hiciera esto, así que terminé por hacer el mio propio.

## Disposición de la interfaz

![Interfaz del script](interfaze_sc.png)

## Características

- WebM VP9 o VP8 con transparencia, y audio Opus.
- Otros formatos, con o sin alfa.
- Tamaño estimado en tiempo real, que se ajusta con cada exportación.
- Comprobación del resultado: avisa si todos los píxeles son opacos.
- Interfaz en español o inglés.

| Códec | Contenedor | Alfa | CRF por defecto |
|---|---|---|---|
| VP9 | WebM | Sí | 24 |
| VP8 | WebM | Sí | 10 |
| ProRes 4444 | MOV | Sí | No aplica |
| QuickTime Animation | MOV | Sí | No aplica |
| VP9 | WebM | No | 31 |
| VP8 | WebM | No | 10 |
| AV1 (SVT) | WebM | No | 32 |
| AV1 (libaom) | WebM | No | 30 |
| H.264 | MP4 | No | 20 |
| H.265 | MP4 | No | 24 |
| ProRes 422 HQ | MOV | No | No aplica |

El desplegable solo muestra los códecs que incluya tu FFmpeg.

## Requisitos

- DaVinci Resolve.
- Python 3 con Tkinter.
- FFmpeg y ffprobe, en el `PATH`.

Probado en Windows. En macOS y Linux no se ha probado dentro de Resolve.

## Instalación

1. Instala Python 3 y FFmpeg.
   - Windows: `winget install Gyan.FFmpeg`
   - macOS (Homebrew): `brew install ffmpeg python-tk`
   - Linux (Debian/Ubuntu): `sudo apt install ffmpeg python3-tk`
2. Copia `Exportar_WebM_Alpha.py` en la carpeta de scripts de Resolve:
   - Windows: `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility`
   - macOS: `~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility`
   - Linux: `~/.local/share/DaVinciResolve/Fusion/Scripts/Utility`
3. Reinicia Resolve.

## Uso

1. Abre tu línea de tiempo.
2. Ve a **Espacio de trabajo → Scripts → Exportar_WebM_Alpha**.
3. Elige el archivo de salida, el códec y la calidad (CRF: cuanto menor, más calidad y más peso).
4. Para exportar solo un tramo, desmarca **Toda la línea de tiempo** y pon marcas In y Out.
5. Pulsa **Exportar**.

Para conservar la transparencia, las zonas vacías de la línea de tiempo no deben tener ningún fondo.

## Cómo funciona

1. Resolve renderiza un archivo intermedio en ProRes 4444 o CineForm RGB de 16 bits.
2. FFmpeg lo convierte al códec elegido.
3. El intermedio se borra.

El intermedio se crea junto al archivo de salida y puede ocupar varios GB, así que deja espacio libre.

## Tamaño estimado

```
Bitrate de vídeo (kbps) = Ancho × Alto × FPS × BPP / 1000
Tamaño (bytes) = (Bitrate de vídeo + Bitrate de audio) × 1000 × Segundos / 8
```

El BPP (bits por píxel) es un valor orientativo para cada códec y CRF. Como depende mucho del contenido, la primera estimación puede desviarse bastante. Después de cada exportación, el script corrige el factor de ese códec.

## Solución de problemas

- **No aparece en el menú:** revisa la carpeta de instalación y que Python 3 esté instalado.
- **No encuentra FFmpeg:** comprueba que `ffmpeg -version` funciona en una terminal y reinicia Resolve.
- **El vídeo sale opaco:** quita cualquier fondo, sólido o clip bajo las zonas transparentes.
- **El reproductor muestra fondo negro:** algunos reproductores ignoran el alfa. Pruébalo en Chrome, Firefox u OBS.
- **Idioma incorrecto:** cámbialo en el selector **Idioma**.

La preferencia de idioma y la calibración del tamaño se guardan en `.webm_alpha_export.json`, en tu carpeta de usuario.
