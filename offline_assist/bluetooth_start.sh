#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════
#  bluetooth_start.sh
#  Creates and starts only the services needed for Bluetooth audio
#  Run once:  sudo bash bluetooth_start.sh
# ═══════════════════════════════════════════════════════════════
set -e

GREEN="\033[32m"; YELLOW="\033[33m"; RED="\033[31m"; RESET="\033[0m"
OK="${GREEN}✓${RESET}"; WARN="${YELLOW}⚠${RESET}"; FAIL="${RED}✗${RESET}"

PI_USER="${SUDO_USER:-pi}"

echo ""
echo "════════════════════════════════════════════"
echo "  Jarvis — Bluetooth Audio Setup"
echo "════════════════════════════════════════════"
echo ""

# ── 1. Install required packages ─────────────────────────────
echo "[1/5] Installing Bluetooth audio packages..."
apt-get install -y -q \
    bluez \
    pulseaudio \
    pulseaudio-module-bluetooth \
    bluetooth
echo -e "  $OK Packages installed"

# ── 2. Configure Bluetooth auto-enable + reconnect ───────────
echo "[2/5] Configuring Bluetooth auto-reconnect..."
BT_CONF="/etc/bluetooth/main.conf"
if ! grep -q "AutoEnable=true" "$BT_CONF" 2>/dev/null; then
    printf "\n[Policy]\nAutoEnable=true\nReconnectAttempts=7\nReconnectIntervals=1,2,4,8,16,32,64\n" >> "$BT_CONF"
    echo -e "  $OK Auto-reconnect written to $BT_CONF"
else
    echo -e "  $OK Already configured"
fi

# ── 3. Create PulseAudio system service ──────────────────────
echo "[3/5] Creating PulseAudio service..."

# Disable the user-session PulseAudio (conflicts with system service)
sudo -u "$PI_USER" systemctl --user disable pulseaudio.service 2>/dev/null || true
sudo -u "$PI_USER" systemctl --user disable pulseaudio.socket  2>/dev/null || true
sudo -u "$PI_USER" systemctl --user stop    pulseaudio.service 2>/dev/null || true

cat > /etc/systemd/system/pulseaudio.service << 'EOF'
[Unit]
Description=PulseAudio Sound Server
After=bluetooth.target
Wants=bluetooth.target

[Service]
Type=simple
User=pi
ExecStart=/usr/bin/pulseaudio --daemonize=no --log-target=journal
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
EOF

echo -e "  $OK /etc/systemd/system/pulseaudio.service created"

# ── 4. Ask for speaker MAC and create BT connect service ─────
echo "[4/5] Bluetooth speaker connect service..."
echo ""
echo "  Run this in another terminal to find your speaker MAC:"
echo "    bluetoothctl devices"
echo ""
read -rp "  Enter speaker MAC address (or press Enter to skip): " BT_MAC

if [ -n "$BT_MAC" ] && [ "$BT_MAC" != "" ]; then
    # Trust the MAC so it auto-reconnects
    bluetoothctl trust "$BT_MAC" 2>/dev/null && \
        echo -e "  $OK Trusted $BT_MAC" || \
        echo -e "  $WARN Could not trust — pair the speaker first"

    cat > /etc/systemd/system/bt-speaker-connect.service << EOF
[Unit]
Description=Connect Bluetooth Speaker on Boot
After=bluetooth.target
Wants=bluetooth.target

[Service]
Type=oneshot
User=pi
ExecStart=/usr/bin/bluetoothctl connect $BT_MAC
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF
    echo -e "  $OK /etc/systemd/system/bt-speaker-connect.service created (MAC: $BT_MAC)"
else
    echo -e "  $WARN Skipped — create bt-speaker-connect.service manually later"
fi

# ── 5. Enable and start everything ───────────────────────────
echo "[5/5] Enabling and starting services..."
systemctl daemon-reload

# bluetooth (base service)
systemctl enable bluetooth
systemctl restart bluetooth
echo -e "  $OK bluetooth started"

# PulseAudio
systemctl enable pulseaudio.service
systemctl restart pulseaudio.service
sleep 2
if systemctl is-active --quiet pulseaudio.service; then
    echo -e "  $OK pulseaudio started"
else
    echo -e "  $WARN pulseaudio did not start — check: journalctl -u pulseaudio -n 20"
fi

# BT speaker connect (only if MAC was provided)
if [ -n "$BT_MAC" ]; then
    systemctl enable bt-speaker-connect.service
    systemctl start  bt-speaker-connect.service || true
    sleep 3
    # Check if sink appeared
    SINK=$(pactl list short sinks 2>/dev/null | grep -i bluez | head -1 | awk '{print $2}')
    if [ -n "$SINK" ]; then
        echo -e "  $OK Speaker connected — sink: $SINK"
        pactl set-default-sink "$SINK"
        echo -e "  $OK Default audio sink set to $SINK"
        # Quick audio test
        echo ""
        echo "  Testing audio output..."
        espeak-ng "Bluetooth connected" 2>/dev/null && \
            echo -e "  $OK Audio test sent — did you hear it?" || \
            echo -e "  $WARN espeak-ng test failed"
    else
        echo -e "  $WARN Speaker sink not found yet — it may appear after a few seconds"
        echo "       Run:  pactl list short sinks"
    fi
fi

# ── Done ──────────────────────────────────────────────────────
echo ""
echo "════════════════════════════════════════════"
echo "  Bluetooth setup complete!"
echo "════════════════════════════════════════════"
echo ""
echo "  Services now running:"
echo "    bluetooth          — $(systemctl is-active bluetooth)"
echo "    pulseaudio         — $(systemctl is-active pulseaudio.service)"
if [ -n "$BT_MAC" ]; then
echo "    bt-speaker-connect — $(systemctl is-active bt-speaker-connect.service)"
fi
echo ""
echo "  Useful commands:"
echo "    pactl list short sinks          — check BT sink"
echo "    bluetoothctl devices            — list paired devices"
echo "    journalctl -u pulseaudio -f     — PulseAudio logs"
echo "    journalctl -u bluetooth  -f     — Bluetooth logs"
echo ""
echo "  After confirming BT works, start Jarvis:"
echo "    sudo systemctl start jarvis"
echo "    journalctl -u jarvis -f"
echo ""
