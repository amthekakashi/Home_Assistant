import RPi.GPIO as GPIO
import time
import threading
import config
from logger import get_logger

log = get_logger(__name__)

class TouchController(threading.Thread):
    def __init__(self, callback):
        super().__init__(daemon=True)
        self.callback = callback
        self.running  = True
        # GPIO already set up by gpio_init.py
        log.info("[TOUCH] TTP223 on BCM %d", config.PIN_TOUCH)

    def run(self):
        while self.running:
            if GPIO.input(config.PIN_TOUCH) == GPIO.HIGH:
                press_start = time.time()
                while GPIO.input(config.PIN_TOUCH) == GPIO.HIGH:
                    time.sleep(0.01)
                duration = time.time() - press_start
                if duration > 0.8:
                    action = "long"
                elif duration > 0.05:
                    taps    = 1
                    timeout = time.time() + 0.3
                    while time.time() < timeout:
                        if GPIO.input(config.PIN_TOUCH) == GPIO.HIGH:
                            taps += 1
                            while GPIO.input(config.PIN_TOUCH) == GPIO.HIGH:
                                time.sleep(0.01)
                            timeout = time.time() + 0.3
                    action = {1:"short", 2:"double", 3:"triple"}.get(taps, "short")
                else:
                    action = None
                if action:
                    log.debug("[TOUCH] %s (%.2fs)", action.upper(), duration)
                    self.callback(action)
            time.sleep(0.05)
