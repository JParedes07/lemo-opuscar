# Reels para Instagram con Lemo-Opuscar

Guía corta para producir un Reel (9:16, 1080×1920) con gancho, voz en español, moraleja, portada y marca de agua de la cuenta.

## 1. Formato
- Pasa `--size 1080x1920` a **todas** las herramientas de render (`still.mjs`, `video.mjs`, `events.mjs`, `readcheck.mjs`) y dibuja la página desde `innerWidth × innerHeight`.
- Zonas seguras de Instagram: nada importante en el 12 % superior (cabecera), en la columna derecha entre el 55 % y el 90 % (botones) ni en el 22 % inferior (texto del post).
- Gancho en el primer segundo: muestra el final o lanza una pregunta. Duración ideal 30–45 s.
- Subtítulos grandes (≥ 60 px), máximo 2 líneas, en el papel vacío entre el 18 % y el 34 % de la altura.

## 2. Voz en español
- En tu PC (con internet): `.venv/Scripts/python core/tts/tts_zh.py lines.json voz/ --voice es-MX-JorgeNeural` (edge-tts; también `es-MX-DaliaNeural`, `es-ES-AlvaroNeural`…).
- Sin internet: `core/tts/tts.py` con `"lang": "es"` y voz `em_alex`, `ef_dora` o `em_santa` (Kokoro).
- Verifica: `core/tts/asr_check.py lines.json voz/ --lang es`.

## 3. Portada
Renderiza un cuadro final con `?poster=1` (la página dibuja el título grande) y guárdalo como `poster.jpg`. Mantén el título dentro del recorte 3:4 del perfil (entre y=240 y y=1680).

## 4. Marca de agua por cuenta
Cada cuenta tiene un archivo en `reels/brands/<cuenta>.json`:

```json
{ "name": "Moralejas en Óleo", "handle": "@moralejasenoleo", "logo": null,
  "position": "top-left", "opacity": 0.7, "size": 40, "color": "auto", "shadow": true }
```

- `logo`: ruta a un PNG (por ejemplo el avatar del zorro), relativa al archivo de la marca; se dibuja en círculo junto al @.
- `position`: `top-left`, `top-right` o `bottom-center` (todas fuera de la interfaz de Reels).
- `color`: `auto` elige tinta oscura o clara según el fondo detrás de la marca.

Aplicar (video o portada):

```sh
python reels/watermark.py films/<nombre>/<nombre>.mp4 reels/brands/moralejasenoleo.json salida/<nombre>_moralejasenoleo.mp4
python reels/watermark.py films/<nombre>/poster.jpg   reels/brands/moralejasenoleo.json salida/portada_<nombre>.jpg
```

Para otra cuenta, copia el JSON con otro nombre y cambia `handle` (y `logo`). El mismo master sale marcado para cada cuenta.
