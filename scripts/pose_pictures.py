"""Copies every pose drawing to the website at the size it is shown. Run after apps/design/generate.py."""
import json
from pathlib import Path

import cv2

root = Path(__file__).resolve().parents[1]
drawings = json.loads((root / "apps/design/drawings.json").read_text())
target = root / "site/public/media/poses"
target.mkdir(parents=True, exist_ok=True)
for pose, name in drawings.items():
    picture = cv2.imread(str(root / f"docs/design/instructor/web/{name}.webp"), cv2.IMREAD_UNCHANGED)
    scale = min(1, 900 / max(picture.shape[:2]))
    small = cv2.resize(picture, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(target / f"{pose}.webp"), small, [cv2.IMWRITE_WEBP_QUALITY, 82])
print(len(drawings), "pictures,", sum(f.stat().st_size for f in target.iterdir()) // 1024, "KB")
