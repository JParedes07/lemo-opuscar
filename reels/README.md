# Reels para Instagram con Lemo-Opuscar

Guía corta para producir un Reel (9:16, 1080×1920) con gancho, voz en español, moraleja, portada y marca de agua de la cuenta.

## 0. Cómo trabajar cada video
- **Plan y tiempo primero.** Antes de empezar, di en una o dos frases qué harás y cuánto tardará, incluido el render (el óleo tarda mucho más que los monigotes). Mientras trabajas, avisa en una línea al empezar una parte importante, al cambiar de plan o al lanzar algo lento.
- **Haz que lo visual se vea mejor.** Personajes de cuerpo completo (brazos, piernas, pies, cara) que actúan, cámara y ambiente siempre en movimiento, y transiciones conectadas: los mismos objetos y personajes pasan de una escena a otra, sin cortes bruscos. Figuras incompletas o planos quietos no se entregan.
- **Lo que dice la voz es lo que se ve**, y desde el mismo punto de vista. Si la historia entra en un sitio o pasa detrás de algo, la cámara va allí o se muestra el interior. Compara cada frase con su plano antes del render final.
- **Fuentes siempre.** Guarda las fuentes de la historia o de los datos y decláralas en el texto de la publicación, y también en el PDF si lo hay.

## 1. Formato
- Pasa `--size 1080x1920` a **todas** las herramientas de render (`still.mjs`, `video.mjs`, `events.mjs`, `readcheck.mjs`) y dibuja la página desde `innerWidth × innerHeight`.
- Zonas seguras de Instagram: nada importante en el 12 % superior (cabecera), en la columna derecha entre el 55 % y el 90 % (botones) ni en el 22 % inferior (texto del post).
- Gancho en el primer segundo: muestra el final o lanza una pregunta. Duración: la del perfil de la cuenta (`format.duration_s`).
- Subtítulos grandes (≥ 60 px), máximo 2 líneas, en el papel vacío entre el 18 % y el 34 % de la altura.

## 2. Voz en español (natural, solo voces gratuitas)
**Toda voz de cualquier cuenta se genera con [`voz/voz_natural.py`](voz/voz_natural.py).** Nada de generar frase por frase ni de acelerar o recortar pausas después (el antiguo `pace.py` queda retirado: aplanaba todas las pausas a ~0,25 s y sonaba a dictado).

```sh
# en la nube: export SSL_CERT_FILE=~/.ccr/ca-bundle.crt   (en el PC no hace falta)
python reels/voz/voz_natural.py films/<video>/lines.json films/<video>/voice --perfil reels/brands/<cuenta>.json
```

Qué hace y por qué suena más humano:
1. **Una sola toma**: todo el guion en una llamada, así la entonación fluye entre frases y no «vuelve a empezar a leer» en cada una.
2. **La velocidad va en la voz** (`voice.rate` del perfil); nunca `atempo` ni aceleraciones después (suenan metálicas).
3. **Pausas cortas, con variación** (±15 %): coma ≈ 0,16 s, punto ≈ 0,24 s y nunca más de 0,26 s entre frases, para que el conector entre directo en la suya. Solo `||` en el texto abre un silencio de suspense ≈ 0,85 s, reservado para retos y revelaciones.
4. **Respiraciones suaves** solo en las pausas largas (≈ 27 dB bajo la voz; `--sin-respiraciones` las quita).

**Antes de la voz, el guion:** se redacta siempre con [`voz/GUION.md`](voz/GUION.md) (frases cortas y variadas, de tú, conectores hablados, números como se dicen, puntuación que dirige la voz). Resumen:
- Como se habla: frases unidas con conectores («y ojo», «así que», «pero»), segunda persona, frases de largo variado.
- La puntuación manda en las pausas: pon comas donde se respira, `?` en las preguntas, `…` para dejar algo en el aire, `||` para el suspense, y ninguna coma ni `…` justo después de un conector. Si `||` no debe verse en los subtítulos, ponlo solo en `"say"`.
- `"pausa_despues": 0.8` en una frase fuerza el silencio que la sigue (solo para un reto o una revelación).

Salida en `voice/`: `<id>.wav` por frase, `dur.json`, `words.json` (tiempos de cada palabra, para subtítulos y animación), **`gaps.json`** (pausa natural antes de cada frase: úsala como hueco en la línea de tiempo en vez de huecos fijos) y `full.wav` + `timeline.json` (la narración ya montada). Solo una cuenta atrás o una revelación suma tiempo a `gaps.json`; un cambio de escena no alarga la pausa.

- Sin internet: `core/tts/tts.py` con `"lang": "es"` y voz `em_alex`, `ef_dora` o `em_santa` (Kokoro).
- Verifica: `core/tts/asr_check.py lines.json voice/ --lang es`.

### Voz siempre por encima
- Voz clara y natural: Jorge `es-MX-JorgeNeural` a la velocidad del perfil de la cuenta, compresión suave (no aplastarla).
- Bajo la voz, la música baja ~13 dB y los efectos y el ambiente ~16 dB; el ducking empieza 0,3 s antes de cada frase.
- Comprobación en `mix.py`: en cada frase la voz debe quedar ≥ 12 dB sobre todo lo demás en promedio y ≥ 8 dB en el peor tramo de 50 ms; si no, la mezcla falla.

## 3. Portada
Cada Reel abre con la portada fija (título + mensaje principal) **leída en voz** (frase `l0` en `lines.json`; la portada dura lo que esa frase + ~0,5 s, mínimo 4 s): el gancho es la voz, no se espera que el usuario lea. Luego sigue la historia; ese primer cuadro sirve como portada al subirlo. Para la imagen aparte, renderiza un cuadro con `?poster=1` (la página dibuja el título grande) y guárdalo como `poster.jpg`. Mantén el título dentro del recorte 3:4 del perfil (entre y=240 y y=1680).

### Cierre
Todo video termina con una despedida hablada de unos 4 s: la frase de `closing.say` del perfil, con el logo, el @ y un botón «Seguir» animado en pantalla, mientras la música sube un poco. Si hay guía en PDF propia, antes va «Comenta PALABRA y te envío el PDF».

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
| `closing` | Frase de despedida y lo que se ve en el cierre |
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
- **Copia en el PC.** Un video no está terminado hasta que su carpeta completa (video, portada, subtítulos, publicación, fuente y PDF si lo hay) está también en la carpeta `VideoStudios\reels\<cuenta>\<video>\` del PC. Si el PC no está conectado al entregar, pide la conexión. Vale igual después de cada corrección.
- **Un hilo por video**, nombrando la cuenta en el pedido: "Prometeo para @moralejasenoleo". Si el pedido no nombra la cuenta, se usa la última con la que se trabajó y se dice cuál.
- El mismo master puede salir para otra cuenta: basta con volver a aplicar la marca con el otro perfil (si comparten estilo y voz).
