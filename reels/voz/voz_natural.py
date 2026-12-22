"""Narración natural con voces gratuitas (edge-tts). Pipeline estándar de voz para TODAS las cuentas.

    python reels/voz/voz_natural.py films/<video>/lines.json films/<video>/voice --perfil reels/brands/<cuenta>.json

Qué hace, en este orden:
  1. Una sola toma: todo el guion (todas las frases de lines.json) se genera en UNA llamada, así la entonación fluye
     de una frase a la siguiente y no vuelve a «empezar a leer» en cada frase.
  2. La velocidad se fija en la propia voz (perfil voice.rate); nunca se acelera después (nada de atempo: suena metálico).
  3. Pausas cortas, con una ligera variación para que no suene a metrónomo:
        coma ≈ 0,16 s · los demás signos ≈ 0,24 s · nunca más de 0,26 s, para que el conector entre directo en su frase
        «||» en el texto = pausa dramática ≈ 0,85 s (solo retos y revelaciones)
        silencio sin puntuación: como mucho 0,12 s.  Cada pausa varía ±15 % (semilla fija: el mismo texto da lo mismo).
  4. Respiraciones suaves (muy bajas) solo en las pausas largas («||» o "pausa_despues").
     --sin-respiraciones las quita.

lines.json = [{"id": "l0", "text": "...", "say": "(opcional: texto a leer si difiere)", "pausa_despues": 0.6 (opcional)}, ...]
  Escribe el guion como se habla: frases unidas con conectores, signos de puntuación reales (son los que dan las pausas)
  y «||» donde quieras un silencio de suspense. «||» no aparece en los subtítulos si usas "text" sin él y "say" con él.

Salida en out_dir:
  <id>.wav       cada frase, 24 kHz mono (empieza con su respiración si sigue a una pausa larga)
  dur.json       {id: segundos}
  words.json     {id: [[palabra, inicio, fin], ...]}  (tiempos dentro de <id>.wav, para subtítulos y animación)
  gaps.json      {id: pausa recomendada ANTES de esa frase}: úsala como hueco en la línea de tiempo del video
  full.wav + timeline.json   la narración completa ya montada con esas pausas y {id: inicio} (para videos que la usan tal cual)
Necesita internet (servicio de Microsoft; funciona en la nube y en el PC; en la nube exporta SSL_CERT_FILE=~/.ccr/ca-bundle.crt). Sin red: core/tts/tts.py (Kokoro) como respaldo.
"""
import sys, os, re, json, io, asyncio, argparse, hashlib, unicodedata, subprocess
import numpy as np, soundfile as sf

SR = 24000
PAUSA = {',': .16, ';': .24, ':': .24, '.': .24, '?': .24, '!': .24, '¿': 0, '¡': 0, '…': .24, '—': .24, '–': .24}
DRAMA = .85; SIN_PUNT = .12; FIN_FRASE_MIN = .24; PAUSA_MAX = .26   # tope de toda pausa que no sea dramática


def norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if c.isalnum() and unicodedata.category(c) != 'Mn')


async def tts(text, voice, rate, pitch):
    import ssl, edge_tts, edge_tts.communicate as ec
    kw = dict(rate=rate, pitch=pitch)
    proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
    if proxy: kw['proxy'] = proxy                                           # nube: salida por el proxy
    ca = os.environ.get('SSL_CERT_FILE')
    if ca and hasattr(ec, '_SSL_CTX'): ec._SSL_CTX = ssl.create_default_context(cafile=ca)
    try: c = edge_tts.Communicate(text, voice, boundary='WordBoundary', **kw)
    except TypeError: c = edge_tts.Communicate(text, voice, **kw)
    audio, words = bytearray(), []
    async for ch in c.stream():
        if ch['type'] == 'audio': audio += ch['data']
        elif ch['type'] == 'WordBoundary': words.append([ch['text'], ch['offset'] / 1e7, (ch['offset'] + ch['duration']) / 1e7])
    if not audio: raise RuntimeError('el servicio no devolvió audio')
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-ac', '1', '-ar', str(SR), '-f', 'f32le', 'pipe:1'],
                       input=bytes(audio), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy(), words


def align(words, text):
    """Para cada palabra de edge-tts: dónde está en el texto, la puntuación que la sigue y si hay «||» después."""
    out, pos = [], 0
    for w, a, b in words:
        k = norm(w); m = None
        for i in range(pos, min(len(text), pos + 300)):
            if text[i].isalnum() and (i == 0 or not text[i - 1].isalnum()):
                j, acc = i, ''
                while j < len(text) and len(acc) < len(k) and (text[j].isalnum() or text[j] in "'-"):
                    acc += norm(text[j]); j += 1
                if acc == k: m = (i, j); break
        if m is None: out.append([w, a, b, '', False, pos]); continue
        j, p = m[1], ''
        while j < len(text) and not text[j].isalnum(): p += text[j]; j += 1
        pos = m[1]; out.append([w, a, b, p.replace(' ', ''), '||' in p, m[0]])
    return out


def silence_span(x, a, b):
    """Tramo silencioso más largo entre a y b (segundos) → (s0, s1) en muestras, o el punto de menor energía."""
    s0, s1 = max(0, int((a - .03) * SR)), min(len(x), int((b + .03) * SR))
    if s1 - s0 < int(.01 * SR): m = (s0 + s1) // 2; return m, m
    w = int(.005 * SR); seg = x[s0:s1]; n = max(1, len(seg) // w)
    db = 20 * np.log10(np.sqrt(np.mean(seg[:n * w].reshape(n, w) ** 2, 1)) + 1e-9)
    q = db < (20 * np.log10(np.abs(x).max() + 1e-9) - 42)
    best, i = (0, 0), 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]: j += 1
            if j - i > best[1] - best[0]: best = (i, j)
            i = j
        else: i += 1
    if best[1] - best[0] < 2:
        m = s0 + int(np.argmin(db)) * w + w // 2; return m, m
    return s0 + best[0] * w + w // 2, s0 + best[1] * w - w // 2


def breath(rng, dur, level):
    """Inspiración suave: ruido filtrado (banda 350–2400 Hz) con envolvente que sube y cae."""
    n = int(dur * SR); x = rng.standard_normal(n + 512)
    f = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR)
    f *= np.exp(-((np.log(fr + 1) - np.log(1150)) / .75) ** 2)   # campana en torno a 1,1 kHz
    x = np.fft.irfft(f, len(x))[:n]
    t = np.linspace(0, 1, n); env = np.sin(np.pi * t ** .7) ** 1.5
    x *= env; return (x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * level).astype(np.float32)


def fade(x, n=int(.008 * SR)):
    x = x.copy(); n = min(n, len(x) // 2)
    if n: x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    return x


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('lines'); ap.add_argument('out')
    ap.add_argument('--perfil'); ap.add_argument('--voice'); ap.add_argument('--rate'); ap.add_argument('--pitch')
    ap.add_argument('--sin-respiraciones', action='store_true')
    a = ap.parse_args()
    V = json.load(open(a.perfil, encoding='utf-8')).get('voice', {}) if a.perfil else {}
    voice = a.voice or V.get('voice', 'es-MX-JorgeNeural'); rate = a.rate or V.get('rate', '+0%'); pitch = a.pitch or V.get('pitch', '+0Hz')
    if V.get('tempo', 1) != 1: print('aviso: el perfil tiene "tempo"; aquí no se acelera después: ajusta "rate"')
    L = json.load(open(a.lines, encoding='utf-8')); os.makedirs(a.out, exist_ok=True)
    spoken = [l.get('say', l['text']).strip() for l in L]
    marked = ' '.join(spoken)                                   # con «||», para saber dónde van las pausas dramáticas
    starts = np.cumsum([0] + [len(s) + 1 for s in spoken])[:-1]  # inicio de cada frase en «marked»
    tts_text = re.sub(r'\s*\|\|\s*', ' ', marked).strip()

    key = hashlib.sha1(json.dumps([tts_text, voice, rate, pitch]).encode()).hexdigest()[:12]
    cache = os.path.join(a.out, '.cache'); os.makedirs(cache, exist_ok=True)
    cw, cj = os.path.join(cache, key + '.wav'), os.path.join(cache, key + '.json')
    if os.path.exists(cw) and os.path.exists(cj): x, _ = sf.read(cw, dtype='float32'); words = json.load(open(cj))
    else:
        for k in range(4):
            try: x, words = asyncio.run(tts(tts_text, voice, rate, pitch)); break
            except Exception as e:
                print('reintento', k + 1, e)
                if k == 3: sys.exit('sin voz: no se pudo contactar con edge-tts (¿hay internet?)')
        sf.write(cw, x, SR); json.dump(words, open(cj, 'w'))

    W = [w[:5] + [int(np.searchsorted(starts, w[5], 'right') - 1)] for w in align(words, marked)]
    rng = np.random.default_rng(int(key, 16) % 2 ** 32); jit = lambda: rng.uniform(.85, 1.15)
    lvl = float(np.sqrt(np.mean(x[np.abs(x) > .02] ** 2))) * 10 ** (-27 / 20)   # respiración ≈ 27 dB bajo la voz
    lines = {l['id']: {'parts': [], 'words': [], 't': 0.0, 'gap': 0.0} for l in L}
    for li, l in enumerate(L):                                   # tras una pausa larga, la frase empieza con una inspiración
        larga = li and (float(L[li - 1].get('pausa_despues', 0)) >= .4 or spoken[li - 1].endswith('||') or l.get('say', l['text']).strip().startswith('||'))
        if larga and not a.sin_respiraciones:
            b = breath(rng, rng.uniform(.2, .28), lvl); D = lines[l['id']]
            D['parts'] += [b, np.zeros(int(.05 * SR), np.float32)]; D['t'] = len(b) / SR + .05
    stats = []; s_prev = int(max(0, W[0][1] - .03) * SR)
    for i, (w, wa, wb, punct, drama, li) in enumerate(W):
        D = lines[L[li]['id']]; nxt = W[i + 1] if i + 1 < len(W) else None
        end_line = nxt is None or nxt[5] != li
        s0, s1 = (min(len(x), int((wb + .12) * SR)),) * 2 if nxt is None else silence_span(x, wb, nxt[1])
        off = D['t'] - s_prev / SR
        D['words'].append([w, round(wa + off, 3), round(wb + off, 3)])
        p = max([PAUSA.get(c, 0) for c in punct] + [0])
        if end_line:                                             # fin de frase: el silencio va a gaps.json, no dentro del wav
            seg = x[s_prev:s0]; D['parts'].append(fade(seg)); D['t'] += len(seg) / SR
            if nxt is not None:
                g = float(L[li].get('pausa_despues', 0)) or (DRAMA * jit() if drama else min(PAUSA_MAX, max(FIN_FRASE_MIN, p) * jit()))
                lines[L[nxt[5]]['id']]['gap'] = round(g, 3); stats.append(g); s_prev = s1
            continue
        if p or drama or s1 - s0 > int(.03 * SR):               # pausa dentro de la frase
            T = DRAMA * jit() if drama else (min(PAUSA_MAX, p * jit()) if p else min((s1 - s0) / SR, SIN_PUNT))
            seg = x[s_prev:s0]; D['parts'].append(fade(seg)); D['t'] += len(seg) / SR
            sil = np.zeros(int(T * SR), np.float32)
            if T >= .4 and not a.sin_respiraciones:
                b = breath(rng, min(.3, T - .14) * rng.uniform(.8, 1), lvl); o = len(sil) - len(b) - int(.04 * SR); sil[o:o + len(b)] += b
            D['parts'].append(sil); D['t'] += T; s_prev = s1
            if p or drama: stats.append(T)

    dur, wj, gaps, tl, full, t = {}, {}, {}, {}, [], 0.0
    for l in L:
        D = lines[l['id']]; y = np.concatenate(D['parts']).astype(np.float32)
        sf.write(os.path.join(a.out, l['id'] + '.wav'), y, SR)
        dur[l['id']] = round(len(y) / SR, 3); wj[l['id']] = [[w, max(0.0, a_), min(b_, dur[l['id']])] for w, a_, b_ in D['words']]; gaps[l['id']] = D['gap']
        if full: full.append(np.zeros(int(D['gap'] * SR), np.float32)); t += D['gap']
        tl[l['id']] = round(t, 3); full.append(y); t += len(y) / SR
    sf.write(os.path.join(a.out, 'full.wav'), np.concatenate(full), SR)
    for n, o in (('dur', dur), ('words', wj), ('gaps', gaps), ('timeline', tl)):
        json.dump(o, open(os.path.join(a.out, n + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    s = np.array(stats)
    print(f'{voice} {rate}: {len(L)} frases, {t:.1f} s, {len(W)}/{len(words)} palabras alineadas')
    print(f'pausas: {len(s)} (mín {s.min():.2f} · mediana {np.median(s):.2f} · máx {s.max():.2f} s, {len(np.unique(np.round(s, 2)))} valores distintos)')


main()
