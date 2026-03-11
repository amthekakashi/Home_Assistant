import RPi.GPIO as GPIO
import config
from logger import get_logger

log = get_logger(__name__)

RELAY_MAP = {
    "light":  config.PIN_RELAY_LIGHT,
    "fan":    config.PIN_RELAY_FAN,
    "relay3": config.PIN_RELAY_3,
    "relay4": config.PIN_RELAY_4,
}

def setup_relays():
    GPIO.setwarnings(False)
    # luma already called setmode(BCM) — this is safe to call again
    GPIO.setmode(GPIO.BCM)
    for name, pin in RELAY_MAP.items():
        GPIO.setup(pin, GPIO.OUT, initial=GPIO.HIGH)
        log.info("[RELAY] %-8s BCM%d OUTPUT (relay OFF)", name.upper(), pin)
    log.info("[RELAY] All relays initialised")

def set_relay(device: str, state: bool):
    pin = RELAY_MAP.get(device)
    if pin is not None:
        GPIO.output(pin, GPIO.LOW if state else GPIO.HIGH)
        log.info("[RELAY] %-8s -> %s (BCM %d)", device.upper(), "ON" if state else "OFF", pin)
    else:
        log.warning("[RELAY] Unknown device: %s", device)

def cleanup():
    log.info("[RELAY] Shutdown")
