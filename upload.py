#!/usr/bin/env python3
"""
YouTube Upload Script — Parte 4
Sube el video 16:9 a YouTube con:
  - Título tomado del guion
  - Miniatura generada por thumbnail.py
  - Descripción automática
  - Tags relevantes

Requiere:
  pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib
  client_secrets.json en la carpeta del proyecto
"""

import os, sys, glob, re, json
from pathlib import Path

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
except ImportError:
    print("❌ Falta instalar dependencias:")
    print("   pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib")
    sys.exit(1)

from config import OUTPUT_DIR, CATEGORY_ID, PRIVACY, LANGUAGE

CLIENT_SECRETS  = "client_secrets.json"
TOKEN_FILE      = "token.json"
SCOPES          = ["https://www.googleapis.com/auth/youtube.upload"]


# ─── AUTENTICACIÓN ────────────────────────────────────────────────────────────
def get_youtube_client():
    creds = None

    # Cargar token guardado
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    # Si no hay token válido, pedir autorización
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CLIENT_SECRETS):
                print(f"❌ No se encontró {CLIENT_SECRETS}")
                print("   Descárgalo de Google Cloud Console → Credenciales → OAuth 2.0")
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS, SCOPES)
            creds = flow.run_local_server(port=8080, open_browser=True)

        # Guardar token para la próxima vez
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        print("✅ Autorización guardada en token.json")

    return build("youtube", "v3", credentials=creds)


# ─── ENCONTRAR ARCHIVOS ───────────────────────────────────────────────────────
def find_latest(pattern):
    files = glob.glob(pattern)
    return max(files, key=os.path.getmtime) if files else None


def extract_title(script_path: str) -> str:
    with open(script_path, "r", encoding="utf-8") as f:
        content = f.read()
    m = re.search(r"\[SECCIÓN: TÍTULO\]\s*(.+?)(?=\[SECCIÓN|\Z)", content, re.DOTALL)
    if m:
        title = re.sub(r"\*+", "", m.group(1)).strip()
        # Limpiar y capitalizar
        title = re.sub(r"\s+", " ", title).strip()
        if title:
            return title
    lines = [l.strip() for l in content.split("\n")
             if l.strip() and not l.startswith("─") and not l.startswith("REFERENCIA")]
    return lines[0] if lines else "Historia Reddit"


def build_description(script_path: str) -> str:
    with open(script_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Extraer el gancho para la descripción
    m = re.search(r"\[SECCIÓN: GANCHO\]\s*(.+?)(?=\[SECCIÓN|\Z)", content, re.DOTALL)
    hook = ""
    if m:
        hook = re.sub(r"\*+", "", m.group(1)).strip()
        dot = hook.find(".")
        if dot != -1:
            hook = hook[:dot + 1]

    desc = f"{hook}\n\n" if hook else ""
    desc += "¿Estás del lado correcto? Déjanos tu opinión en los comentarios.\n\n"
    desc += "#RedditStories #HistoriasReddit #AITA"
    return desc


# ─── SUBIR VIDEO ──────────────────────────────────────────────────────────────
def upload_video(youtube, video_path: str, title: str, description: str, thumbnail_path: str | None):
    print(f"📤 Subiendo: {os.path.basename(video_path)}")
    print(f"   Título: {title}")

    body = {
        "snippet": {
            "title":       title,
            "description": description,
            "tags":        ["reddit", "historias", "AITA", "drama", "confesiones"],
            "categoryId":  CATEGORY_ID,
            "defaultLanguage": LANGUAGE,
        },
        "status": {
            "privacyStatus": PRIVACY,
        }
    }

    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True, chunksize=10*1024*1024)

    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    # Subida con progreso
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            pct = int(status.progress() * 100)
            print(f"   Progreso: {pct}%", end="\r")

    video_id = response["id"]
    print(f"\n✅ Video subido: https://youtube.com/watch?v={video_id}")

    # Subir miniatura
    if thumbnail_path and os.path.exists(thumbnail_path):
        print(f"🖼️  Subiendo miniatura...")
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(thumbnail_path, mimetype="image/png")
        ).execute()
        print(f"✅ Miniatura aplicada")

    return video_id


# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    # Encontrar archivos
    video_path = find_latest(os.path.join(OUTPUT_DIR, "*_16x9.mp4"))
    if not video_path:
        print(f"❌ No se encontró video 16x9 en {OUTPUT_DIR}/")
        print("   Corre primero render.py")
        sys.exit(1)

    # Encontrar guion con mismo nombre base
    base        = Path(video_path).stem.replace("_16x9", "")
    script_path = os.path.join(OUTPUT_DIR, f"{base}.txt")
    thumb_path  = os.path.join(OUTPUT_DIR, f"{base}_thumbnail.png")

    if not os.path.exists(script_path):
        # Buscar cualquier .txt reciente
        script_path = find_latest(os.path.join(OUTPUT_DIR, "*.txt"))

    if not script_path or not os.path.exists(script_path):
        print("❌ No se encontró el guion .txt")
        sys.exit(1)

    title       = extract_title(script_path)
    description = build_description(script_path)
    thumbnail   = thumb_path if os.path.exists(thumb_path) else None

    print(f"🎬 Video:     {os.path.basename(video_path)}")
    print(f"📄 Guion:     {os.path.basename(script_path)}")
    print(f"🖼️  Miniatura: {os.path.basename(thumbnail) if thumbnail else 'no encontrada'}")
    print(f"📝 Título:    {title}")
    print(f"🔒 Privacidad: {PRIVACY}\n")

    # Conectar a YouTube
    print("🔐 Conectando con YouTube...")
    youtube = get_youtube_client()

    # Subir
    video_id = upload_video(youtube, video_path, title, description, thumbnail)

    print(f"\n🎉 ¡Listo! Tu video está en:")
    print(f"   https://youtube.com/watch?v={video_id}")


if __name__ == "__main__":
    main()