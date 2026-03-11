from hardware.relay import set_relay
import config
from logger import get_logger

log = get_logger(__name__)

class SceneManager:
    def __init__(self, state_manager, speaker):
        self.state, self.speaker = state_manager, speaker

    def activate(self, scene_name: str) -> bool:
        scene = config.SCENES.get(scene_name)
        if not scene:
            log.warning("[SCENE] Unknown: %s", scene_name); return False
        updates = {}
        for device, st in scene.items():
            set_relay(device, st)
            updates[f"relay_{device}"] = st
        self.state.batch_update(updates)
        log.info("[SCENE] ✓ %s  →  %s", scene_name, scene)
        self.speaker.say_async(f"{scene_name} scene activated")
        return True
