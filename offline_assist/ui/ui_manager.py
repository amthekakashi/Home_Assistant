import time, threading, socket
from PIL import Image, ImageDraw
from hardware.display_driver import get_device
import config
from ui.themes.modern import ModernTheme
from logger import get_logger

log = get_logger(__name__)
SCREEN_ORDER = ["home","weather","sensor","devices","music","timer","stats"]
_IP_REFRESH  = 60.0

class UIManager(threading.Thread):
    def __init__(self, state_manager):
        super().__init__(daemon=True)
        self.state   = state_manager
        self.device  = get_device()
        self.running = True
        self.frame   = 0
        self.theme   = ModernTheme()
        self._img    = Image.new("1", (self.device.width, self.device.height))
        self._drw    = ImageDraw.Draw(self._img)
        self._last_ip_refresh = 0.0
        t = self.theme
        self._dispatch = {
            "boot":        lambda s,f: t.draw_boot(self._drw, f),
            "home":        lambda s,f: t.draw_home(self._drw, s, f),
            "listening":   lambda s,f: t.draw_listening(self._drw, f),
            "weather":     lambda s,f: t.draw_weather(self._drw, s, f),
            "sensor":      lambda s,f: t.draw_sensor(self._drw, s, f),
            "music":       lambda s,f: t.draw_music(self._drw, s, f),
            "devices":     lambda s,f: t.draw_devices(self._drw, s, f),
            "timer":       lambda s,f: t.draw_timer(self._drw, s, f),
            "stats":       lambda s,f: t.draw_stats(self._drw, s, f),
            "timer_alert": lambda s,f: t.draw_timer_alert(self._drw, f),
            "alarm_alert": lambda s,f: t.draw_alarm_alert(self._drw, f),
            "screensaver": lambda s,f: t.draw_screensaver(self._drw, f),
        }
        log.info("[UI] ✓ %dx%d @ %d fps", self.device.width, self.device.height, config.FPS)

    def _refresh_ip(self):
        now = time.monotonic()
        if now - self._last_ip_refresh < _IP_REFRESH: return
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8",80)); ip=s.getsockname()[0]; s.close()
        except Exception: ip="Offline"
        self.state.update("cached_ip", ip)
        self._last_ip_refresh = now

    def run(self):
        frame_dur = 1.0 / config.FPS
        while self.running:
            t0   = time.monotonic()
            snap = self.state.snapshot()
            idle = t0 - snap.get("last_interaction", t0)
            screen = ("screensaver"
                      if idle > config.SCREENSAVER_TIMEOUT and not snap.get("is_playing")
                      else snap.get("screen","home"))
            if screen == "stats":
                self._refresh_ip(); snap = self.state.snapshot()
            self._drw.rectangle((0,0,self.device.width-1,self.device.height-1), fill="black")
            self._dispatch.get(screen, self._dispatch["home"])(snap, self.frame)
            self.device.display(self._img)
            self.frame += 1
            sleep_t = frame_dur - (time.monotonic()-t0)
            if sleep_t > 0: time.sleep(sleep_t)
