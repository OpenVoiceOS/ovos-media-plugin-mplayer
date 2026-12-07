"""The backends build on the right base classes, and the legacy loader
builds one backend for each active mplayer entry. ``MplayerCtrl`` is a mock,
so no process starts."""
import unittest
from unittest.mock import MagicMock, patch

from ovos_plugin_manager.templates.audio import AudioBackend
from ovos_plugin_manager.templates.media import (
    AudioPlayerBackend, VideoPlayerBackend)

import ovos_plugin_mplayer
import ovos_plugin_mplayer.audio
from ovos_plugin_mplayer import MplayerOCPAudioService, MplayerOCPVideoService
from ovos_plugin_mplayer.audio import MplayerAudioService, load_service


class MockedEngine(unittest.TestCase):
    def setUp(self):
        for module in (ovos_plugin_mplayer, ovos_plugin_mplayer.audio):
            patcher = patch.object(module, "MplayerCtrl", MagicMock())
            patcher.start()
            self.addCleanup(patcher.stop)


class TestNewBackends(MockedEngine):
    def test_audio_backend_is_audioplayerbackend(self):
        self.assertIsInstance(MplayerOCPAudioService({}), AudioPlayerBackend)

    def test_video_backend_is_videoplayerbackend(self):
        self.assertIsInstance(MplayerOCPVideoService({}), VideoPlayerBackend)

    def test_audio_starts_mplayer_without_video(self):
        MplayerOCPAudioService({})
        ovos_plugin_mplayer.MplayerCtrl.assert_called_once_with(
            mplayer_args=["-novideo"])

    def test_supported_uris(self):
        self.assertEqual(MplayerOCPAudioService({}).supported_uris(),
                         ['file', 'http', 'https'])


class TestLegacyAdapter(MockedEngine):
    def test_legacy_is_audiobackend(self):
        svc = MplayerAudioService({}, bus=MagicMock(), name='mplayer')
        self.assertIsInstance(svc, AudioBackend)

    def test_supported_uris(self):
        svc = MplayerAudioService({}, bus=MagicMock(), name='mplayer')
        self.assertEqual(svc.supported_uris(), ['file', 'http', 'https'])

    def test_load_service_builds_active_mplayer_backends(self):
        cfg = {"backends": {
            "a": {"type": "mplayer", "active": True},
            "b": {"type": "mplayer", "active": False},
            "c": {"type": "mpv", "active": True},
        }}
        services = load_service(cfg, bus=MagicMock())
        self.assertEqual([s.name for s in services], ["a"])

    def test_load_service_empty(self):
        self.assertEqual(load_service({"backends": {}}, bus=MagicMock()), [])


if __name__ == "__main__":
    unittest.main()
