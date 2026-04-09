# Reddit Story Video Generator

Pipeline de automatización completo para generar, producir y subir videos estilo **Reddit Stories** a YouTube. Desde trending topics hasta video publicado, sin intervención manual.

## ¿Qué hace?

1. **Analiza tendencias** de YouTube en tu región
2. **Aprende el estilo** de canales de referencia que configures
3. **Genera un guion original** con Gemini AI siguiendo el estilo aprendido
4. **Narra el guion** con text-to-speech en español
5. **Sincroniza subtítulos** palabra por palabra con Whisper
6. **Renderiza el video** combinando gameplay de fondo + audio + subtítulos (formato 16:9)
7. **Genera la miniatura** automáticamente con el título del video
8. **Sube a YouTube** con título, descripción y tags generados del guion

## Resultado

Cada ejecución produce:

| Archivo | Descripción |
|---|---|
| `.txt` | Guion completo estructurado por secciones |
| `.srt` | Subtítulos sincronizados |
| `.mp3` | Narración de audio |
| `_16x9.mp4` | Video final para YouTube (1920×1080) |
| `_thumbnail.png` | Miniatura (1280×720) |
| `_card.png` | Tarjeta blanca para intro del video |

---

## Requisitos

- Python 3.10+
- [FFmpeg](https://ffmpeg.org/download.html) instalado y en el PATH
- Credenciales de Google (ver [Configuración](#configuración))

### Dependencias Python

```bash
pip install -r requirements.txt
pip install openai-whisper
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib
python -m playwright install chromium
```

---

## Instalación

```bash
git clone https://github.com/tu-usuario/ProyectoReddit.git
cd ProyectoReddit
pip install -r requirements.txt
```

---

## Configuración

Edita **`config.py`** antes de correr el proyecto. Es el único archivo que necesitas tocar.

### 1. API Keys

Necesitas dos claves de Google:

**YouTube Data API v3** — para obtener trending topics y analizar canales de referencia
1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un proyecto → Habilita "YouTube Data API v3" → Credenciales → Crear clave de API

**Google Gemini API** — para generar los guiones
1. Ve a [Google AI Studio](https://aistudio.google.com/)
2. Crea una API key

Ponlas en `config.py`:

```python
YOUTUBE_API_KEY = "tu_youtube_api_key"
GEMINI_API_KEY  = "tu_gemini_api_key"
```

O como variables de entorno (más seguro, no queda nada en el código):

```bash
# Linux / macOS
export YOUTUBE_API_KEY="tu_key"
export GEMINI_API_KEY="tu_key"

# Windows PowerShell
$env:YOUTUBE_API_KEY = "tu_key"
$env:GEMINI_API_KEY  = "tu_key"
```

### 2. Canales de referencia

Agrega los canales de YouTube cuyo estilo quieres imitar. El pipeline analiza sus últimos videos para aprender tono, estructura y tipo de historias:

```python
REFERENCE_CHANNELS = [
    "https://www.youtube.com/@NombreDelCanal",
    "https://www.youtube.com/@OtroCanal",
]
```

### 3. Datos de tu canal

```python
CHANNEL_HANDLE = "@TuCanal"
CHANNEL_AVATAR = "./assets/avatar.png"  # foto de perfil de tu canal
```

Reemplaza `assets/avatar.png` con la imagen de perfil de tu canal.

### 4. Gameplay

Coloca tus videos de gameplay (`.mp4`) en la carpeta `gameplay/`. El renderer elige uno al azar como fondo en cada video. Funcionan bien: Minecraft, Subway Surfers, Overcooked, o cualquier gameplay con movimiento continuo.

### 5. Subida a YouTube (opcional)

Para subir automáticamente necesitas credenciales OAuth2:

1. En [Google Cloud Console](https://console.cloud.google.com/) → Credenciales → Crear → ID de cliente OAuth 2.0 → Aplicación de escritorio
2. Descarga el JSON y guárdalo como `client_secrets.json` en la raíz del proyecto
3. La primera vez que corras `upload.py` se abrirá el navegador para autorizar tu cuenta. El token se guarda en `token.json` para las siguientes veces.

### Otras opciones en config.py

```python
REGION_CODE    = "CO"                 # Región trending: CO, MX, ES, US...
VOICE          = "es-MX-JorgeNeural"  # Voz TTS (ver comentarios en config.py)
WHISPER_MODEL  = "base"               # Precisión subtítulos: tiny/base/small/medium
PRIVACY        = "public"             # Privacidad del video: public/private/unlisted
VIDEO_CRF      = 23                   # Calidad de video (18=alta, 28=media)
FONT_SIZE      = 35                   # Tamaño de subtítulos
```

---

## Uso

### Pipeline completo (recomendado)

```bash
python main.py
```

Corre todos los pasos en orden y al final pregunta si quieres subir a YouTube.

### Paso a paso

```bash
python generate.py    # 1. Genera el guion
python audio.py       # 2. Genera el audio
python captions.py    # 3. Genera subtítulos precisos
python render.py      # 4. Renderiza el video
python thumbnail.py   # 5. Genera la miniatura
python upload.py      # 6. Sube a YouTube
```

Cada script detecta automáticamente el archivo más reciente en `output/`, así que puedes correrlos de forma independiente o repetir solo un paso.

---

## Estructura del proyecto

```
ProyectoReddit/
├── config.py          ← Toda tu configuración aquí
├── main.py            ← Runner del pipeline completo
├── generate.py        ← Paso 1: Guion con Gemini
├── audio.py           ← Paso 2: Audio con Edge TTS
├── captions.py        ← Paso 3: Subtítulos con Whisper
├── render.py          ← Paso 4: Video con FFmpeg
├── thumbnail.py       ← Paso 5: Miniatura con Playwright
├── upload.py          ← Paso 6: Subida a YouTube
│
├── assets/
│   ├── avatar.png        ← Foto de perfil de tu canal
│   └── template.html     ← Template HTML de la miniatura (editable)
│
├── gameplay/          ← Tus videos de gameplay (no incluidos en el repo)
├── output/            ← Archivos generados (no incluidos en el repo)
│
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Cómo funciona por dentro

### Generación del guion

El pipeline obtiene los trending de YouTube en tu región y los últimos videos de tus canales de referencia. Con eso construye un prompt para Gemini que le pide replicar el estilo aprendido sobre un tema trending. El guion se genera en dos partes para maximizar la longitud (~1300 palabras / ~10 minutos de video):

```
TÍTULO → GANCHO → CONTEXTO → ANTECEDENTES → DESARROLLO
→ COMPLICACIÓN → CLÍMAX → CONSECUENCIAS → RESOLUCIÓN → REFLEXIÓN → PREGUNTA FINAL
```

### Subtítulos

`captions.py` usa Whisper para transcribir el audio con timestamps a nivel de palabra y los agrupa en bloques de 2, logrando sincronización exacta con la voz.

### Render

FFmpeg combina el gameplay (en loop si es más corto que el audio), la narración y los subtítulos quemados. Salida: H.264 1920×1080, AAC 192k.

### Miniatura

Playwright lanza Chrome headless, carga `assets/template.html` con el título del video inyectado y toma un screenshot de 1280×720. El template es HTML/CSS puro, fácil de personalizar.

---

## APIs y límites gratuitos

| Servicio | Límite gratuito | Uso por video |
|---|---|---|
| YouTube Data API v3 | 10,000 unidades/día | ~150 unidades |
| Google Gemini 2.5 Flash | 500 req/día | 2 req |
| Edge TTS | Ilimitado | — |
| Whisper | Local, sin límite | — |
| YouTube Upload | 6 videos/día* | 1 video |

*El límite de subida aplica a cuentas nuevas. Se amplía con el tiempo o solicitando cuota adicional en Google Cloud.

---

## Personalizar la miniatura

Edita `assets/template.html`. Es HTML/CSS estándar. Las variables que se inyectan automáticamente son:

| Variable | Contenido |
|---|---|
| `{{CHANNEL_HANDLE}}` | Nombre del canal |
| `{{AVATAR_SRC}}` | Ruta a la imagen de perfil |
| `{{BODY_TEXT}}` | Título del video en mayúsculas |
| `{{BG_IMAGE}}` | Imagen de fondo |

---

## Licencia

MIT — úsalo, modifícalo y compártelo libremente.
