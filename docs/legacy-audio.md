# Legacy ovos-audio
<!-- agent-hint
covers: the mycroft.plugin.audioservice entry point, its config and how it reports playback to ovos-audio
source: pyproject.toml, ovos_plugin_mplayer/audio.py
generated: no
verify: grep -q '^ovos_mplayer = "ovos_plugin_mplayer.audio"' pyproject.toml && grep -q "in \['mplayer', 'ovos_mplayer'\]" ovos_plugin_mplayer/audio.py && grep -q "backends\[b\].get('active', True)" ovos_plugin_mplayer/audio.py
see: limits.md
-->

This page tells you how to use the plugin with the legacy `ovos-audio` service instead of ovos-media.

## Example

```json
{
  "Audio": {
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
2. Add a backend entry with `"type": "ovos_mplayer"` (or `"mplayer"`) under the `backends` block that ovos-audio reads.
3. Restart ovos-audio.

## Reference

| Item | Value |
| :--- | :--- |
| Entry-point group | `mycroft.plugin.audioservice` |
| Entry-point name | `ovos_mplayer`, which points to the module `ovos_plugin_mplayer.audio` |
| Loader | `load_service(base_config, bus)` makes one `MplayerAudioService` for each entry in `backends` |
| Accepted `type` values | `mplayer`, `ovos_mplayer` |
| `active` default | `true`: an entry with no `active` key loads |

`MplayerAudioService` is a class of its own on the v1 `AudioBackend` template. It shares `mplayerlib` with the ovos-media backends, but no playback code.

### How the legacy service reports playback

| What happens | Call |
| :--- | :--- |
| mplayer writes a start line | `_track_start_callback("track")` |
| mplayer writes an `EOF code` line after a start line | `_track_start_callback(None)`, then `ocp_stop()` |
| mplayer cannot open the file | nothing |

`get_track_length()` answers `0` for a stream, and `None` when nothing plays.

---
[← Playback events](events.md) · [Home](index.md) · [Known limits →](limits.md)
