#!/bin/sh
# Mezcla para Reels: la voz SIEMPRE por encima de la música y los efectos.
#   sh reels/mezcla_voz.sh voz.wav salida.wav fondo1.wav [fondo2.wav …]
# voz.wav  = la narración ya montada en la línea de tiempo (una sola pista).
# fondoN   = música, efectos, ambientes (cada uno ya en su sitio en la línea de tiempo).
# Qué hace:
#   voz   → filtro de graves (80 Hz), compresión suave, −16 LUFS (clara y pareja)
#   fondo → todo junto a FONDO_LUFS (−30 por defecto), con limitador en LIMITE_FONDO (−14 dBFS):
#           ningún golpe de efecto puede llegar al nivel de los picos de la voz
#         → se agacha (sidechain) mientras hay voz: unos −8 a −12 dB más
#   mezcla→ limitador final a −1 dBFS. Luego mux.sh normaliza el video a −14 LUFS sin cambiar el balance.
# Al final mide voz y fondo y avisa si el fondo queda a menos de 12 dB de la voz.
# Variables: FONDO_LUFS=-30  LIMITE_FONDO=0.2 (≈ −14 dBFS)
set -e
[ $# -ge 3 ] || { echo "uso: sh reels/mezcla_voz.sh voz.wav salida.wav fondo1.wav [fondo2.wav …]"; exit 1; }
VOZ=$1; OUT=$2; shift 2
FL=${FONDO_LUFS:--30}; LIM=${LIMITE_FONDO:-0.2}
n=$#; ins="-i $VOZ"; pre=""; labs=""; i=1
for f in "$@"; do ins="$ins -i $f"; pre="$pre[$i:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[b$i];"; labs="$labs[b$i]"; i=$((i+1)); done
FC="[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2,loudnorm=I=-16:TP=-2:LRA=7,aresample=48000,asplit=3[v][k][vm];\
${pre}${labs}amix=inputs=$n:normalize=0:duration=longest,loudnorm=I=$FL:TP=-9:LRA=11,aresample=48000,alimiter=limit=$LIM:level=disabled[bl];\
[bl][k]sidechaincompress=threshold=0.01:ratio=12:attack=15:release=400:makeup=1[bd];[bd]asplit=2[bd1][bm];\
[v][bd1]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.89:level=disabled[out]"
T=${TMPDIR:-/tmp}/mezcla_voz.$$; mkdir -p "$T"
# shellcheck disable=SC2086
ffmpeg -hide_banner -loglevel error -y $ins -filter_complex "$FC" \
  -map "[out]" -ar 48000 "$OUT" -map "[vm]" -ar 48000 "$T/v.wav" -map "[bm]" -ar 48000 "$T/b.wav"
lufs() { ffmpeg -hide_banner -nostats -i "$1" -af ebur128 -f null - 2>&1 | sed -n 's/^ *I: *\(-\{0,1\}[0-9.]*\) LUFS/\1/p' | tail -1; }
LV=$(lufs "$T/v.wav"); LB=$(lufs "$T/b.wav")
rm -f "$T/v.wav" "$T/b.wav"; rmdir "$T" 2>/dev/null || true
awk -v v="$LV" -v b="$LB" -v o="$OUT" 'BEGIN{d=v-b; printf "voz %.1f LUFS · fondo %.1f LUFS · la voz va %.1f dB por encima → %s\n", v, b, d, o;
  if (d < 12) print "! el fondo queda cerca de la voz: baja FONDO_LUFS (p. ej. FONDO_LUFS=-34)"}'
