"""Legacy ovos-audio (``mycroft.plugin.audioservice``) backend.

It uses the v1 ``AudioBackend`` callbacks, not ``PlaybackEvent``.
"""
from collections import deque
from threading import Lock

from ovos_plugin_manager.templates.audio import AudioBackend
from ovos_utils.log import LOG

from ovos_plugin_mplayer import ask_seconds
from ovos_plugin_mplayer.mplayerlib import MplayerCtrl


class MplayerAudioService(AudioBackend):
    """mplayer backend for the legacy ovos-audio service."""

    def __init__(self, config, bus=None, name='mplayer'):
        super().__init__(config, bus, name)
        self.normal_volume = 100
        self.low_volume = 50
        self._paused = False
        # An EOF belongs to the file mplayer opened, which can differ from
        # the most recent play request, even when both have the same URI.
        self._load_lock = Lock()
        self._pending_loads = deque()
        self._requested_load = None
        self._opened_load = None
        self.mpc = MplayerCtrl(mplayer_args=["-novideo"])
        self.mpc.ee.on("mplayer_media_opening", self.handle_media_opening)
        self.mpc.ee.on("mplayer_media_started", self.handle_media_started)
        self.mpc.ee.on("mplayer_media_finished", self.handle_media_finished)

    def handle_media_opening(self, evt):
        with self._load_lock:
            self._opened_load = self._pending_loads.popleft() if self._pending_loads else None

    def handle_media_started(self, evt):
        with self._load_lock:
            if self._opened_load is None or self._opened_load is not self._requested_load:
                return
            self._paused = False
        if self._track_start_callback:
            self._track_start_callback("track")

    def handle_media_finished(self, evt):
        with self._load_lock:
            ended, self._opened_load = self._opened_load, None
            if ended is None or ended is not self._requested_load:
                return
            self._requested_load = None
            self._paused = False
        if self._track_start_callback:
            self._track_start_callback(None)
        self.ocp_stop()

    def supported_uris(self):
        return ['file', 'http', 'https']

    def play(self, repeat=False):
        if not self._now_playing:
            LOG.debug("play ignored: no track loaded")
            return
        load = object()
        with self._load_lock:
            previous = self._requested_load
            self._requested_load = load
            self._pending_loads.append(load)
        try:
            self.mpc.loadfile(self._now_playing)
        except Exception:
            with self._load_lock:
                if load in self._pending_loads:
                    self._pending_loads.remove(load)
                if self._requested_load is load:
                    self._requested_load = previous
            raise
        self.mpc.set_property("volume", self.normal_volume)

    def stop(self):
        if self.mpc.playing:
            self.mpc.stop()
            return True
        return False

    def pause(self):
        if self.mpc.playing and not self._paused:
            self._paused = True
            self.mpc.pause()

    def resume(self):
        if self.mpc.playing and self._paused:
            self._paused = False
            self.mpc.pause()

    def get_track_length(self):
        """Milliseconds; 0 for a stream; None when nothing plays."""
        if not self.mpc.playing:
            return None
        length = ask_seconds(self.mpc, self.mpc.get_time_length)
        if not isinstance(length, (int, float)):
            return None
        return length * 1000

    def get_track_position(self):
        """Milliseconds; None when nothing plays."""
        if not self.mpc.playing:
            return None
        position = ask_seconds(self.mpc, self.mpc.get_time_pos)
        if not isinstance(position, (int, float)):
            return None
        return position * 1000

    def set_track_position(self, milliseconds):
        if self.mpc.playing:
            self.mpc.set_property("time_pos", milliseconds / 1000)

    def lower_volume(self):
        if self.mpc.playing:
            self.mpc.set_property("volume", self.low_volume)

    def restore_volume(self):
        if self.mpc.playing:
            self.mpc.set_property("volume", self.normal_volume)

    def shutdown(self):
        self.mpc.destroy()


def load_service(base_config, bus):
    backends = base_config.get('backends', {})
    services = [(b, backends[b]) for b in backends
                if backends[b].get('type') in ['mplayer', 'ovos_mplayer'] and
                backends[b].get('active', True)]
    instances = [MplayerAudioService(s[1], bus, s[0]) for s in services]
    if len(instances) == 0:
        LOG.warning("No mplayer backends have been configured")
    return instances
