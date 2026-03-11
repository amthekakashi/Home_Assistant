import threading, datetime, time
import config
from tools.sunrise import get_sunrise_sunset
from logger import get_logger

log = get_logger(__name__)

class AutoSceneManager(threading.Thread):
    def __init__(self, scene_manager, state_manager):
        super().__init__(daemon=True)
        self.scenes, self.state = scene_manager, state_manager
        self.running = True
        self._last_date = None
        self._sunrise = self._sunset = None

    def _refresh(self):
        today = datetime.date.today()
        if today != self._last_date:
            self._sunrise, self._sunset = get_sunrise_sunset(
                config.LATITUDE, config.LONGITUDE)
            self._last_date = today
            log.info("[AUTO-SCENE] Sunrise=%s  Sunset=%s", self._sunrise, self._sunset)

    def run(self):
        while self.running:
            self._refresh()
            now_t = datetime.time(datetime.datetime.now().hour,
                                  datetime.datetime.now().minute)
            if self._sunrise and now_t == self._sunrise:
                self.scenes.activate("morning")
            if self._sunset and now_t == self._sunset:
                self.scenes.activate("night")
            time.sleep(30)
