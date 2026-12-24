# ovos-media-plugin-mplayer
<!-- agent-hint
covers: what the plugin does, install, configuration, the three backends
source: pyproject.toml, ovos_plugin_mplayer/__init__.py, ovos_plugin_mplayer/audio.py
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://github.com/OpenVoiceOS) plugin plays audio and video through the `mplayer` program. It supplies an audio backend and a video backend for [ovos-media](https://github.com/OpenVoiceOS/ovos-media). It also supplies an audio backend for the legacy [ovos-audio](https://github.com/OpenVoiceOS/ovos-audio) service.

## Install

```bash
uv pip install --prerelease=allow ovos-media-plugin-mplayer
```

The flag is necessary because the plugin releases, and the `ovos-plugin-manager` versions that it needs, are prereleases.

Install the plugin in the Python environment that runs ovos-media or ovos-audio. Then restart that service. The `mplayer` program must be on the `PATH` of the service. See [System requirements](docs/requirements.md).

## Backends

| Used by | Entry-point group | Entry-point name | Loads |
| :--- | :--- | :--- | :--- |
| ovos-media, audio | `opm.media.audio` | `ovos-media-audio-plugin-mplayer` | `ovos_plugin_mplayer:MplayerOCPAudioService` |
| ovos-media, video | `opm.media.video` | `ovos-media-video-plugin-mplayer` | `ovos_plugin_mplayer:MplayerOCPVideoService` |
| legacy ovos-audio | `mycroft.plugin.audioservice` | `ovos_mplayer` | `ovos_plugin_mplayer.audio` |

## Configuration

This `mycroft.conf` block is for ovos-media. For the legacy service, see [Legacy ovos-audio](docs/legacy-audio.md).

```json
{
  "enable_old_audioservice": false,
  "media": {
    "preferred_audio_services": ["ovos-media-audio-plugin-mplayer"],
    "preferred_video_services": ["ovos-media-video-plugin-mplayer"],
    "video_players": {
      "mplayer": {
        "module": "ovos-media-video-plugin-mplayer",
        "fullscreen": true
      }
    }
  }
}
```

By default, ovos-media loads both backends of an installed plugin with no `*_players` entry. An entry changes a setting.

| Key | Default | Effect |
| :--- | :--- | :--- |
| `enable_old_audioservice` | `true` | ovos-audio reads this key. Set `false` so that the legacy service does not play media. |
| `media.preferred_audio_services` | none | The list from which ovos-media selects the audio backend. |
| `media.preferred_video_services` | none | The list from which ovos-media selects the video backend. |
| `media.video_players.<name>.module` | none | The entry-point name. It is necessary in each entry. |
| `media.video_players.<name>.fullscreen` | `true` | The video backend sets the mplayer `fullscreen` property to this value for each track. |

`fullscreen` is the only key that the ovos-media backends of this plugin read. For the other keys and the selection order, see the [ovos-media configuration reference](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/configuration.md).

## Documentation

| Page | What you get there |
| :--- | :--- |
| [System requirements](docs/requirements.md) | The `mplayer` program, its command line and the URIs that play |
| [Playback events](docs/events.md) | What the ovos-media backends report, and what each verb sends to mplayer |
| [Legacy ovos-audio](docs/legacy-audio.md) | The configuration and the behavior of the legacy backend |
| [Known limits](docs/limits.md) | What does not work, with the open issues |
| [OVOS technical manual: media plugins](https://openvoiceos.github.io/beta-technical-manual/media-plugins/) | The playback plugins of OpenVoiceOS |

## License

[Apache-2.0](LICENSE)
