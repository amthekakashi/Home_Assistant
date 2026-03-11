from vosk import Model, KaldiRecognizer
import json
import config
from logger import get_logger

log = get_logger(__name__)

class CommandRecognizer:
    def __init__(self):
        log.info("[VOICE] Loading Vosk model from %s ...", config.VOSK_MODEL_PATH)
        model = Model(config.VOSK_MODEL_PATH)
        self.recognizer = KaldiRecognizer(model, config.AUDIO_RATE)
        log.info("[VOICE] ✓ Vosk model loaded and ready")

    def process_audio(self, pcm_data: bytes) -> str | None:
        if self.recognizer.AcceptWaveform(pcm_data):
            result = json.loads(self.recognizer.Result())
            text   = result.get("text", "").strip()
            if text:
                # ★ This is the most important debug line —
                #   shows exactly what Jarvis heard over SSH
                log.info('[VOICE] ✓ Heard: "%s"', text)
                return text
            else:
                log.debug("[VOICE] ✗ Recognised empty (silence or unclear)")
        return None
