"""Typed, JSON-serialisable live posture snapshot definitions."""

from dataclasses import dataclass, asdict
import json
from typing import Dict, Optional


SNAPSHOT_SCHEMA_VERSION = 1

ALL_CHECKS = (
    "lateral_head_tilt",
    "shoulder_tilt",
    "trunk_lean",
    "forward_head",
    "slouch",
)

CHECK_UNITS = {
    "lateral_head_tilt": "degrees",
    "shoulder_tilt": "degrees",
    "trunk_lean": "degrees",
    "forward_head": "percent",
    "slouch": "percent",
}

CHECK_DEFAULT_THRESHOLDS = {
    "lateral_head_tilt": 10.0,
    "shoulder_tilt": 8.0,
    "trunk_lean": 12.0,
    "forward_head": 15.0,
    "slouch": 15.0,
}

CHECK_LANDMARKS = {
    "lateral_head_tilt": ("left_ear", "right_ear"),
    "shoulder_tilt": ("left_shoulder", "right_shoulder"),
    "trunk_lean": ("left_shoulder", "right_shoulder", "left_hip", "right_hip"),
    "forward_head": ("left_ear", "right_ear", "left_shoulder", "right_shoulder"),
    "slouch": ("nose", "left_shoulder", "right_shoulder"),
}

UNVERIFIED_LABEL_CHECKS = frozenset({"forward_head"})


@dataclass
class CheckSnapshot:
    """Live state for a single posture check.

    Note on units: `measured_value` and `threshold` use uncorrected normalized-frame
    units (matching the scoring rules). `display_angle_deg` is aspect-ratio-corrected
    and signed for UI display, so `display_angle_deg` must never be shown beside
    `threshold`.
    """
    status: str                         # "ok" | "drifting" | "reminded" | "unavailable"
    unavailable_reason: Optional[str]   # "hips_not_visible" | "no_baseline" | "tracking_lost" | None
    measured_value: Optional[float]
    threshold: float
    unit: str                           # "degrees" | "percent"
    display_angle_deg: Optional[float]
    min_visibility: Optional[float]
    drifting_since: Optional[float]
    label_verified: bool = True

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "CheckSnapshot":
        return cls(
            status=data["status"],
            unavailable_reason=data.get("unavailable_reason"),
            measured_value=data.get("measured_value"),
            threshold=float(data["threshold"]),
            unit=data["unit"],
            display_angle_deg=data.get("display_angle_deg"),
            min_visibility=data.get("min_visibility"),
            drifting_since=data.get("drifting_since"),
            label_verified=bool(data.get("label_verified", True)),
        )


@dataclass
class PostureSnapshot:
    schema_version: int
    timestamp: float
    engine_state: str                   # "idle" | "calibrating" | "running" | "paused" | "stopped"
    tracking: str                       # "ok" | "no_person" | "low_visibility" | "camera_error" | "not_tracking"
    calibration_progress: Optional[float]
    checks: Dict[str, CheckSnapshot]

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "timestamp": self.timestamp,
            "engine_state": self.engine_state,
            "tracking": self.tracking,
            "calibration_progress": self.calibration_progress,
            "checks": {k: v.to_dict() for k, v in self.checks.items()},
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict) -> "PostureSnapshot":
        checks = {
            k: CheckSnapshot.from_dict(v)
            for k, v in data.get("checks", {}).items()
        }
        return cls(
            schema_version=int(data["schema_version"]),
            timestamp=float(data["timestamp"]),
            engine_state=data["engine_state"],
            tracking=data["tracking"],
            calibration_progress=data.get("calibration_progress"),
            checks=checks,
        )

    @classmethod
    def from_json(cls, raw: str) -> "PostureSnapshot":
        return cls.from_dict(json.loads(raw))
