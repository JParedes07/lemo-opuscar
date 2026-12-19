"""Tighten the narration: speed up 10 % (pitch kept) and shorten pauses inside each line.
Writes <film>/voice2/ (wavs, dur.json, warp.json: per line [[old_t, new_t], ...] knots).
usage: .venv/bin/python films/pace.py films/<film>"""
import json, os, sys, subprocess, numpy as np, soundfile as sf
F = sys.argv[1]; SRC = os.path.join(F, 'voice'); DST = os.path.join(F, 'voice2'); os.makedirs(DST, exist_ok=True)
TEMPO = 1.10
def pauses(x, sr, thr_db=-38, min_d=.18):
    w = int(.02 * sr); n = len(x) // w
    db = 20 * np.log10(np.sqrt(np.mean(x[:n * w].reshape(n, w) ** 2, 1)) + 1e-9)
    q = db < (db.max() + thr_db); out = []; i = 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]: j += 1
            if i > 0 and j < n and (j - i) * w / sr >= min_d: out.append((i * w / sr, j * w / sr))
            i = j
        else: i += 1
    return out
dur, warp = {}, {}
for fn in sorted(os.listdir(SRC)):
    if not fn.endswith('.wav'): continue
    id_ = fn[:-4]; x, sr = sf.read(os.path.join(SRC, fn))
    if x.ndim > 1: x = x.mean(1)
    P = pauses(x, sr); keep = []; knots = [[0, 0]]; pos = 0; nt = 0
    for a, b in P:
        d = b - a; nd = min(d, .30 if d > .45 else d * .8)   # sentence pauses → 0.30 s, commas a bit shorter
        keep.append(x[int(pos * sr):int(a * sr)]); nt += (a - pos); knots.append([a, nt])
        c = int((a + d / 2) * sr); h = int(nd / 2 * sr)
        keep.append(x[c - h:c + h] * 0.3); nt += nd; knots.append([b, nt]); pos = b
    keep.append(x[int(pos * sr):]); nt += len(x) / sr - pos; knots.append([len(x) / sr, nt])
    y = np.concatenate(keep); tmp = os.path.join(DST, id_ + '_t.wav'); sf.write(tmp, y, sr)
    out = os.path.join(DST, fn)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af', f'atempo={TEMPO}', out], check=True); os.remove(tmp)
    k = [[round(o, 3), round(n / TEMPO, 3)] for o, n in knots]
    warp[id_] = k; dur[id_] = round(sf.info(out).duration, 3)
    print(id_, round(len(x) / sr, 2), '→', dur[id_], 'pauses', len(P))
json.dump(dur, open(os.path.join(DST, 'dur.json'), 'w')); json.dump(warp, open(os.path.join(DST, 'warp.json'), 'w'))
