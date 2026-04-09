#!/usr/bin/env python3
"""
Captions Generator — Whisper word-by-word
Escucha el audio y genera .srt con 2-3 palabras por bloque,
sincronizado exactamente con la voz.
Requiere: pip install openai-whisper
"""

import os, sys, glob, re
from pathlib import Path

try:
    import whisper
except ImportError:
    print("❌ Falta instalar whisper: pip install openai-whisper")
    sys.exit(1)

from config import OUTPUT_DIR, WHISPER_MODEL, WORDS_PER_SUB, MIN_DURATION


def find_latest_audio():
    files = glob.glob(os.path.join(OUTPUT_DIR, "*.mp3"))
    return max(files, key=os.path.getmtime) if files else None


def fmt(s):
    h  = int(s // 3600)
    m  = int((s % 3600) // 60)
    sc = int(s % 60)
    ms = int((s % 1) * 1000)
    return f"{h:02}:{m:02}:{sc:02},{ms:03}"


def generate(audio_path, output_srt):
    print(f"🧠 Cargando modelo Whisper '{WHISPER_MODEL}'...")
    model = whisper.load_model(WHISPER_MODEL)

    print(f"🎙️  Transcribiendo audio...")
    result = model.transcribe(audio_path, language="es", word_timestamps=True, verbose=False)

    # Recopilar todas las palabras
    words = []
    for seg in result["segments"]:
        for w in seg.get("words", []):
            word = w["word"].strip()
            if word:
                words.append({
                    "word":  word.upper(),
                    "start": w["start"],
                    "end":   w["end"],
                })

    if not words:
        print("❌ No se detectaron palabras. Prueba con modelo 'small'.")
        sys.exit(1)

    print(f"   {len(words)} palabras detectadas.")

    # Agrupar en bloques de WORDS_PER_SUB con duración mínima garantizada
    blocks = []
    i = 0
    while i < len(words):
        chunk = words[i:i + WORDS_PER_SUB]
        start = chunk[0]["start"]
        end   = chunk[-1]["end"]

        # Garantizar duración mínima
        if end - start < MIN_DURATION:
            end = start + MIN_DURATION

        # Garantizar que no se solape con el siguiente bloque
        if blocks:
            prev = blocks[-1]
            if start <= prev["end"]:
                start = prev["end"] + 0.05

        blocks.append({
            "text":  " ".join(w["word"] for w in chunk),
            "start": round(start, 3),
            "end":   round(end,   3),
        })
        i += WORDS_PER_SUB

    # Escribir .srt
    with open(output_srt, "w", encoding="utf-8") as f:
        for idx, b in enumerate(blocks, 1):
            f.write(f"{idx}\n{fmt(b['start'])} --> {fmt(b['end'])}\n{b['text']}\n\n")

    print(f"✅ SRT guardado: {output_srt} ({len(blocks)} bloques)")


def main():
    audio = sys.argv[1] if len(sys.argv) > 1 else find_latest_audio()
    if not audio or not os.path.exists(audio):
        print(f"❌ No se encontró audio en {OUTPUT_DIR}/")
        sys.exit(1)

    print(f"🔊 Audio: {audio}\n")
    base = Path(audio).stem
    srt  = os.path.join(OUTPUT_DIR, f"{base}.srt")

    generate(audio, srt)
    print(f"\n💡 Ahora corre render.py")


if __name__ == "__main__":
    main()