# System requirements
<!-- agent-hint
covers: what the machine needs for real mplayer playback, the URI schemes, and what the tests cover
source: ovos_plugin_mplayer/__init__.py:MplayerBaseService, ovos_plugin_mplayer/mplayerlib.py, pyproject.toml
generated: no
verify: grep -q "return \['file', 'http', 'https'\]" ovos_plugin_mplayer/__init__.py && grep -q 'ovos-plugin-manager>=3.2.4a1' pyproject.toml
see: events.md
-->

This page tells you what the machine needs before the plugin can play a track.

## Example

```bash
command -v mplayer
```

When this command prints a path, the plugin can start mplayer. When it prints nothing, install mplayer from the package manager of your system first.

## Steps

1. Install the `mplayer` program. The Python package does not supply it.
2. Install the plugin in the same Python environment as ovos-media or ovos-audio.
3. For video, run the service in a session that has a display. mplayer opens its own window.

## Reference

| Item | Value | Source |
| :--- | :--- | :--- |
| System program | `mplayer`, started in `-slave -idle` mode | `mplayerlib.MplayerCtrl` |
| Python dependencies | `ovos-plugin-manager>=3.2.4a1,<4.0.0` | `pyproject.toml` |
| URI schemes | `file`, `http`, `https` | `supported_uris()` |
| Seek | yes (`can_seek = True`) | `MplayerBaseService` |
| Pause | yes (`can_pause = True`) | `MplayerBaseService` |
| Audio backend | starts mplayer with `-novideo` | `MplayerBaseService.__init__` |

`mplayerlib` imports `pyee`. The plugin does not declare `pyee`: `ovos-plugin-manager` installs it through `ovos-bus-client` and `ovos-utils`.

Each backend starts one mplayer process when it is made. `shutdown()` ends the process.

## What the tests cover

No test starts a real mplayer. The tests drive the real `mplayerlib` and replace `subprocess.Popen` with the fake process in `test/fake_mplayer.py`, and `urlopen` with a fake that does not open the URI. No result in the tests comes from a real mplayer.

The fake process writes what `mplayerlib` expects to read:

- After `loadfile`: a blank line when a file plays, then `Starting playback...`.
- After `stop`: a blank line when a file plays.
- At the end of a file: a blank line.
- After `get_time_pos` and `get_time_length`: an `ANS_TIME_POSITION` or `ANS_LENGTH` line.

The reader thread of `mplayerlib` reads these lines after the command returns. The conformance test holds the output of the fake until `settle()`, so a verb can come between a command and the lines that it causes.

`test/test_conformance.py` runs the [MediaBackend conformance harness](https://github.com/OpenVoiceOS/ovoscope/blob/dev/docs/media-backend-conformance.md) of ovoscope on the audio and the video backend.

---
[Home](index.md) · [Playback events →](events.md)
