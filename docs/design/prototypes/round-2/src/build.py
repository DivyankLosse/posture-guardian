"""Rebuild ../index.html: python3 build.py"""
import pathlib, re, runpy
h = pathlib.Path(__file__).parent; runpy.run_path(str(h / "figure.py"))
lib = (h.parents[4] / "yoga/poses/pose_library.yaml").read_text()
hold = lambda p: re.search(rf"^{p}:.*?hold_seconds: (\d+)", lib, re.S | re.M).group(1)
s = (h / "index.src.html").read_text()
for k, v in {"portrait": (h / "portrait.svgfrag").read_text(), "warrior": (h / "warrior.svgfrag").read_text(), "boat": hold("boat_pose"), "dog": hold("downward_dog")}.items(): s = s.replace("{{%s}}" % k, v)
(h.parent / "index.html").write_text(s); print("built", len(s))
