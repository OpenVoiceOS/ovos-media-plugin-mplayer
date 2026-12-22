"""The engine events reach the plugin: reader thread, emitter, handler,
reporter. Only the mplayer process and ``urlopen`` are fake."""
import os
import queue
import sys
import threading
import unittest
from unittest.mock import patch

import pytest

from ovos_plugin_manager.templates.media import PlaybackEvent

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from fake_mplayer import FakeMplayer, FakeUrlopen  # noqa: E402

import ovos_plugin_mplayer  # noqa: E402
from ovos_plugin_mplayer import mplayerlib  # noqa: E402

A = "file:///tmp/a.wav"
B = "file:///tmp/b.wav"
_TIMEOUT = 2


class Recorder:
    def __init__(self):
        self.events = []

    def __call__(self, event, **data):
        self.events.append((event, data))


class EngineCase(unittest.TestCase):
    service_class = "MplayerOCPAudioService"

    def setUp(self):
        print("plugin:", ovos_plugin_mplayer.__file__)
        self.assertTrue(mplayerlib.__file__.endswith(
            os.path.join("ovos_plugin_mplayer", "mplayerlib.py")))
        self.processes = []
        for patcher in (
                patch.object(mplayerlib, "Popen", side_effect=self._new_process),
                patch.object(mplayerlib, "urlopen", FakeUrlopen())):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.service = getattr(ovos_plugin_mplayer, self.service_class)({})
        self.addCleanup(self._shutdown)
        self.fake = self.processes[-1]
        self.fake.hold()
        self.record = Recorder()
        self.service.bind_event_reporter(self.record)

    def _shutdown(self):
        self.service.shutdown()
        for thread in threading.enumerate():
            if thread.name in ("MplayerStdoutEvents", "MplayerStderrEvents") \
                    and thread.mpc is self.service.mpc:
                thread.join(_TIMEOUT)
                self.assertFalse(thread.is_alive(), thread.name)

    def _new_process(self, *args, **kwargs):
        self.processes.append(FakeMplayer(*args, **kwargs))
        return self.processes[-1]

    def deliver(self):
        """The fake writes what it held; wait until the reader handled it."""
        self.fake.release()
        self.assertTrue(self.fake.settle(_TIMEOUT))
        self.fake.hold()

    def play(self, uri):
        self.assertTrue(self.service.load_track(uri))
        self.service.play()
        self.deliver()


class TestEvents(EngineCase):

    def test_start_reports_track_start_with_uri(self):
        self.play(A)
        self.assertEqual(self.record.events,
                         [(PlaybackEvent.TRACK_START, {"uri": A})])

    def test_start_line_comes_after_load_track_returns(self):
        self.assertTrue(self.service.load_track(A))
        self.service.play()
        self.assertEqual(self.record.events, [])
        self.deliver()
        self.assertEqual(self.record.events,
                         [(PlaybackEvent.TRACK_START, {"uri": A})])

    def test_natural_end_reports_end_of_media(self):
        self.play(A)
        self.fake.finish()
        self.deliver()
        self.assertEqual(self.record.events[1:],
                         [(PlaybackEvent.END_OF_MEDIA, {"uri": A})])

    def test_two_tracks_in_order(self):
        self.play(A)
        self.fake.finish()
        self.deliver()
        self.play(B)
        self.fake.finish()
        self.deliver()
        self.assertEqual(self.record.events, [
            (PlaybackEvent.TRACK_START, {"uri": A}),
            (PlaybackEvent.END_OF_MEDIA, {"uri": A}),
            (PlaybackEvent.TRACK_START, {"uri": B}),
            (PlaybackEvent.END_OF_MEDIA, {"uri": B})])

    def test_late_end_of_stopped_track_does_not_end_the_next(self):
        """Issue 41: stop(), load_track(B), play(), the late blank line of
        A, the start line of B, the blank line of B."""
        self.play(A)
        self.assertTrue(self.service.stop())
        self.assertTrue(self.service.load_track(B))
        self.service.play()
        self.assertEqual(self.fake.held[0], "EOF code: 4  \n")
        self.assertEqual(self.fake.held[-1], "Starting playback...\n")
        self.deliver()
        self.fake.finish()
        self.deliver()
        self.assertEqual(self.record.events, [
            (PlaybackEvent.TRACK_START, {"uri": A}),
            (PlaybackEvent.TRACK_START, {"uri": B}),
            (PlaybackEvent.END_OF_MEDIA, {"uri": B})])

    @pytest.mark.xfail(strict=True, raises=AssertionError,
                       reason="ovos-media-plugin-mplayer#42")
    def test_blank_line_in_a_track_reports_nothing(self):
        self.play(A)
        self.fake.stdout.write("\n")
        self.assertTrue(self.fake.settle(_TIMEOUT))
        self.assertEqual(self.record.events,
                         [(PlaybackEvent.TRACK_START, {"uri": A})])

    def test_each_service_reports_its_own_events(self):
        other = ovos_plugin_mplayer.MplayerOCPVideoService({})
        self.addCleanup(other.shutdown)
        other_record = Recorder()
        other.bind_event_reporter(other_record)
        self.play(A)
        self.fake.finish()
        self.deliver()
        self.assertEqual(len(self.record.events), 2)
        self.assertEqual(other_record.events, [])

    def test_shutdown_two_times(self):
        self.play(A)
        self.service.shutdown()
        self.service.shutdown()
        reader = [t for t in threading.enumerate()
                  if t.name == "MplayerStdoutEvents" and t.mpc is self.service.mpc]
        for thread in reader:
            thread.join(_TIMEOUT)
        self.assertFalse(any(t.is_alive() for t in reader))
        self.assertEqual(self.fake.poll(), 0)

    @pytest.mark.xfail(strict=True, raises=AssertionError,
                       reason="ovos-media-plugin-mplayer#45")
    def test_late_start_line_of_a_replaced_track_reports_nothing(self):
        """The start and the end of A arrive after load_track(B)."""
        self.assertTrue(self.service.load_track(A))
        self.assertTrue(self.service.load_track(B))
        self.assertEqual(self.fake.held.count("Starting playback...\n"), 2)
        self.deliver()
        self.assertEqual(self.record.events,
                         [(PlaybackEvent.TRACK_START, {"uri": B})])
        self.fake.finish()
        self.deliver()
        self.assertEqual(self.record.events[1:],
                         [(PlaybackEvent.END_OF_MEDIA, {"uri": B})])

    @pytest.mark.xfail(strict=True, raises=AssertionError,
                       reason="ovos-media-plugin-mplayer#46")
    def test_replaced_track_with_no_blank_line(self):
        """The events do not depend on the blank lines between two files."""
        self.fake.blank_on_replace = False
        self.play(A)
        self.play(B)
        self.fake.finish()
        self.deliver()
        self.assertEqual(self.record.events, [
            (PlaybackEvent.TRACK_START, {"uri": A}),
            (PlaybackEvent.TRACK_START, {"uri": B}),
            (PlaybackEvent.END_OF_MEDIA, {"uri": B})])

    @pytest.mark.xfail(strict=True, raises=AssertionError,
                       reason="ovos-media-plugin-mplayer#40")
    def test_file_that_does_not_open_reports_error(self):
        self.play(A)
        self.fake.opens = False
        self.play(B)
        self.assertEqual(self.record.events, [
            (PlaybackEvent.TRACK_START, {"uri": A}),
            (PlaybackEvent.ERROR, {"uri": B, "error": f"mplayer cannot play {B}"})])
        self.assertFalse(self.service.stop())

    @pytest.mark.xfail(strict=True, raises=AssertionError,
                       reason="ovos-media-plugin-mplayer#40")
    def test_stop_while_a_file_opens_reports_stopped(self):
        """mplayer ends a slow open on the stop command."""
        self.fake.opens = False
        self.assertTrue(self.service.load_track(A))
        self.assertTrue(self.service.stop())
        self.deliver()
        self.assertEqual(self.record.events,
                         [(PlaybackEvent.STOPPED, {"uri": A})])

    def test_stderr_line_reports_nothing(self):
        self.play(A)
        self.fake.stderr.write("Audio output truncated at end.\n")
        self.assertTrue(self.fake.stderr.drained(_TIMEOUT))
        self.assertEqual(len(self.record.events), 1)

    def test_shutdown_ends_the_process_without_error(self):
        """Issue 34: shutdown() raised KeyError."""
        service = ovos_plugin_mplayer.MplayerOCPAudioService({})
        fake = self.processes[-1]
        self.assertTrue(service.load_track(A))
        service.shutdown()
        self.assertEqual(fake.poll(), 0)
        self.assertIn(("stop", ""), fake.commands)
        self.assertEqual(fake.commands[-1], ("quit", ""))


class TestPosition(EngineCase):

    def test_position_and_length_in_milliseconds(self):
        self.play(A)
        self.fake.release()
        self.assertEqual(self.service.get_track_position(), 12500)
        self.assertEqual(self.service.get_track_length(), 200000)

    def test_stream_length_is_minus_one(self):
        self.play(A)
        self.fake.release()
        self.fake.length = 0.0
        self.assertEqual(self.service.get_track_length(), -1)

    def test_nothing_playing_is_none_and_mplayer_is_not_asked(self):
        self.assertIsNone(self.service.get_track_position())
        self.assertIsNone(self.service.get_track_length())
        self.assertEqual([c for c, _ in self.fake.commands if c.startswith("get_")], [])

    def test_no_answer_is_none(self):
        """Issue 36: no answer raised queue.Empty."""
        self.play(A)
        self.fake.release()
        self.fake.answers = False
        self.assertIsNone(self.service.get_track_position())
        self.assertIsNone(self.service.get_track_length())

    def test_seek_sends_seconds(self):
        self.play(A)
        self.service.set_track_position(5000)
        self.assertEqual(self.fake.commands[-1], ("set_property", "time_pos 5.0"))

    def test_answer_after_the_end_is_none(self):
        """mplayerlib answers None when the track ended during the question."""
        self.play(A)
        self.fake.release()
        self.service.mpc.playing = False
        self.assertIsNone(self.service.get_track_position())
        self.assertIsNone(self.service.get_track_length())

    def test_an_old_answer_does_not_shift_the_next(self):
        """Issue 36: an answer that a question left in the queue was read
        as the answer of the next question."""
        self.play(A)
        self.fake.release()
        self.service.mpc._stdout_queue.put_nowait("ANS_TIME_POSITION=12.5\n")
        self.assertEqual(self.service.get_track_length(), 200000)
        with self.assertRaises(queue.Empty):
            self.service.mpc._stdout_queue.get_nowait()


if __name__ == "__main__":
    unittest.main()
