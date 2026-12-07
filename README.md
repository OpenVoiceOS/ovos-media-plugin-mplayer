# ovos-media-plugin-mplayer

This plugin adds mplayer as an audio and video backend for [ovos-media](https://github.com/OpenVoiceOS/ovos-media), and as a backend for the legacy ovos-audio service.

## Install

```bash
uv pip install --prerelease=allow ovos-media-plugin-mplayer
```

The `mplayer` program must be on the machine. See [System requirements](docs/requirements.md).

## Configuration

```json
{
  "media": {
    "preferred_audio_services": ["ovos-media-audio-plugin-mplayer"],
    "preferred_video_services": ["ovos-media-video-plugin-mplayer"]
  }
}
```

## Documentation

The full documentation is in [docs/](docs/index.md).
