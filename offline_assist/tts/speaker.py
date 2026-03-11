import subprocess
import threading
import queue
import time
import os
import config
from logger import get_logger

log = get_logger(__name__)


class Speaker:
    def __init__(self):
        self._q = queue.Queue()
        self._bt_routed = False

        threading.Thread(
            target=self._tts_worker,
            name="tts-worker",
            daemon=True
        ).start()

        threading.Thread(
            target=self._bt_connect_loop,
            name="bt-connect",
            daemon=True
        ).start()

        threading.Thread(
            target=self._bt_route_loop,
            name="bt-route",
            daemon=True
        ).start()

        log.info("[TTS] Speaker ready — espeak-ng + PulseAudio")

    # ─────────────────────────────────────────────
    # PulseAudio environment
    # ─────────────────────────────────────────────
    def _get_pulse_env(self):
        env = os.environ.copy()
        env["PULSE_RUNTIME_PATH"] = "/run/user/1000/pulse"
        env["XDG_RUNTIME_DIR"] = "/run/user/1000"
        env["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/run/user/1000/bus"
        return env

    # ─────────────────────────────────────────────
    # Find Bluetooth sink
    # ─────────────────────────────────────────────
    def _find_bt_sink(self):
        try:
            r = subprocess.run(
                ["pactl", "list", "short", "sinks"],
                capture_output=True,
                text=True,
                timeout=3,
                env=self._get_pulse_env()
            )

            for line in r.stdout.splitlines():
                if config.BT_SINK.lower() in line.lower():
                    return line.split()[1]

        except Exception:
            pass

        return None

    # ─────────────────────────────────────────────
    # Bluetooth auto connect
    # ─────────────────────────────────────────────
    def _bt_connect_loop(self):

        if config.BT_SPEAKER_MAC == "XX:XX:XX:XX:XX:XX":
            log.warning("[TTS/BT] BT_SPEAKER_MAC not set")
            return

        attempt = 0

        while True:

            if self._find_bt_sink():
                time.sleep(30)
                continue

            attempt += 1

            log.info(
                "[TTS/BT] Connecting %s (attempt %d)",
                config.BT_SPEAKER_MAC,
                attempt
            )

            try:
                r = subprocess.run(
                    ["bluetoothctl", "connect", config.BT_SPEAKER_MAC],
                    capture_output=True,
                    text=True,
                    timeout=12
                )

                if "Connection successful" in r.stdout:
                    log.info("[TTS/BT] Connected")

            except Exception as e:
                log.warning("[TTS/BT] Connect error: %s", e)

            time.sleep(10)

    # ─────────────────────────────────────────────
    # Route audio to BT
    # ─────────────────────────────────────────────
    def _bt_route_loop(self):

        while True:

            sink = self._find_bt_sink()

            if sink:

                try:
                    subprocess.run(
                        ["pactl", "set-default-sink", sink],
                        capture_output=True,
                        timeout=3,
                        env=self._get_pulse_env()
                    )

                    if not self._bt_routed:
                        log.info("[TTS/BT] Routed audio → %s", sink)
                        self._bt_routed = True

                except Exception as e:
                    log.warning("[TTS/BT] Route error: %s", e)

                time.sleep(30)

            else:

                if self._bt_routed:
                    log.warning("[TTS/BT] Sink lost")
                    self._bt_routed = False

                time.sleep(5)

    # ─────────────────────────────────────────────
    # TTS worker
    # ─────────────────────────────────────────────
    def _tts_worker(self):

        env = self._get_pulse_env()

        while True:

            text = self._q.get()

            if text is None:
                break

            sink = self._find_bt_sink()

            if sink:

                try:
                    # route audio
                    subprocess.run(
                        ["pactl", "set-default-sink", sink],
                        env=env
                    )

                    # wake bluetooth speaker
                    subprocess.run(
                        ["pactl", "set-sink-mute", sink, "0"],
                        env=env
                    )

                    time.sleep(0.6)

                except Exception as e:
                    log.warning("[TTS/BT] Wake error: %s", e)

            log.info('[TTS] ▶ Speaking (→ BT): "%s"', text)

            try:

                subprocess.run(
                    [
                        "espeak-ng",
                        "-a", "200",
                        "-s", str(config.TTS_RATE),
                        text
                    ],
                    timeout=30,
                    env=env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )

                log.debug('[TTS] ✓ Done speaking: "%s"', text)

            except Exception as e:
                log.error("[TTS] Playback failed: %s", e)

    # ─────────────────────────────────────────────
    # Public functions
    # ─────────────────────────────────────────────
    def say_async(self, text: str):
        self._q.put(text)

    def say(self, text: str):
        self._q.put(text)

    @property
    def bt_connected(self):
        return self._bt_routed