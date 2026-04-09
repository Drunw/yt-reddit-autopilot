#!/usr/bin/env python3
"""
Pipeline completo — Reddit Story Video Generator
Corre todos los pasos en orden:
  1. Genera el guion con Gemini
  2. Genera el audio con Edge TTS
  3. Genera subtítulos precisos con Whisper
  4. Renderiza el video (16:9)
  5. Genera la miniatura
  6. (Opcional) Sube a YouTube
"""

import asyncio
import sys


def step(n, title):
    print(f"\n{'─'*60}")
    print(f"  PASO {n}: {title}")
    print(f"{'─'*60}\n")


def main():
    # ── Paso 1: Guion ────────────────────────────────────────────────────────
    step(1, "Generando guion")
    import generate
    generate.main()

    # ── Paso 2: Audio ────────────────────────────────────────────────────────
    step(2, "Generando audio")
    import audio
    asyncio.run(audio.main())

    # ── Paso 3: Subtítulos ───────────────────────────────────────────────────
    step(3, "Generando subtítulos sincronizados")
    import captions
    captions.main()

    # ── Paso 4: Render ───────────────────────────────────────────────────────
    step(4, "Renderizando video")
    import render
    render.main()

    # ── Paso 5: Miniatura ────────────────────────────────────────────────────
    step(5, "Generando miniatura")
    import thumbnail
    thumbnail.main()

    # ── Paso 6: Subida ───────────────────────────────────────────────────────
    print(f"\n{'─'*60}")
    answer = input("  ¿Subir a YouTube ahora? [s/N]: ").strip().lower()
    if answer == "s":
        print(f"{'─'*60}\n")
        import upload
        upload.main()
    else:
        print("\n  Video listo. Corre upload.py cuando quieras subirlo.")

    print(f"\n{'═'*60}")
    print("  ✅  Pipeline completado.")
    print(f"{'═'*60}\n")


if __name__ == "__main__":
    main()
