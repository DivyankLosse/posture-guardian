"""Reads the joints of a finished drawing with the bundled pose model and runs the pose's own checks on them.
usage: check_drawing.py pose_id=drawing-name [...]      Shows agreement with the app's targets, not that a pose is safe."""
import pathlib
import sys

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

here = pathlib.Path(__file__).resolve().parent
root = here.parents[2]
sys.path.insert(0, str(root))
from yoga.poses.loader import load_pose_library  # noqa: E402
from yoga.scoring.evaluator import evaluate_pose  # noqa: E402
from yoga.scoring.side_rules import SIDE_RULE_HANDLERS  # noqa: E402

poses = load_pose_library(str(root / "yoga/poses/pose_library.yaml"))
model = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(BaseOptions(model_asset_path=str(root / "models/pose_landmarker_lite.task"))))
names = {11: "shoulder", 13: "elbow", 15: "wrist", 23: "hip", 25: "knee", 27: "ankle"}
for item in sys.argv[1:]:
    pose_id, drawing = item.split("=")
    img = cv2.imread(str(here / "cutouts" / f"{drawing}.png"), cv2.IMREAD_UNCHANGED)
    alpha = img[..., 3:] / 255
    pad = round(max(img.shape[:2]) * 0.25)
    flat = cv2.copyMakeBorder((img[..., :3] * alpha + 215 * (1 - alpha)).astype("uint8"), pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(215, 215, 215))
    found = model.detect(mp.Image(mp.ImageFormat.SRGB, cv2.cvtColor(flat, cv2.COLOR_BGR2RGB))).pose_landmarks
    if not found:
        print(f"{pose_id}: no body found")
        continue
    h, w = flat.shape[:2]
    points = {f"{side}_{n}": (found[0][i + k].x * w, found[0][i + k].y * h) for i, n in names.items() for k, side in enumerate(("left", "right"))}
    for n in ("shoulder", "hip"):
        (a, b), (c, d) = points[f"left_{n}"], points[f"right_{n}"]
        points[f"mid_{n}"] = ((a + c) / 2, (b + d) / 2)
    pose = poses[pose_id]
    side = SIDE_RULE_HANDLERS[pose.side_rule](points)[0] if pose.side_rule else None
    results = evaluate_pose(pose, points, side)
    targets = {c.name: c for c in pose.checks}
    print(f"{pose_id}: {sum(r.is_within_tolerance for r in results)}/{len(results)}  " + ", ".join(
        f"{r.check_name} {r.measured_value:.0f} (target {targets[r.check_name].target_degrees} ±{targets[r.check_name].tolerance_degrees}){'' if r.is_within_tolerance else ' OUT'}" for r in results))
