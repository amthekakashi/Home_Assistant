import time, threading
from hardware.relay import set_relay
from logger import get_logger

log = get_logger(__name__)

class TimerManager(threading.Thread):
    def __init__(self, state_manager, music_player, speaker):
        super().__init__(daemon=True)
        self.state, self.music, self.speaker = state_manager, music_player, speaker
        self.running   = True
        self._end_time = 0.0

    def set_timer(self, minutes: int):
        self._end_time = time.monotonic() + minutes * 60
        self.state.batch_update({"timer_active": True, "timer_label": f"{minutes}m timer"})
        log.info("[TIMER] Set %d min", minutes)

    def clear_timer(self):
        self._end_time = 0.0
        self.state.update("timer_active", False)
        log.info("[TIMER] Cleared")

    def run(self):
        while self.running:
            if self._end_time:
                remaining = self._end_time - time.monotonic()
                self.state.update("timer_remaining", max(0, int(remaining)))
                if remaining <= 0:
                    log.info("[TIMER] ★ Expired!")
                    self._end_time = 0.0
                    self.state.batch_update({"timer_active": False, "screen": "timer_alert"})
                    if self.state.get("is_playing"): self.music.pause()
                    self.speaker.say_async("Timer is up!")
                    for _ in range(4):
                        set_relay("light", True);  time.sleep(0.4)
                        set_relay("light", False); time.sleep(0.4)
            time.sleep(1)
