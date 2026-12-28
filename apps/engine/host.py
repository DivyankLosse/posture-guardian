"""Runs the posture and yoga engines for the desktop apps.

The app owns the camera and sends frames down stdin; replies are one JSON object per line on stdout.
Nothing uses the network (see offline.py) and no frame is written to disk.
With --camera (Windows) this process opens the camera instead, and "camera" turns it on and off.

In:  {"cmd": "..."} per line. "frame" adds w, h and t, then w*h*4 bytes of BGRA follow.
Out: {"type": "ready" | "state" | "reminder" | "summary" | "library" | "practice" | "held" | "saved" | "camera" | "preview" |
      "ack" | "error"}
Every "frame" gets exactly one "state", "practice" or "error", so the app sends the next only when ready.
"""
import argparse
import base64
import json
import os
import queue
import sys
import threading
import time
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _folder in (str(ROOT), str(Path(__file__).resolve().parent)):
    if _folder not in sys.path:
        sys.path.insert(0, _folder)

# Native libraries print to fd 1, which would corrupt the message stream.
_out = os.fdopen(os.dup(1), "w", buffering=1, encoding="utf-8")
os.dup2(2, 1)

# MediaPipe imports matplotlib for drawing helpers that are never used here. When packaged, the real one
# rebuilds its font list on every launch, which takes ten seconds.
for _name in ("matplotlib", "matplotlib.pyplot"):
    sys.modules[_name] = types.ModuleType(_name)

import numpy as np  # noqa: E402

import desk_report  # noqa: E402
import offline  # noqa: E402
from common.paths import align_data_path, poise_data_path, resource_path  # noqa: E402

MODEL = "pose_landmarker_lite.task"


def send(kind, **fields):
    _out.write(json.dumps({"type": kind, **fields}) + "\n")


class FrameSlot:
    """Stands in for the engine's camera: holds the one frame the app last sent."""

    def __init__(self):
        self.frame = None

    def open(self):
        pass

    def release(self):
        self.frame = None

    def read_frame(self):
        frame, self.frame = self.frame, None
        return frame


class Keel:
    """Desk posture. Checks whose meaning is not validated never leave this process."""

    def __init__(self, extractor=None):
        from src.orchestrator.engine import PostureGuardianEngine
        from src.orchestrator.snapshot import UNVERIFIED_LABEL_CHECKS

        offline.close()
        self._hidden = UNVERIFIED_LABEL_CHECKS
        self._slot = FrameSlot()
        self._failure = None
        self.engine = PostureGuardianEngine(
            str(resource_path("config", "config.yaml")),
            str(resource_path("models", MODEL)),
            str(poise_data_path("session_stats.json")),
            camera_capture=self._slot,
            pose_extractor=extractor,
        )
        self.engine.register_alert_callback(self._on_alert)
        self._limits = self.engine._config["thresholds"]
        self._be(desk_report.SENSITIVITY)

    def _be(self, percent):
        self._shortest = desk_report.shortest(percent)
        self.engine._config["thresholds"] = desk_report.scaled(self._limits, percent)     # read again for every picture

    def _on_alert(self, event):
        if event.deviation_type not in self._hidden:
            send("reminder", check=event.deviation_type)

    def _session(self, now):
        summary = self.engine.get_session_summary(now)
        shown = {k: v for k, v in summary["deviations"].items() if k not in self._hidden}
        return {
            "start": summary["session_start"],
            "end": summary["session_end"],
            "tracked": summary["tracked_seconds"],
            "untracked": summary["untracked_seconds"],
            "reminders": {k: v["alert_count"] for k, v in shown.items() if v["alert_count"]},
            "longest": max((v["longest_alert_duration"] for v in shown.values()), default=0),
            "segments": desk_report.clean([s for s in summary["segments"] if s["check"] not in self._hidden], self._shortest),
        }

    def _state(self, now):
        snapshot = self.engine.get_last_snapshot()
        body = snapshot.to_dict() if snapshot else {"engine_state": self.engine.get_state().lower(),
                                                    "tracking": "not_tracking", "checks": {},
                                                    "calibration_progress": None}
        body["checks"] = {k: v for k, v in body["checks"].items() if k not in self._hidden}
        send("state", **body, failure=self._failure, session=self._session(now))

    def frame(self, image, now):
        if self.engine.get_state() == "IDLE":     # the camera can start a moment before the session does
            return self._state(now)
        self._slot.frame = image
        result = self.engine.process_frame(now)
        self._failure = result.get("reason") if result.get("calibration_failed") else None
        self._state(now)

    def command(self, name, message, now):
        if name == "start":
            self._failure = None
            self.engine.start_calibration()
        elif name == "recalibrate":
            self._failure = None
            self.engine.recalibrate()
        elif name == "pause":
            self.engine.pause(now)
            self._state(now)
        elif name == "resume":
            self.engine.resume(now)
        elif name == "stop":
            self.engine.stop(now)
            send("summary", session=self._session(now))
        elif name == "sensitivity":
            self._be(message["percent"])
        elif name == "history":
            from src.analytics.session import read_session_records
            rows = [vars(r) for r in read_session_records(poise_data_path("session_history.jsonl")) if (r.tracked_seconds or 0) >= 1]
            rows = [row for row in map(self._past, rows) if row]
            # The finished pages go along, because the app closes this process as soon as an ended session is saved.
            reports = desk_report.weeks(rows, now)
            for report in reports:
                report["page"] = desk_report.page(report, message.get("name", ""))
            send("history", rows=rows[-60:], reports=reports)
        else:
            raise ValueError(f"unknown command {name}")

    def _past(self, row):
        """A saved session as the lists show it. None for a damaged one, so it cannot hide the others."""
        try:
            row["checks"] = {k: v for k, v in row["checks"].items() if k not in self._hidden}
            row["segments"] = desk_report.clean([s for s in row["segments"] if s["check"] not in self._hidden], self._shortest)
            row["reminders"] = sum(v.get("alert_count", 0) for v in row["checks"].values())
            return row if all(s["start"] <= s["end"] for s in row["segments"]) else None
        except (AttributeError, KeyError, TypeError):
            return None

    def close(self, now):
        self.engine.stop(now)


class Sunfold:
    """Guided practice: form checks, hold timer, correction pacing, programme progress."""

    def __init__(self, extractor=None):
        from yoga.orchestrator.yoga_engine import YogaSessionEngine
        from yoga.poses.loader import load_pose_library
        from yoga.programmes.loader import load_programmes
        from yoga.voice.throttle import SpeechThrottle

        self.poses = load_pose_library(str(resource_path("yoga", "poses", "pose_library.yaml")))
        self.programmes = load_programmes(str(resource_path("yoga", "programmes", "programmes.yaml")), self.poses)
        self._extractor = extractor
        self.engine = YogaSessionEngine(self.poses, extractor)
        self._throttle = SpeechThrottle()
        self._timer = None
        self._running = False
        self._session_id = None
        self._started = None

    def _need_extractor(self):
        if self._extractor is None:
            offline.close()
            from yoga.pose_extraction.full_body_extractor import FullBodyExtractor
            self._extractor = FullBodyExtractor(str(resource_path("models", MODEL)))
            self.engine._extractor = self._extractor

    def _library(self):
        from yoga.programmes.progress import load_progress, next_day_index, resolve_programme
        progress = load_progress()
        programme = resolve_programme(self.programmes, progress) or next(iter(self.programmes.values()))
        done = progress.completed_days if progress.programme_id == programme.programme_id else []
        send("library",
             programme={"id": programme.programme_id, "title": programme.title, "blurb": programme.blurb,
                        "days": [{"label": d.label, "poses": d.pose_ids} for d in programme.days]},
             completed=done, today=next_day_index(programme, progress) if done else 0,
             programmes=[{"id": p.programme_id, "title": p.title, "blurb": p.blurb}
                         for p in self.programmes.values()],
             poses={k: {"name": p.display_name, "hold": p.hold_seconds, "view": p.camera_view,
                        "hint": p.setup_hint, "category": p.category,
                        "checks": {c.name: c.label or c.name for c in p.checks}}
                    for k, p in self.poses.items()})

    def frame(self, image, now):
        result = self.engine.process_frame(image)
        # The evaluator falls back to "<name> is out of range" when the library has no sentence for that direction.
        checks = [{"name": c.check_name, "ok": bool(c.is_within_tolerance),
                   "say": None if (c.feedback_message or "").endswith("is out of range") else c.feedback_message}
                  for c in result.check_results]
        good = result.status.value == "OK" and bool(checks) and all(c["ok"] for c in checks)
        say = None
        if self._running and self._timer:
            self._timer.update(good, now)
            wrong = next((c["say"] for c in checks if not c["ok"] and c["say"]), None)
            if wrong and self._throttle.should_speak(wrong, now):
                self._throttle.mark_spoken(wrong, now)
                say = wrong
        send("practice", status=result.status.value, good=good, checks=checks, side=result.detected_side,
             missing=result.missing_landmarks, points={k: [round(v[0], 4), round(v[1], 4)]
                                                        for k, v in result.landmarks.items()},
             held=self._timer.elapsed_at(now) if self._timer else 0,
             target=self._timer.hold_seconds if self._timer else 0,
             complete=bool(self._timer and self._timer.is_complete(now)), say=say)

    def _log(self, now):
        """Write one record for the pose being left. Returns the seconds held."""
        from yoga.history.practice_log import PracticeRecord, append_record
        if not self._timer or not self._started:
            return 0.0
        held, pose = self._timer.elapsed_at(now), self.poses[self.engine.active_pose_id]
        complete = self._timer.is_complete(now)
        if held > 0:
            ended = datetime.now(timezone.utc).isoformat()
            append_record(PracticeRecord(ended, pose.pose_id, pose.display_name, round(held, 1), self._timer.hold_seconds,
                                         complete, self._session_id, self._started, ended))
        self._timer, self._started, self._running = None, None, False
        return held

    def command(self, name, message, now):
        from yoga.history.practice_log import PracticeRecord, append_record, new_session_id, read_records
        from yoga.programmes import progress as pg
        from yoga.timing.hold_timer import HoldTimer
        if name == "library":
            self._library()
        elif name == "begin":
            self._session_id = new_session_id()
        elif name == "pose":
            self._need_extractor()
            self._log(now)
            self.engine.select_pose(message["id"])
            self._throttle.reset()
            self._timer = HoldTimer(message.get("seconds") or self.poses[message["id"]].hold_seconds)
        elif name == "hold":
            self._running = True
            self._started = self._started or datetime.now(timezone.utc).isoformat()
        elif name == "pause":
            self._running = False
            if self._timer:
                self._timer.update(False, now)
        elif name == "leave":
            send("held", seconds=self._log(now))
        elif name == "timed":   # practised without the camera, so nothing is claimed about form
            pose, ended = self.poses[message["id"]], datetime.now(timezone.utc)
            started = ended - timedelta(seconds=message["seconds"])
            append_record(PracticeRecord(ended.isoformat(), pose.pose_id, pose.display_name, 0.0, pose.hold_seconds, False,
                                         self._session_id, started.isoformat(), ended.isoformat(), mode="timer"))
        elif name == "day_done":
            progress = pg.select_programme(pg.load_progress(), message["programme"])
            if message["day"] not in progress.completed_days:
                progress.completed_days.append(message["day"])
            send("saved", ok=pg.save_progress(progress))
        elif name == "programme":
            fresh = pg.ProgrammeProgress() if message.get("again") else pg.load_progress()
            pg.save_progress(pg.select_programme(fresh, message["id"]))
            self._library()
        elif name == "history":
            send("history", rows=[vars(r) for r in read_records()][-200:])
        else:
            raise ValueError(f"unknown command {name}")

    def close(self, now):
        self._log(now)
        self.engine.close()


def handle(app, message, now, image=None):
    name = message["cmd"]
    try:
        if name in ("frame", "lost"):   # lost: camera unplugged or stalled
            app.frame(image, now)
        else:
            app.command(name, message, now)
            send("ack", cmd=name)
    except Exception as error:  # one bad message must not end the session
        send("error", message=f"{type(error).__name__}: {error}", cmd=name)


def serve(app, stream):
    """Timestamps come from the app, so pauses and tests never depend on this process's clock."""
    now = 0.0
    try:
        while line := stream.readline():
            try:
                message = json.loads(line)
            except ValueError:
                send("error", message="unreadable message")
                break
            now, image = message.get("t", now), None
            if message["cmd"] == "quit":
                break
            if message["cmd"] == "frame":
                size = message["w"] * message["h"] * 4
                raw = stream.read(size)
                if len(raw) < size:
                    break
                image = np.ascontiguousarray(np.frombuffer(raw, np.uint8).reshape(message["h"], message["w"], 4)[..., :3])
            handle(app, message, now, image)
    finally:
        app.close(now)


class Camera:
    """Reads the camera on its own thread and keeps only the newest picture. The device is open only while on."""

    WIDTH, SILENCE = 640, 2.0

    def __init__(self, wake):
        self._wake, self._lock = wake, threading.Lock()
        self._picture, self._waiting, self._stop = None, False, None
        self._folder = os.environ.get("TEST_FEED")     # only for automated checks: current.png stands in for the camera

    def on(self, rate):
        self.off()
        self._stop = threading.Event()
        threading.Thread(target=self._run, args=(self._stop, 1 / rate), daemon=True).start()

    def off(self):
        with self._lock:
            if self._stop:
                self._stop.set()
            self._stop = self._picture = None

    @property
    def running(self):
        return self._stop is not None

    def take(self):
        with self._lock:
            self._waiting = False
            return self._picture

    def _open(self):
        import cv2
        if self._folder:
            return None
        os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")   # otherwise opening takes many seconds
        for backend in (cv2.CAP_MSMF, cv2.CAP_DSHOW) if sys.platform == "win32" else (cv2.CAP_ANY,):
            device = cv2.VideoCapture(0, backend)
            if device.isOpened() and device.read()[0]:
                return device
            device.release()
        return None

    def _read(self, device):
        import cv2
        if self._folder:
            picture = cv2.imread(os.path.join(self._folder, "current.png"))
        else:
            picture = device.read()[1] if device else None
        if picture is None:
            return None
        return cv2.resize(picture, (self.WIDTH, round(self.WIDTH * picture.shape[0] / picture.shape[1] / 2) * 2),
                          interpolation=cv2.INTER_AREA)

    def _run(self, stop, gap):
        device = self._open()
        if not stop.is_set():
            found = device is not None or self._folder is not None
            self._wake.put({"cmd": "camera_state", "ok": found})
        seen, tried, due = time.monotonic(), time.monotonic(), 0.0
        while not stop.is_set():
            picture, t = self._read(device), time.monotonic()
            if picture is not None:
                seen = t
            elif not self._folder and t - tried > self.SILENCE:
                tried = t
                if device:
                    device.release()
                device = self._open()
            if picture is None or self._folder:
                stop.wait(gap)
            if t < due or (picture is None and t - seen < self.SILENCE):
                continue
            due = t + gap * 0.9
            with self._lock:
                if stop.is_set():
                    break
                self._picture = picture
                if self._waiting:
                    continue
                self._waiting = True
            self._wake.put({"cmd": "picture"})
        if device:
            device.release()


SLEPT = 60      # seconds without any message while the camera is on. A missing camera still reports every few seconds.


def serve_camera(app, stream):
    """Same messages, but pictures come from the camera opened here, and so does the clock."""
    inbox = queue.Queue()
    wall, ticks = time.time(), time.monotonic()
    clock = lambda: wall + time.monotonic() - ticks  # noqa: E731
    camera, preview, live = Camera(inbox), False, False
    last = 0.0      # when the newest message had been handled, so a slow model load is not taken for sleep

    # The camera is switched here, not below: loading the pose model can keep the main thread busy for seconds,
    # and "off", or the app going away, must not wait for that.
    def listen():
        try:
            for line in stream:
                try:
                    message = json.loads(line)
                    name = message["cmd"]
                except (ValueError, KeyError, TypeError):
                    send("error", message="unreadable message")
                    continue
                inbox.put(message)
                if name == "camera":
                    camera.on(message.get("rate", 10)) if message["on"] else camera.off()
                elif name == "quit":
                    break
        finally:
            camera.off()
            inbox.put({"cmd": "quit"})

    threading.Thread(target=listen, daemon=True).start()
    try:
        while (message := inbox.get())["cmd"] != "quit":
            name = message["cmd"]
            if live and clock() - last > SLEPT:      # that was not practice or sitting time, and the camera stays off
                if name != "camera":      # already switched as this message asks
                    camera.off()
                live = False
                handle(app, {"cmd": "pause"}, last)
                send("slept")
                if name == "pause":
                    continue
            if name == "camera":
                live, preview = bool(message["on"]), bool(message.get("preview"))
            elif name == "camera_state":
                if live:
                    send("camera", ok=message["ok"])
            elif name == "picture":
                picture = camera.take()
                if not live or not camera.running:
                    continue
                if preview and picture is not None:
                    import cv2
                    small = cv2.resize(picture, None, fx=0.75, fy=0.75, interpolation=cv2.INTER_AREA)
                    send("preview", jpg=base64.b64encode(cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 80])[1]).decode(),
                         aspect=picture.shape[1] / picture.shape[0])
                handle(app, {"cmd": "frame"}, clock(), picture)
            else:
                handle(app, message, clock())
            last = clock()
    finally:
        camera.off()
        app.close(clock())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("app", choices=["keel", "sunfold"])
    parser.add_argument("--camera", action="store_true", help="open the camera here instead of receiving frames")
    options = parser.parse_args()
    app = {"keel": Keel, "sunfold": Sunfold}[options.app]()
    send("ready")
    (serve_camera if options.camera else serve)(app, sys.stdin.buffer)


if __name__ == "__main__":
    main()
