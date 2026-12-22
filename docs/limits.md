# Known limits
<!-- agent-hint
covers: the known limits of the mplayer plugin, each with its open issue or its code line
source: ovos_plugin_mplayer/, test/, gh issue list -R OpenVoiceOS/ovos-media-plugin-mplayer
generated: no
verify: test -f test/data/radio.log && grep -q 'EOF code: ' ovos_plugin_mplayer/mplayerlib.py
see: index.md
-->

This page lists the limits of the plugin that a user can meet, and the issue that tracks each one.

## Example

```bash
gh issue list -R OpenVoiceOS/ovos-media-plugin-mplayer --state open
```

## Limits

| Limit | Where | Issue |
| :--- | :--- | :--- |
| The test suite starts no real mplayer. It replays the stdout of MPlayer 1.5, recorded with a null audio output. | `test/data/` | none |
| A file that breaks off, such as a truncated download, reports `END_OF_MEDIA`. mplayer writes the same `EOF code: 1` for it as for a natural end. | `MplayerStdoutEvents.run` | none |
| A playlist file, such as `.m3u` or `.pls`, reports `ERROR`. mplayer does not play a playlist that `loadfile` names. | `MplayerCtrl.loadfile` | none |
| The end of a track whose end line arrives after the next `loadfile` reports nothing. When a track ends and the host loads the next one before the reader thread reads the end line, the host gets no `END_OF_MEDIA` for it. | `MplayerBaseService.handle_media_finished` | none |
| After a natural end, `play()` with no `load_track()` starts the track again. A `stop()` before the start line returns `True`, but the template forwards the late `TRACK_START`, and the end reports `END_OF_MEDIA`, not `STOPPED`. ovos-media calls `load_track()` before each `play()`, so it does not reach this order. | `MediaBackend.play` of ovos-plugin-manager | [ovos-plugin-manager#511](https://github.com/OpenVoiceOS/ovos-plugin-manager/issues/511) |
| `load_track` opens the URI with `urlopen` to follow redirects before `loadfile`. A URI that `urlopen` cannot open does not load. | `MplayerCtrl.loadfile` | none |
| The plugin accepts only the `file`, `http` and `https` schemes. | `supported_uris()` | none |

---
[← Legacy ovos-audio](legacy-audio.md) · [Home](index.md)
