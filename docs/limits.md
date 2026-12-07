# Known limits
<!-- agent-hint
covers: the known limits of the mplayer plugin, each with its open issue or its code line
source: ovos_plugin_mplayer/, test/, gh issue list -R OpenVoiceOS/ovos-media-plugin-mplayer
generated: no
verify: grep -q 'ovos-media-plugin-mplayer#42' test/unittests/test_engine_events.py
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
| No result in the tests comes from a real mplayer. The fake process writes the lines that `mplayerlib` expects. | `test/fake_mplayer.py` | none |
| Each blank stdout line after a start line ends the track. A blank line in the middle of a track ends it too. The strict xfail `test_blank_line_in_a_track_reports_nothing` shows it. | `MplayerStdoutEvents.run` | [#42](https://github.com/OpenVoiceOS/ovos-media-plugin-mplayer/issues/42) |
| The stderr of mplayer reaches no handler, so a file that mplayer cannot open reports no `ERROR`. The lines that mplayer writes for a failed open are not known. The conformance tests do not declare `SUPPORTS_TRACK_ERROR` for this reason. | `MplayerStderrEvents.run` | [#40](https://github.com/OpenVoiceOS/ovos-media-plugin-mplayer/issues/40) |
| The end of a track whose end line arrives after the next `loadfile` reports nothing. When a track ends and the host loads the next one before the reader thread reads the end line, the host gets no `END_OF_MEDIA` for it. | `MplayerBaseService.handle_media_finished` | none |
| When the start line of A arrives after `load_track(B)`, the plugin reports `TRACK_START` for B, and the blank line that ends A reports a false `END_OF_MEDIA` for B while B plays. The real start and end of B report nothing. The host moves its queue past a track that plays. The test `test_late_start_line_after_load_ends_the_next_track` shows it. | `MplayerBaseService.handle_media_started` | [#45](https://github.com/OpenVoiceOS/ovos-media-plugin-mplayer/issues/45) |
| After a natural end, `play()` with no `load_track()` starts the track again. A `stop()` before the start line returns `True`, but the template forwards the late `TRACK_START`, and the end reports `END_OF_MEDIA`, not `STOPPED`. ovos-media calls `load_track()` before each `play()`, so it does not reach this order. | `MediaBackend.play` of ovos-plugin-manager | [ovos-plugin-manager#511](https://github.com/OpenVoiceOS/ovos-plugin-manager/issues/511) |
| `STOPPED` depends on the blank line that mplayer writes after `stop`. No recorded mplayer output shows it. | `MplayerBaseService._stop` | none |
| The end of a replaced track depends on a blank line that mplayer writes when `loadfile` replaces a track. No recorded mplayer output shows it. Without that line, the reader ignores the start line of the next track B: B reports no `TRACK_START`, and the end of B reports nothing. The host never learns that B plays. The test `test_no_blank_line_on_replace_loses_the_next_track` shows it. | `MplayerStdoutEvents.run` | [#46](https://github.com/OpenVoiceOS/ovos-media-plugin-mplayer/issues/46) |
| `load_track` opens the URI with `urlopen` to follow redirects before `loadfile`. A URI that `urlopen` cannot open does not load. | `MplayerCtrl.loadfile` | none |
| The plugin accepts only the `file`, `http` and `https` schemes. | `supported_uris()` | none |

---
[← Legacy ovos-audio](legacy-audio.md) · [Home](index.md)
