# ovos-media-plugin-mplayer

This plugin plays audio and video through an `mplayer` process in slave mode. It serves ovos-media and the legacy ovos-audio service.

## Map

| Path | Content |
| :--- | :--- |
| `ovos_plugin_mplayer/__init__.py` | `MplayerBaseService` and the two ovos-media backends |
| `ovos_plugin_mplayer/audio.py` | `MplayerAudioService` and `load_service` for the legacy service |
| `ovos_plugin_mplayer/mplayerlib.py` | `MplayerCtrl` and the reader of the mplayer output |
| `ovos_plugin_mplayer/version.py` | The version block. The release workflow writes it. Do not edit it. |
| `pyproject.toml` | Metadata, dependencies and the three entry points |
| `test/` | Tests. `fake_mplayer.py` replaces the process, and `data/` holds recordings of a real mplayer. |
| `docs/` | Pages for users. `check_examples.py` compares them with the source. |

## Setup and test

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/pytest test/
uvx ruff check .
python3 docs/check_examples.py
```

The tests need no `mplayer` program.

`.github/workflows/build-tests.yml` installs the `test` extra and runs `test/`. `coverage.yml` measures `ovos_plugin_mplayer`. `lint.yml` runs ruff. No workflow runs `docs/check_examples.py`. `opm-check.yml` imports the two `opm.media.*` classes and reports the result. A failed import does not fail the job.

## Rules that a test or a workflow enforces

- The `opm.media.*` entry points use `module:Class`. The legacy entry point names a module that has `load_service` (`test/unittests/test_entry_points.py`).
- The recordings in `test/data` give the events that `test/test_recordings.py` asserts.
- Both ovos-media backends pass the ovoscope `MediaBackend` conformance harness (`test/test_conformance.py`).
- `license_check.yml` fails on a dependency with a forbidden license. `pip_audit.yml` only warns about a dependency with a known vulnerability.

## Notes

- The ovos-media backends report through `report` and `report_track_end`. They send no state message on the bus.
- The handlers of mplayer events run on the reader thread. A `get_*` query from that thread gets no answer.
- The legacy backend and the ovos-media backends share `mplayerlib` and `ask_seconds` in `__init__.py`. They share no other code.
