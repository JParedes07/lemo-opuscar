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

## 4. Perfil de cada cuenta
Todo lo que cambia de una cuenta a otra vive en **un solo archivo**: `reels/brands/<cuenta>.json`. El motor, las herramientas y las reglas de esta guía son comunes. Ejemplo completo: [`brands/moralejasenoleo.json`](brands/moralejasenoleo.json).

| Bloque | Qué fija |
|---|---|
| `account`, `name`, `handle`, `content` | Quién es la cuenta y de qué trata |
| `watermark` | Marca de agua (la lee `watermark.py`) |
| `style` | Estilo visual de `styles/` (`slug`) y rasgos propios de la cuenta |
| `format` | Tamaño, duración, portada leída en voz, subtítulos |
| `voice` | Motor, voz, velocidad y tono de la narración |
| `music` | Tipo de música de fondo, regla de efectos y mezcla (voz ≥ 12 dB por encima) |
| `caption` | Tono del texto, estructura, emoji y hashtags base |
| `delivery` | Carpeta y archivos de cada entrega |

Antes de producir un video, abre el perfil de la cuenta y sigue sus valores; lo que no esté en el perfil lo decide la historia.

### Marca de agua
- `watermark.logo`: ruta a un PNG (por ejemplo el avatar del zorro), relativa al archivo del perfil; se dibuja en círculo junto al @.
- `watermark.position`: `center` (por defecto y regla general: la marca va siempre en el centro del cuadro, semitransparente), `top-center`, `top-left`, `top-right` o `bottom-center`.
- `watermark.color`: `auto` elige tinta oscura o clara según el fondo detrás de la marca.

Aplicar (video o portada):

```sh
python reels/watermark.py films/<nombre>/<nombre>.mp4 reels/brands/moralejasenoleo.json salida/<nombre>_moralejasenoleo.mp4
python reels/watermark.py films/<nombre>/poster.jpg   reels/brands/moralejasenoleo.json salida/portada_<nombre>.jpg
```

## 5. Trabajar con varias cuentas
- **Un perfil por cuenta.** Para una cuenta nueva copia [`brands/_plantilla.json`](brands/_plantilla.json) a `brands/<cuenta>.json`, rellena cada `<…>` y borra las claves `_ayuda`.
- **Una carpeta por cuenta** en los archivos del proyecto: `reels/<cuenta>/<video>/` (por ejemplo `reels/moralejasenoleo/prometeo/`), con el video marcado, la portada, `subtitles_es.srt`, `publicacion_instagram.md` y la fuente.
- **Una sola carpeta por video, sin carpetas de versiones.** Nada de `-v2`, `-v3`, `-monigotes` ni copias por estilo o voz: cada revisión sobrescribe los archivos de `reels/<cuenta>/<video>/` con el mismo nombre (en los archivos del proyecto y en la carpeta del PC). Si se prueba otro estilo o voz, al decidir queda solo la versión elegida en esa carpeta. Las versiones viejas solo se guardan si se piden, y entonces van a una subcarpeta `_archivo/` dentro de la del video.
- **Un hilo por video**, nombrando la cuenta en el pedido: "Prometeo para @moralejasenoleo". Si el pedido no nombra la cuenta, se usa la última con la que se trabajó y se dice cuál.
- El mismo master puede salir para otra cuenta: basta con volver a aplicar la marca con el otro perfil (si comparten estilo y voz).
