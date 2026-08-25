import pytest
from yoga.programmes.models import Programme, ProgrammeDay, ProgrammeProgress
from yoga.models.pose_definition import PoseDefinition
from yoga.ui.programme_shelf import build_today_card, build_shelf_rows

def test_build_today_card_fresh_progress():
    prog = Programme("p1", "Test", "Blurb", "daily", [
        ProgrammeDay("Day 1", ["pose1", "pose2"]),
        ProgrammeDay("Day 2", ["pose1"])
    ])
    progress = ProgrammeProgress("p1", [])
    class DummyPose:
        def __init__(self, name):
            self.display_name = name
            
    pose_lib = {
        "pose1": DummyPose("Pose One"),
        "pose2": DummyPose("Pose Two")
    }
    
    card = build_today_card(prog, progress, pose_lib)
    assert card["programme_title"] == "Test"
    assert card["day_label"] == "Day 1"
    assert card["day_number"] == 1
    assert card["total_days"] == 2
    assert card["pose_names"] == ["Pose One", "Pose Two"]
    assert card["progress_text"] == "Day 1 of 2"
    assert card["is_rest"] is False
    assert card["is_finished"] is False

def test_build_today_card_rest_day():
    prog = Programme("p1", "Test", "Blurb", "daily", [
        ProgrammeDay("Rest", [])
    ])
    progress = ProgrammeProgress("p1", [])
    
    card = build_today_card(prog, progress, {})
    assert card["is_rest"] is True
    assert card["pose_names"] == []
    assert card["day_label"] == "Rest"

def test_build_today_card_finished():
    prog = Programme("p1", "Test", "Blurb", "daily", [
        ProgrammeDay("Day 1", [])
    ])
    progress = ProgrammeProgress("p1", [0])
    
    card = build_today_card(prog, progress, {})
    assert card["is_finished"] is True
    assert card["day_label"] == ""
    assert card["pose_names"] == []

def test_build_shelf_rows_is_active():
    prog1 = Programme("p1", "T1", "B1", "daily", [ProgrammeDay("D1", [])])
    prog2 = Programme("p2", "T2", "B2", "daily", [ProgrammeDay("D1", [])])
    
    progress = ProgrammeProgress("p2", [])
    
    rows = build_shelf_rows({"p1": prog1, "p2": prog2}, "daily", progress)
    # The order depends on programmes_for_goal, which preserves library order.
    # We just need to check is_active
    for r in rows:
        if r["programme_id"] == "p2":
            assert r["is_active"] is True
        else:
            assert r["is_active"] is False

def test_build_shelf_rows_no_matching_goal():
    prog = Programme("p1", "T", "B", "strength", [ProgrammeDay("D1", [])])
    progress = ProgrammeProgress("p1", [])
    
    # Should fallback to all programmes
    rows = build_shelf_rows({"p1": prog}, "unknown_goal", progress)
    assert len(rows) == 1
    assert rows[0]["programme_id"] == "p1"

def test_build_shelf_rows_progress_text():
    # 7 days
    days = [ProgrammeDay(f"D{i}", []) for i in range(7)]
    prog = Programme("p1", "T", "B", "daily", days)
    
    # active on fresh progress -> "Day 1 of 7"
    progress_fresh = ProgrammeProgress("p1", [])
    rows = build_shelf_rows({"p1": prog}, "daily", progress_fresh)
    assert rows[0]["progress_text"] == "Day 1 of 7"
    
    # active on finished progress -> "Completed"
    progress_done = ProgrammeProgress("p1", list(range(7)))
    rows = build_shelf_rows({"p1": prog}, "daily", progress_done)
    assert rows[0]["progress_text"] == "Completed"

def test_select_programme():
    from yoga.programmes.progress import select_programme
    progress = ProgrammeProgress("p1", [0, 1])
    
    # same programme preserves completed days
    p1 = select_programme(progress, "p1")
    assert p1.programme_id == "p1"
    assert p1.completed_days == [0, 1]
    
    # different programme resets
    p2 = select_programme(progress, "p2")
    assert p2.programme_id == "p2"
    assert p2.completed_days == []
