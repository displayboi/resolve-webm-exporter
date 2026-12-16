# Resolve-WebM-Exporter
A Python script that exports from DaVinci Resolve to WebM with an alpha channel, as well as to other codecs, using FFmpeg.

I realized there was no free plugin that did this, so I ended up making my own.

## Interface layout

![Script interface](interfaze_sc.png)

## Features

- VP9 or VP8 WebM with transparency, and Opus audio.
- Other formats, with or without alpha.
- Real-time size estimate that adjusts with each export.
- Output check: warns you if every pixel is opaque.
- Configurable keyframe interval.
- Interface in Spanish, English or Russian.

| Codec | Container | Alpha | Default CRF |
|---|---|---|---|
| VP9 | WebM | Yes | 24 |
| VP8 | WebM | Yes | 10 |
| ProRes 4444 | MOV | Yes | N/A |
| QuickTime Animation | MOV | Yes | N/A |
| VP9 | WebM | No | 31 |
| VP8 | WebM | No | 10 |
| AV1 (SVT) | WebM | No | 32 |
| AV1 (libaom) | WebM | No | 30 |
| H.264 | MP4 | No | 20 |
| H.265 | MP4 | No | 24 |
| ProRes 422 HQ | MOV | No | N/A |

The dropdown only shows the codecs included in your FFmpeg build.

## Requirements

- DaVinci Resolve.
- Python 3 with Tkinter.
- FFmpeg and ffprobe, available on your `PATH`.

Tested on Windows. It has not been tested inside Resolve on macOS or Linux.

## Installation

1. Install Python 3 and FFmpeg.
   - Windows: `winget install Gyan.FFmpeg`
   - macOS (Homebrew): `brew install ffmpeg python-tk`
   - Linux (Debian/Ubuntu): `sudo apt install ffmpeg python3-tk`
2. Copy `Resolve-WebM-Exporter.py` into the Resolve scripts folder:
   - Windows: `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility`
   - macOS: `~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility`
   - Linux: `~/.local/share/DaVinciResolve/Fusion/Scripts/Utility`
3. Restart Resolve.

## Usage

1. Open your timeline.
2. Go to **Workspace → Scripts → Exportar_WebM_Alpha**.
3. Choose the output file, the codec and the quality (CRF: the lower the value, the higher the quality and the larger the file), using the number box or the slider. The range adapts to the selected codec.
4. Optionally, set the keyframe interval in frames (0 keeps the codec's default). It does not apply to ProRes or QuickTime Animation.
5. To export only a section, uncheck **Entire timeline** and set In and Out marks.
6. Click **Export**.

To keep transparency, the empty areas of the timeline must not have any background.

## How it works

1. Resolve renders an intermediate file in ProRes 4444 or CineForm RGB 16-bit.
2. FFmpeg converts it to the selected codec.
3. The intermediate file is deleted.

The intermediate file is created next to the output file and can take up several GB, so make sure you have enough free space.

## Estimated size

$$Video bitrate (kbps) = \frac{Width × Height × FPS × BPP}{1000}$$
$$Size (bytes) = \frac{(Video bitrate + Audio bitrate) × 1000 × Seconds}{8}$$

BPP (bits per pixel) is an approximate value for each codec and CRF. Since it depends heavily on the content, the first estimate can be quite far off. After each export, the script corrects the factor for that codec.

## Troubleshooting

- **The script doesn't appear in the menu:** check the installation folder and make sure Python 3 is installed.
- **FFmpeg is not found:** check that `ffmpeg -version` works in a terminal, then restart Resolve.
- **The video comes out opaque:** remove any background, solid or clip underneath the transparent areas.
- **The player shows a black background:** some players ignore alpha. Try it in Chrome, Firefox or OBS.
- **Wrong language:** change it in the **Language** selector.

The language preference and size calibration are saved in `.webm_alpha_export.json`, in your user folder.
