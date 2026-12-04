#!/usr/bin/env bash
# 자막 영상에 음성 트랙을 붙입니다.
#   macOS:  ./tools/add_narration.sh            (say 한국어 음성 Yuna로 SRT 타이밍에 맞춰 합성)
#   직접 녹음: ./tools/add_narration.sh my_voice.m4a
set -euo pipefail
V=simulation/video
IN=$V/HB-EDU_v2_digital_twin_demo.mp4
OUT=$V/HB-EDU_v2_digital_twin_demo_voice.mp4
if [ $# -ge 1 ]; then
  ffmpeg -y -i "$IN" -i "$1" -map 0:v -map 1:a -c:v copy -c:a aac -shortest "$OUT"; exit 0
fi
command -v say >/dev/null || { echo "say(macOS)가 없으면 녹음 파일 경로를 인자로 주세요"; exit 1; }
TMP=$(mktemp -d); i=0; inputs=(); filters=""
# SRT 블록마다 음성을 만들고 시작 시각만큼 지연시켜 합칩니다
python3 - "$V/narration.srt" > "$TMP/cues.tsv" <<'PY'
import sys,re
t=open(sys.argv[1],encoding='utf-8').read().strip().split('\n\n')
for b in t:
    l=b.split('\n'); h,m,s=l[1].split(' --> ')[0].replace(',','.').split(':')
    print(f"{int(h)*3600+int(m)*60+float(s):.3f}\t{' '.join(l[2:])}")
PY
while IFS=$'\t' read -r start text; do
  say -v Yuna -r 190 -o "$TMP/c$i.aiff" "$text"
  inputs+=(-i "$TMP/c$i.aiff"); ms=$(python3 -c "print(int($start*1000))")
  filters+="[$((i+1)):a]adelay=${ms}|${ms}[a$i];"; i=$((i+1))
done < "$TMP/cues.tsv"
mix=$(for k in $(seq 0 $((i-1))); do printf "[a%d]" $k; done)
ffmpeg -y -i "$IN" "${inputs[@]}" -filter_complex "${filters}${mix}amix=inputs=$i:normalize=0[a]" -map 0:v -map "[a]" -c:v copy -c:a aac "$OUT"
echo "→ $OUT"
