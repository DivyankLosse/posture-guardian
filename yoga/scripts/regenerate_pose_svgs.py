"""Rebuild pose illustrations from yoga/scripts/pose_joints.json.

Each pose is a set of joint coordinates; pose_figure.svg() renders them in
the house style. Editing a drawing means moving a joint, not hand-tuning
an SVG -- which is what let ten poses ship as copies of one figure.

Covers the 31 poses that were generated. The remaining 19 were drawn by
hand before this tool existed and have no joint data; they are left alone.

    python yoga/scripts/regenerate_pose_svgs.py [--check]

--check regenerates into memory and reports any file that differs, without
writing. Use it to confirm the JSON still matches what is on disk.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from yoga.scripts.pose_figure import svg

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(__file__).parent / "pose_joints.json"
IMAGES = ROOT / "yoga" / "poses" / "images"


def main() -> int:
    check = "--check" in sys.argv
    poses = json.loads(DATA.read_text(encoding="utf-8"))
    drifted = []
    for name, spec in sorted(poses.items()):
        joints = {k: tuple(v) for k, v in spec["joints"].items()}
        rendered = svg(joints, spec["guide"])
        target = IMAGES / f"{name}.svg"
        if check:
            current = target.read_text(encoding="utf-8") if target.exists() else ""
            if current != rendered:
                drifted.append(name)
        else:
            target.write_text(rendered, encoding="utf-8")
    if check:
        print(f"drifted: {drifted or 'none'} ({len(poses)} checked)")
        return 1 if drifted else 0
    print(f"regenerated {len(poses)} illustrations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
