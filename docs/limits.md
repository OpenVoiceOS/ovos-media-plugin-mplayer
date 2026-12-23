# Known limits
<!-- agent-hint
covers: the limits of the plugin that a user can meet, with the open issue where one exists
source: ovos_plugin_mplayer/__init__.py, ovos_plugin_mplayer/audio.py, ovos_plugin_mplayer/mplayerlib.py, gh issue list -R OpenVoiceOS/ovos-media-plugin-mplayer
generated: no
verify: python3 docs/check_examples.py
see: index.md
-->

This page lists the limits of the plugin that a user can meet. A limit with an open issue links it.

## All backends

| Limit | Code | Issue |
| :--- | :--- | :--- |
| When the mplayer process dies during a track, the plugin reports nothing. No later track plays. | `MplayerStdoutEvents.run` | [#49](https://github.com/OpenVoiceOS/ovos-media-plugin-mplayer/issues/49) |
| After a track starts, the plugin reports no error. A track that breaks off counts as a normal end. | `handle_media_finished` | none |
| A playlist file, such as `.m3u` or `.pls`, does not play. The plugin sends `loadfile`, never `loadlist`. | `MplayerCtrl.loadfile` | none |
| The plugin replaces each `https` in the URI with `ffmpeg://https`. A URI with `https` in its path or query reaches mplayer changed. | `MplayerCtrl.loadfile` | none |
| The plugin opens the URI with `urlopen` with no timeout. A server that does not answer can block the load. | `MplayerCtrl.loadfile` | none |
| The volume values are fixed: 100 for each track, and 50 while OVOS listens or speaks. | `low_volume`, `normal_volume` | none |
| The output drivers are fixed, with `-ao alsa,` for audio. | `AO_DRIVER`, `VO_DRIVER` | none |

## Legacy ovos-audio backend

| Limit | Code | Issue |
| :--- | :--- | :--- |
| A stop before mplayer starts a stream is lost, and the stream plays. | `MplayerAudioService.stop` | [#50](https://github.com/OpenVoiceOS/ovos-media-plugin-mplayer/issues/50) |
| A stop and a play with no pause between them can report a false end for the new track. | `handle_media_finished` | [#51](https://github.com/OpenVoiceOS/ovos-media-plugin-mplayer/issues/51) |
| A backward seek past the start of the track raises `AnsError`, and the position does not change. | `MplayerAudioService.set_track_position` | none |
| When mplayer cannot play a file that opened, the backend reports nothing. | `MplayerAudioService.__init__` | none |

---
[← Legacy ovos-audio](legacy-audio.md) · [Home](index.md)
