# Playback events
<!-- agent-hint
covers: which PlaybackEvent the ovos-media backends report, the mplayer output behind each one, and what each verb sends
source: ovos_plugin_mplayer/__init__.py:MplayerBaseService, ovos_plugin_mplayer/mplayerlib.py:MplayerStdoutEvents
generated: no
verify: python3 docs/check_examples.py
see: legacy-audio.md
-->

This page tells you which `PlaybackEvent` the ovos-media backends of this plugin report, and which mplayer output causes each one. The legacy `ovos_mplayer` service uses other callbacks. See [Legacy ovos-audio](legacy-audio.md).

## Example

A track that plays to its end gives this sequence:

```text
load_track(uri)  -> sends loadfile, returns True; the call reports nothing
                    mplayer writes "Playing <file>."
                    mplayer writes "Starting playback..." -> TRACK_START(uri)
play()           -> no command: loadfile started the track
                    mplayer writes "EOF code: 1"          -> END_OF_MEDIA(uri)
```

A track that the host stops gives this sequence:

```text
stop()           -> sends the mplayer "stop" command, returns True
                    mplayer writes "EOF code: 4"          -> STOPPED(uri)
```

A file that opens but that mplayer cannot play gives this sequence:

```text
load_track(uri)  -> sends loadfile, returns True
                    mplayer writes "Playing <file>."
                    mplayer writes "*** uninit(...)"      -> ERROR(uri)
```

For a URI that `urlopen` cannot open, `load_track` returns `False` and reports nothing.

## How the plugin reports

The ovos-media backends do not send playback state on the message bus. They call `self.report(...)` or `self.report_track_end(...)` of `ovos-plugin-manager`. `report_track_end` reports `ERROR` when it gets an error. It reports `STOPPED` when `stop()` ended the track, and `END_OF_MEDIA` in the other cases.

The handlers run on the stdout reader thread of `mplayerlib`. They send no `get_*` query, because the answer comes through the same thread.

## Events

| Event | When | mplayer output | Handler |
| :--- | :--- | :--- | :--- |
| `TRACK_START` | Playback starts | `Starting playback...` | `handle_media_started` |
| `END_OF_MEDIA` | The track ends with no stop request | `EOF code:` after a start line | `handle_media_finished` |
| `STOPPED` | The track ends after `stop()`, or `stop()` ends a slow open | `EOF code:`, or `*** uninit(` with no start line | `handle_media_finished`, `handle_media_failed` |
| `ERROR` | mplayer cannot play the file that it opened | `*** uninit(` with no start line, after two blank lines | `handle_media_failed` |

mplayer writes `EOF code` and `*** uninit` only at the message level that the plugin sets. A blank line alone has no meaning, because mplayer writes one before each ICY title of a radio stream. A `*** uninit` line after one blank line means that only the audio or video output closed.

The plugin does not use the number of the `EOF code` line. The backends report no `PAUSED` or `RESUMED`.

A `stop()` can come before the start of a track. If the start then arrives within 30 seconds, the `ovos-plugin-manager` template does not send `TRACK_START` to the host. It stops the track again.

## Verbs

| Verb | What it does |
| :--- | :--- |
| `load_track(uri)` | Sends `loadfile`, then sets `volume` to 100, and `fullscreen` for video. It returns `False` when it cannot send `loadfile`. |
| `play()` | Sends `loadfile` of the last URI again when mplayer holds no track, for example after its end. In all other cases it sends nothing. |
| `stop()` | Sends `stop`. It returns `False` when no track is loaded. |
| `pause()`, `resume()` | Send `pause`, which toggles. They act only on a track that started. |
| `lower_volume()` | Sets `volume` to 50 on a track that started. |
| `restore_volume()` | Sets `volume` to 100 on a track that started. |
| `get_track_position()` | Sends `get_time_pos`. It returns milliseconds, or `None` when nothing plays or mplayer gives no answer. |
| `get_track_length()` | Sends `get_time_length`. It returns milliseconds, `-1` for a stream with no length, or `None`. |
| `set_track_position(ms)` | Sets the mplayer `time_pos` property on a track that started. |

A `play()` call directly after `stop()`, before mplayer writes the end line, sends nothing.

## Which track an event names

mplayer opens the files in the order of the `loadfile` commands, and writes a `Playing` line for each one. The plugin gives each `loadfile` command a number, and ties each `Playing` line to the next number. The start, the end or the failure that follows belongs to that command.

A track that a later `loadfile` replaced reports nothing more. Thus a late start or a late end of track A never touches track B.

Take the order `stop()`, `load_track(B)`, `play()`, late end of A, start of B, end of B. The host gets `TRACK_START(B)` and `END_OF_MEDIA(B)`, and nothing for A.

---
[← System requirements](requirements.md) · [Home](index.md) · [Legacy ovos-audio →](legacy-audio.md)
