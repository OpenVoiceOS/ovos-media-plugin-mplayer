"""A fake mplayer process for the real ``ovos_plugin_mplayer.mplayerlib``.

``FakeMplayer`` replaces ``subprocess.Popen``. It reads the slave commands
that ``MplayerCtrl`` writes and writes the lines that the reader threads of
``mplayerlib`` parse. The lines are those of a real mplayer at the message
level of ``mplayerlib``, see ``test/data``:

- ``loadfile``: the end of the file that plays, a blank line, ``Playing``
  with the name of the file, then ``Starting playback...``.
- the end of a file: ``EOF code``, two blank lines, ``*** uninit``. The code
  is 1 for a natural end, 2 for ``loadfile`` and 4 for ``stop``.
- a file that does not open: the same with no start and no ``EOF code``.
- ``get_time_pos`` and ``get_time_length``: ``ANS_TIME_POSITION`` and
  ``ANS_LENGTH`` lines.

``ReplayMplayer`` writes a recording of ``test/data``.

Each line goes to a pipe object. The reader thread of ``mplayerlib`` reads it
after the command returns, so no event comes inside a verb.
"""
import threading
from urllib.error import URLError


class Pipe:
    """A text pipe that knows when its reader waits with nothing to read."""

    def __init__(self):
        self._lines = []
        self._closed = False
        self._waiting = False
        self._cond = threading.Condition()

    def write(self, text):
        with self._cond:
            self._lines.append(text)
            self._cond.notify_all()

    def readline(self):
        with self._cond:
            self._waiting = True
            self._cond.notify_all()
            self._cond.wait_for(lambda: self._lines or self._closed)
            self._waiting = False
            return self._lines.pop(0) if self._lines else ""

    def close(self):
        with self._cond:
            self._closed = True
            self._cond.notify_all()

    def drained(self, timeout):
        """True when the reader handled each line and waits for the next."""
        with self._cond:
            return self._cond.wait_for(
                lambda: self._closed or (self._waiting and not self._lines),
                timeout)


class Stdin:
    def __init__(self, process):
        self._process = process

    def write(self, text):
        for line in text.splitlines():
            if line.strip():
                self._process.command(*line.split(" ", 1))

    def flush(self):
        pass


class FakeMplayer:
    position = 12.5
    length = 200.0
    answers = True
    blank_on_replace = True
    opens = True  # False: the next files do not open

    def __init__(self, *args, **kwargs):
        self.args = args
        self.commands = []
        self.stdout = Pipe()
        self.stderr = Pipe()
        self.stdin = Stdin(self)
        self.returncode = None
        self.playing = False
        self.held = None
        self._lock = threading.Lock()

    # what mplayer writes
    def _out(self, line):
        if self.held is not None:
            self.held.append(line)
        else:
            self.stdout.write(line)

    def _end(self, eof_code, blank=True):
        self.playing = False
        self._out(f"EOF code: {eof_code}  \n")
        self._close(blank)

    def _close(self, blank=True):
        if blank:
            self._out("\n")
            self._out("\n")
        self._out("*** uninit(0x1642)\n")

    def command(self, name, args=""):
        with self._lock:
            self.commands.append((name, args.strip()))
            if name == "loadfile":
                if self.playing:
                    self._end(2, self.blank_on_replace)
                if self.blank_on_replace:
                    self._out("\n")
                self._out(f"Playing {args.strip()}.\n")
                if self.opens:
                    self.playing = True
                    self._out("Starting playback...\n")
                else:
                    self._close()
            elif name == "stop" and self.playing:
                self._end(4)
            elif name == "get_time_pos" and self.answers:
                self._out(f"ANS_TIME_POSITION={self.position}\n")
            elif name == "get_time_length" and self.answers:
                self._out(f"ANS_LENGTH={self.length:.2f}\n")

    def finish(self):
        """The file plays to its end."""
        with self._lock:
            if self.playing:
                self._end(1)

    def hold(self):
        with self._lock:
            self.held = []

    def release(self):
        with self._lock:
            held, self.held = self.held or [], None
            for line in held:
                self.stdout.write(line)

    def settle(self, timeout=2.0):
        return self.stdout.drained(timeout)

    # the Popen interface that mplayerlib uses
    def poll(self):
        return self.returncode

    def terminate(self):
        self.returncode = 0
        self.stdout.close()
        self.stderr.close()

    kill = terminate


class ReplayMplayer(FakeMplayer):
    """Writes the stdout of a recording. A ``>>> `` line of the recording is
    a command that the test sends before ``step()`` writes what follows."""

    def __init__(self, path, *args, **kwargs):
        super().__init__(*args, **kwargs)
        with open(path) as f:
            head, *self.steps = f.read().split(">>> ")
        assert not head, "a recording starts with a command"

    def command(self, name, args=""):
        self.commands.append((name, args.strip()))

    def step(self):
        command, *lines = self.steps.pop(0).splitlines(keepends=True)
        name, _, args = command.strip().partition(" ")
        assert (name, args) in self.commands, f"{command!r} was not sent"
        for line in lines:
            self.stdout.write(line)
        return self.settle()


class FakeResponse:
    def __init__(self, url):
        self._url = url

    def geturl(self):
        return self._url


class FakeUrlopen:
    """``urlopen`` of ``mplayerlib``: no network, and a failure on request."""

    def __init__(self):
        self.fail_next = False

    def __call__(self, request, *args, **kwargs):
        if self.fail_next:
            self.fail_next = False
            raise URLError("fake: the file does not open")
        return FakeResponse(request.full_url)
