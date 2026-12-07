# Playback events
<!-- agent-hint
covers: which PlaybackEvent the mplayer backends report, and the mplayer output behind each one
source: ovos_plugin_mplayer/__init__.py:MplayerBaseService, ovos_plugin_mplayer/mplayerlib.py:MplayerStdoutEvents
generated: no
verify: grep -q 'self.report(PlaybackEvent.TRACK_START, uri=self._playing\[1\])' ovos_plugin_mplayer/__init__.py && grep -q 'self.report_track_end(uri=ended\[1\])' ovos_plugin_mplayer/__init__.py
see: legacy-audio.md
-->

This page tells you which `PlaybackEvent` the ovos-media backends of this plugin report, and which mplayer output causes each one. The legacy `ovos_mplayer` service uses other callbacks; see [Legacy ovos-audio](legacy-audio.md).

## Example

A track that plays to its end gives this sequence:

```text
load_track(uri)  -> sends loadfile, returns True; the call reports nothing
                    mplayer writes "Starting playback..." -> TRACK_START(uri)
play()           -> no command: loadfile started the track
                    mplayer writes a blank line            -> END_OF_MEDIA(uri)
```

A track that ovos-media stops gives this sequence:

```text
stop()           -> sends the mplayer "stop" command, returns True
                    mplayer writes a blank line            -> STOPPED(uri)
```

## How the plugin reports

The plugin never sends playback state on the message bus. It calls `self.report(...)` or `self.report_track_end(...)` of `ovos-plugin-manager`. `report_track_end` reports `STOPPED` after a call to `stop()`, and `END_OF_MEDIA` in all other cases.

The handlers run on the stdout reader thread of `mplayerlib`. They send no `get_*` query: the answer comes through the same thread.

## Reference

| Event | When | mplayer output | Code |
| :--- | :--- | :--- | :--- |
| `TRACK_START` | Playback starts | `Starting playback...`, or an `ICY Info` line | `handle_media_started` |
| `END_OF_MEDIA` | The track ends with no stop request | a blank line after a start line | `handle_media_finished` |
| `STOPPED` | The track ends after `stop()` | a blank line after a start line | `handle_media_finished` |

The plugin reports no `PAUSED`, `RESUMED` or `ERROR`. A `load_track` that cannot send `loadfile` returns `False` and reports nothing.

| Verb | Command |
| :--- | :--- |
| `load_track(uri)` | `loadfile`, then `volume` (and `fullscreen` for video) |
| `play()` | `loadfile` of the loaded uri when `stop()` or the end of the track unloaded it; else nothing |
| `stop()` | `stop` when a loaded track did not end; returns `False` when nothing plays |
| `pause()`, `resume()` | `pause`, which toggles |
| `get_track_position()` | `get_time_pos`; milliseconds, or `None` when nothing plays or mplayer gives no answer |
| `get_track_length()` | `get_time_length`; milliseconds, `-1` for a stream (mplayer answers `0`), or `None` |
| `set_track_position(ms)` | `set_property time_pos` |

### Which track an event names

mplayer names no track in its output. The plugin gives each `loadfile` command a number. A start line belongs to the last `loadfile`. The end that follows the start line belongs to the same `loadfile`. When a later `loadfile` replaced that track before its end line arrived, the end reports nothing. Thus a late end of track A never ends track B, and it does not use the stop request that belongs to B.

For the order `stop()`, `load_track(B)`, `play()`, late blank line of A, start line of B, blank line of B, the host gets `TRACK_START(B)` and `END_OF_MEDIA(B)`, and nothing for A.

---
[← System requirements](requirements.md) · [Home](index.md) · [Legacy ovos-audio →](legacy-audio.md)
