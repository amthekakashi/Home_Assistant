import time, threading, datetime
from logger import get_logger

log = get_logger(__name__)

class AlarmManager(threading.Thread):
    def __init__(self, state_manager, music_player, speaker):
        super().__init__(daemon=True)
        self.state, self.music, self.speaker = state_manager, music_player, speaker
        self.running = True
        self._alarms: list[tuple[datetime.time, str]] = []
        self._lock   = threading.Lock()

    def add_alarm(self, hour: int, minute: int, label: str = "alarm"):
        t = datetime.time(hour % 24, minute % 60)
        with self._lock:
            self._alarms.append((t, label))
            self._alarms.sort(key=lambda x: x[0])
        self.state.update("alarm_set", True)
        log.info("[ALARM] Set %02d:%02d", hour, minute)

    def clear_alarms(self):
        with self._lock: self._alarms.clear()
        self.state.update("alarm_set", False)
        log.info("[ALARM] Cleared")

    def run(self):
        while self.running:
            now   = datetime.datetime.now()
            now_t = datetime.time(now.hour, now.minute)
            with self._lock:
                triggered = [a for a in self._alarms if a[0] == now_t]
                for a in triggered: self._alarms.remove(a)
            for _, label in triggered:
                log.info("[ALARM] ★ Triggered: %s", label)
                self.state.update("screen", "alarm_alert")
                self.speaker.say_async(f"{label}! Wake up!")
                if not self.state.get("is_playing"): self.music.play()
            self.state.update("alarm_set", bool(self._alarms))
            time.sleep(30)
