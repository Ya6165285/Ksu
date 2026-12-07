# Шаг 2. Расшифровка: режем звук на $PARTS кусков и гоняем whisper параллельно (по 2 потока на кусок).
# 37 минут на Intel 8 ядер ≈ 20 минут. Каждый кусок держи короче ~30 мин работы (лимит фоновых задач).
set -e
S="$(cd "$(dirname "$0")" && pwd)"; . "$S/config.sh"; cd "$M"
D=$(bin/ffprobe -v error -show_entries format=duration -of csv=p=0 audio16.wav)
SEG=$(python3 -c "import math;print(math.ceil($D/$PARTS))")
echo "$SEG" > part_len.txt
bin/ffmpeg -v error -y -i audio16.wav -f segment -segment_time "$SEG" -c copy part%d.wav
i=0
while [ $i -lt "$PARTS" ]; do
  ./whisper.cpp/build/bin/whisper-cli -m "whisper.cpp/models/ggml-$WHISPER_MODEL.bin" -l ru -t 2 -ojf -of "tr$i" -f "part$i.wav" > "w$i.log" 2>&1 &
  i=$((i+1))
done
wait
"$M/venv/bin/python" "$S/tx.py"
