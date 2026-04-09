#!/usr/bin/env python3
"""
Reddit Story Audio Generator — Parte 2
Lee el guion generado y produce el audio de narración con Edge TTS.
Gratis e ilimitado. Para escalar, cambiar a OpenAI TTS (ver comentarios al final).
"""

import asyncio
import os
import re
import sys
import glob
from pathlib import Path

try:
    import edge_tts
except ImportError:
    print("❌ Falta instalar edge-tts. Corre: pip install edge-tts")
    sys.exit(1)

from config import OUTPUT_DIR, VOICE, RATE

# ─── LIMPIAR GUION ────────────────────────────────────────────────────────────
def clean_script(text: str) -> str:
    """Elimina etiquetas y elementos que no deben narrarse."""
    # Quitar etiquetas [SECCIÓN: ...]
    text = re.sub(r"\[SECCIÓN:.*?\]", "", text)
    # Quitar líneas de metadata al inicio (REFERENCIAS USADAS, separadores)
    text = re.sub(r"REFERENCIAS USADAS:.*?─{10,}", "", text, flags=re.DOTALL)
    # Quitar negritas markdown
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    # Quitar líneas que empiecen con # (títulos markdown)
    text = re.sub(r"^#+\s.*$", "", text, flags=re.MULTILINE)
    # Limpiar líneas vacías múltiples
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ─── ENCONTRAR GUION MÁS RECIENTE ─────────────────────────────────────────────
def find_latest_script() -> str | None:
    """Encuentra el .txt más reciente en la carpeta output."""
    pattern = os.path.join(OUTPUT_DIR, "*.txt")
    files = [f for f in glob.glob(pattern) if not f.endswith("_meta.json")]
    if not files:
        return None
    return max(files, key=os.path.getmtime)


# ─── GENERAR AUDIO ────────────────────────────────────────────────────────────
async def generate_audio(text: str, output_path: str):
    """Genera el audio con Edge TTS."""
    communicate = edge_tts.Communicate(text, VOICE, rate=RATE)
    await communicate.save(output_path)


# ─── MAIN ──────────────────────────────────────────────────────────────────────
async def main():
    # Determinar qué guion usar
    if len(sys.argv) > 1:
        script_path = sys.argv[1]
    else:
        script_path = find_latest_script()
        if not script_path:
            print(f"❌ No se encontró ningún guion en {OUTPUT_DIR}/")
            print("   Corre primero generate.py o pasa la ruta del .txt como argumento:")
            print("   python audio.py ./output/mi_guion.txt")
            sys.exit(1)

    if not os.path.exists(script_path):
        print(f"❌ Archivo no encontrado: {script_path}")
        sys.exit(1)

    print(f"📄 Guion: {script_path}")

    # Leer y limpiar el guion
    with open(script_path, "r", encoding="utf-8") as f:
        raw_text = f.read()

    clean_text = clean_script(raw_text)
    word_count = len(clean_text.split())
    print(f"   {word_count} palabras — duración estimada: ~{word_count // 130} minutos")

    # Generar ruta de salida
    base = Path(script_path).stem
    audio_path = os.path.join(OUTPUT_DIR, f"{base}.mp3")

    print(f"\n🎙️  Generando audio con Edge TTS...")
    print(f"   Voz: {VOICE} | Velocidad: {RATE}")
    await generate_audio(clean_text, audio_path)

    size_mb = os.path.getsize(audio_path) / (1024 * 1024)
    print(f"\n✅ ¡Audio generado!")
    print(f"   🔊 Audio: {audio_path} ({size_mb:.1f} MB)")
    print(f"\n💡 Para cambiar la voz, edita VOICE en config.py")
    print(f"   Para escalar a OpenAI TTS, ver comentarios al final del archivo.")


if __name__ == "__main__":
    asyncio.run(main())


# ─── MIGRACIÓN A OPENAI TTS (cuando quieras escalar) ─────────────────────────
#
# Instala: pip install openai
# Costo:   ~$0.10 por video de 10 min (~$15 por millón de caracteres)
#
# Reemplaza la función generate_audio con esto:
#
# from openai import OpenAI
# client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
#
# def generate_audio_openai(text: str, output_path: str):
#     response = client.audio.speech.create(
#         model="tts-1",           # o "tts-1-hd" para mayor calidad
#         voice="onyx",            # onyx=masculina profunda, nova=femenina natural
#         input=text,
#         speed=1.05,
#     )
#     response.stream_to_file(output_path)
#
# Voces OpenAI: alloy, echo, fable, onyx, nova, shimmer
# Todas hablan español sin configuración adicional.
