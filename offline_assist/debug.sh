#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════
#  Jarvis Debug Script
#  SSH in and run:  bash debug.sh
#  Checks every subsystem without rebooting.
# ═══════════════════════════════════════════════════════════

GREEN="\033[32m"; YELLOW="\033[33m"; RED="\033[31m"; RESET="\033[0m"
OK="${GREEN}✓${RESET}"; WARN="${YELLOW}⚠${RESET}"; FAIL="${RED}✗${RESET}"

echo ""
echo "══════════════════════════════════════════════════"
echo "  Jarvis Debug Checker"
echo "══════════════════════════════════════════════════"
echo ""

# ── Systemd service status ────────────────────────────────
echo "── SYSTEMD SERVICES ─────────────────────────────"
for svc in jarvis pulseaudio bt-speaker-connect; do
    state=$(systemctl is-active "$svc" 2>/dev/null || echo "not-found")
    if   [ "$state" = "active" ];    then echo -e "  $OK  $svc"
    elif [ "$state" = "not-found" ]; then echo -e "  $WARN $svc  (not installed)"
    else                                  echo -e "  $FAIL $svc  ($state)"
    fi
done
echo ""

# ── Bluetooth ─────────────────────────────────────────────
echo "── BLUETOOTH ────────────────────────────────────"
bt_power=$(bluetoothctl show 2>/dev/null | grep "Powered:" | awk '{print $2}')
if [ "$bt_power" = "yes" ]; then
    echo -e "  $OK  Bluetooth adapter powered"
else
    echo -e "  $FAIL Bluetooth adapter off or missing"
fi

bt_devices=$(bluetoothctl devices 2>/dev/null | wc -l)
echo -e "  $OK  Paired devices: $bt_devices"
bluetoothctl devices 2>/dev/null | while read -r line; do
    echo "       $line"
done

connected=$(bluetoothctl info 2>/dev/null | grep "Connected: yes" | wc -l)
if [ "$connected" -gt 0 ]; then
    echo -e "  $OK  Speaker connected"
else
    echo -e "  $WARN No device currently connected (may connect after boot)"
fi
echo ""

# ── PulseAudio sinks ──────────────────────────────────────
echo "── PULSEAUDIO SINKS ─────────────────────────────"
sinks=$(pactl list short sinks 2>/dev/null)
if [ -z "$sinks" ]; then
    echo -e "  $FAIL PulseAudio not running or no sinks"
else
    echo "$sinks" | while read -r line; do
        echo "  $line"
    done
    if echo "$sinks" | grep -qi "bluez"; then
        echo -e "  $OK  Bluetooth sink present"
    else
        echo -e "  $WARN No Bluetooth sink — speaker may not be connected"
    fi
fi
echo ""

# ── Audio input (microphone) ──────────────────────────────
echo "── AUDIO INPUT ──────────────────────────────────"
sources=$(pactl list short sources 2>/dev/null | grep -v "monitor")
if [ -z "$sources" ]; then
    echo -e "  $FAIL No microphone source found"
else
    echo "$sources" | while read -r line; do echo "  $line"; done
    echo -e "  $OK  Microphone source(s) present"
fi
echo ""

# ── GPIO / SPI ────────────────────────────────────────────
echo "── GPIO / SPI ───────────────────────────────────"
if ls /dev/spidev* &>/dev/null; then
    echo -e "  $OK  SPI devices: $(ls /dev/spidev*)"
else
    echo -e "  $FAIL No SPI device — run: sudo raspi-config → Interface → SPI"
fi
if groups | grep -q gpio; then
    echo -e "  $OK  User in gpio group"
else
    echo -e "  $WARN User not in gpio group — run: sudo usermod -aG gpio $USER"
fi
echo ""

# ── Python venv + packages ────────────────────────────────
echo "── PYTHON ENVIRONMENT ───────────────────────────"
VENV="$(dirname "$0")/venv"
if [ -f "$VENV/bin/python" ]; then
    echo -e "  $OK  venv found: $VENV"
    echo -n "  Checking packages... "
    missing=$("$VENV/bin/pip" show pvporcupine vosk pyaudio RPi.GPIO luma.lcd pyttsx3 2>&1 \
              | grep "not found" | wc -l)
    if [ "$missing" = "0" ]; then
        echo -e "${GREEN}all OK${RESET}"
    else
        echo -e "${RED}$missing missing${RESET} — run: venv/bin/pip install -r requirements.txt"
    fi
else
    echo -e "  $FAIL venv not found — run install.sh first"
fi
echo ""

# ── Vosk model ────────────────────────────────────────────
echo "── VOSK MODEL ───────────────────────────────────"
MODEL="$(dirname "$0")/models/vosk-model-small-en-us-0.15"
if [ -d "$MODEL" ]; then
    echo -e "  $OK  Model present: $MODEL"
else
    echo -e "  $FAIL Model missing — rerun install.sh step 4"
fi
echo ""

# ── Log file ──────────────────────────────────────────────
echo "── LOG FILE ─────────────────────────────────────"
LOGFILE="$(dirname "$0")/logs/jarvis.log"
if [ -f "$LOGFILE" ]; then
    lines=$(wc -l < "$LOGFILE")
    size=$(du -sh "$LOGFILE" | cut -f1)
    echo -e "  $OK  $LOGFILE  ($lines lines, $size)"
    echo ""
    echo "  Last 10 log lines:"
    tail -10 "$LOGFILE" | while read -r line; do echo "    $line"; done
else
    echo -e "  $WARN Log file not found — Jarvis has not run yet"
fi
echo ""

# ── Quick TTS test ────────────────────────────────────────
echo "── TTS AUDIO TEST ───────────────────────────────"
echo -e "  Running: espeak 'Jarvis audio test'"
espeak "Jarvis audio test" 2>/dev/null && echo -e "  $OK  espeak ran (check speaker)" \
    || echo -e "  $FAIL espeak failed — check audio setup"
echo ""

echo "══════════════════════════════════════════════════"
echo "  To watch live Jarvis output:"
echo "    journalctl -u jarvis -f"
echo "  Or if running manually:"
echo "    cd $(dirname "$0") && source venv/bin/activate && python main.py"
echo "══════════════════════════════════════════════════"
echo ""
