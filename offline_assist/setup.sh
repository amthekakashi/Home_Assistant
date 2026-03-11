#!/usr/bin/env bash
# Manual dev setup — no systemd. Use install.sh for production.
set -e
sudo apt-get update -y
sudo apt-get install -y python3-pip python3-venv portaudio19-dev \
    libasound2-dev libatlas-base-dev espeak pulseaudio \
    pulseaudio-module-bluetooth libgpiod2
python3 -m venv venv && source venv/bin/activate
pip install --upgrade pip && pip install -r requirements.txt
mkdir -p models logs music_files
wget -q https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip \
    -O /tmp/vosk.zip && unzip -q /tmp/vosk.zip -d models/
echo "Done. Edit config.py then: source venv/bin/activate && python main.py"
