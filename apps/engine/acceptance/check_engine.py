"""Acceptance checks for the desk engine, with a fake camera and fixed timestamps.

    python apps/engine/acceptance/check_engine.py

Run after every backend change. Exits 1 if any check fails.
"""
import logging
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
logging.disable(logging.CRITICAL)
from src.orchestrator.engine import EngineState as S, PostureGuardianEngine  # noqa: E402
from src.pose.extractor import ExtractionResult  # noqa: E402

STEP = 0.1


def body(shoulder=0.0, ears=0.0):
    return dict(nose=(.5, .3), left_ear=(.55 + ears, .3), right_ear=(.45 + ears, .3), mid_ear=(.5 + ears, .3),
                left_shoulder=(.65, .6), right_shoulder=(.35, .6 + shoulder), mid_shoulder=(.5, .6 + shoulder / 2))


UPRIGHT, TILTED, EARS_OFF = body(), body(shoulder=.06), body(ears=.12)


class Camera:
    is_open = plugged = False

    def open(self): self.is_open = self.plugged = True
    def release(self): self.is_open = False
    def read_frame(self): return np.zeros((90, 160, 3), np.uint8) if self.is_open and self.plugged else None


class Person:
    pts, status = UPRIGHT, "no_person"

    def extract_with_status(self, _):
        return ExtractionResult(pts=self.pts, status="ok" if self.pts else self.status, visibilities={})


class Rig:
    def __init__(self, owns_camera=False):
        self.t, self.camera, self.person, self.alerts, self.last = 0.0, Camera(), Person(), [], {}
        self.engine = PostureGuardianEngine(str(ROOT / "config/config.yaml"), "unused", tempfile.mkdtemp() + "/s.json",
                                            camera_capture=self.camera, pose_extractor=self.person)
        self.engine._owns_camera = owns_camera
        self.engine.register_alert_callback(self.alerts.append)

    def run(self, seconds, person=None):
        self.person.pts = person
        for _ in range(round(seconds / STEP)):
            self.last = self.engine.process_frame(self.t)
            self.t += STEP
        return self

    def settle(self):
        while self.engine.get_state() == S.CALIBRATING:
            self.last = self.engine.process_frame(self.t)
            self.t += STEP
        return self

    def calibrate(self, person=UPRIGHT):
        self.person.pts = person
        self.engine.start_calibration()
        return self.settle()

    def until_alert(self, limit=60):
        start = self.t
        while not self.alerts and self.t < start + limit:
            self.run(STEP, TILTED)
        return self.t - start

    @property
    def stats(self): return self.engine._session_recorder.get_summary()
    def check(self, name): return self.stats["deviations"].get(name, {})
    @property
    def tracking(self): return self.engine.get_last_snapshot().tracking


results = []


def expect(name, ok, seen):
    results.append(bool(ok))
    print(f"{'pass' if ok else 'FAIL'}  {name}  ({seen})")


def near(a, b, by=.35): return abs(a - b) <= by


r = Rig(True).calibrate(None)
expect("failed calibration closes the engine's own camera", not r.camera.is_open, r.engine.get_state())
r.run(1)
expect("ticks after a failure report it instead of raising", r.last.get("calibration_failed"), r.last.get("reason"))
r.calibrate()
expect("retry after a failure works", r.engine.get_state() == S.RUNNING and r.camera.is_open, r.engine.get_state())

r = Rig().calibrate().run(10, TILTED)
r.engine.recalibrate(); r.person.pts = None; r.settle(); r.t += 600
r.calibrate().run(1, TILTED)
expect("a failed recalibration and a 10 min gap are not posture time", near(r.stats["tracked_seconds"], 11), round(r.stats["tracked_seconds"], 1))

r = Rig(True).calibrate().run(2, UPRIGHT)
r.engine.pause(r.t); closed = not r.camera.is_open
r.engine.recalibrate()
expect("pausing closes the camera and recalibrating reopens it", closed and r.camera.is_open, f"closed {closed}")

r = Rig(); r.person.pts = UPRIGHT; r.engine.start_calibration(); r.run(2, UPRIGHT)
r.engine.pause(r.t); r.t += 60; r.engine.resume(r.t); r.settle()
expect("pausing during calibration does not fail it", r.engine.get_state() == S.RUNNING, r.engine.get_state())

r = Rig().calibrate().run(5, TILTED); r.engine.pause(r.t); r.t += 600; r.engine.resume(r.t); r.run(5, TILTED)
expect("a 10 min pause is not tracked", near(r.stats["tracked_seconds"], 10) and near(r.stats["untracked_seconds"], 600), round(r.stats["tracked_seconds"], 1))
r.engine.pause(r.t)
expect("a paused engine does not claim nobody is there", r.tracking == "not_tracking", r.tracking)

seconds = Rig().calibrate().until_alert()
expect("a reminder needs 30 s of drift", near(seconds, 30), round(seconds, 1))
for name, gap in (("a pause", "pause"), ("60 s out of view", "away")):
    r = Rig().calibrate().run(20, TILTED)
    if gap == "pause":
        r.engine.pause(r.t); r.t += 300; r.engine.resume(r.t)
    else:
        r.run(60, None)
    seconds = r.until_alert()
    expect(f"{name} starts the 30 s again", near(seconds, 30), round(seconds, 1))

r = Rig().calibrate().run(40, TILTED).run(.1, UPRIGHT).run(60, TILTED).run(5, UPRIGHT)
longest = r.check("shoulder_tilt")["longest_alert_duration"]
expect("one good frame does not split a long slump", len(r.alerts) == 1 and near(longest, 100, 3), round(longest, 1))

r = Rig().calibrate().run(5, TILTED); r.camera.plugged = False; r.run(30, TILTED); lost = r.tracking
r.camera.plugged = True; r.run(5, TILTED)
expect("an unplugged camera is reported, untracked, and recovers", lost == "camera_error" and r.tracking == "ok" and near(r.stats["tracked_seconds"], 10), f"{lost}, {r.stats['tracked_seconds']:.1f} s")

r = Rig().calibrate().run(5, TILTED); r.person.status = "low_visibility"; r.run(20, None)
expect("low confidence is reported and untracked", r.tracking == "low_visibility" and near(r.stats["tracked_seconds"], 5), r.tracking)

r = Rig().calibrate().run(40, EARS_OFF)
expect("forward head sends no reminder", not [a for a in r.alerts if a.deviation_type == "forward_head"], f"{len(r.alerts)} sent")
expect("forward head is not in the statistics", "forward_head" not in r.stats["deviations"], r.check("forward_head"))
status = r.engine.get_last_snapshot().checks["forward_head"].status
expect("forward head is reported as unavailable", status == "unavailable", status)

seen = []; r.engine.register_snapshot_callback(seen.append); r.engine.stop(r.t); r.engine.stop(r.t)
expect("stopping sends one final state", len(seen) == 1 and seen[0].engine_state == "stopped", len(seen))

print(f"\n{sum(results)} of {len(results)} passed")
sys.exit(0 if all(results) else 1)
