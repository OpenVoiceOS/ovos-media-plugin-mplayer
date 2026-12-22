"""MediaBackend v2 conformance: the ovoscope harness against the mplayer
backends, on the real ``mplayerlib`` with a fake mplayer process."""
import os
from unittest.mock import patch

from ovos_plugin_manager.templates.media import PlaybackEvent
from ovoscope.media_backend import MediaBackendConformanceHarness

import ovos_plugin_mplayer
from ovos_plugin_mplayer import (
    MplayerOCPAudioService, MplayerOCPVideoService, mplayerlib)
from fake_mplayer import FakeMplayer, FakeUrlopen


class MplayerConformanceDriver:
    SUPPORTS_FAILED_START = True
    # mplayer writes no error for a track that started: it ends the track.
    # A file that does not open is in test_engine_events.py.
    SUPPORTS_TRACK_ERROR = False
    CHECK_FAILED_START_ORDER = True
    CHECK_FAILED_START_WHILE_PLAYING = True
    CHECK_STOP_BEFORE_START = True
    CHECK_STOP_WHILE_PAUSED = True
    CHECK_RESUME_NO_TRACK_START = True
    CHECK_REPLAY = True
    REQUIRE_STOPPED = True
    # SUPPORTS_LATE_EVENT stays False: a late end of a replaced track
    # reports nothing, see test_late_end_of_replaced_track_reports_nothing.
    # REQUIRE_PAUSED stays False: the plugin reports no PAUSED or RESUMED.
    backend_class = None
    event_timeout = 2.0

    def make_backend(self):
        print("plugin:", ovos_plugin_mplayer.__file__)
        assert mplayerlib.__file__.endswith(
            os.path.join("ovos_plugin_mplayer", "mplayerlib.py"))
        self.urlopen = FakeUrlopen()
        for patcher in (
                patch.object(mplayerlib, "Popen", side_effect=self._new_process),
                patch.object(mplayerlib, "urlopen", self.urlopen)):
            patcher.start()
            self.addCleanup(patcher.stop)
        return self.backend_class({})

    def _new_process(self, *args, **kwargs):
        # The fake holds its output until settle() or release_start(), so
        # a verb can come between a command and the lines that it causes.
        self.fake = FakeMplayer(*args, **kwargs)
        self.fake.hold()
        return self.fake

    def settle(self):
        self.fake.release()
        self.assertTrue(self.fake.settle(self.event_timeout),
                        "the reader thread did not handle every line")
        self.fake.hold()

    def start(self, uri):
        mark = self.recorder.mark()
        self.assertTrue(self.backend.load_track(uri))
        self.backend.play()
        self.settle()
        self.wait_event(PlaybackEvent.TRACK_START, mark)
        return mark

    def wait_event(self, event, mark):
        # the fake holds the STOPPED line until settle()
        if event is PlaybackEvent.STOPPED:
            self.settle()
        return super().wait_event(event, mark)

    def finish_track(self):
        self.fake.finish()
        self.settle()

    def fail_next_start(self):
        self.urlopen.fail_next = True

    def release_start(self):
        self.settle()

    def test_stop_reports_stopped_with_its_uri(self):
        self.start(self.uri_a)
        mark = self.recorder.mark()
        self.assertTrue(self.backend.stop())
        self.settle()
        self.assertEqual(self.recorder.since(mark),
                         [(PlaybackEvent.STOPPED, {"uri": self.uri_a})])

    def test_stop_with_nothing_playing_returns_false(self):
        self.assertFalse(self.backend.stop())
        self.settle()
        self.assertEqual(self.recorder.since(0), [])

    def test_end_after_next_load_track_names_the_ended_track(self):
        """load_track(B) fails to load, so A plays on, and its end names A."""
        self.start(self.uri_a)
        self.fail_next_start()
        self.assertFalse(self.backend.load_track(self.uri_b))
        mark = self.recorder.mark()
        self.finish_track()
        data = self.wait_event(PlaybackEvent.END_OF_MEDIA, mark)
        self.assertEqual(data["uri"], self.uri_a)

    def test_track_start_names_its_track(self):
        mark = self.start(self.uri_a)
        events = self.recorder.since(mark)
        self.assertEqual(events, [(PlaybackEvent.TRACK_START, {"uri": self.uri_a})])

    def test_late_end_of_replaced_track_reports_nothing(self):
        """The blank line of A comes after the loadfile of B: A was
        replaced, so its end reports nothing, and the end of B is B's."""
        self.start(self.uri_a)
        mark = self.recorder.mark()
        self.start(self.uri_b)
        self.settle()
        self.assertEqual(self.recorder.since(mark),
                         [(PlaybackEvent.TRACK_START, {"uri": self.uri_b})])
        mark = self.recorder.mark()
        self.finish_track()
        self.settle()
        self.assertEqual(self.recorder.since(mark),
                         [(PlaybackEvent.END_OF_MEDIA, {"uri": self.uri_b})])

    def test_play_after_stop_starts_the_track_again(self):
        self.start(self.uri_a)
        self.backend.stop()
        self.settle()
        mark = self.recorder.mark()
        self.backend.play()
        self.settle()
        self.wait_event(PlaybackEvent.TRACK_START, mark)
        self.finish_track()
        data = self.wait_event(PlaybackEvent.END_OF_MEDIA, mark)
        self.assertEqual(data["uri"], self.uri_a)

    def test_stop_during_switch_names_the_new_track(self):
        self.start(self.uri_a)
        self.assertTrue(self.backend.load_track(self.uri_b))
        mark = self.recorder.mark()
        self.backend.stop()
        self.settle_stop()
        self.assertEqual(self.recorder.since(mark),
                         [(PlaybackEvent.STOPPED, {"uri": self.uri_b})])


class TestMplayerAudioConformance(MplayerConformanceDriver,
                                  MediaBackendConformanceHarness):
    backend_class = MplayerOCPAudioService


class TestMplayerVideoConformance(MplayerConformanceDriver,
                                  MediaBackendConformanceHarness):
    backend_class = MplayerOCPVideoService
