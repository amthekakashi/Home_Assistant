import vlc, os, random, threading
import config
from logger import get_logger

log = get_logger(__name__)

class MusicPlayer:
    def __init__(self, state_manager):
        self.state         = state_manager
        self.instance      = vlc.Instance("--no-video", "--aout=alsa")
        self.player        = self.instance.media_player_new()
        self.playlist: list[str] = []
        self.current_index = -1
        self.volume        = config.DEFAULT_VOLUME
        self.player.audio_set_volume(self.volume)
        self._lock         = threading.Lock()
        self._load_music()
        em = self.player.event_manager()
        em.event_attach(vlc.EventType.MediaPlayerEndReached, self._on_end)

    def _load_music(self):
        os.makedirs(config.MUSIC_DIR, exist_ok=True)
        self.playlist = [f for f in os.listdir(config.MUSIC_DIR)
                         if f.lower().endswith(".mp3")]
        random.shuffle(self.playlist)
        log.info("[MUSIC] %d tracks in %s", len(self.playlist), config.MUSIC_DIR)

    def _on_end(self, event):
        threading.Thread(target=self.next_track, daemon=True).start()

    def _play_file(self, path: str, label: str):
        log.info("[MUSIC] ▶ %s", label)
        media = self.instance.media_new(path)
        with self._lock:
            self.player.set_media(media)
            self.player.play()
        self.state.batch_update({"current_song": label, "is_playing": True, "screen": "music"})

    def play(self):
        if not self.playlist:
            log.warning("[MUSIC] No tracks — add MP3s to %s", config.MUSIC_DIR); return
        if self.current_index == -1: self.current_index = 0
        self._play_file(
            os.path.join(config.MUSIC_DIR, self.playlist[self.current_index]),
            self.playlist[self.current_index].replace(".mp3", ""))

    def play_radio(self):
        log.info("[MUSIC] Starting radio stream")
        self._play_file(config.RADIO_URL, "LIVE RADIO")

    def pause(self):
        self.player.pause(); self.state.update("is_playing", False)
        log.debug("[MUSIC] Paused")

    def resume(self):
        self.player.play(); self.state.update("is_playing", True)
        log.debug("[MUSIC] Resumed")

    def stop(self):
        self.player.stop()
        self.state.batch_update({"is_playing": False, "current_song": None, "screen": "home"})
        log.debug("[MUSIC] Stopped")

    def next_track(self):
        if self.playlist:
            self.current_index = (self.current_index + 1) % len(self.playlist)
            self.play()

    def previous_track(self):
        if self.playlist:
            self.current_index = (self.current_index - 1) % len(self.playlist)
            self.play()

    def toggle_playback(self):
        if self.state.get("is_playing"):    self.pause()
        elif self.current_index == -1:      self.play()
        else:                               self.resume()

    def adjust_volume(self, amount: int):
        self.volume = max(0, min(100, self.volume + amount))
        self.player.audio_set_volume(self.volume)
        self.state.update("volume", self.volume)
        log.debug("[MUSIC] Volume %d%%", self.volume)
