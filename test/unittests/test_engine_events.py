"""The engine events reach the plugin: reader thread, emitter, handler.

Only the mplayer process is fake. Other test files put a stub
``mplayerlib`` in ``sys.modules``, so each test imports the real package
again and puts the old modules back after it.
"""
import importlib
import os
import sys
import threading
import unittest
from unittest.mock import patch

from ovos_utils.fakebus import FakeBus
from ovos_utils.ocp import MediaState, PlayerState

_MODULES = ("ovos_plugin_mplayer", "ovos_plugin_mplayer.mplayerlib")
_TIMEOUT = 2


class FakeProcess:
    """Text pipes in place of the mplayer process."""

    def __init__(self, *args, **kwargs):
        self._fds = []
        self.stdin, self._stdin_reader = self._pipe()
        self._stdout_writer, self.stdout = self._pipe()
        self._stderr_writer, self.stderr = self._pipe()
        self._returncode = None

    def _pipe(self):
        r, w = os.pipe()
        reader, writer = os.fdopen(r, "r"), os.fdopen(w, "w")
        self._fds += [reader, writer]
        return writer, reader

    def write_stdout(self, line):
        self._stdout_writer.write(line)
        self._stdout_writer.flush()

    def poll(self):
        return self._returncode

    def terminate(self):
        self._returncode = 0

    kill = terminate

    def end_output(self):
        self._returncode = 0
        self._stdout_writer.close()
        self._stderr_writer.close()

    def close(self):
        for f in self._fds:
            f.close()


class TestEngineEvents(unittest.TestCase):

    def setUp(self):
        self._saved = {name: sys.modules.pop(name, None) for name in _MODULES}
        self.plugin = importlib.import_module("ovos_plugin_mplayer")
        self.mplayerlib = importlib.import_module("ovos_plugin_mplayer.mplayerlib")
        print("mplayerlib:", self.mplayerlib.__file__)
        self.assertTrue(self.mplayerlib.__file__.endswith(
            os.path.join("ovos_plugin_mplayer", "mplayerlib.py")))
        self.processes = []
        popen = patch.object(self.mplayerlib, "Popen", side_effect=self._new_process)
        popen.start()
        self.addCleanup(popen.stop)

    def tearDown(self):
        for proc in self.processes:
            proc.end_output()
        for thread in threading.enumerate():
            if thread.name in ("MplayerStdoutEvents", "MplayerStderrEvents"):
                thread.join(_TIMEOUT)
                self.assertFalse(thread.is_alive(), thread.name)
        for proc in self.processes:
            proc.close()
        for name, module in self._saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    def _new_process(self, *args, **kwargs):
        proc = FakeProcess()
        self.processes.append(proc)
        return proc

    def _service(self, cls_name):
        bus = FakeBus()
        record = {"media": [], "player": [], "tracks": []}
        changed = threading.Condition()

        def add(key, value):
            with changed:
                record[key].append(value)
                changed.notify_all()

        bus.on("ovos.common_play.media.state",
               lambda msg: add("media", msg.data.get("state")))
        bus.on("ovos.common_play.player.state",
               lambda msg: add("player", msg.data.get("state")))
        service = getattr(self.plugin, cls_name)({}, bus=bus)
        service.set_track_start_callback(lambda name: add("tracks", name))
        service._now_playing = "file:///tmp/track.wav"
        return service, self.processes[-1], record, changed

    def _wait(self, changed, predicate):
        with changed:
            return changed.wait_for(predicate, _TIMEOUT)

    def test_start_reports_track(self):
        service, proc, record, changed = self._service("MplayerOCPAudioService")
        proc.write_stdout("Starting playback...\n")
        self.assertTrue(self._wait(changed, lambda: record["tracks"]))
        self.assertEqual(record["tracks"], ["track"])

    def test_natural_end_reports_end_of_media(self):
        service, proc, record, changed = self._service("MplayerOCPAudioService")
        proc.write_stdout("Starting playback...\n")
        proc.write_stdout("\n")
        self.assertTrue(self._wait(changed, lambda: record["player"]))
        self.assertIn(MediaState.END_OF_MEDIA, record["media"])
        self.assertIn(PlayerState.STOPPED, record["player"])

    def test_end_reports_for_its_own_service_only(self):
        audio, audio_proc, audio_rec, audio_changed = self._service("MplayerOCPAudioService")
        video, video_proc, video_rec, video_changed = self._service("MplayerOCPVideoService")
        audio_proc.write_stdout("Starting playback...\n")
        audio_proc.write_stdout("\n")
        self.assertTrue(self._wait(audio_changed, lambda: audio_rec["player"]))
        self.assertEqual(audio_rec["tracks"], ["track", None])
        self.assertIn(PlayerState.STOPPED, audio_rec["player"])
        self.assertEqual(video_rec, {"media": [], "player": [], "tracks": []})

    def test_two_tracks_in_order(self):
        service, proc, record, changed = self._service("MplayerOCPAudioService")
        proc.write_stdout("Starting playback...\n")
        proc.write_stdout("\n")
        self.assertTrue(self._wait(changed, lambda: len(record["tracks"]) == 2))
        service._now_playing = "file:///tmp/track2.wav"
        proc.write_stdout("Starting playback...\n")
        proc.write_stdout("\n")
        self.assertTrue(self._wait(changed, lambda: len(record["tracks"]) == 4))
        self.assertEqual(record["tracks"], ["track", None, "track", None])
        self.assertEqual(record["player"].count(PlayerState.STOPPED), 2)

    def test_reader_thread_survives_a_start(self):
        service, proc, record, changed = self._service("MplayerOCPAudioService")
        proc.write_stdout("Starting playback...\n")
        self.assertTrue(self._wait(changed, lambda: record["tracks"]))
        readers = [t for t in threading.enumerate()
                   if t.name == "MplayerStdoutEvents" and t.mpc is service.mpc]
        self.assertEqual(len(readers), 1)
        self.assertTrue(readers[0].is_alive())
        proc.write_stdout("\n")
        self.assertTrue(self._wait(changed, lambda: len(record["tracks"]) == 2))
        self.assertEqual(record["tracks"], ["track", None])


if __name__ == "__main__":
    unittest.main()
