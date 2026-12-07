# ovos-media-plugin-mplayer documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

This plugin lets ovos-media and ovos-audio play files and HTTP streams through mplayer in slave mode.

The plugin supplies 3 backends: `ovos-media-audio-plugin-mplayer`, `ovos-media-video-plugin-mplayer` and the legacy `ovos_mplayer`.

## Quickstart

```bash
uv pip install --prerelease=allow ovos-media-plugin-mplayer
```

```json
{
  "media": {
    "preferred_audio_services": ["ovos-media-audio-plugin-mplayer"]
  }
}
```

## Pages

| Page | What you get there |
| :--- | :--- |
| [System requirements](requirements.md) | The `mplayer` program, the URI schemes, and what the tests cover |
| [Playback events](events.md) | Which `PlaybackEvent` the plugin reports, and the mplayer output behind each one |
| [Legacy ovos-audio](legacy-audio.md) | The `mycroft.plugin.audioservice` entry point and its config |
| [Known limits](limits.md) | Limits, with links to the open issues |

## Related pages in ovos-media

- [Playback backends](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backends.md)
- [Backend events](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backend-events.md)
