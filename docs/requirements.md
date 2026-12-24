# System requirements
<!-- agent-hint
covers: the mplayer program, how the plugin starts it, the URIs that play, and what the tests cover
source: ovos_plugin_mplayer/__init__.py:MplayerBaseService, ovos_plugin_mplayer/mplayerlib.py:MplayerCtrl, pyproject.toml, test/
generated: no
verify: python3 docs/check_examples.py
see: events.md
-->

This page tells you what the machine needs before the plugin can play a track.

## Check for mplayer

```bash
command -v mplayer
```

The command prints a path when mplayer is on the `PATH`. If it prints nothing, install `mplayer` with the package manager of your system. The Python package does not supply it.

For video, run the service in a session that has a display.

## How the plugin starts mplayer

Each backend starts one mplayer process when it is made. `shutdown()` ends the process. With both ovos-media backends loaded, two processes run.

The audio backends use this command line:

```text
mplayer -msglevel all=4:global=6:cplayer=7 -novideo -vo xmega,xv, -ao alsa, -slave -idle
```

The video backend uses this command line:

```text
mplayer -msglevel all=4:global=6:cplayer=7 -vo xmega,xv, -ao alsa, -slave -idle
```

No configuration key changes the program name, the `-vo` value or the `-ao` value.

If mplayer is not on the `PATH`, the backend does not load. ovos-media logs `Failed to load` with the entry-point name. ovos-audio logs `Failed to load audio service`.

The plugin does not start a second mplayer process when the first one dies. See [Known limits](limits.md).

## URIs

The backends accept the `file`, `http` and `https` schemes. Write a local file as a `file://` URI, not as a bare path.

Before `loadfile`, the plugin opens the URI with the Python `urlopen` function. This step follows HTTP redirects, and mplayer gets the final URL. A URI that `urlopen` cannot open does not load. A missing file and an HTTP error are two examples.

The plugin gives an `https` URL to mplayer as `ffmpeg://https://...`.

## Reference

| Item | Value | Source |
| :--- | :--- | :--- |
| Python dependency | `ovos-plugin-manager>=3.2.4a1,<4.0.0` | `pyproject.toml` |
| URI schemes | `file`, `http`, `https` | `supported_uris()` |
| Seek | yes (`can_seek = True`) | `MplayerBaseService` |
| Pause | yes (`can_pause = True`) | `MplayerBaseService` |

## What the tests cover

No test starts a real mplayer. `test/data` holds the output of MPlayer 1.5 (Debian 12), and `test/test_recordings.py` replays it through the real `mplayerlib`. The recordings cover these cases:

- a natural end, a stop and a replaced track
- files that do not open, and a damaged file
- a radio stream with titles
- a video on a machine with no sound card

The conformance, engine event and legacy play tests use the fake process in `test/fake_mplayer.py`. `test/test_e2e.py` and `test/unittests/test_backends.py` replace `MplayerCtrl` with a mock.

`test/test_conformance.py` runs the [MediaBackend conformance harness](https://github.com/OpenVoiceOS/ovoscope/blob/dev/docs/media-backend-conformance.md) of ovoscope on the audio and the video backend.

---
[Home](index.md) · [Playback events →](events.md)
