from tools.auto_scene import AutoSceneManager
from tools.greeting import get_greeting
from tts.speaker import Speaker
from commands.parser import CommandParser

log = get_logger(__name__)

_LISTEN_CHUNKS = int(config.AUDIO_RATE * 3 / config.AUDIO_CHUNK)
_DEV_NAMES = {
    "light": "light",
    "fan": "fan",
    "relay3": "socket 3",
    "relay4": "socket 4",
}


class Assistant:
    def __init__(self):
        self._print_banner()

        self.state      = StateManager()
        self.speaker    = Speaker()
        self.ui         = UIManager(self.state)
        self.music      = MusicPlayer(self.state)
        self.weather    = WeatherFetcher(self.state)
        self.timer      = TimerManager(self.state, self.music, self.speaker)
        self.alarm      = AlarmManager(self.state, self.music, self.speaker)
        self.scenes     = SceneManager(self.state, self.speaker)
        self.auto_fan   = AutoFanTimer(self.state, self.speaker)
        self.auto_scene = AutoSceneManager(self.scenes, self.state)
        self.parser     = CommandParser()

        log.info("[MAIN] Opening audio stream  rate=%d  chunk=%d",
                 config.AUDIO_RATE, config.AUDIO_CHUNK)
        self.pa = pyaudio.PyAudio()
        self.stream = self.pa.open(
            rate=config.AUDIO_RATE,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=config.AUDIO_CHUNK,
        )

        log.info("[MAIN] Loading Porcupine  keywords=%s", config.WAKE_WORDS)
        self.porcupine = pvporcupine.create(
            access_key=config.PORCUPINE_KEY,
            keywords=config.WAKE_WORDS,
        )

        self.recognizer = CommandRecognizer()
        setup_relays()
        self.touch = TouchController(self.handle_touch)
        self.state.update("last_interaction", time.time())
        self._print_status_table()

    # ── Banner / status ───────────────────────────────────────
    def _print_banner(self):
        log.info("=" * 60)
        log.info("  JARVIS HOME ASSISTANT  v6")
        log.info("  %s", datetime.datetime.now().strftime("%A %d %B %Y  %H:%M:%S"))
        log.info("=" * 60)

    def _print_status_table(self):
        log.info("+-----------------------------------------+")
        log.info("|  SUBSYSTEM STATUS AT STARTUP            |")
        log.info("+----------------------+------------------+")
        checks = [
            ("Audio stream",     "open"),
            ("Wake word engine", str(config.WAKE_WORDS)),
            ("Vosk STT",         "loaded"),
            ("Relay GPIOs",      "all LOW"),
            ("Touch sensor",     "BCM %d" % config.PIN_TOUCH),
            ("Display",          "SPI"),
            ("Music dir",        config.MUSIC_DIR),
            ("BT speaker MAC",   config.BT_SPEAKER_MAC),
            ("BT sink",          config.BT_SINK),
            ("Weather city",     config.CITY),
            ("Log file",         config.LOG_FILE),
        ]
        for label, value in checks:
            log.info("|  %-20s  %-16s  |", label, str(value)[:16])
        log.info("+----------------------+------------------+")

        if config.BT_SPEAKER_MAC == "XX:XX:XX:XX:XX:XX":
            log.warning("[MAIN] BT_SPEAKER_MAC not set — TTS may be silent!")
        if config.PORCUPINE_KEY == "YOUR_PICOVOICE_ACCESS_KEY":
            log.warning("[MAIN] PORCUPINE_KEY not set — wake word will not work!")
        if config.OPENWEATHER_KEY == "YOUR_OPENWEATHER_API_KEY":
            log.warning("[MAIN] OPENWEATHER_KEY not set — weather will show --")

    def interact(self):
        self.state.update("last_interaction", time.time())

    # ── Touch ─────────────────────────────────────────────────
    def handle_touch(self, action):
        self.interact()
        curr = self.state.get("screen")
        log.debug("[TOUCH] %s  screen=%s", action.upper(), curr)

        if curr in ("timer_alert", "alarm_alert"):
            self.state.update("screen", "home")
            if curr == "alarm_alert":
                self.alarm.clear_alarms()
            return

        if curr == "music":
            if action == "short":
                self.music.toggle_playback()
            elif action == "double":
                self.music.next_track()
            elif action == "triple":
                self.music.previous_track()
            elif action == "long":
                self.state.update("screen", "home")
            return

        if action == "short":
            idx = SCREEN_ORDER.index(curr) if curr in SCREEN_ORDER else 0
            nxt = SCREEN_ORDER[(idx + 1) % len(SCREEN_ORDER)]
            self.state.update("screen", nxt)
            log.debug("[TOUCH] Navigate to %s", nxt)
        elif action == "double":
            self.trigger_listening()
        elif action == "triple":
            self.music.toggle_playback()
        elif action == "long":
            ns = not self.state.get("relay_light")
            set_relay("light", ns)
            self.state.update("relay_light", ns)
            self.speaker.say_async("Light " + ("on" if ns else "off"))

    # ── Wake word ─────────────────────────────────────────────
    def trigger_listening(self):
        self.interact()
        if self.state.get("is_playing"):
            self.music.pause()
        self.state.batch_update({"is_listening": True, "screen": "listening"})
        log.info("[WAKE] Wake word detected — listening for command")

    # ── Commands ──────────────────────────────────────────────
    def execute_command(self, cmd_text):
        self.interact()
        cmd    = self.parser.parse(cmd_text)
        action = cmd["action"]
        log.info("[CMD]  Action: %-20s  Raw: %s", action, cmd_text)

        if action == "relay_on":
            dev = cmd["device"]
            set_relay(dev, True)
            self.state.update("relay_" + dev, True)
            self.speaker.say_async(_DEV_NAMES.get(dev, dev) + " turned on")

        elif action == "relay_off":
            dev = cmd["device"]
            set_relay(dev, False)
            self.state.update("relay_" + dev, False)
            self.speaker.say_async(_DEV_NAMES.get(dev, dev) + " turned off")

        elif action == "fan_auto":
            mins = cmd["minutes"]
            self.auto_fan.set(mins)
            self.speaker.say_async("Fan on, auto off in %d minutes" % mins)

        elif action == "scene":
            self.scenes.activate(cmd["name"])

        elif action == "timer_set":
            mins = cmd["minutes"]
            self.timer.set_timer(mins)
            self.speaker.say_async("Timer set for %d minutes" % mins)
            self.state.update("screen", "timer")

        elif action == "timer_clear":
            self.timer.clear_timer()
            self.speaker.say_async("Timer cleared")

        elif action == "alarm_set":
            h = cmd["hour"]
            m = cmd["minute"]
            self.alarm.add_alarm(h, m)
            self.speaker.say_async("Alarm set for %02d:%02d" % (h, m))

        elif action == "alarm_clear":
            self.alarm.clear_alarms()
            self.speaker.say_async("Alarm cleared")

        elif action == "music_play":
            self.music.play()

        elif action == "music_stop":
            self.music.stop()
            self.speaker.say_async("Music stopped")

        elif action == "music_pause":
            self.music.pause()
            self.speaker.say_async("Music paused")

        elif action == "music_next":
            self.music.next_track()

        elif action == "music_prev":
            self.music.previous_track()

        elif action == "radio":
            self.music.play_radio()
            self.speaker.say_async("Tuning in to radio")

        elif action == "volume_up":
            self.music.adjust_volume(15)
            self.speaker.say_async("Volume %d" % self.state.get("volume"))

        elif action == "volume_down":
            self.music.adjust_volume(-15)
            self.speaker.say_async("Volume %d" % self.state.get("volume"))

        elif action == "volume_max":
            self.music.adjust_volume(100)
            self.speaker.say_async("Volume max")

        elif action == "volume_mute":
            self.music.adjust_volume(-100)
            self.speaker.say_async("Muted")

        elif action == "show_sensor":
            lt = self.state.get("local_temp")
            lh = self.state.get("local_humidity")
            if lt:
                self.speaker.say_async(
                    "Room is %s degrees, humidity %s percent" % (lt, lh))
            else:
                self.speaker.say_async("Sensor not ready yet")
            self.state.update("screen", "sensor")
            time.sleep(5)

        elif action == "show_weather":
            self.speaker.say_async(
                "Outside: %s, %s" % (
                    self.state.get("weather_desc"),
                    self.state.get("weather_temp")))
            self.state.update("screen", "weather")
            time.sleep(5)

        elif action == "tell_time":
            self.speaker.say_async(
                "The time is " + datetime.datetime.now().strftime("%I:%M %p"))

        elif action == "tell_date":
            self.speaker.say_async(
                "Today is " + datetime.datetime.now().strftime("%A, %d %B"))

        elif action == "show_stats":
            self.state.update("screen", "stats")
            time.sleep(5)

        else:
            log.warning("[CMD]  Unrecognised input: %s", cmd_text)
            self.speaker.say_async("Sorry, I did not understand that")

        if self.state.get("screen") not in (
                "music", "weather", "sensor", "stats", "timer",
                "timer_alert", "alarm_alert"):
            self.state.update("screen", "home")

        if (self.state.get("is_playing") and
                action not in ("music_stop", "music_pause", "volume_mute")):
            self.music.resume()

    # ── Main loop ─────────────────────────────────────────────
    def run(self):
        log.info("[MAIN] Starting background threads...")
        for t in (self.ui, self.touch, self.weather,
                  self.timer, self.alarm, self.auto_fan, self.auto_scene):
            t.start()
            log.debug("[MAIN] Started %s", t.__class__.__name__)

        self.state.update("screen", "boot")
        log.info("[MAIN] Boot animation — waiting 5s")
        time.sleep(5)
        self.state.batch_update({"boot_done": True, "screen": "home"})
        self.speaker.say_async(get_greeting())

        frame_len      = self.porcupine.frame_length
        audio_chunks   = []
        last_heartbeat = time.monotonic()

        log.info("=" * 60)
        log.info("  READY — say %s to activate", config.WAKE_WORDS[0].upper())
        log.info("  Logs: journalctl -u jarvis -f")
        log.info("=" * 60)

        try:
            while True:
                raw = self.stream.read(frame_len, exception_on_overflow=False)
                pcm = struct.unpack_from("h" * frame_len, raw)

                # Periodic heartbeat
                now = time.monotonic()
                if now - last_heartbeat >= config.HEARTBEAT_INTERVAL:
                    snap = self.state.snapshot()
                    log.info(
                        "[HEARTBEAT] alive | screen=%-10s | bt=%s | playing=%s | temp=%s",
                        snap.get("screen"),
                        "OK" if self.speaker.bt_connected else "NO",
                        "YES" if snap.get("is_playing") else "NO",
                        snap.get("local_temp", "--"),
                    )
                    last_heartbeat = now

                # Wake word detection
                if not self.state.get("is_listening"):
                    score = self.porcupine.process(pcm)
                    if score >= 0:
                        log.info("[WAKE] Detected: %s", config.WAKE_WORDS[score])
                        self.trigger_listening()
                else:
                    log.debug("[VOICE] Collecting 3s of audio...")
                    audio_chunks.clear()
                    for _ in range(_LISTEN_CHUNKS):
                        audio_chunks.append(
                            self.stream.read(config.AUDIO_CHUNK,
                                             exception_on_overflow=False))
                    text = self.recognizer.process_audio(b"".join(audio_chunks))
                    self.state.update("is_listening", False)

                    if text:
                        self.execute_command(text)
                    else:
                        log.warning("[VOICE] Nothing recognised")
                        self.speaker.say_async("I did not catch that")
                        self.state.update("screen", "home")

        except KeyboardInterrupt:
            log.info("[MAIN] Shutting down...")
        finally:
            self.stream.stop_stream()
            self.stream.close()
            self.pa.terminate()
            self.porcupine.delete()
            cleanup()
            log.info("[MAIN] Shutdown complete")
            sys.exit(0)


if __name__ == "__main__":
    Assistant().run()