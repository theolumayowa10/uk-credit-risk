# Draw the six page backgrounds at 3x from layout.py
cd "$(dirname "$0")"; python3 layout.py bg
for n in 1 2 3 1_dark 2_dark 3_dark; do google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --window-size=1440,1024 --force-device-scale-factor=3 --user-data-dir=/tmp/ch$n --screenshot="$PWD/bg/page${n}_background.png" "file://$PWD/bg/page$n.svg" >/dev/null 2>&1 & done; wait
