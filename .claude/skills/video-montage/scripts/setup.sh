# Шаг 1. Установка всего нужного в $M (ничего не ставит в систему). zsh/bash: sh setup.sh
set -e
S="$(cd "$(dirname "$0")" && pwd)"; . "$S/config.sh"
mkdir -p "$M/bin" && cd "$M"
# ffmpeg/ffprobe — статические сборки для macOS Intel (evermeet.cx больше не отдаёт по API).
# Для Apple Silicon замени amd64 на arm64. Для Linux: apt install ffmpeg и симлинки в $M/bin.
if [ ! -x bin/ffmpeg ]; then
  curl -sL -o bin/ff.zip https://ffmpeg.martin-riedl.de/redirect/latest/macos/amd64/release/ffmpeg.zip
  curl -sL -o bin/fp.zip https://ffmpeg.martin-riedl.de/redirect/latest/macos/amd64/release/ffprobe.zip
  (cd bin && unzip -o -q ff.zip && unzip -o -q fp.zip && rm ff.zip fp.zip && xattr -c ffmpeg ffprobe 2>/dev/null || true)
fi
# Python-окружение. pip обязательно обновить: старый pip 21 начинает собирать пакеты из исходников и виснет.
# OpenCV строго < 5: в 5.x нет cv2.CascadeClassifier.
[ -x venv/bin/python ] || python3 -m venv venv
./venv/bin/python -m pip -q install -U pip
./venv/bin/pip -q install --only-binary=:all: cmake numpy pillow "opencv-python-headless<5"
# whisper.cpp — локальная расшифровка (без интернета и без ключей)
[ -d whisper.cpp ] || git clone -q --depth 1 https://github.com/ggml-org/whisper.cpp
(cd whisper.cpp && ../venv/bin/cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_METAL=OFF >/dev/null && ../venv/bin/cmake --build build -j 8 --config Release --target whisper-cli >/dev/null)
[ -f "whisper.cpp/models/ggml-$WHISPER_MODEL.bin" ] || (cd whisper.cpp && sh ./models/download-ggml-model.sh "$WHISPER_MODEL" >/dev/null)
# Звук 16 кГц моно для расшифровки и поиска пауз
[ -f audio16.wav ] || bin/ffmpeg -v error -y -i "$SRC" -map 0:a:0 -ac 1 -ar 16000 audio16.wav
echo DONE
