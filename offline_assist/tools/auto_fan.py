import threading, time
from hardware.relay import set_relay
from logger import get_logger

log = get_logger(__name__)

class AutoFanTimer(threading.Thread):
    def __init__(self, state_manager, speaker):
        super().__init__(daemon=True)
        self.state, self.speaker = state_manager, speaker
        self.running   = True
        self._end_time = 0.0

    def set(self, minutes: int):
        self._end_time = time.monotonic() + minutes * 60
        set_relay("fan", True)
        self.state.batch_update({"relay_fan": True, "fan_auto_mins": minutes})
        log.info("[AUTO-FAN] ON — auto-off in %d min", minutes)

    def cancel(self):
        self._end_time = 0.0
        self.state.update("fan_auto_mins", 0)
        log.info("[AUTO-FAN] Cancelled")

    def run(self):
        while self.running:
            if self._end_time and time.monotonic() >= self._end_time:
                self._end_time = 0.0
                set_relay("fan", False)
                self.state.batch_update({"relay_fan": False, "fan_auto_mins": 0})
                log.info("[AUTO-FAN] ★ Auto-off triggered")
                self.speaker.say_async("Fan turned off")
            time.sleep(5)
