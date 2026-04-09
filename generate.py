#!/usr/bin/env python3
"""
Reddit Story Video Generator v2
- Toma trending topics de YouTube
- Aprende el estilo de canales y videos de referencia
- Genera guiones estilo Reddit story en español neutro
- Usa Google Gemini API (gratis hasta 500 req/día)
"""

import os
import json
import re
import time
import requests
from datetime import datetime
from config import (
    YOUTUBE_API_KEY, GEMINI_API_KEY, GEMINI_MODEL,
    OUTPUT_DIR, REGION_CODE, MAX_TRENDING, MAX_REF_VIDEOS,
    REFERENCE_CHANNELS, REFERENCE_VIDEOS,
)


# ─── HELPERS DE PARSING ───────────────────────────────────────────────────────
def extract_video_id(url_or_id: str) -> str:
    patterns = [
        r"(?:v=|youtu\.be/|embed/)([A-Za-z0-9_-]{11})",
        r"^([A-Za-z0-9_-]{11})$",
    ]
    for p in patterns:
        m = re.search(p, url_or_id)
        if m:
            return m.group(1)
    raise ValueError(f"No se pudo extraer video ID de: {url_or_id}")


def extract_channel_id(url_or_id: str):
    m = re.search(r"/channel/(UC[A-Za-z0-9_-]+)", url_or_id)
    if m:
        return m.group(1)
    if re.match(r"^UC[A-Za-z0-9_-]+$", url_or_id):
        return url_or_id
    return None  # es @handle, resolver por API


def resolve_handle(handle_url: str) -> str:
    handle = re.search(r"@([\w.-]+)", handle_url)
    if not handle:
        raise ValueError(f"No se pudo extraer @handle de: {handle_url}")
    params = {
        "part": "id",
        "forHandle": f"@{handle.group(1)}",
        "key": YOUTUBE_API_KEY,
    }
    resp = requests.get(
        "https://www.googleapis.com/youtube/v3/channels", params=params, timeout=10
    )
    resp.raise_for_status()
    items = resp.json().get("items", [])
    if not items:
        raise ValueError(f"Canal no encontrado: {handle_url}")
    return items[0]["id"]


# ─── YOUTUBE: TRENDING ────────────────────────────────────────────────────────
def get_trending_topics() -> list[dict]:
    params = {
        "part": "snippet,statistics",
        "chart": "mostPopular",
        "regionCode": REGION_CODE,
        "maxResults": MAX_TRENDING,
        "key": YOUTUBE_API_KEY,
    }
    resp = requests.get(
        "https://www.googleapis.com/youtube/v3/videos", params=params, timeout=10
    )
    resp.raise_for_status()
    return [
        {
            "title": i["snippet"]["title"],
            "description": i["snippet"].get("description", "")[:200],
            "views": i.get("statistics", {}).get("viewCount", "?"),
            "channel": i["snippet"]["channelTitle"],
        }
        for i in resp.json().get("items", [])
    ]


# ─── YOUTUBE: VIDEOS DE UN CANAL ──────────────────────────────────────────────
def get_channel_videos(channel_ref: str) -> list[dict]:
    channel_id = extract_channel_id(channel_ref) or resolve_handle(channel_ref)

    # Obtener uploads playlist ID
    resp = requests.get(
        "https://www.googleapis.com/youtube/v3/channels",
        params={"part": "contentDetails", "id": channel_id, "key": YOUTUBE_API_KEY},
        timeout=10,
    )
    resp.raise_for_status()
    items = resp.json().get("items", [])
    if not items:
        return []
    playlist_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    # Obtener videos del playlist
    resp2 = requests.get(
        "https://www.googleapis.com/youtube/v3/playlistItems",
        params={
            "part": "snippet",
            "playlistId": playlist_id,
            "maxResults": MAX_REF_VIDEOS,
            "key": YOUTUBE_API_KEY,
        },
        timeout=10,
    )
    resp2.raise_for_status()
    return [
        {
            "title": i["snippet"]["title"],
            "description": i["snippet"].get("description", "")[:300],
            "channel": i["snippet"]["channelTitle"],
        }
        for i in resp2.json().get("items", [])
    ]


# ─── YOUTUBE: VIDEO ESPECÍFICO ────────────────────────────────────────────────
def get_video_info(video_ref: str) -> dict:
    vid_id = extract_video_id(video_ref)
    resp = requests.get(
        "https://www.googleapis.com/youtube/v3/videos",
        params={"part": "snippet,statistics", "id": vid_id, "key": YOUTUBE_API_KEY},
        timeout=10,
    )
    resp.raise_for_status()
    items = resp.json().get("items", [])
    if not items:
        return {}
    sn = items[0]["snippet"]
    st = items[0].get("statistics", {})
    return {
        "title": sn["title"],
        "description": sn.get("description", "")[:400],
        "channel": sn["channelTitle"],
        "views": st.get("viewCount", "?"),
        "likes": st.get("likeCount", "?"),
    }


# ─── RECOPILAR REFERENCIAS ────────────────────────────────────────────────────
def gather_references() -> dict:
    all_videos = []
    errors = []

    for ch in REFERENCE_CHANNELS:
        if not ch.strip():
            continue
        try:
            print(f"   📺 Canal: {ch}")
            videos = get_channel_videos(ch.strip())
            all_videos.extend(videos)
            print(f"      → {len(videos)} videos obtenidos")
        except Exception as e:
            errors.append(str(e))
            print(f"      ⚠️  Error: {e}")

    for vid in REFERENCE_VIDEOS:
        if not vid.strip():
            continue
        try:
            print(f"   🎬 Video: {vid}")
            info = get_video_info(vid.strip())
            if info:
                all_videos.append(info)
                print(f"      → \"{info['title']}\"")
        except Exception as e:
            errors.append(str(e))
            print(f"      ⚠️  Error: {e}")

    return {"videos": all_videos, "errors": errors}


# ─── GEMINI: LLAMADA CON REINTENTOS ──────────────────────────────────────────
def gemini_call(prompt: str) -> str:
    """Llama a Gemini con reintentos automáticos ante rate limit."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 8192, "temperature": 0.9},
    }
    wait = 65  # gemini-2.5-flash: 10 req/min → esperar >60s entre reintentos
    for attempt in range(1, 5):
        resp = requests.post(url, json=body, timeout=120)
        if resp.status_code == 429 and attempt < 4:
            print(f"   ⏳ Rate limit, esperando {wait}s... (intento {attempt}/4)")
            time.sleep(wait)
        else:
            resp.raise_for_status()
            break
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


# ─── GEMINI: GENERAR GUION EN DOS PARTES ─────────────────────────────────────
def generate_script(trending: list[dict], references: dict) -> dict:
    trending_str = "\n".join(
        f"{i+1}. [{v['views']} vistas] {v['title']} — canal: {v['channel']}"
        for i, v in enumerate(trending)
    )

    ref_section = ""
    if references["videos"]:
        ref_lines = "\n".join(
            f"- \"{v['title']}\" ({v.get('channel', '?')})"
            + (f"\n  {v['description'][:200]}" if v.get("description") else "")
            for v in references["videos"]
        )
        ref_section = f"""
════════════════════════════════════════
VIDEOS DE REFERENCIA — aprende su estilo:
{ref_lines}

Analiza estos patrones antes de escribir:
• ¿Cómo abren? (pregunta directa, afirmación fuerte, in medias res)
• ¿Qué tono usan? (confesional, dramático, irónico, íntimo)
• ¿Cómo cierran? (pregunta a audiencia, moraleja, cliffhanger)
• ¿Qué tipo de conflictos aparecen más?

Replica ESE estilo con precisión en tu guion.
════════════════════════════════════════
"""

    # ── PARTE 1: primera mitad del guion ─────────────────────────────────────
    print("   ✍️  Parte 1/2 — generando primera mitad...")
    prompt_parte1 = f"""Eres un guionista experto en videos virales de YouTube estilo Reddit stories.
{ref_section}
TRENDING DE YOUTUBE HOY:
{trending_str}

INSTRUCCIONES:
1. Elige el tema trending más dramático o que mejor encaje con las referencias.
2. Inventa una historia ORIGINAL y CREÍBLE. No copies ningún video.
3. Escribe en español neutro, sin regionalismos.
4. Aplica el estilo de las referencias.

Escribe SOLO la PRIMERA MITAD del guion con estas secciones. Cada sección bien desarrollada:

[SECCIÓN: TÍTULO]
Gancho fuerte tipo Reddit, máx 12 palabras.

[SECCIÓN: GANCHO]
30-45 segundos. Primera frase impactante que presenta el conflicto. Termina con algo que genere intriga.

[SECCIÓN: CONTEXTO]
75-90 segundos. Quién eres, tu situación, los personajes clave con detalles concretos que los hagan reales.

[SECCIÓN: ANTECEDENTES]
100-120 segundos. Historia de fondo: cómo llegaste a esta situación. Eventos previos, dinámica entre personajes.

[SECCIÓN: DESARROLLO]
160-180 segundos. El evento principal con mucho detalle: diálogos reales, reacciones, emociones, escalada del conflicto.

Tono: conversacional, íntimo, primera persona. Usa diálogos entre personajes.
IMPORTANTE: Mínimo 650 palabras en total. Desarrolla cada sección completamente.
Termina en un punto de tensión, dejando la historia incompleta para continuar.

Responde SOLO con el guion de esta primera mitad. Sin preámbulos."""

    parte1 = gemini_call(prompt_parte1)

    # ── PARTE 2: segunda mitad ────────────────────────────────────────────────
    print("   ✍️  Parte 2/2 — generando segunda mitad...")
    prompt_parte2 = f"""Eres un guionista experto en videos virales de YouTube estilo Reddit stories.

Aquí está la PRIMERA MITAD de un guion que ya escribiste:
───────────────────────────────────────
{parte1}
───────────────────────────────────────

Ahora escribe la SEGUNDA MITAD continuando exactamente desde donde se quedó.
Mantén el mismo tono, estilo y personajes. NO repitas nada de la primera mitad.

Escribe SOLO estas secciones:

[SECCIÓN: COMPLICACIÓN]
90-120 segundos. Un giro inesperado que agrava la situación. Algo que el oyente no esperaba.

[SECCIÓN: CLÍMAX]
75-90 segundos. El momento de mayor tensión o la revelación principal. La confrontación definitiva.

[SECCIÓN: CONSECUENCIAS]
60-75 segundos. Qué pasó justo después del clímax. Reacciones de todos los involucrados.

[SECCIÓN: RESOLUCIÓN]
45-60 segundos. Cómo quedó todo al final. Qué cambió, qué no cambió.

[SECCIÓN: REFLEXIÓN]
30-45 segundos. Tu opinión personal: qué aprendiste, qué harías diferente.

[SECCIÓN: PREGUNTA FINAL]
15 segundos. Dos preguntas directas a la audiencia pidiendo su opinión.

Tono: conversacional, íntimo, primera persona. Usa diálogos.
IMPORTANTE: Mínimo 650 palabras en total. Desarrolla cada sección completamente.

Responde SOLO con el guion de esta segunda mitad. Sin preámbulos."""

    parte2 = gemini_call(prompt_parte2)

    # ── Unir las dos partes ───────────────────────────────────────────────────
    script_text = parte1.strip() + "\n\n" + parte2.strip()

    return {
        "raw": script_text,
        "trending_used": trending,
        "references_used": [v["title"] for v in references["videos"]],
    }


# ─── GENERAR .SRT ──────────────────────────────────────────────────────────────
def text_to_srt(script_text: str) -> str:
    clean = re.sub(r"\[SECCIÓN:.*?\]", "", script_text)
    clean = re.sub(r"\*\*.*?\*\*", "", clean)
    clean = re.sub(r"\n+", " ", clean).strip()
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if s.strip()]

    wps = 130 / 60
    blocks, t = [], 0.0
    for i, sent in enumerate(sentences, 1):
        dur = max(len(sent.split()) / wps, 1.5)
        blocks.append(f"{i}\n{_t(t)} --> {_t(t+dur)}\n{sent}\n")
        t += dur + 0.1
    return "\n".join(blocks)


def _t(s: float) -> str:
    h, r = divmod(int(s), 3600)
    m, sec = divmod(r, 60)
    return f"{h:02}:{m:02}:{sec:02},{int((s%1)*1000):03}"


# ─── EXTRAER TÍTULO ────────────────────────────────────────────────────────────
def extract_title(text: str) -> str:
    m = re.search(r"TÍTULO[:\s]+(.+)", text, re.IGNORECASE)
    if m:
        t = re.sub(r"[^\w\s\-áéíóúÁÉÍÓÚüÜñÑ]", "", m.group(1).strip())
        return t[:60]
    return f"historia_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


# ─── GUARDAR ARCHIVOS ──────────────────────────────────────────────────────────
def save_outputs(result: dict) -> dict:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    title = extract_title(result["raw"])
    base  = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{title.replace(' ','_').lower()}"

    script_path = os.path.join(OUTPUT_DIR, f"{base}.txt")
    with open(script_path, "w", encoding="utf-8") as f:
        if result.get("references_used"):
            f.write("REFERENCIAS USADAS:\n")
            f.write("\n".join(f"  - {r}" for r in result["references_used"]))
            f.write("\n\n" + "─"*60 + "\n\n")
        f.write(result["raw"])

    srt_path = os.path.join(OUTPUT_DIR, f"{base}.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(text_to_srt(result["raw"]))

    meta_path = os.path.join(OUTPUT_DIR, f"{base}_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({
            "title": title,
            "generated_at": datetime.now().isoformat(),
            "region": REGION_CODE,
            "references_used": result.get("references_used", []),
            "script_file": script_path,
            "srt_file": srt_path,
        }, f, ensure_ascii=False, indent=2)

    return {"title": title, "script": script_path, "srt": srt_path, "meta": meta_path}


# ─── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    print("🔍 Obteniendo trending topics de YouTube...")
    trending = get_trending_topics()
    print(f"   {len(trending)} temas encontrados:")
    for i, t in enumerate(trending[:5]):
        print(f"   {i+1}. {t['title']}")

    references = {"videos": [], "errors": []}
    if REFERENCE_CHANNELS or REFERENCE_VIDEOS:
        print("\n📚 Analizando referencias...")
        references = gather_references()
        print(f"   Total: {len(references['videos'])} videos de referencia analizados.")
    else:
        print("\n💡 Sin referencias — agrega canales/videos en REFERENCE_CHANNELS o REFERENCE_VIDEOS")

    print("\n✍️  Generando guion...")
    result = generate_script(trending, references)

    print("\n💾 Guardando archivos...")
    paths = save_outputs(result)

    print("\n✅ ¡Listo!")
    print(f"   📄 Guion:      {paths['script']}")
    print(f"   🎬 Subtítulos: {paths['srt']}")
    print(f"   📋 Metadata:   {paths['meta']}")
    print(f"\n   Título: «{paths['title']}»")


if __name__ == "__main__":
    main()
