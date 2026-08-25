import pytest
import os

try:
    from PySide6.QtWidgets import QApplication
    HAS_PYSIDE = True
except ImportError:
    HAS_PYSIDE = False

from yoga.ui.yoga_mode_window import YogaModeWindow
from yoga.ui.history_window import HistoryWindow

@pytest.mark.skipif(not HAS_PYSIDE, reason="PySide6 is not available")
def test_window_construction(monkeypatch, tmp_path):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    monkeypatch.setattr("yoga.history.practice_log.align_data_path",
                        lambda name: tmp_path / name)
    monkeypatch.setattr("yoga.programmes.progress.align_data_path",
                        lambda name: tmp_path / name)
    
    from yoga.history.practice_log import append_record, PracticeRecord, default_log_path
    assert tmp_path in default_log_path().parents
    
    from datetime import datetime, timezone
    append_record(PracticeRecord(
        timestamp=datetime.now(timezone.utc).isoformat(),
        pose_id="mountain_pose",
        display_name="Mountain",
        held_seconds=10.0,
        target_seconds=10.0,
        completed=True
    ))
    
    # Ensure QApplication exists
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
        
    hw = HistoryWindow()
    assert hw is not None
    
    from common.paths import resource_path
    from yoga.poses.loader import load_pose_library
    pose_library = load_pose_library(str(resource_path("yoga", "poses", "pose_library.yaml")))
    
    ymw = YogaModeWindow(pose_library, None)
    assert ymw is not None
