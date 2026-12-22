"""Draws the Sunfold landscape layers into ../apple/Resources/Sunfold. Needs node, Chrome and opencv.  usage: landscape.py"""
import json, subprocess, sys, tempfile
from pathlib import Path
import cv2

here, out, work = Path(__file__).parent, Path(__file__).parent / "../apple/Resources/Sunfold", Path(tempfile.mkdtemp())
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
subprocess.run(["node", here / "landscape-page.js", work], check=True)
plan = json.loads((work / "manifest.json").read_text())
for name in plan["sky"]:
    shot = work / f"{name}.png"
    subprocess.run([CHROME, "--headless=new", f"--user-data-dir={work}/profile", "--hide-scrollbars", "--default-background-color=00000000",
                    "--force-device-scale-factor=2", f"--window-size=2900,{plan['height'] + 100}", f"--screenshot={shot}", f"file://{work}/{name}.html"],
                   check=True, capture_output=True, timeout=60)
    sheet = cv2.imread(str(shot), cv2.IMREAD_UNCHANGED)
    for key, y, w, h in plan["pieces"]:
        cv2.imwrite(str(out / f"{name}-{key}.webp"), sheet[2 * y:2 * (y + h), :2 * w], [cv2.IMWRITE_WEBP_QUALITY, 86])
(out / "sky.json").write_text(json.dumps(plan["sky"], indent=1))
