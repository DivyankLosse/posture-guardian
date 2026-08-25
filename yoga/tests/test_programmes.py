import os
import json
import pytest
from pathlib import Path

from yoga.poses.loader import load_pose_library
from common.paths import resource_path
from yoga.programmes.models import Programme, ProgrammeDay, ProgrammeProgress
from yoga.programmes.loader import load_programmes
from yoga.programmes.progress import (
    load_progress, save_progress, next_day_index, is_finished,
    mark_day_complete, days_completed, programmes_for_goal,
    resolve_programme
)
from common.preferences import GOALS

REAL_POSE_YAML = str(resource_path("yoga", "poses", "pose_library.yaml"))
REAL_PROG_YAML = str(resource_path("yoga", "programmes", "programmes.yaml"))

@pytest.fixture
def pose_library():
    return load_pose_library(REAL_POSE_YAML)

def test_shipped_programmes_load(pose_library):
    # 1. The shipped programmes load, and every pose_id in them exists.
    # The loader validates pose_ids against the library.
    progs = load_programmes(REAL_PROG_YAML, pose_library)
    assert len(progs) == 4
    assert "seven_days_of_moving" in progs
    assert "building_strength" in progs
    assert "open_and_lengthen" in progs
    assert "wind_down" in progs

def test_unknown_pose_raises(tmp_path, pose_library):
    # 2. A programme referencing an unknown pose raises, naming the pose.
    yaml_content = """
test_prog:
  title: "Test"
  goal: "daily"
  days:
    - label: "Day 1"
      poses: ["made_up_pose_id"]
"""
    p = tmp_path / "prog.yaml"
    p.write_text(yaml_content)
    with pytest.raises(ValueError, match="unknown pose 'made_up_pose_id'"):
        load_programmes(str(p), pose_library)

def test_unknown_goal_raises(tmp_path, pose_library):
    # 3. A programme with an unknown goal raises.
    yaml_content = """
test_prog:
  title: "Test"
  goal: "not_a_real_goal"
  days:
    - label: "Day 1"
      poses: []
"""
    p = tmp_path / "prog.yaml"
    p.write_text(yaml_content)
    with pytest.raises(ValueError, match="unknown goal 'not_a_real_goal'"):
        load_programmes(str(p), pose_library)

def test_ordering_rule_raises(tmp_path, pose_library):
    # 4. A day with a side-view pose before a front-view pose raises, naming the day.
    # "chair_pose" is side view, "mountain_pose" is front view.
    yaml_content = """
test_prog:
  title: "Test"
  goal: "daily"
  days:
    - label: "Mixed up day"
      poses: ["chair_pose", "mountain_pose"]
"""
    p = tmp_path / "prog.yaml"
    p.write_text(yaml_content)
    with pytest.raises(ValueError, match="day 'Mixed up day' has side-view pose before front-view pose 'mountain_pose'"):
        load_programmes(str(p), pose_library)

def test_rest_day(tmp_path, pose_library):
    # 5. A rest day (empty poses) loads and is_rest is True.
    yaml_content = """
test_prog:
  title: "Test"
  goal: "daily"
  days:
    - label: "Rest"
      poses: []
"""
    p = tmp_path / "prog.yaml"
    p.write_text(yaml_content)
    progs = load_programmes(str(p), pose_library)
    assert progs["test_prog"].days[0].is_rest is True

def test_progress_next_day():
    prog = Programme("p1", "T", "B", "daily", [
        ProgrammeDay("D1", []), ProgrammeDay("D2", []), ProgrammeDay("D3", [])
    ])
    progress = ProgrammeProgress("p1", [])
    
    # 6. next_day_index on fresh progress is 0.
    assert next_day_index(prog, progress) == 0
    assert not is_finished(prog, progress)

    # 7. After completing days 0 and 1, next_day_index is 2.
    p2 = mark_day_complete(progress, 0)
    p3 = mark_day_complete(p2, 1)
    assert next_day_index(prog, p3) == 2

    # 8. Completing days out of order (1 then 0) still gives next_day_index 2.
    p_out = mark_day_complete(progress, 1)
    p_out = mark_day_complete(p_out, 0)
    assert next_day_index(prog, p_out) == 2

    # 9. next_day_index returns None when every day is complete; is_finished True.
    p_done = mark_day_complete(p3, 2)
    assert next_day_index(prog, p_done) is None
    assert is_finished(prog, p_done) is True

def test_mark_day_complete_idempotent():
    # 10. mark_day_complete does not mutate its input and is idempotent.
    progress = ProgrammeProgress("p1", [0])
    p2 = mark_day_complete(progress, 1)
    assert progress.completed_days == [0]  # input not mutated
    assert p2.completed_days == [0, 1]
    
    p3 = mark_day_complete(p2, 1)
    assert p3.completed_days == [0, 1]  # idempotent, no duplicates

def test_out_of_bounds_progress():
    # 11. completed_days containing an index beyond the programme length does not break next_day_index.
    prog = Programme("p1", "T", "B", "daily", [
        ProgrammeDay("D1", []), ProgrammeDay("D2", [])
    ])
    progress = ProgrammeProgress("p1", [0, 99]) # 99 is out of bounds
    assert next_day_index(prog, progress) == 1
    assert days_completed(prog, progress) == 1

def test_programmes_for_goal():
    # 12. programmes_for_goal sorts correctly, and returns ALL programmes for an unknown goal or None.
    p1 = Programme("p1", "T1", "B", "daily", [])
    p2 = Programme("p2", "T2", "B", "strength", [])
    p3 = Programme("p3", "T3", "B", "daily", [])
    progs = {"p1": p1, "p2": p2, "p3": p3}
    
    assert programmes_for_goal(progs, "strength") == [p2, p1, p3]
    assert programmes_for_goal(progs, "daily") == [p1, p3, p2]
    assert programmes_for_goal(progs, "unknown_goal") == [p1, p2, p3]
    assert programmes_for_goal(progs, None) == [p1, p2, p3]

def test_progress_io(tmp_path):
    # 13. Progress round-trips through save/load; a corrupt file returns defaults.
    path = tmp_path / "prog.json"
    progress = ProgrammeProgress("my_prog", [0, 2])
    
    assert save_progress(progress, path)
    loaded = load_progress(path)
    assert loaded.programme_id == "my_prog"
    assert loaded.completed_days == [0, 2]
    
    # corrupt file
    path.write_text("not json")
    corrupt_loaded = load_progress(path)
    assert corrupt_loaded.programme_id is None
    assert corrupt_loaded.completed_days == []
    
    # write array instead of object
    path.write_text("[]")
    array_loaded = load_progress(path)
    assert array_loaded.programme_id is None
    assert array_loaded.completed_days == []

def test_load_progress_filters_invalid_indices(tmp_path):
    path = tmp_path / "prog.json"
    path.write_text('{"programme_id": "p1", "completed_days": [0, "1", -1, 2.5, 3]}')
    loaded = load_progress(path)
    assert loaded.completed_days == [0, 3]

def test_mark_day_complete_negative():
    progress = ProgrammeProgress("p1", [0])
    p2 = mark_day_complete(progress, -1)
    assert p2 is progress
    assert p2.completed_days == [0]

def test_resolve_programme():
    prog = Programme("p1", "T", "B", "daily", [])
    progs = {"p1": prog}
    
    assert resolve_programme(progs, ProgrammeProgress("p1", [])) is prog
    assert resolve_programme(progs, ProgrammeProgress("p2", [])) is None
    assert resolve_programme(progs, ProgrammeProgress(None, [])) is None

def test_goals_sort_own_programme_first(pose_library):
    progs = load_programmes(REAL_PROG_YAML, pose_library)
    for goal in GOALS:
        sorted_progs = programmes_for_goal(progs, goal.key)
        # Ensure that the first programme returned has the matching goal
        assert sorted_progs[0].goal == goal.key

