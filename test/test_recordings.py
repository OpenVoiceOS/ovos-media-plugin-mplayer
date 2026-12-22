"""The events for the stdout of a real mplayer, replayed from ``test/data``.

The recordings come from MPlayer 1.5 (Debian 12), with the message level of
``mplayerlib`` and ``-ao null``. ``radio.log`` is an MP3 stream with ICY titles.
"""
import os
from unittest.mock import patch

import pytest
from ovos_plugin_manager.templates.media import PlaybackEvent

from fake_mplayer import FakeUrlopen, ReplayMplayer
from ovos_plugin_mplayer import MplayerOCPAudioService, mplayerlib
from ovos_plugin_mplayer.audio import MplayerAudioService

DATA = os.path.join(os.path.dirname(__file__), "data")
A = "file:///m/a.wav"
B = "file:///m/b.mp3"
RADIO = "http://127.0.0.1:8000/radio.mp3"
START, END = PlaybackEvent.TRACK_START, PlaybackEvent.END_OF_MEDIA
STOPPED, ERROR = PlaybackEvent.STOPPED, PlaybackEvent.ERROR


@pytest.fixture
def replay():
    """``replay(name, service_class)`` returns a service and the fake process
    that writes the recording ``name``."""
    services = []

    def make(name, service_class=MplayerOCPAudioService):
        path = os.path.join(DATA, f"{name}.log")
        with patch.object(mplayerlib, "Popen",
                          side_effect=lambda *a, **k: ReplayMplayer(path, *a, **k)):
            services.append(service_class({}))
        return services[-1], services[-1].mpc._process

    with patch.object(mplayerlib, "urlopen", FakeUrlopen()):
        yield make
        for service in services:
            service.shutdown()


def record(service):
    events = []
    service.bind_event_reporter(
        lambda event, **data: events.append((event, data.get("uri"))))
    return events


def load(service, fake, uri):
    assert service.load_track(uri)
    service.play()
    assert fake.step()


def test_natural_end(replay):
    service, fake = replay("natural_end")
    events = record(service)
    load(service, fake, A)
    assert events == [(START, A), (END, A)]


def test_stop(replay):
    service, fake = replay("stop")
    events = record(service)
    load(service, fake, A)
    assert service.stop()
    assert fake.step()
    assert events == [(START, A), (STOPPED, A)]


def test_replace(replay):
    service, fake = replay("replace")
    events = record(service)
    load(service, fake, A)
    load(service, fake, B)
    assert events == [(START, A), (START, B), (END, B)]


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="ovos-media-plugin-mplayer#40")
def test_missing_file_and_noise(replay):
    service, fake = replay("not_opened")
    events = record(service)
    for uri in ("file:///m/missing.mp3", "file:///m/noise.mp3"):
        load(service, fake, uri)
        assert events == [(ERROR, uri)]
        events.clear()


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="ovos-media-plugin-mplayer#42")
def test_radio_title_does_not_end_the_track(replay):
    service, fake = replay("radio")
    events = record(service)
    load(service, fake, RADIO)
    assert events == [(START, RADIO)]
    assert service.stop()
    assert fake.step()
    assert events == [(START, RADIO), (STOPPED, RADIO)]


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="ovos-media-plugin-mplayer#42")
def test_radio_title_does_not_end_the_track_of_the_legacy_service(replay):
    service, fake = replay("radio", MplayerAudioService)
    calls = []
    service.set_track_start_callback(calls.append)
    service.add_list([RADIO])
    service.play()
    assert fake.step()
    assert calls == ["track"]
