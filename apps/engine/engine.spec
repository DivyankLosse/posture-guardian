# Engine helper shared by Keel and Sunfold on macOS and Windows:  pyinstaller apps/engine/engine.spec
import os
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

ROOT = os.path.abspath(os.path.join(SPECPATH, "..", ".."))
a = Analysis(
    ["host.py"],
    pathex=[ROOT],
    binaries=collect_dynamic_libs("mediapipe"),
    datas=[(f"{ROOT}/models/pose_landmarker_lite.task", "models"), (f"{ROOT}/config/config.yaml", "config"),
           (f"{ROOT}/yoga/poses/pose_library.yaml", "yoga/poses"), (f"{ROOT}/yoga/programmes/programmes.yaml", "yoga/programmes")]
    + collect_data_files("mediapipe"),
    hiddenimports=["mediapipe.tasks.python.vision", "src.orchestrator.engine", "src.orchestrator.snapshot", "yoga.orchestrator.yoga_engine",
                   "yoga.pose_extraction.full_body_extractor", "yoga.history.practice_log", "yoga.programmes.loader",
                   "yoga.programmes.progress", "yoga.timing.hold_timer", "yoga.voice.throttle"],
    excludes=["PySide6", "qfluentwidgets", "tkinter", "matplotlib", "contourpy", "kiwisolver", "fontTools", "IPython", "pytest", "torch", "tensorflow", "jax", "pandas"],
)
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="engine-host", console=True, upx=False)
COLLECT(exe, a.binaries, a.datas, name="engine", upx=False)
