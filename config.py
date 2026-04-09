"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         CONFIGURACIÓN DEL PROYECTO                          ║
║              Edita este archivo antes de correr el pipeline.                 ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import os

# ─── API KEYS ─────────────────────────────────────────────────────────────────
# Opción 1: ponlas directo aquí (no subas este archivo a GitHub con keys reales)
# Opción 2: créalas como variables de entorno y déjalas en blanco acá.

YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY", "")   # YouTube Data API v3
GEMINI_API_KEY  = os.environ.get("GEMINI_API_KEY",  "")   # Google Gemini API

# ─── GENERACIÓN DE GUION ──────────────────────────────────────────────────────
GEMINI_MODEL   = "gemini-2.5-flash"   # Modelo de Gemini a usar
REGION_CODE    = "CO"                 # Región para trending: CO, MX, ES, US...
MAX_TRENDING   = 10                   # Cuántos trending analizar
MAX_REF_VIDEOS = 8                    # Máx. videos a analizar por canal de referencia

# Canales de referencia para aprender el estilo (URL completa o @handle):
REFERENCE_CHANNELS = [
    # "https://www.youtube.com/@NombreDelCanal",
]

# Videos individuales de referencia (URL completa o ID de 11 caracteres):
REFERENCE_VIDEOS = [
    # "https://www.youtube.com/watch?v=xxxxxxxxxxx",
]

# ─── AUDIO ────────────────────────────────────────────────────────────────────
# Voces disponibles en español neutro:
#   Masculinas: es-MX-JorgeNeural, es-ES-AlvaroNeural, es-US-AlonsoNeural
#   Femeninas:  es-MX-DaliaNeural, es-ES-ElviraNeural, es-US-PalomaNeural
VOICE = "es-MX-JorgeNeural"   # Voz de narración
RATE  = "+5%"                  # Velocidad: +0% normal, +10% rápido, -10% lento

# ─── SUBTÍTULOS (Whisper) ─────────────────────────────────────────────────────
WHISPER_MODEL = "base"   # tiny / base / small / medium (más grande = más preciso)
WORDS_PER_SUB = 2        # Palabras por bloque de subtítulo
MIN_DURATION  = 0.4      # Duración mínima por bloque (segundos)

# ─── VIDEO ────────────────────────────────────────────────────────────────────
VIDEO_CRF  = 23   # Calidad de video: 0-51, menor = mejor calidad (18-28 recomendado)
FONT_SIZE  = 35   # Tamaño de fuente de subtítulos (se ve bien en 1920x1080)

# ─── CANAL DE YOUTUBE ─────────────────────────────────────────────────────────
CHANNEL_HANDLE = "@TuCanal"              # Nombre de tu canal (para la miniatura)
CHANNEL_AVATAR = "./assets/avatar.png"  # Ruta a la foto de perfil del canal
TEMPLATE_PATH  = "./assets/template.html"

# ─── SUBIDA A YOUTUBE ─────────────────────────────────────────────────────────
CATEGORY_ID = "24"       # 24 = Entretenimiento (ver: https://goo.gl/codes/youtube)
PRIVACY     = "public"   # public / private / unlisted
LANGUAGE    = "es"

# ─── DIRECTORIOS ──────────────────────────────────────────────────────────────
OUTPUT_DIR   = os.environ.get("OUTPUT_DIR",   "./output")    # Donde se guardan los archivos generados
GAMEPLAY_DIR = os.environ.get("GAMEPLAY_DIR", "./gameplay")  # Videos de gameplay para el fondo
