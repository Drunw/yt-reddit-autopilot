#!/usr/bin/env python3
"""
Reddit Story Video Renderer — versión estable
Gameplay + audio + subtítulos (.srt del generate.py)
"""

import os, sys, glob, random, subprocess, shutil, tempfile
from pathlib import Path
from config import OUTPUT_DIR, GAMEPLAY_DIR, VIDEO_CRF, FONT_SIZE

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

def render(gameplay, audio, srt, output, duration):
    loop = ["-stream_loop", "-1"] if get_duration(gameplay) < duration else []

    # Copiar srt a ruta temporal simple
    tmp_srt = os.path.join(tempfile.gettempdir(), "sub.srt")
    shutil.copy2(srt, tmp_srt)
    safe_srt = tmp_srt.replace("\\", "/").replace(":", "\\:")

    sub = (
        f"subtitles='{safe_srt}'"
        f":force_style='FontName=Impact,FontSize={FONT_SIZE},"
        f"PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        f"Outline=1,Shadow=0,Bold=1,Alignment=2,MarginV=40'"
    )

    vf = f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,{sub}"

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
    print(f"   Renderizando 16:9...")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"   ⚠️  Error:\n{r.stderr[-600:]}")
        return False
    return True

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

    duration = get_duration(audio)
    print(f"🎮 {os.path.basename(gameplay)}")
    print(f"🔊 {os.path.basename(audio)}")
    print(f"📝 {os.path.basename(srt)}")
    print(f"⏱️  {int(duration//60)}m {int(duration%60)}s\n")

    out_h = os.path.join(OUTPUT_DIR, f"{base}_16x9.mp4")

    ok = render(gameplay, audio, srt, out_h, duration)

    print()
    if ok and os.path.exists(out_h):
        mb = os.path.getsize(out_h) / (1024*1024)
        print(f"✅ {out_h} ({mb:.0f} MB)")

if __name__ == "__main__":
    main()