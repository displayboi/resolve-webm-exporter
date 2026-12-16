#!/usr/bin/env python3
"""Exportar desde DaVinci Resolve con FFmpeg (WebM con alfa y otros códecs).

Instalar en la carpeta Fusion/Scripts/Utility y ejecutar desde
Espacio de trabajo > Scripts. Requiere FFmpeg.
"""
import json
import locale
import os
import re
import shutil
import subprocess
import tempfile
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CONFIG = os.path.join(os.path.expanduser("~"), ".webm_alpha_export.json")

VP9 = ["-b:v", "0", "-deadline", "good", "-cpu-used", "2", "-row-mt", "1"]
VP8 = ["-b:v", "20M", "-deadline", "good", "-cpu-used", "2", "-auto-alt-ref", "0"]
OPUS = ["-c:a", "libopus", "-b:a", "160k", "-ac", "2"]
AAC = ["-c:a", "aac", "-b:a", "192k", "-ac", "2"]
PCM = ["-c:a", "pcm_s16le"]

# (nombre, extensión, alfa, codificador, formato de píxel, CRF, opciones, audio)
CODECS = [
    ("VP9", "webm", True, "libvpx-vp9", "yuva420p", 24, VP9 + ["-auto-alt-ref", "0"], OPUS),
    ("VP8", "webm", True, "libvpx", "yuva420p", 10, VP8, OPUS),
    ("ProRes 4444", "mov", True, "prores_ks", "yuva444p10le", None, ["-profile:v", "4444"], PCM),
    ("QuickTime Animation", "mov", True, "qtrle", "argb", None, [], PCM),
    ("VP9", "webm", False, "libvpx-vp9", "yuv420p", 31, VP9, OPUS),
    ("VP8", "webm", False, "libvpx", "yuv420p", 10, VP8, OPUS),
    ("AV1 (SVT)", "webm", False, "libsvtav1", "yuv420p", 32, ["-preset", "7"], OPUS),
    ("AV1 (libaom)", "webm", False, "libaom-av1", "yuv420p", 30,
     ["-b:v", "0", "-cpu-used", "5", "-row-mt", "1"], OPUS),
    ("H.264", "mp4", False, "libx264", "yuv420p", 20, ["-preset", "medium"], AAC),
    ("H.265", "mp4", False, "libx265", "yuv420p", 24, ["-preset", "medium", "-tag:v", "hvc1"], AAC),
    ("ProRes 422 HQ", "mov", False, "prores_ks", "yuv422p10le", None, ["-profile:v", "3"], PCM),
]

# Rango de CRF permitido por cada codificador (el resto: 0-63)
CRF_RANGE = {"libvpx": (4, 63), "libx264": (0, 51), "libx265": (0, 51)}

TEXT = {
    "es": {
        "title": "Exportar con FFmpeg", "output": "Archivo de salida", "browse": "Elegir…",
        "codec": "Códec", "alpha": "con alfa", "noalpha": "sin alfa",
        "crf": "CRF (menor = más calidad)", "audio": "Incluir audio",
        "keyframe": "Intervalo de fotogramas clave (0 = auto)",
        "whole": "Toda la línea de tiempo (si no, marcas In/Out)",
        "language": "Idioma", "export": "Exportar",
        "ready": "Listo", "rendering": "Renderizando en Resolve…",
        "encoding": "Codificando…", "checking": "Verificando transparencia…",
        "done": "Terminado", "error": "Error",
        "estimated": "Tamaño estimado: ≈ %s",
        "overwrite": "El archivo ya existe. ¿Reemplazarlo?",
        "ok": "Exportado:\n%s\n%s",
        "opaque": "Exportado, pero todos los píxeles son opacos.\n"
                  "Comprueba que la línea de tiempo no tenga un fondo.\n%s",
        "no_timeline": "Abre un proyecto y una línea de tiempo.",
        "no_tool": "No encuentro %s. Instala FFmpeg y añádelo al PATH.",
        "no_codecs": "Tu FFmpeg no incluye ningún códec compatible.",
        "no_master": "No hay ProRes 4444 ni CineForm RGB 16 bits.\nDisponibles: %s",
        "settings": "Resolve rechazó los ajustes de render.",
        "start": "No se pudo iniciar el render.", "failed": "El render no terminó: %s",
        "no_file": "Resolve no generó el archivo intermedio.",
        "no_alpha": "El intermedio no tiene canal alfa (%s).",
        "marks": "Pon marcas In y Out en la línea de tiempo.",
    },
    "en": {
        "title": "Export with FFmpeg", "output": "Output file", "browse": "Browse…",
        "codec": "Codec", "alpha": "with alpha", "noalpha": "no alpha",
        "crf": "CRF (lower = better quality)", "audio": "Include audio",
        "keyframe": "Keyframe interval (frames, 0 = auto)",
        "whole": "Entire timeline (otherwise In/Out marks)",
        "language": "Language", "export": "Export",
        "ready": "Ready", "rendering": "Rendering in Resolve…",
        "encoding": "Encoding…", "checking": "Checking transparency…",
        "done": "Done", "error": "Error",
        "estimated": "Estimated size: ≈ %s",
        "overwrite": "The file already exists. Replace it?",
        "ok": "Exported:\n%s\n%s",
        "opaque": "Exported, but every pixel is opaque.\n"
                  "Check that the timeline has no background.\n%s",
        "no_timeline": "Open a project and a timeline.",
        "no_tool": "%s not found. Install FFmpeg and add it to PATH.",
        "no_codecs": "Your FFmpeg has no supported codec.",
        "no_master": "Neither ProRes 4444 nor CineForm RGB 16-bit is available.\nAvailable: %s",
        "settings": "Resolve rejected the render settings.",
        "start": "Could not start the render.", "failed": "Render did not finish: %s",
        "no_file": "Resolve did not create the intermediate file.",
        "no_alpha": "The intermediate has no alpha channel (%s).",
        "marks": "Set In and Out marks on the timeline.",
    },
    "ru": {
        "title": "Экспорт через FFmpeg", "output": "Выходной файл", "browse": "Обзор…",
        "codec": "Кодек", "alpha": "с альфой", "noalpha": "без альфы",
        "crf": "CRF (меньше = выше качество)", "audio": "Включить аудио",
        "keyframe": "Интервал ключевых кадров (0 = авто)",
        "whole": "Вся таймлиния (иначе метки In/Out)",
        "language": "Язык", "export": "Экспорт",
        "ready": "Готово", "rendering": "Рендеринг в Resolve…",
        "encoding": "Кодирование…", "checking": "Проверка прозрачности…",
        "done": "Завершено", "error": "Ошибка",
        "estimated": "Расчётный размер: ≈ %s",
        "overwrite": "Файл уже существует. Заменить его?",
        "ok": "Экспортировано:\n%s\n%s",
        "opaque": "Экспортировано, но все пиксели непрозрачны.\n"
                  "Проверьте, что на таймлинии нет фона.\n%s",
        "no_timeline": "Откройте проект и таймлинию.",
        "no_tool": "%s не найден. Установите FFmpeg и добавьте его в PATH.",
        "no_codecs": "В вашем FFmpeg нет поддерживаемых кодеков.",
        "no_master": "Недоступны ни ProRes 4444, ни CineForm RGB 16 бит.\nДоступно: %s",
        "settings": "Resolve отклонил параметры рендера.",
        "start": "Не удалось запустить рендер.", "failed": "Рендер не завершён: %s",
        "no_file": "Resolve не создал промежуточный файл.",
        "no_alpha": "В промежуточном файле нет альфа-канала (%s).",
        "marks": "Поставьте метки In и Out на таймлинии.",
    },
}
lang = "en"


def t(key):
    return TEXT[lang][key]


def resolve_language():
    """Idioma de Resolve según sus preferencias. La API no lo expone y el
    formato no está documentado, así que si no se reconoce se usa el del sistema."""
    home = os.path.expanduser("~")
    folders = [
        os.path.join(os.environ.get("APPDATA", ""), "Blackmagic Design",
                     "DaVinci Resolve", "Preferences"),
        os.path.join(home, "Library/Preferences/Blackmagic Design/DaVinci Resolve"),
        os.path.join(home, ".local/share/DaVinciResolve/configs"),
    ]
    pattern = re.compile(
        r"(?im)^\s*<?([\w.]*language[\w.]*)(?:\s*=\s*|>)\s*\"?([\w-]+)")
    for folder in folders:
        for name in ("config.user.xml", "config.dat"):
            try:
                with open(os.path.join(folder, name), encoding="utf-8", errors="ignore") as f:
                    data = f.read()
            except OSError:
                continue
            for key, value in pattern.findall(data):
                if re.search("subtitle|transcri|audio|metadata|keyboard", key, re.I):
                    continue
                value = value.lower().replace("-", "_")
                if value.split("_")[0] in ("es", "spanish", "español", "espanol"):
                    return "es"
                if value.split("_")[0] in ("ru", "russian", "русский"):
                    return "ru"
                if value.split("_")[0] in ("en", "english", "fr", "french", "de", "german",
                                           "it", "italian", "pt", "portuguese", "ja",
                                           "japanese", "zh", "chinese", "ko", "korean",
                                           "ru", "russian"):
                    return "en"
    system = (locale.getlocale()[0] or "").lower()
    if system.startswith(("es", "spanish")):
        return "es"
    return "ru" if system.startswith(("ru", "russian")) else "en"


def find_tool(name):
    exe = name + (".exe" if os.name == "nt" else "")
    found = shutil.which(name)
    if found:
        return found
    for folder in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin",
                   r"C:\ffmpeg\bin", r"C:\Program Files\ffmpeg\bin"):
        path = os.path.join(folder, exe)
        if os.path.isfile(path):
            return path
    raise RuntimeError(t("no_tool") % name)


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True,
                            errors="replace", creationflags=NO_WINDOW)
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-1500:])
    return result.stdout


def available_codecs():
    listing = run([find_tool("ffmpeg"), "-hide_banner", "-encoders"])
    names = {line.split()[1] for line in listing.splitlines() if len(line.split()) > 1}
    found = [c for c in CODECS if c[3] in names]
    if not found:
        raise RuntimeError(t("no_codecs"))
    return found


def probe(path, entries):
    return run([find_tool("ffprobe"), "-v", "error", "-select_streams", "v:0",
                "-show_entries", entries, "-of", "default=nw=1:nk=1", path]).strip()


def select_master_codec(project):
    """Códec QuickTime con alfa para el intermedio."""
    formats = project.GetRenderFormats() or {}
    candidates = ["mov"] + [f for f, ext in formats.items() if ext.lower() == "mov"]
    seen = {}
    for mov in candidates:
        codecs = project.GetRenderCodecs(mov) or {}
        seen.update(codecs)
        for wanted in ("prores4444", "cineformrgb16"):
            for description, codec in sorted(codecs.items()):
                name = (description + "|" + codec).lower().replace(" ", "")
                if wanted in name and project.SetCurrentRenderFormatAndCodec(mov, codec):
                    return description
    raise RuntimeError(t("no_master") % ", ".join(seen))


def render_master(project, folder, alpha, audio, frames, status):
    """frames = None (toda la línea de tiempo) o (primero, último)."""
    previous = project.GetCurrentRenderFormatAndCodec()
    job = None
    try:
        select_master_codec(project)
        project.SetCurrentRenderMode(1)
        settings = {"TargetDir": folder, "CustomName": "master",
                    "ExportVideo": True, "ExportAudio": audio,
                    "ExportAlpha": alpha, "SelectAllFrames": frames is None}
        if frames:
            settings.update(MarkIn=frames[0], MarkOut=frames[1])
        if not project.SetRenderSettings(settings):
            raise RuntimeError(t("settings"))
        if alpha and not project.SetRenderSettings({"AlphaMode": 1}):
            raise RuntimeError(t("settings"))
        job = project.AddRenderJob()
        if not job or not project.StartRendering(job):
            raise RuntimeError(t("start"))
        while project.IsRenderingInProgress():
            info = project.GetRenderJobStatus(job)
            status(t("rendering"), info.get("CompletionPercentage", 0))
            time.sleep(0.2)
        info = project.GetRenderJobStatus(job)
        if info.get("JobStatus") != "Complete":
            raise RuntimeError(t("failed") % info)
    finally:
        if job:
            project.DeleteRenderJob(job)
        project.SetRenderSettings({"SelectAllFrames": True})
        if previous:
            project.SetCurrentRenderFormatAndCodec(previous["format"], previous["codec"])
    files = [f for f in os.listdir(folder) if f.lower().endswith(".mov")]
    if not files:
        raise RuntimeError(t("no_file"))
    return os.path.join(folder, files[0])


def encode(source, target, codec, crf, audio, status, gop=0):
    _, ext, alpha, encoder, pix_fmt, default_crf, options, audio_options = codec
    if alpha:
        found = probe(source, "stream=pix_fmt")
        if not found.startswith(("yuva", "gbrap", "rgba", "bgra", "argb", "abgr", "ya")):
            raise RuntimeError(t("no_alpha") % found)
    duration = float(probe(source, "format=duration") or 0)
    even = "crop=trunc(iw/2)*2:trunc(ih/2)*2"
    if pix_fmt == "argb":
        filters, color = "format=argb", []
    else:
        filters = "scale=out_color_matrix=bt709:out_range=tv,format=%s,%s" % (pix_fmt, even)
        color = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    cmd = [find_tool("ffmpeg"), "-y", "-v", "error", "-progress", "pipe:1", "-i", source,
           "-map", "0:v:0", "-vf", filters, "-c:v", encoder, "-pix_fmt", pix_fmt]
    cmd += options + color
    if default_crf is not None:
        cmd += ["-crf", str(crf)]
        if gop > 0:  # los códecs sin CRF (ProRes, Animation) son intra-frame
            cmd += ["-g", str(gop)]
    if alpha and ext == "webm":
        cmd += ["-metadata:s:v:0", "alpha_mode=1"]
    if audio:
        cmd += ["-map", "0:a:0?"] + audio_options
    cmd.append(target)
    with tempfile.TemporaryFile(mode="w+", errors="replace") as log:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=log,
                                   text=True, creationflags=NO_WINDOW)
        for line in process.stdout:
            key, _, value = line.strip().partition("=")
            if key == "out_time_us" and value.isdigit() and duration:
                status(t("encoding"), min(100, int(value) / duration / 10000))
        if process.wait() != 0:
            log.seek(0)
            raise RuntimeError(log.read()[-1500:])


def is_transparent(path, codec):
    decoder = {"libvpx-vp9": ["-c:v", "libvpx-vp9"],
               "libvpx": ["-c:v", "libvpx"]}.get(codec[3], [])
    out = run([find_tool("ffmpeg"), "-v", "error"] + decoder + ["-i", path, "-vf",
               "format=rgba,alphaextract,signalstats,"
               "metadata=print:key=lavfi.signalstats.YMIN:file=-",
               "-an", "-f", "null", "-"])
    return any(float(l.split("=")[1]) < 255 for l in out.splitlines() if "YMIN=" in l)


def timeline_range(timeline, whole):
    start = int(timeline.GetStartFrame())
    if whole:
        return start, int(timeline.GetEndFrame()) - 1
    marks = (timeline.GetMarkInOut() or {}).get("video", {})
    if "in" not in marks or "out" not in marks:
        raise RuntimeError(t("marks"))
    first, last = int(marks["in"]), int(marks["out"])
    if first < start:  # marcas relativas al inicio
        first, last = first + start, last + start
    return first, last


def export(project, target, codec, crf, audio, frames, status, gop=0):
    folder = tempfile.mkdtemp(prefix="export_tmp_", dir=os.path.dirname(target))
    try:
        master = render_master(project, folder, codec[2], audio, frames, status)
        # Se codifica en la carpeta temporal: un fallo no estropea un archivo previo
        result = os.path.join(folder, "result." + codec[1])
        encode(master, result, codec, crf, audio, status, gop)
        transparent = None
        if codec[2]:
            status(t("checking"), 100)
            transparent = is_transparent(result, codec)
        os.replace(result, target)
        return transparent
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# Bits por píxel orientativos: (codificador, alfa) -> (CRF de referencia, BPP,
# puntos de CRF que reducen el tamaño a la mitad). Sin CRF, el BPP es fijo.
BPP = {
    ("libvpx-vp9", True): (31, 0.075, 10), ("libvpx-vp9", False): (31, 0.06, 10),
    ("libvpx", True): (10, 0.18, 12), ("libvpx", False): (10, 0.15, 12),
    ("libsvtav1", False): (32, 0.04, 10), ("libaom-av1", False): (30, 0.045, 10),
    ("libx264", False): (20, 0.10, 6), ("libx265", False): (24, 0.05, 6),
    ("prores_ks", True): (None, 5.3, None), ("prores_ks", False): (None, 3.54, None),
    ("qtrle", True): (None, 8.0, None),
}
AUDIO_KBPS = {"libopus": 160, "aac": 192, "pcm_s16le": 1536}


def estimate_size(codec, crf, width, height, fps, seconds, audio):
    """Bitrate (kbps) = ancho x alto x FPS x BPP / 1000."""
    reference, bpp, half = BPP[(codec[3], codec[2])]
    if reference is not None:
        bpp *= 2 ** ((reference - crf) / half)
    video = width * height * fps * bpp / 1000
    sound = AUDIO_KBPS[codec[7][1]] if audio else 0
    return video * 1000 * seconds / 8, sound * 1000 * seconds / 8


def timeline_info(timeline, whole):
    """(ancho, alto, fps, segundos) de lo que se va a exportar."""
    first, last = timeline_range(timeline, whole)
    fps = float(str(timeline.GetSetting("timelineFrameRate")).split()[0])
    return (int(timeline.GetSetting("timelineResolutionWidth")),
            int(timeline.GetSetting("timelineResolutionHeight")),
            fps, (last - first + 1) / fps)


def human(size):
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return "%.1f %s" % (size, unit)
        size /= 1024
    return "%.2f GB" % size


def save_config(config):
    try:
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump(config, f)
    except OSError:
        pass


def load_config():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main():
    global lang
    host = globals().get("resolve") or globals()["app"].GetResolve()
    project = host.GetProjectManager().GetCurrentProject()
    timeline = project.GetCurrentTimeline() if project else None
    config = load_config()
    choice = config.get("language", "auto")
    factors = config.setdefault("factors", {})  # calibración por códec
    lang = choice if choice in TEXT else resolve_language()

    root = tk.Tk()
    root.resizable(False, False)
    try:
        if not timeline:
            raise RuntimeError(t("no_timeline"))
        codecs = available_codecs()
    except Exception as error:
        root.withdraw()
        messagebox.showerror(t("error"), str(error))
        root.destroy()
        return

    path = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "export." + codecs[0][1]))
    crf = tk.IntVar(value=codecs[0][5] or 0)
    keyframes = tk.IntVar(value=0)
    audio = tk.BooleanVar(value=True)
    whole = tk.BooleanVar(value=True)
    message = tk.StringVar()
    size_text = tk.StringVar()
    box = ttk.Frame(root, padding=14)
    box.grid()
    translated = []

    def place(widget, key, **grid):
        translated.append((widget, key))
        widget.grid(**grid)
        return widget

    def current():
        return codecs[combo.current()]

    def browse():
        ext = current()[1]
        chosen = filedialog.asksaveasfilename(defaultextension="." + ext,
                                              filetypes=[(ext.upper(), "*." + ext)])
        if chosen:
            path.set(chosen)

    def codec_changed(*_):
        codec = current()
        path.set(os.path.splitext(path.get())[0] + "." + codec[1])
        low, high = CRF_RANGE.get(codec[3], (0, 63))
        spin.configure(from_=low, to=high)
        slider.configure(from_=low, to=high)
        if codec[5] is not None:
            crf.set(codec[5])
        for widget in (spin, slider, gop_spin):
            widget.state(["disabled" if codec[5] is None else "!disabled"])
        refresh()

    def retranslate():
        root.title(t("title"))
        for widget, key in translated:
            widget.configure(text=t(key))
        index = max(combo.current(), 0)
        combo["values"] = ["%s · .%s · %s" % (c[0], c[1], t("alpha" if c[2] else "noalpha"))
                           for c in codecs]
        combo.current(index)
        message.set(t("ready"))
        refresh()

    def language_changed(_):
        global lang
        value = ("auto", "es", "en", "ru")[language.current()]
        lang = value if value in TEXT else resolve_language()
        config["language"] = value
        save_config(config)
        retranslate()

    place(ttk.Label(box), "output", row=0, column=0, sticky="w")
    ttk.Entry(box, textvariable=path, width=48).grid(row=1, column=0, columnspan=2, sticky="we")
    place(ttk.Button(box, command=browse), "browse", row=1, column=2)
    place(ttk.Label(box), "codec", row=2, column=0, sticky="w")
    combo = ttk.Combobox(box, state="readonly", width=34)
    combo.grid(row=2, column=1, columnspan=2, sticky="we", pady=3)
    combo.bind("<<ComboboxSelected>>", codec_changed)
    place(ttk.Label(box), "crf", row=3, column=0, sticky="w")
    crf_box = ttk.Frame(box)
    crf_box.grid(row=3, column=1, columnspan=2, sticky="we")
    spin = ttk.Spinbox(crf_box, from_=0, to=63, textvariable=crf, width=5)
    spin.pack(side="left")
    slider = ttk.Scale(crf_box, from_=0, to=63, orient="horizontal",
                       command=lambda v: crf.set(round(float(v))))
    slider.pack(side="left", fill="x", expand=True, padx=(8, 0))
    place(ttk.Label(box), "keyframe", row=4, column=0, sticky="w")
    gop_spin = ttk.Spinbox(box, from_=0, to=1000, textvariable=keyframes, width=5)
    gop_spin.grid(row=4, column=1, sticky="w")

    def sync_slider(*_):
        try:
            value = crf.get()
        except tk.TclError:
            return
        if round(float(slider.get())) != value:
            slider.set(value)
    crf.trace_add("write", sync_slider)
    place(ttk.Checkbutton(box, variable=audio), "audio", row=5, column=0, sticky="w")
    place(ttk.Checkbutton(box, variable=whole), "whole", row=6, column=0,
          columnspan=3, sticky="w")
    place(ttk.Label(box), "language", row=7, column=0, sticky="w")
    language = ttk.Combobox(box, state="readonly", width=12,
                            values=["Auto", "Español", "English", "Русский"])
    language.current(("auto", "es", "en", "ru").index(choice if choice in TEXT else "auto"))
    language.grid(row=7, column=1, sticky="w")
    language.bind("<<ComboboxSelected>>", language_changed)
    ttk.Label(box, textvariable=size_text).grid(row=8, column=0, columnspan=3,
                                                sticky="w", pady=(8, 0))
    bar = ttk.Progressbar(box, length=420, maximum=100)
    bar.grid(row=9, column=0, columnspan=3, pady=(6, 2), sticky="we")
    ttk.Label(box, textvariable=message).grid(row=10, column=0, columnspan=3, sticky="w")

    def key(codec):
        return codec[3] + ("+alpha" if codec[2] else "")

    def refresh(*_):
        try:
            codec = current()
            info = timeline_info(timeline, whole.get())
            video, sound = estimate_size(codec, crf.get() if codec[5] is not None else 0,
                                         *info, audio.get())
            size_text.set(t("estimated") % human(video * factors.get(key(codec), 1) + sound))
        except tk.TclError:  # campo CRF vacío mientras se escribe
            size_text.set("")
        except Exception as error:
            size_text.set(str(error))

    def calibrate(codec, quality, include_audio, info, real):
        """Corrige la fórmula con el tamaño real de cada exportación."""
        video, sound = estimate_size(codec, quality, *info, include_audio)
        ratio = max(0.02, min(50, max(real - sound, 1) / video))
        old = factors.get(key(codec))
        factors[key(codec)] = ratio if old is None else (old * ratio) ** 0.5
        save_config(config)

    for variable in (crf, audio, whole):
        variable.trace_add("write", refresh)

    def watch():
        # Recoge cambios hechos en Resolve (duración, marcas, resolución)
        if not running:
            refresh()
        root.after(1000, watch)

    running = []

    def status(text, percent):
        message.set(text)
        bar["value"] = percent
        root.update()

    def busy(on):
        running[:] = [True] if on else []
        for widget in box.winfo_children() + crf_box.winfo_children():
            if isinstance(widget, (ttk.Button, ttk.Entry, ttk.Checkbutton, ttk.Scale)):
                widget.state(["disabled" if on else "!disabled"])
        for widget in (combo, language):
            widget.state(["disabled" if on else "!disabled"])
        if not on and current()[5] is None:
            for widget in (spin, slider, gop_spin):
                widget.state(["disabled"])
        root.protocol("WM_DELETE_WINDOW", (lambda: None) if on else root.destroy)

    def action():
        busy(True)
        try:
            codec = current()
            target = os.path.abspath(os.path.splitext(path.get())[0] + "." + codec[1])
            if os.path.exists(target) and not messagebox.askyesno(
                    t("title"), t("overwrite")):
                return
            frames = None if whole.get() else timeline_range(timeline, False)
            low, high = CRF_RANGE.get(codec[3], (0, 63))
            quality = min(max(crf.get(), low), high) if codec[5] is not None else 0
            try:
                gop = max(0, keyframes.get())
            except tk.TclError:
                gop = 0
            include_audio = audio.get()
            info = timeline_info(timeline, whole.get())
            transparent = export(project, target, codec, quality, include_audio,
                                 frames, status, gop)
            status(t("done"), 100)
            calibrate(codec, quality, include_audio, info, os.path.getsize(target))
            real = human(os.path.getsize(target))
            if transparent is False:
                messagebox.showwarning(t("title"), t("opaque") % real)
            else:
                messagebox.showinfo(t("title"), t("ok") % (target, real))
        except Exception as error:
            status(t("error"), 0)
            messagebox.showerror(t("error"), str(error))
        finally:
            busy(False)
            refresh()

    place(ttk.Button(box, command=action), "export",
          row=11, column=2, sticky="e", pady=(8, 0))
    retranslate()
    codec_changed()
    watch()
    root.mainloop()


if __name__ == "__main__":
    main()
