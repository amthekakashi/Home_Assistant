import threading, time

class StateManager:
    def __init__(self):
        self._lock  = threading.RLock()
        self._state = {
            "screen": "boot", "is_listening": False,
            "current_song": None, "is_playing": False, "volume": 60,
            "relay_light": False, "relay_fan": False,
            "relay_relay3": False, "relay_relay4": False,
            "weather_temp": "--C", "weather_desc": "Syncing",
            "weather_humidity": "--%", "weather_feels": "--C",
            "local_temp": None, "local_humidity": None, "local_comfort": None,
            "timer_active": False, "timer_remaining": 0, "timer_label": "",
            "alarm_set": False, "fan_auto_mins": 0,
            "last_interaction": time.time(), "boot_done": False,
            "cached_ip": "...", "ip_cache_time": 0.0,
        }

    def update(self, key, value):
        with self._lock: self._state[key] = value

    def batch_update(self, updates: dict):
        with self._lock: self._state.update(updates)

    def get(self, key, default=None):
        with self._lock: return self._state.get(key, default)

    def snapshot(self) -> dict:
        with self._lock: return dict(self._state)
