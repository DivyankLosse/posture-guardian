"""The ten poses added after the first fifty: a textbook body passes every check, a person just standing there does not."""
import os

import pytest

from yoga.poses.loader import load_pose_library
from yoga.scoring.evaluator import evaluate_pose

POSES = load_pose_library(os.path.join(os.path.dirname(__file__), "..", "poses", "pose_library.yaml"))


def body(left, right=None):
    """Joints in the order shoulder, elbow, wrist, hip, knee, ankle. A front view gives both sides."""
    names = ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")
    points = {f"left_{n}": p for n, p in zip(names, left)}
    if right:
        points.update({f"right_{n}": p for n, p in zip(names, right)})
        for n in ("shoulder", "hip"):
            a, b = points[f"left_{n}"], points[f"right_{n}"]
            points[f"mid_{n}"] = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return points


def mirrored(left):
    return [(200 - x, y) for x, y in left]


def front(left):
    return body(left, mirrored(left))


# Seen by the camera, so a person's left is on the right of the picture. Side views have the head on the left.
TEXTBOOK = {
    "upward_salute": front([(122, 100), (126, 62), (126, 25), (110, 170), (110, 230), (110, 290)]),
    "easy_pose": front([(122, 130), (138, 172), (150, 212), (114, 215), (165, 238), (118, 256)]),
    "corpse_pose": body([(60, 240), (85, 244), (112, 244), (135, 241), (195, 240), (252, 242)]),
    "legs_up_the_wall": body([(50, 240), (75, 246), (100, 246), (125, 238), (128, 178), (131, 118)]),
    "dancer_pose": body([(105, 115), (70, 105), (35, 100), (145, 175), (147, 233), (146, 290)]),
    "three_legged_dog": body([(80, 215), (62, 245), (45, 275), (130, 145), (165, 90), (200, 36)]),
    "wide_legged_forward_fold": front([(116, 205), (122, 240), (120, 272), (112, 150), (138, 215), (164, 280)]),
    "reverse_table_top": body([(70, 190), (70, 226), (70, 262), (140, 190), (205, 192), (206, 262)]),
    "knees_to_chest": body([(60, 240), (85, 215), (112, 198), (135, 243), (92, 195), (138, 180)]),
    "reclining_hand_to_big_toe": body([(60, 240), (85, 205), (112, 170), (135, 242), (130, 182), (124, 122)]),
}
STANDING = front([(122, 100), (126, 140), (126, 178), (110, 170), (110, 230), (110, 290)])


@pytest.mark.parametrize("pose_id", TEXTBOOK)
def test_textbook_body_passes(pose_id):
    failed = [r.check_name for r in evaluate_pose(POSES[pose_id], TEXTBOOK[pose_id]) if not r.is_within_tolerance]
    assert failed == []


@pytest.mark.parametrize("pose_id", TEXTBOOK)
def test_just_standing_does_not_pass(pose_id):
    assert not all(r.is_within_tolerance for r in evaluate_pose(POSES[pose_id], STANDING))
