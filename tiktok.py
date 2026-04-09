#!/usr/bin/env python3
"""
TikTok Video Generator
Genera un video vertical de 2 minutos para TikTok con:
  - Gameplay centrado con barras negras (letterbox)
  - Audio + subtítulos de los primeros 2 minutos
  - Pantalla final de 4 seg: "Para ver la historia completa ve a YouTube"
  - Logo de YouTube en la pantalla final

Requiere FFmpeg y Pillow instalados.
"""

import os, sys, glob, random, subprocess, shutil, io
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("❌ Falta instalar Pillow: pip install Pillow")
    sys.exit(1)

# ─── CONFIGURACIÓN ────────────────────────────────────────────────────────────
OUTPUT_DIR     = os.environ.get("OUTPUT_DIR",   "./output")
GAMEPLAY_DIR   = os.environ.get("GAMEPLAY_DIR", "./gameplay")
YOUTUBE_HANDLE = "@HilosEnLaOscuridad"
TIKTOK_DURATION = 120   # 2 minutos en segundos
OUTRO_DURATION  = 4     # segundos de la pantalla final
VIDEO_CRF       = 23
FONT_SIZE       = 42    # subtítulos más grandes para vertical
WINDOWS_FONTS   = "C:/Windows/Fonts/"
LINUX_FONTS     = "/usr/share/fonts/"

# Resolución TikTok
W, H = 1080, 1920


# ─── HELPERS ──────────────────────────────────────────────────────────────────
def check_ffmpeg():
    if not shutil.which("ffmpeg"):
        print("❌ FFmpeg no encontrado en PATH.")
        sys.exit(1)

def find_latest(pattern):
    files = glob.glob(pattern)
    return max(files, key=os.path.getmtime) if files else None

def find_random_gameplay():
    files = glob.glob(os.path.join(GAMEPLAY_DIR, "*.mp4"))
    return random.choice(files) if files else None

def get_duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except:
        return 0.0

def load_font(size, bold=False):
    win = ["ariblk.ttf", "impact.ttf", "arialbd.ttf"] if bold else ["arial.ttf", "calibri.ttf"]
    lnx = ["truetype/liberation/LiberationSans-Bold.ttf",
           "truetype/dejavu/DejaVuSans-Bold.ttf"] if bold else \
          ["truetype/liberation/LiberationSans-Regular.ttf",
           "truetype/dejavu/DejaVuSans.ttf"]
    for name in win:
        try: return ImageFont.truetype(WINDOWS_FONTS + name, size)
        except: pass
    for name in lnx:
        try: return ImageFont.truetype(LINUX_FONTS + name, size)
        except: pass
    return ImageFont.load_default()


# ─── GENERAR PANTALLA FINAL ───────────────────────────────────────────────────
def generate_outro(output_path: str):
    """Genera la imagen de la pantalla final con logo de YouTube y texto."""
    img  = Image.new("RGB", (W, H), (15, 15, 15))
    draw = ImageDraw.Draw(img)

    # Logo de YouTube dibujado (rectángulo rojo + triángulo blanco)
    # Centro de la pantalla, arriba del texto
    lw, lh = 180, 126
    lx = (W - lw) // 2
    ly = H // 2 - 160

    # Fondo rojo redondeado del logo
    draw.rounded_rectangle([lx, ly, lx+lw, ly+lh], radius=20, fill=(255, 0, 0))

    # Triángulo blanco (play)
    tx = lx + lw // 2
    ty = ly + lh // 2
    draw.polygon([
        (tx - 28, ty - 36),
        (tx - 28, ty + 36),
        (tx + 42, ty)
    ], fill=(255, 255, 255))

    # Texto principal
    main_font = load_font(52, bold=True)
    line1 = "Para ver la historia"
    line2 = "completa ve a:"
    for i, line in enumerate([line1, line2]):
        bbox  = draw.textbbox((0,0), line, font=main_font)
        tw    = bbox[2] - bbox[0]
        tx_   = (W - tw) // 2
        ty_   = ly + lh + 50 + i * 70
        # Sombra
        draw.text((tx_+2, ty_+2), line, font=main_font, fill=(0,0,0))
        draw.text((tx_, ty_), line, font=main_font, fill=(255,255,255))

    # Handle de YouTube
    handle_font = load_font(58, bold=True)
    bbox   = draw.textbbox((0,0), YOUTUBE_HANDLE, font=handle_font)
    hw     = bbox[2] - bbox[0]
    hx     = (W - hw) // 2
    hy     = ly + lh + 210
    draw.text((hx+2, hy+2), YOUTUBE_HANDLE, font=handle_font, fill=(0,0,0))
    draw.text((hx, hy), YOUTUBE_HANDLE, font=handle_font, fill=(255, 50, 50))

    # Línea decorativa
    draw.rectangle([(W//2 - 120, hy + 80), (W//2 + 120, hy + 84)], fill=(255,0,0))

    img.save(output_path, "PNG")
    print(f"   ✅ Pantalla final generada")


# ─── RECORTAR SRT A 2 MINUTOS ────────────────────────────────────────────────
def trim_srt(srt_path: str, max_seconds: float, output_path: str):
    """Copia el .srt pero solo hasta max_seconds."""
    with open(srt_path, "r", encoding="utf-8") as f:
        content = f.read()

    blocks = content.strip().split("\n\n")
    kept   = []

    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 2:
            continue
        # Parsear tiempo de inicio
        try:
            time_line = lines[1]
            start_str = time_line.split(" --> ")[0]
            parts     = start_str.replace(",", ".").split(":")
            seconds   = int(parts[0])*3600 + int(parts[1])*60 + float(parts[2])
            if seconds <= max_seconds:
                kept.append(block)
        except Exception:
            kept.append(block)

    # Renumerar
    result = ""
    for i, block in enumerate(kept, 1):
        lines       = block.strip().split("\n")
        lines[0]    = str(i)
        result     += "\n".join(lines) + "\n\n"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(result)


# ─── RENDER VIDEO PRINCIPAL (vertical letterbox) ──────────────────────────────
def render_main(gameplay, audio, srt, output, duration):
    """Renderiza el video vertical con gameplay centrado y barras negras."""
    loop    = ["-stream_loop", "-1"] if get_duration(gameplay) < duration else []
    tmp_srt = os.path.join(os.environ.get("TEMP", os.getcwd()), "tiktok_sub.srt")
    shutil.copy2(srt, tmp_srt)
    safe_srt = tmp_srt.replace("\\", "/").replace(":", "\\:")

    sub = (
        f"subtitles='{safe_srt}'"
        f":force_style='FontName=Impact,FontSize={FONT_SIZE},"
        f"PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        f"Outline=1,Shadow=0,Bold=1,Alignment=2,MarginV=480'"
    )

    # Recortar lados para llenar 1080x1920
    vf = (
        f"scale=-2:{H},"
        f"crop={W}:{H},"
        f"{sub}"
    )

    cmd = [
        "ffmpeg", "-y",
        *loop,
        "-i", gameplay,
        "-i", audio,
        "-t", str(duration),
        "-vf", vf,
        "-c:v", "libx264", "-crf", str(VIDEO_CRF), "-preset", "fast",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        "-map", "0:v:0", "-map", "1:a:0",
        output
    ]
    print("   🎬 Renderizando video principal...")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"   ⚠️  Error:\n{r.stderr[-600:]}")
        return False
    return True


# ─── RENDER OUTRO ─────────────────────────────────────────────────────────────
def render_outro_video(img_path: str, output: str):
    """Convierte la imagen del outro a un clip de video."""
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", img_path,
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-t", str(OUTRO_DURATION),
        "-vf", f"scale={W}:{H},format=yuv420p",
        "-c:v", "libx264", "-crf", str(VIDEO_CRF), "-preset", "fast",
        "-c:a", "aac", "-b:a", "192k",
        "-r", "30",
        output
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"   ⚠️  Error outro: {r.stderr[-400:]}")
        return False
    return True


# ─── CONCATENAR ───────────────────────────────────────────────────────────────
def concat_videos(first: str, second: str, output: str) -> bool:
    first_abs  = os.path.abspath(first).replace("\\", "/")
    second_abs = os.path.abspath(second).replace("\\", "/")
    lst        = output + "_list.txt"
    with open(lst, "w") as f:
        f.write(f"file '{first_abs}'\n")
        f.write(f"file '{second_abs}'\n")
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", output]
    r   = subprocess.run(cmd, capture_output=True, text=True)
    os.remove(lst)
    if r.returncode != 0:
        print(f"   ⚠️  Error concat: {r.stderr[-400:]}")
        return False
    return True


# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    check_ffmpeg()

    audio = find_latest(os.path.join(OUTPUT_DIR, "*.mp3"))
    if not audio:
        print("❌ No se encontró .mp3 en output/"); sys.exit(1)

    base = Path(audio).stem
    srt  = os.path.join(OUTPUT_DIR, f"{base}.srt")
    if not os.path.exists(srt):
        print(f"❌ No se encontró {srt}"); sys.exit(1)

    gameplay = find_random_gameplay()
    if not gameplay:
        print(f"❌ No hay MP4s en {GAMEPLAY_DIR}/"); sys.exit(1)

    audio_dur = get_duration(audio)
    clip_dur  = min(TIKTOK_DURATION, audio_dur)

    print(f"🎮 {os.path.basename(gameplay)}")
    print(f"🔊 {os.path.basename(audio)}")
    print(f"📝 {os.path.basename(srt)}")
    print(f"⏱️  Clip: {int(clip_dur//60)}m {int(clip_dur%60)}s\n")

    # Rutas temporales
    tmp_srt   = os.path.join(OUTPUT_DIR, f"{base}_tiktok.srt")
    tmp_main  = os.path.join(OUTPUT_DIR, f"{base}_tiktok_main.mp4")
    tmp_outro_img = os.path.join(OUTPUT_DIR, "_outro.png")
    tmp_outro_vid = os.path.join(OUTPUT_DIR, "_outro.mp4")
    out_tiktok    = os.path.join(OUTPUT_DIR, f"{base}_tiktok.mp4")

    # 1. Recortar SRT a 2 minutos
    print("✂️  Recortando subtítulos...")
    trim_srt(srt, clip_dur, tmp_srt)

    # 2. Render video principal
    ok = render_main(gameplay, audio, tmp_srt, tmp_main, clip_dur)
    if not ok:
        print("❌ Falló el render principal"); sys.exit(1)

    # 3. Generar pantalla final
    print("🎨 Generando pantalla final...")
    generate_outro(tmp_outro_img)
    render_outro_video(tmp_outro_img, tmp_outro_vid)

    # 4. Concatenar
    print("🔗 Uniendo clips...")
    if concat_videos(tmp_main, tmp_outro_vid, out_tiktok):
        print(f"\n✅ TikTok listo: {out_tiktok}")
        mb = os.path.getsize(out_tiktok) / (1024*1024)
        print(f"   Tamaño: {mb:.0f} MB")
        print(f"\n📱 Descripción sugerida para TikTok:")
        print(f"   Para ver la historia completa ve a mi canal de YouTube {YOUTUBE_HANDLE}")
    else:
        print("❌ Falló la concatenación")

    # Limpiar temporales
    for f in [tmp_srt, tmp_main, tmp_outro_img, tmp_outro_vid]:
        if os.path.exists(f):
            os.remove(f)


if __name__ == "__main__":
    main()