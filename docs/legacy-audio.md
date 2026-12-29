# Legacy ovos-audio
<!-- agent-hint
covers: the mycroft.plugin.audioservice backend, its configuration and how it reports playback to ovos-audio
source: pyproject.toml, ovos_plugin_mplayer/audio.py
generated: no
verify: python3 docs/check_examples.py
see: limits.md
-->

This page tells you how to use the plugin with the legacy `ovos-audio` service instead of ovos-media. The legacy backend plays audio only.

## Example

```json
{
  "Audio": {
    "default-backend": "mplayer",
    "backends": {
      "mplayer": {
        "type": "ovos_mplayer",
        "active": true
      }
    }
  }
}
```

## Steps

1. Install the plugin in the environment of `ovos-audio`.
2. Add the `Audio` keys from the example to `mycroft.conf`.
3. Restart ovos-audio.

This plugin needs `ovos-plugin-manager` 3.2.4a1 or later. `ovos-audio` 1.2.0 requires a version below 3.0.0, so use a prerelease of `ovos-audio`.

## Configuration

| Key | Default | Effect |
| :--- | :--- | :--- |
| `Audio.backends.<name>.type` | none | `ovos_mplayer` or `mplayer` selects this backend. |
| `Audio.backends.<name>.active` | `true` | `false` does not load the entry. |
| `Audio.default-backend` | `mpv` | ovos-audio uses the backend with this name when the request names no other backend. When no loaded backend has this name, it uses the first loaded backend. The value `mpv` comes from the default `mycroft.conf` of `ovos-config`. |
| `enable_old_audioservice` | `true` | ovos-audio starts the legacy service only when this is `true`. |

`load_service` makes one `MplayerAudioService`, and thus one mplayer process, for each active entry of this type.

## How the legacy service reports playback

| What happens | What the backend does |
| :--- | :--- |
| mplayer writes a start line for the current request | Calls the track callback with `"track"` |
| mplayer writes an `EOF code` line for the current request after a start line | Calls the track callback with `None`, then `ocp_stop()` |
| A start or end arrives for a track replaced by a newer play request | Ignores it, even if both requests used the same URI |
| `urlopen` cannot open the URI | `play()` raises, and ovos-audio marks the media invalid |
| mplayer cannot play a file that opened | Nothing |

`get_track_position()` and `get_track_length()` answer in milliseconds. They answer `None` when nothing plays or mplayer gives no answer. The length of a stream with no length is `0`.

`stop()` returns `False` and sends nothing when mplayer did not start a track. Volume ducking sets the mplayer volume to 50, and then back to 100.

`MplayerAudioService` uses the `AudioBackend` template of `ovos-plugin-manager`. It shares `mplayerlib` and the `ask_seconds` function with the ovos-media backends. `ask_seconds` reads the position and the length. It shares no other code with them.

---
[← Playback events](events.md) · [Home](index.md) · [Known limits →](limits.md)
