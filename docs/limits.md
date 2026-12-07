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
| A start line that arrives after the next `loadfile` names the next track. The plugin cannot tell it from the start of the next track. | `MplayerBaseService.handle_media_started` | none |
| `STOPPED` depends on the blank line that mplayer writes after `stop`. No recorded mplayer output shows it. | `MplayerBaseService._stop` | none |
| `load_track` opens the URI with `urlopen` to follow redirects before `loadfile`. A URI that `urlopen` cannot open does not load. | `MplayerCtrl.loadfile` | none |
| The plugin accepts only the `file`, `http` and `https` schemes. | `supported_uris()` | none |

---
[← Legacy ovos-audio](legacy-audio.md) · [Home](index.md)
