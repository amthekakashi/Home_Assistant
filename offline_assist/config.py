# ══════════════════════════════════════════════════════════
#  JARVIS CONFIG  —  edit this file before first run
# ══════════════════════════════════════════════════════════

# ── Keys (REQUIRED) ───────────────────────────────────────
PORCUPINE_KEY      = ""
OPENWEATHER_KEY    = ""

# ── Bluetooth Speaker (REQUIRED for TTS audio) ────────────
# Run:  bluetoothctl devices
# Copy the MAC address of your speaker below (e.g. AA:BB:CC:DD:EE:FF)
BT_SPEAKER_MAC     = "6B:15:E1:95:27:62"
# Run:  pactl list short sinks   (after connecting speaker once)
# Paste the partial sink name that contains "bluez" below
BT_SINK            = "bluez_output.6B_15_E1_95_27_62.1"

# ── GPIO PINS ─────────────────────────────────────────────
PIN_RELAY_LIGHT    = 17
PIN_RELAY_FAN      = 27
PIN_RELAY_3        = 22
PIN_RELAY_4        = 23
PIN_TOUCH          = 24
PIN_DHT            = 4
DHT_TYPE           = 22

# ── Nokia 5110 LCD (SPI) ──────────────────────────────────
DISPLAY_RST        = 25
DISPLAY_DC         = 24
DISPLAY_SPI_PORT   = 0
DISPLAY_SPI_DEVICE = 0

# ── Audio ─────────────────────────────────────────────────
AUDIO_RATE         = 16000
AUDIO_CHUNK        = 512
TTS_RATE           = 160
TTS_VOLUME         = 0.95

# ── Wake word ─────────────────────────────────────────────
WAKE_WORDS         = ["jarvis"]

# ── Speech recognition ────────────────────────────────────
VOSK_MODEL_PATH    = "models/vosk-model-small-en-us-0.15"

# ── Music ─────────────────────────────────────────────────
MUSIC_DIR          = "music_files"
DEFAULT_VOLUME     = 60
RADIO_URL          = "http://usa9.fastcast4u.com/proxy/jamz?mp=/1"

# ── Weather ───────────────────────────────────────────────
CITY               = "Ooty,IN"
UNITS              = "metric"
WEATHER_CACHE_SEC  = 1800

# ── Location (for offline sunrise/sunset) ─────────────────
LATITUDE           = 11.4102
LONGITUDE          = 76.6950

# ── UI ────────────────────────────────────────────────────
FPS                = 6
SCREENSAVER_TIMEOUT = 300

# ── Debug / Logging ───────────────────────────────────────
LOG_FILE           = "logs/jarvis.log"
LOG_MAX_BYTES      = 1_000_000
LOG_BACKUP_COUNT   = 3
# How often (seconds) to print "still alive" heartbeat in SSH console
HEARTBEAT_INTERVAL = 60

# ── Scenes ────────────────────────────────────────────────
SCENES = {
    "morning": {"light": True,  "fan": False, "relay3": False, "relay4": False},
    "night":   {"light": False, "fan": False, "relay3": False, "relay4": False},
    "work":    {"light": True,  "fan": True,  "relay3": False, "relay4": False},
    "relax":   {"light": True,  "fan": True,  "relay3": False, "relay4": False},
}
