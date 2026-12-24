"""Compare the tables and examples of the pages with the source files.

Reads text and ASTs only. Exits 1 on a difference.
"""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAILED = []
COUNT = 0


def check(what, documented, actual):
    global COUNT
    COUNT += 1
    if documented != actual:
        FAILED.append(f"{what}: page says {documented!r}, source says {actual!r}")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def rows(page, heading):
    """The body rows of the first table after ``heading``, as cell lists."""
    section = read(page).split(f"\n{heading}\n", 1)[1]
    table = []
    for line in section.splitlines():
        if line.startswith("|"):
            table.append([c.strip() for c in line.strip("|").split("|")])
        elif table:
            break
    return table[2:]


def plain(cell):
    return cell.strip("`")


def blocks(page, lang):
    return re.findall(rf"```{lang}\n(.*?)```", read(page), re.S)


def node(tree, name):
    return next(n for n in ast.walk(tree)
                if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name == name)


def attribute(tree, name):
    """The literal that ``name`` or ``self.name`` gets."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign):
            target = n.targets[0]
            if getattr(target, "attr", getattr(target, "id", None)) == name:
                return ast.literal_eval(n.value)
    raise LookupError(name)


def get_default(tree, key):
    """The default of the ``<something>.get(key, default)`` call."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "attr", None) == "get" \
                and len(n.args) == 2 and ast.literal_eval(n.args[0]) == key:
            return ast.literal_eval(n.args[1])
    raise LookupError(key)


project = tomllib.loads(read("pyproject.toml"))["project"]
init = ast.parse(read("ovos_plugin_mplayer/__init__.py"))
legacy = ast.parse(read("ovos_plugin_mplayer/audio.py"))
lib_text = read("ovos_plugin_mplayer/mplayerlib.py")
lib = ast.parse(lib_text)

# entry points
entry_points = {(group, name): target
                for group, eps in project["entry-points"].items()
                for name, target in eps.items()}
documented = {(plain(r[1]), plain(r[2])): plain(r[3])
              for r in rows("README.md", "## Backends")}
check("README entry points", documented, entry_points)
names = {name for _, name in entry_points}

# ovos-media configuration
media = json.loads(blocks("README.md", "json")[0])["media"]
fullscreen = get_default(init, "fullscreen")
for key, group in (("preferred_audio_services", "opm.media.audio"),
                   ("preferred_video_services", "opm.media.video")):
    check(f"README {key}", media[key], list(project["entry-points"][group]))
entry = media["video_players"]["mplayer"]
check("README video module", entry["module"],
      list(project["entry-points"]["opm.media.video"])[0])
check("README fullscreen example", entry["fullscreen"], fullscreen)
table = {plain(r[0]): r[1] for r in rows("README.md", "## Configuration")}
check("README fullscreen default",
      json.loads(plain(table["media.video_players.<name>.fullscreen"])), fullscreen)

# requirements page
pin = next(d for d in project["dependencies"] if d.startswith("ovos-plugin-manager"))
reference = {r[0]: r[1] for r in rows("docs/requirements.md", "## Reference")}
check("dependency", plain(reference["Python dependency"]), pin)
schemes = re.findall(r"`(\w+)`", reference["URI schemes"])
for tree, cls in ((init, "MplayerBaseService"), (legacy, "MplayerAudioService")):
    returned = node(node(tree, cls), "supported_uris").body[-1].value
    check(f"schemes of {cls}", schemes, ast.literal_eval(returned))
drivers = [attribute(lib, n) for n in ("MSGLEVEL", "VO_DRIVER", "AO_DRIVER")]
video_args = []
audio_args = ["-novideo"]
check("-novideo in source", '["-novideo"]' in read("ovos_plugin_mplayer/__init__.py"), True)
commands = [b.strip() for b in blocks("docs/requirements.md", "text")]
for command, extra in zip(commands, (audio_args, video_args), strict=True):
    expected = ["mplayer", "-msglevel", drivers[0], *extra, "-vo", drivers[1],
                "-ao", drivers[2], "-slave", "-idle"]
    check("mplayer command line", command.split(), expected)

# events page
events = rows("docs/events.md", "## Events")
check("event names", [plain(r[0]) for r in events],
      ["TRACK_START", "END_OF_MEDIA", "STOPPED", "ERROR"])
for row in events:
    for marker in re.findall(r"`([^`]+)`", row[2]):
        check(f"mplayer line {marker!r} is read",
              marker.rstrip(" ").lower() in lib_text.lower(), True)
    for handler in re.findall(r"`([^`]+)`", row[3]):
        node(init, handler)
verbs = {plain(r[0]): r[1] for r in rows("docs/events.md", "## Verbs")}
normal, low = attribute(init, "normal_volume"), attribute(init, "low_volume")
check("lower_volume value", int(re.search(r"to (\d+)", verbs["lower_volume()"])[1]), low)
check("restore_volume value",
      int(re.search(r"to (\d+)", verbs["restore_volume()"])[1]), normal)
check("load_track volume",
      int(re.search(r"`volume` to (\d+)", verbs["load_track(uri)"])[1]), normal)

# legacy page
example = json.loads(blocks("docs/legacy-audio.md", "json")[0])["Audio"]
accepted = next(ast.literal_eval(n.comparators[0])
                for n in ast.walk(node(legacy, "load_service"))
                if isinstance(n, ast.Compare) and isinstance(n.ops[0], ast.In)
                and isinstance(n.comparators[0], ast.List))
table = {plain(r[0]): r for r in rows("docs/legacy-audio.md", "## Configuration")}
types = re.findall(r"`(\w+)`", table["Audio.backends.<name>.type"][2])
check("legacy types", sorted(types), sorted(accepted))
check("legacy example type", example["backends"]["mplayer"]["type"] in accepted, True)
check("legacy active default",
      json.loads(plain(table["Audio.backends.<name>.active"][1])),
      get_default(legacy, "active"))

# limits page
limits = read("docs/limits.md")
check("limits volume values",
      [int(v) for v in re.search(r"fixed: (\d+) for each track, and (\d+)", limits).groups()],
      [normal, low])
check("limits -ao value", re.search(r"`-ao ([^`]+)`", limits)[1], drivers[2])

# index page
listed = re.findall(r"\]\((\w[\w-]*\.md)\)", read("docs/index.md"))
check("index pages", sorted(listed),
      sorted(p.name for p in (ROOT / "docs").glob("*.md") if p.name != "index.md"))

for line in FAILED:
    print(line)
print(f"compared: {COUNT}, differences: {len(FAILED)}; entry points: {len(names)}")
sys.exit(1 if FAILED else 0)
