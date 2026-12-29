"""The legacy ovos-audio backend plays through the real ``mplayerlib`` with
a fake mplayer process, in the call order of ovos-audio."""
import os
import unittest
from unittest.mock import patch

from fake_mplayer import FakeMplayer, FakeUrlopen
from ovos_utils.fakebus import FakeBus
from ovos_utils.ocp import MediaState, PlayerState

from ovos_plugin_mplayer import mplayerlib
from ovos_plugin_mplayer.audio import MplayerAudioService, load_service

URI = "file:///tmp/a.wav"


class TestLegacyPlay(unittest.TestCase):
    def setUp(self):
        print("mplayerlib:", mplayerlib.__file__)
        self.assertTrue(mplayerlib.__file__.endswith(
            os.path.join("ovos_plugin_mplayer", "mplayerlib.py")))
        self.processes = []
        for patcher in (
                patch.object(mplayerlib, "Popen", side_effect=self._new_process),
                patch.object(mplayerlib, "urlopen", FakeUrlopen())):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.bus = FakeBus()
        self.states = []
        for msg_type in ("ovos.common_play.media.state",
                         "ovos.common_play.player.state"):
            self.bus.on(msg_type,
                        lambda msg: self.states.append(msg.data["state"]))
        config = {"backends": {"mplayer": {"type": "mplayer", "active": True}}}
        self.service = load_service(config, self.bus)[0]
        self.addCleanup(self.service.shutdown)
        self.fake = self.processes[-1]
        self.tracks = []
        self.service.set_track_start_callback(self.tracks.append)

    def _new_process(self, *args, **kwargs):
        self.processes.append(FakeMplayer(*args, **kwargs))
        return self.processes[-1]

    def _play(self):
        self.service.clear_list()
        self.service.add_list([URI])
        self.service.play()
        self.assertTrue(self.fake.settle(2))

    def test_play_in_the_order_of_ovos_audio(self):
        """Issue 35: play() raised AttributeError: meta."""
        self.assertIsInstance(self.service, MplayerAudioService)
        self._play()
        self.assertIn(("loadfile", URI), self.fake.commands)
        self.assertEqual(self.tracks, ["track"])

    def test_natural_end_reports_end_of_media(self):
        self._play()
        self.states.clear()
        self.fake.finish()
        self.assertTrue(self.fake.settle(2))
        self.assertEqual(self.tracks, ["track", None])
        self.assertEqual(self.states,
                         [PlayerState.STOPPED, MediaState.END_OF_MEDIA])

    def test_late_stop_does_not_end_the_next_track(self):
        self._play()
        self.service.ocp_start()
        self.fake.hold()
        self.assertTrue(self.service.stop())
        self.service.ocp_stop()
        self.assertTrue(self.fake.settle())
        self.states.clear()
        self.tracks.clear()

        next_uri = "file:///tmp/b.wav"
        self.service.clear_list()
        self.service.add_list([next_uri])
        self.service.play()
        self.service.ocp_start()
        self.fake.release()
        self.assertTrue(self.fake.settle())
        self.assertEqual(self.service._now_playing, next_uri)
        self.assertEqual(self.tracks, ["track"])
        self.assertNotIn(MediaState.END_OF_MEDIA, self.states)

        self.fake.finish()
        self.assertTrue(self.fake.settle())
        self.assertEqual(self.tracks, ["track", None])
        self.assertEqual(self.states.count(MediaState.END_OF_MEDIA), 1)

    def test_replaying_same_uri_ignores_the_replaced_load(self):
        self._play()
        self.tracks.clear()
        self._play()
        self.assertEqual(self.tracks, ["track"])
        self.assertEqual(self.service._now_playing, URI)
        self.fake.finish()
        self.assertTrue(self.fake.settle())
        self.assertEqual(self.tracks, ["track", None])

    def test_failed_load_does_not_consume_the_next_start(self):
        self.service.add_list([URI])
        with patch.object(self.service.mpc, "loadfile", side_effect=OSError), self.assertRaises(OSError):
            self.service.play()
        self._play()
        self.assertEqual(self.tracks, ["track"])

    def test_play_without_track_sends_nothing(self):
        self.service.play()
        self.assertEqual(self.fake.commands, [])

    def test_position_and_length(self):
        self.assertIsNone(self.service.get_track_position())
        self._play()
        self.assertEqual(self.service.get_track_position(), 12500)
        self.assertEqual(self.service.get_track_length(), 200000)
        self.fake.length = 0.0
        self.assertEqual(self.service.get_track_length(), 0)

    def test_a_stopped_player_does_not_seek(self):
        self.service.seek_forward(5)
        self.assertEqual(self.fake.commands, [])

    def test_set_track_position_sends_seconds(self):
        self._play()
        self.service.set_track_position(5000)
        self.assertEqual(self.fake.commands[-1], ("set_property", "time_pos 5.0"))

    def test_a_playing_track_seeks(self):
        self._play()
        self.service.seek_forward(5)
        self.assertEqual(self.fake.commands[-1], ("set_property", "time_pos 17.5"))


if __name__ == "__main__":
    unittest.main()
