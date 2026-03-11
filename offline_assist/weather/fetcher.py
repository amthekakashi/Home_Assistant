import requests, time, threading
import config
from logger import get_logger

log = get_logger(__name__)

class WeatherFetcher(threading.Thread):
    def __init__(self, state_manager):
        super().__init__(daemon=True)
        self.state       = state_manager
        self.running     = True
        self._cache_time = 0.0

    def run(self):
        self._fetch()
        while self.running:
            time.sleep(60)
            if time.monotonic() - self._cache_time > config.WEATHER_CACHE_SEC:
                self._fetch()

    def _fetch(self):
        log.debug("[WEATHER] Fetching %s ...", config.CITY)
        try:
            url = (f"http://api.openweathermap.org/data/2.5/weather"
                   f"?q={config.CITY}&appid={config.OPENWEATHER_KEY}&units={config.UNITS}")
            res = requests.get(url, timeout=5).json()
            if res.get("cod") == 200:
                m = res["main"]
                self.state.batch_update({
                    "weather_temp":     f"{int(m['temp'])}C",
                    "weather_desc":     res["weather"][0]["main"],
                    "weather_humidity": f"{m['humidity']}%",
                    "weather_feels":    f"{int(m['feels_like'])}C",
                })
                log.info("[WEATHER] ✓ %s  %d°C  feels %d°C  hum %d%%",
                         res["weather"][0]["main"],
                         int(m["temp"]), int(m["feels_like"]), m["humidity"])
                self._cache_time = time.monotonic()
            else:
                log.warning("[WEATHER] API: %s", res.get("message","error"))
        except Exception as e:
            log.warning("[WEATHER] Fetch failed: %s", e)
