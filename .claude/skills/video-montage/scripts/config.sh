# Настройки монтажа. Подключается из остальных скриптов: source config.sh
# Поменяй под новый ролик.
export M="${M:-$HOME/Downloads/montage}"                          # рабочая папка (бинарники, расшифровка, сегменты)
export SRC="${SRC:-$HOME/Downloads/девушка на миллион.mov}"       # исходное видео
export CANVAS="${CANVAS:-$M/canvas}"                              # фоны S01.png..SNN.png из canvas.js
export OUT="${OUT:-$HOME/Downloads/Монтаж.mp4}"                   # готовый ролик
export WHISPER_MODEL="${WHISPER_MODEL:-small}"                    # small — норм для русского; base быстрее, хуже
export PARTS="${PARTS:-4}"                                        # на сколько кусков резать звук для параллельной расшифровки
