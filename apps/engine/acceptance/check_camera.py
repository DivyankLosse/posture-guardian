"""Checks that the camera is off whenever it should be, with a stub camera and a slow stand-in for the pose model.

    python apps/engine/acceptance/check_camera.py

Exits 1 if any check fails. The real camera is never opened.
"""
import json
import queue
import sys
import threading
import time
from pathlib import Path

import cv2  # noqa: F401  (loaded now, so that the first check does not time the import)
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[3])]
import host  # noqa: E402

LOAD = 1.5
slept = 0.0


class Clock:
    """The time module, with a clock that can jump as it does when a computer sleeps."""
    time = staticmethod(time.time)

    @staticmethod
    def monotonic():
        return time.monotonic() + slept


host.time = Clock
sent = []
host.send = lambda type, **fields: sent.append((type, fields))


class Device:
    held = 0

    def __init__(self, delay=0.0):
        time.sleep(delay)
        Device.held += 1

    def read(self):
        time.sleep(0.01)
        return True, np.zeros((48, 64, 3), np.uint8)

    def release(self):
        Device.held -= 1


class SlowApp:
    """Blocks on the first pose, as loading MediaPipe does."""

    def __init__(self):
        self.frames, self.loading, self.closed, self.last, self.paused = 0, threading.Event(), False, 0.0, None

    def command(self, name, message, now):
        if name == "pause":
            self.paused = now
        if name == "pose":
            self.loading.set()
            time.sleep(LOAD)

    def frame(self, image, now):
        assert image is not None
        self.frames, self.last = self.frames + 1, now

    def close(self, now):
        self.closed = True


class Pipe:
    def __init__(self):
        self._lines = queue.Queue()

    def say(self, line):
        self._lines.put(line if isinstance(line, str) else json.dumps(line))

    def end(self):
        self._lines.put(None)

    def __iter__(self):
        return iter(self._lines.get, None)


def until(true, limit):
    start = time.monotonic()
    while not true() and time.monotonic() - start < limit:
        time.sleep(0.005)
    return true()


def session(delay=0.0):
    host.Camera._open = lambda self: Device(delay)
    app, pipe = SlowApp(), Pipe()
    thread = threading.Thread(target=host.serve_camera, args=(app, pipe), daemon=True)
    thread.start()
    return app, pipe, thread


ON, OFF, POSE = {"cmd": "camera", "on": True, "rate": 50}, {"cmd": "camera", "on": False}, {"cmd": "pose", "id": "x"}
QUICK = LOAD / 3
results = []


def check(what, ok):
    results.append(bool(ok))
    print("pass" if ok else "FAIL", "", what)


app, pipe, thread = session()
pipe.say(ON)
check("on opens the camera and delivers pictures", until(lambda: Device.held == 1 and app.frames > 3, 2))
pipe.say(OFF)
check("off releases it", until(lambda: Device.held == 0, QUICK))
time.sleep(0.05)
seen = app.frames
time.sleep(0.15)
check("no picture reaches the app after off", app.frames == seen)
pipe.say(ON)
check("it can be switched on again", until(lambda: Device.held == 1 and app.frames > seen, 2))
pipe.say("[1]")
pipe.say("not json")
pipe.say(POSE)
app.loading.wait(2)
pipe.say(OFF)
check("off does not wait for the model to load", until(lambda: Device.held == 0, QUICK))
pipe.end()
thread.join(LOAD + 1)
check("the helper then ends and saves", app.closed)

app, pipe, thread = session()
pipe.say(ON)
until(lambda: app.frames > 0, 2)
pipe.say(POSE)
app.loading.wait(2)
pipe.end()
check("off at once when the app dies during loading", until(lambda: Device.held == 0, QUICK))
thread.join(LOAD + 1)

sent.clear()
app, pipe, thread = session(delay=0.3)
pipe.say(ON)
pipe.say(OFF)
time.sleep(0.5)
check("off while it is still opening: released, never reported as on", Device.held == 0 and not any(t == "camera" for t, _ in sent) and app.frames == 0)
pipe.end()
thread.join(1)

app, pipe, thread = session()
pipe.say(ON)
until(lambda: app.frames > 3, 2)
slept = 8 * 3600.0
check("after sleep the camera goes off", until(lambda: Device.held == 0, 1))
check("the app is told", any(t == "slept" for t, _ in sent))
check("time asleep is not counted", app.paused is not None and app.paused - app.last < 1)
seen = app.frames
pipe.say(ON)
check("and it works again when asked", until(lambda: app.frames > seen + 3, 2))
pipe.end()
thread.join(1)

app, pipe, thread = session()
pipe.say({**ON, "rate": 1})
until(lambda: app.frames > 0, 2)
slept += 8 * 3600.0
pipe.say({"cmd": "pause"})
until(lambda: app.paused is not None, 2)
time.sleep(0.1)
check("nor when the app's own pause comes first", app.paused - app.last < 2)
pipe.end()
thread.join(1)

sent.clear()
host.SLEPT = LOAD * 0.7
app, pipe, thread = session()
pipe.say(ON)
until(lambda: app.frames > 0, 2)
pipe.say(POSE)
app.loading.wait(2)
time.sleep(LOAD)
seen = app.frames
check("a slow model load is not taken for sleep", until(lambda: app.frames > seen + 3, 2) and Device.held == 1 and not any(t == "slept" for t, _ in sent))
pipe.end()
thread.join(1)

print(f"\n{sum(results)} of {len(results)} passed")
sys.exit(not all(results))
