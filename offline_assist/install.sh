#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════
#  Jarvis Home Assistant — install script (Trixie-compatible)
#  Run ONCE from inside /home/pi/offline_assistant:
#    sudo bash install.sh
# ═══════════════════════════════════════════════════════════
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PI_USER="${SUDO_USER:-pi}"
PI_HOME="/home/$PI_USER"

echo ""
echo "════════════════════════════════════════════════════"
echo "  Jarvis Home Assistant — Install Script  v6"
echo "════════════════════════════════════════════════════"
echo ""

# ── 1. System packages ────────────────────────────────────
echo "[1/8] Installing system packages..."
apt-get update -y -q

# Detect Debian version and pick the right package names
DEBIAN_VER=$(grep -oP '(?<=VERSION_ID=")[0-9]+' /etc/os-release 2>/dev/null || echo "12")

if [ "$DEBIAN_VER" -ge 13 ]; then
    # Trixie (Debian 13) — libatlas-base-dev renamed, libgpiod2 renamed
    ATLAS_PKG="libatlas3-base"
    GPIOD_PKG="libgpiod-dev"
    echo "  Detected Debian $DEBIAN_VER (Trixie) — using updated package names"
else
    # Bullseye / Bookworm (Debian 11/12)
    ATLAS_PKG="libatlas-base-dev"
    GPIOD_PKG="libgpiod2"
    echo "  Detected Debian $DEBIAN_VER — using standard package names"
fi

apt-get install -y -q \
    python3-pip python3-venv portaudio19-dev \
    libasound2-dev "$ATLAS_PKG" espeak \
    pulseaudio pulseaudio-module-bluetooth \
    "$GPIOD_PKG" bluetooth bluez unzip wget

echo "  ✓ System packages installed"

# ── 2. Bluetooth auto-reconnect ───────────────────────────
echo "[2/8] Configuring Bluetooth auto-reconnect..."
BT_CONF="/etc/bluetooth/main.conf"
if ! grep -q "AutoEnable=true" "$BT_CONF" 2>/dev/null; then
    printf "\n[Policy]\nAutoEnable=true\nReconnectAttempts=7\nReconnectIntervals=1,2,4,8,16,32,64\n" >> "$BT_CONF"
    echo "  ✓ Auto-reconnect configured"
else
    echo "  ✓ Already configured"
fi

# ── 3. Python venv ────────────────────────────────────────
echo "[3/8] Creating Python virtual environment..."
cd "$SCRIPT_DIR"
sudo -u "$PI_USER" python3 -m venv venv
sudo -u "$PI_USER" venv/bin/pip install --upgrade pip -q
echo "  Installing Python packages (this takes a few minutes)..."
sudo -u "$PI_USER" venv/bin/pip install -r requirements.txt -q
echo "  ✓ venv ready"

# ── 4. Vosk model ─────────────────────────────────────────
echo "[4/8] Vosk speech model..."
sudo -u "$PI_USER" mkdir -p "$SCRIPT_DIR/models"
if [ ! -d "$SCRIPT_DIR/models/vosk-model-small-en-us-0.15" ]; then
    echo "  Downloading ~50 MB..."
    wget -q --show-progress \
        https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip \
        -O /tmp/vosk.zip
    sudo -u "$PI_USER" unzip -q /tmp/vosk.zip -d "$SCRIPT_DIR/models/"
    rm /tmp/vosk.zip
    echo "  ✓ Model extracted"
else
    echo "  ✓ Model already present — skipping"
fi

# ── 5. Directories ────────────────────────────────────────
echo "[5/8] Creating runtime directories..."
sudo -u "$PI_USER" mkdir -p "$SCRIPT_DIR/logs" "$SCRIPT_DIR/music_files"
echo "  ✓ logs/  music_files/"

# ── 6. Collect required user inputs ──────────────────────
echo ""
echo "[6/8] Configuration — please enter your details:"
echo ""

read -rp "  Picovoice access key        : " PORCUPINE_KEY
read -rp "  OpenWeatherMap API key      : " WEATHER_KEY
echo ""
echo "  ── Bluetooth Speaker ──────────────────────────────"
echo "  To find your speaker MAC, open another terminal and run:"
echo "    bluetoothctl devices"
echo "  (pair it first if you haven't — see README)"
echo ""
read -rp "  Bluetooth speaker MAC       : " BT_MAC
echo ""
echo "  To find your sink name, connect the speaker then run:"
echo "    pactl list short sinks"
echo "  Look for a line containing 'bluez' and copy that name."
echo "  If unsure just press Enter to keep the default 'bluez_sink'"
echo ""
read -rp "  PulseAudio sink name [bluez_sink]: " BT_SINK
BT_SINK="${BT_SINK:-bluez_sink}"
echo ""

# Patch config.py
sed -i "s|YOUR_PICOVOICE_ACCESS_KEY|$PORCUPINE_KEY|g" "$SCRIPT_DIR/config.py"
sed -i "s|YOUR_OPENWEATHER_API_KEY|$WEATHER_KEY|g"    "$SCRIPT_DIR/config.py"
sed -i "s|XX:XX:XX:XX:XX:XX|$BT_MAC|g"               "$SCRIPT_DIR/config.py"
sed -i "s|BT_SINK            = \"bluez_sink\"|BT_SINK            = \"$BT_SINK\"|g" "$SCRIPT_DIR/config.py"
echo "  ✓ config.py updated"

# Patch bt-speaker-connect.service
sed -i "s|XX:XX:XX:XX:XX:XX|$BT_MAC|g" "$SCRIPT_DIR/systemd/bt-speaker-connect.service"
echo "  ✓ bt-speaker-connect.service updated"

# Trust the speaker MAC so BlueZ reconnects automatically
if [ -n "$BT_MAC" ] && [ "$BT_MAC" != "XX:XX:XX:XX:XX:XX" ]; then
    bluetoothctl trust "$BT_MAC" 2>/dev/null && \
        echo "  ✓ Speaker MAC trusted in bluetoothctl" || \
        echo "  ⚠  bluetoothctl trust failed — pair the speaker first, then re-run"
fi

# ── 7. Systemd services ───────────────────────────────────
echo "[7/8] Installing systemd services..."

# Disable user-session PulseAudio so system-level one takes over
sudo -u "$PI_USER" systemctl --user disable pulseaudio.service 2>/dev/null || true
sudo -u "$PI_USER" systemctl --user disable pulseaudio.socket  2>/dev/null || true

# Install services
cp "$SCRIPT_DIR/systemd/pulseaudio.service"         /etc/systemd/system/pulseaudio.service
cp "$SCRIPT_DIR/systemd/bt-speaker-connect.service" /etc/systemd/system/bt-speaker-connect.service

# Jarvis service — substitute actual user home path
sed "s|/home/pi|$PI_HOME|g" "$SCRIPT_DIR/systemd/jarvis.service" \
    > /etc/systemd/system/jarvis.service

systemctl daemon-reload
systemctl enable pulseaudio.service
systemctl enable bt-speaker-connect.service
systemctl enable jarvis.service
echo "  ✓ All services enabled"

# ── 8. Enable SPI for Nokia display ──────────────────────
echo "[8/8] Enabling SPI interface..."
if raspi-config nonint do_spi 0 2>/dev/null; then
    echo "  ✓ SPI enabled"
else
    echo "  ⚠  raspi-config not available — enable SPI manually:"
    echo "     sudo raspi-config → Interface Options → SPI → Enable"
fi

# ── Done ──────────────────────────────────────────────────
echo ""
echo "════════════════════════════════════════════════════"
echo "  Installation complete!"
echo "════════════════════════════════════════════════════"
echo ""
echo "  ┌─────────────────────────────────────────────────────┐"
echo "  │  NEXT STEPS                                         │"
echo "  │                                                     │"
echo "  │  1. Pair your BT speaker (if not done):             │"
echo "  │       bluetoothctl                                  │"
echo "  │       > power on                                    │"
echo "  │       > scan on                                     │"
echo "  │       > pair AA:BB:CC:DD:EE:FF                      │"
echo "  │       > trust AA:BB:CC:DD:EE:FF                     │"
echo "  │       > connect AA:BB:CC:DD:EE:FF                   │"
echo "  │       > exit                                        │"
echo "  │                                                     │"
echo "  │  2. Start Jarvis now:                               │"
echo "  │       sudo systemctl start jarvis                   │"
echo "  │                                                     │"
echo "  │  3. Watch live output over SSH:                     │"
echo "  │       journalctl -u jarvis -f                       │"
echo "  │                                                     │"
echo "  │  4. Full system check:                              │"
echo "  │       bash debug.sh                                 │"
echo "  │                                                     │"
echo "  │  5. Reboot to test auto-start:                      │"
echo "  │       sudo reboot                                   │"
echo "  └─────────────────────────────────────────────────────┘"
echo ""
