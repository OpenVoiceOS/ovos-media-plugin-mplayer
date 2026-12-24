# ovos-media-plugin-mplayer documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: python3 docs/check_examples.py
see: ../README.md
-->

This plugin lets ovos-media and ovos-audio play files and HTTP or HTTPS streams through mplayer.

To install and configure the plugin, read the [README](../README.md).

| Page | What you get there |
| :--- | :--- |
| [System requirements](requirements.md) | The `mplayer` program, its command line, the URIs that play and the tests |
| [Playback events](events.md) | Which `PlaybackEvent` the plugin reports, and the mplayer output behind each one |
| [Legacy ovos-audio](legacy-audio.md) | The `mycroft.plugin.audioservice` backend and its configuration |
| [Known limits](limits.md) | What does not work, with the open issues |

## Related pages in ovos-media

- [Playback backends](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backends.md)
- [Backend events](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backend-events.md)
