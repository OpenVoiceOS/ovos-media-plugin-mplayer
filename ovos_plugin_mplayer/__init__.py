import queue
import threading
from collections import deque
from typing import Optional

from ovos_plugin_manager.templates.media import (
    AudioPlayerBackend, MediaBackend, PlaybackEvent, VideoPlayerBackend)
from ovos_utils.log import LOG

from ovos_plugin_mplayer.mplayerlib import AnsError, MplayerCtrl, NoMplayerRunning


def ask_seconds(mpc: MplayerCtrl, query) -> Optional[float]:
    """The answer of one ``get_*`` query of ``mpc``, or None when mplayer
    gives no valid answer.

    All answers share one queue with no link to the question, so the answers
    that an earlier question left are removed first. Never call this from the
    stdout reader thread: the answer comes through that thread.
    """
    while True:
        try:
            mpc._stdout_queue.get_nowait()
        except queue.Empty:
            break
    try:
        return query()
    except (queue.Empty, AnsError, NoMplayerRunning):
        return None


class MplayerBaseService(MediaBackend):
    """mplayer engine for the ovos-media v2 backends.

    mplayer opens the files in the order of the ``loadfile`` commands, and
    writes a line for each file that it opens. The start, the end or the
    failure that follows belongs to that file. A track that a later
    ``loadfile`` replaced reports nothing more.
    """

    can_seek = True
    can_pause = True

    def __init__(self, config, bus=None, video=False):
        super().__init__(config, bus)
        self.normal_volume = 100
        self.low_volume = 50
        self.is_video = video
        self._paused = False
        self._loaded_uri = None
        self._loads = 0
        # (load number, uri) of the last loadfile, until its end
        self._sent = None
        # the loads that mplayer did not open yet, and the one that it opened
        self._waiting = deque()
        self._opened = None
        # the last load that stop() ended
        self._stopped = None
        # (load number, uri) of the track whose start line came, until its end
        self._playing = None
        self._lock = threading.Lock()
        self.mpc = MplayerCtrl(mplayer_args=[] if video else ["-novideo"])
        self.mpc.ee.on("mplayer_media_opening", self.handle_media_opening)
        self.mpc.ee.on("mplayer_media_failed", self.handle_media_failed)
        self.mpc.ee.on("mplayer_media_started", self.handle_media_started)
        self.mpc.ee.on("mplayer_media_finished", self.handle_media_finished)

    # mplayer events, on the stdout reader thread
    def handle_media_opening(self, evt):
        with self._lock:
            self._opened = self._waiting.popleft() if self._waiting else None

    def handle_media_failed(self, evt):
        with self._lock:
            failed, self._opened = self._opened, None
            current = failed is not None and failed == self._sent
            if current:
                self._sent = None
        if not current:
            LOG.debug(f"mplayer cannot play a replaced track {failed}, not reported")
        elif failed == self._stopped:  # the stop ended the open
            self.report_track_end(uri=failed[1])
        else:
            self.report_track_end(uri=failed[1],
                                  error=f"mplayer cannot play {failed[1]}")

    def handle_media_started(self, evt):
        with self._lock:
            started = self._opened
            current = started is not None and started == self._sent
            if current:
                self._playing = started
                self._paused = False
        if not current:
            LOG.debug(f"mplayer start of a replaced track {started}, not reported")
            return
        self.report(PlaybackEvent.TRACK_START, uri=started[1])

    def handle_media_finished(self, evt):
        with self._lock:
            ended, self._playing = self._playing, None
            current = ended is not None and ended == self._sent
            if current:
                self._sent = None
            self._paused = False
        if not current:
            LOG.debug(f"mplayer end of a replaced track {ended}, not reported")
            return
        self.report_track_end(uri=ended[1])

    # verbs
    def supported_uris(self):
        return ['file', 'http', 'https']

    def _send(self, uri: str) -> bool:
        """Send ``loadfile``. mplayer starts the file at once."""
        with self._lock:
            before = self._sent
            self._loads += 1
            load = self._sent = (self._loads, uri)
            self._waiting.append(load)
        try:
            self.mpc.loadfile(uri)
        except Exception:
            LOG.exception(f"mplayer failed to load {uri}")
            with self._lock:
                self._waiting.remove(load)
                if self._sent == load:
                    self._sent = before
            return False
        self.mpc.set_property("volume", self.normal_volume)
        if self.is_video:
            self.mpc.set_property('fullscreen',
                                  1 if self.config.get("fullscreen", True) else 0)
        return True

    def load_track(self, uri: str, metadata: dict = None) -> bool:
        """Send ``loadfile``: mplayer starts the track with no ``play()``."""
        self.meta = metadata or {}
        self._loaded_uri = uri
        return self._send(uri)

    def play(self):
        """Start the loaded track again when ``stop()`` or its end
        unloaded it; else ``load_track`` already started it."""
        if self._sent is None and self._loaded_uri is not None:
            self._send(self._loaded_uri)

    def _stop(self) -> bool:
        if self._sent is None:
            return False
        self._stopped = self._sent
        try:
            self.mpc.stop()
        except NoMplayerRunning:
            return False
        return True

    def pause(self):
        if self._playing is not None and not self._paused:
            self._paused = True
            self.mpc.pause()

    def resume(self):
        if self._playing is not None and self._paused:
            self._paused = False
            self.mpc.pause()

    def get_track_length(self) -> Optional[int]:
        """Milliseconds, -1 for a stream with no length (mplayer answers
        0), None when nothing plays or mplayer gives no answer."""
        if self._playing is None:
            return None
        length = ask_seconds(self.mpc, self.mpc.get_time_length)
        if not isinstance(length, (int, float)):
            return None
        return int(length * 1000) if length > 0 else -1

    def get_track_position(self) -> Optional[int]:
        """Milliseconds, None when nothing plays or mplayer gives no answer."""
        if self._playing is None:
            return None
        position = ask_seconds(self.mpc, self.mpc.get_time_pos)
        if not isinstance(position, (int, float)):
            return None
        return int(position * 1000)

    def set_track_position(self, milliseconds):
        if self._playing is not None:
            self.mpc.set_property("time_pos", milliseconds / 1000)

    def lower_volume(self):
        if self._playing is not None:
            self.mpc.set_property("volume", self.low_volume)

    def restore_volume(self):
        if self._playing is not None:
            self.mpc.set_property("volume", self.normal_volume)

    def shutdown(self):
        if self._shut_down:
            return
        super().shutdown()
        self.mpc.destroy()


class MplayerOCPAudioService(AudioPlayerBackend, MplayerBaseService):
    def __init__(self, config, bus=None):
        super().__init__(config, bus, video=False)


class MplayerOCPVideoService(VideoPlayerBackend, MplayerBaseService):
    def __init__(self, config, bus=None):
        super().__init__(config, bus, video=True)
