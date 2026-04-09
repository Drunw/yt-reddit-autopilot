#!/usr/bin/env python3
"""
Reddit Story Thumbnail Generator v4 — Playwright + HTML
Renderiza la miniatura usando Chrome headless para emojis, fuentes y CSS perfectos.
Genera dos imágenes:
  - [nombre]_thumbnail.png  — con fondo de anime (para YouTube)
  - [nombre]_card.png       — solo la tarjeta blanca (para intro del video)

Requiere:
  pip install playwright
  python -m playwright install chromium
"""

import os, sys, glob, re, random, urllib.request
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("❌ Falta instalar playwright:")
    print("   pip install playwright")
    print("   python -m playwright install chromium")
    sys.exit(1)

from config import CHANNEL_HANDLE, CHANNEL_AVATAR, TEMPLATE_PATH, OUTPUT_DIR

BG_IMAGES = [
    "https://images.unsplash.com/photo-1578632767115-351597cf2477?w=1280&q=80",
    "https://images.unsplash.com/photo-1541701494587-cb58502866ab?w=1280&q=80",
    "https://images.unsplash.com/photo-1614583224978-f05ce51ef5fa?w=1280&q=80",
    "https://images.unsplash.com/photo-1607604276583-eef5d076aa5f?w=1280&q=80",
    "https://images.unsplash.com/photo-1560972550-aba3456b5564?w=1280&q=80",
]


def extract_hook(script_path: str) -> str:
    with open(script_path, "r", encoding="utf-8") as f:
        content = f.read()
    # Usar el TÍTULO para la miniatura — más corto y directo
    m = re.search(r"\[SECCIÓN: TÍTULO\]\s*(.+?)(?=\[SECCIÓN|\Z)", content, re.DOTALL)
    if m:
        title = re.sub(r"\*+", "", m.group(1)).strip().upper()
        if title:
            return title
    return "HISTORIA REDDIT"


def find_latest_script() -> str | None:
    files = [f for f in glob.glob(os.path.join(OUTPUT_DIR, "*.txt"))
             if "_meta" not in f]
    return max(files, key=os.path.getmtime) if files else None


def download_bg() -> str | None:
    url = random.choice(BG_IMAGES)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = r.read()
        tmp_path = os.path.join(OUTPUT_DIR, "_tmp_bg.jpg")
        with open(tmp_path, "wb") as f:
            f.write(data)
        return os.path.abspath(tmp_path)
    except Exception as e:
        print(f"   ⚠️  No se pudo descargar fondo: {e}")
        return None


def render_thumbnail(body_text: str, bg_path: str | None, output_path: str, card_only: bool = False):
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        html = f.read()

    avatar_abs = os.path.abspath(CHANNEL_AVATAR)
    avatar_src = "file:///" + avatar_abs.replace("\\", "/")
    bg_src     = ("file:///" + bg_path.replace("\\", "/")) if bg_path else ""

    html = html.replace("{{CHANNEL_HANDLE}}", CHANNEL_HANDLE)
    html = html.replace("{{AVATAR_SRC}}", avatar_src)
    html = html.replace("{{BODY_TEXT}}", body_text)
    html = html.replace("{{BG_IMAGE}}", bg_src)

    if card_only:
        html = html.replace(
            '<div id="bg"></div>',
            '<div id="bg" style="display:none"></div>'
        )
        html = html.replace(
            '<div id="overlay"></div>',
            '<div id="overlay" style="display:none"></div>'
        )
        html = html.replace("<body>", '<body style="background:white;">')

    tmp_html = os.path.join(OUTPUT_DIR, "_tmp_thumb.html")
    with open(tmp_html, "w", encoding="utf-8") as f:
        f.write(html)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page    = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto("file:///" + os.path.abspath(tmp_html).replace("\\", "/"))
        page.wait_for_timeout(1000)

        if card_only:
            page.locator("#card").screenshot(path=output_path)
        else:
            page.screenshot(path=output_path,
                            clip={"x": 0, "y": 0, "width": 1280, "height": 720})
        browser.close()

    os.remove(tmp_html)


def main():
    script_path = sys.argv[1] if len(sys.argv) > 1 else find_latest_script()
    if not script_path or not os.path.exists(script_path):
        print(f"❌ No se encontró guion en {OUTPUT_DIR}/")
        sys.exit(1)

    print(f"📄 Guion: {script_path}")
    body_text = extract_hook(script_path)
    print(f"   Texto: {body_text[:80]}")

    base       = Path(script_path).stem
    thumb_path = os.path.join(OUTPUT_DIR, f"{base}_thumbnail.png")
    card_path  = os.path.join(OUTPUT_DIR, f"{base}_card.png")

    print("\n🌐 Descargando fondo...")
    bg_path = download_bg()

    print("🎨 Renderizando miniatura completa...")
    render_thumbnail(body_text, bg_path, thumb_path, card_only=False)

    print("🎨 Renderizando tarjeta (intro)...")
    render_thumbnail(body_text, bg_path, card_path, card_only=True)

    tmp_bg = os.path.join(OUTPUT_DIR, "_tmp_bg.jpg")
    if os.path.exists(tmp_bg):
        os.remove(tmp_bg)

    print(f"\n✅ Miniatura: {thumb_path} ({os.path.getsize(thumb_path)//1024} KB)")
    print(f"✅ Tarjeta:   {card_path} ({os.path.getsize(card_path)//1024} KB)")
    print(f"\n💡 Para cambiar el canal o diseño edita: config.py y {TEMPLATE_PATH}")


if __name__ == "__main__":
    main()