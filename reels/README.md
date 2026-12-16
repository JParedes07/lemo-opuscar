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

### Voz siempre por encima
- Voz pausada, clara y natural: Jorge `es-MX-JorgeNeural` a `-12%`, compresión suave (no aplastarla).
- Bajo la voz, la música baja ~13 dB y los efectos y el ambiente ~16 dB; el ducking empieza 0,3 s antes de cada frase.
- Comprobación en `mix.py`: en cada frase la voz debe quedar ≥ 12 dB sobre todo lo demás en promedio y ≥ 8 dB en el peor tramo de 50 ms; si no, la mezcla falla.

## 3. Portada
Cada Reel abre con la portada fija (título + mensaje principal) **leída en voz** (frase `l0` en `lines.json`; la portada dura lo que esa frase + ~0,5 s, mínimo 4 s): el gancho es la voz, no se espera que el usuario lea. Luego sigue la historia; ese primer cuadro sirve como portada al subirlo. Para la imagen aparte, renderiza un cuadro con `?poster=1` (la página dibuja el título grande) y guárdalo como `poster.jpg`. Mantén el título dentro del recorte 3:4 del perfil (entre y=240 y y=1680).

## 4. Marca de agua por cuenta
Cada cuenta tiene un archivo en `reels/brands/<cuenta>.json`:

```json
{ "name": "Moralejas en Óleo", "handle": "@moralejasenoleo", "logo": null,
  "position": "center", "opacity": 0.45, "size": 40, "color": "auto", "shadow": true }
```

- `logo`: ruta a un PNG (por ejemplo el avatar del zorro), relativa al archivo de la marca; se dibuja en círculo junto al @.
- `position`: `center` (por defecto y regla de la cuenta: la marca va siempre en el centro del cuadro, semitransparente), `top-center`, `top-left`, `top-right` o `bottom-center`.
- `color`: `auto` elige tinta oscura o clara según el fondo detrás de la marca.

Aplicar (video o portada):

```sh
python reels/watermark.py films/<nombre>/<nombre>.mp4 reels/brands/moralejasenoleo.json salida/<nombre>_moralejasenoleo.mp4
python reels/watermark.py films/<nombre>/poster.jpg   reels/brands/moralejasenoleo.json salida/portada_<nombre>.jpg
```

Para otra cuenta, copia el JSON con otro nombre y cambia `handle` (y `logo`). El mismo master sale marcado para cada cuenta.
