import os
import json
import pytest
from pathlib import Path

from common.preferences import (
    Preferences, load_preferences, save_preferences, 
    Goal, GOALS, get_goal, goal_categories
)
from yoga.poses.loader import VALID_CATEGORIES

def test_load_missing_file(tmp_path):
    path = tmp_path / "missing.json"
    prefs = load_preferences(path)
    assert prefs.goal is None
    assert prefs.onboarded is False
    assert prefs.voice_enabled is True
    assert prefs.show_measurements is False
    assert prefs.schema_version == 1

def test_load_malformed_json(tmp_path):
    path = tmp_path / "malformed.json"
    path.write_text("{ not valid json }")
    prefs = load_preferences(path)
    assert prefs.schema_version == 1  # default

def test_load_json_array(tmp_path):
    path = tmp_path / "array.json"
    path.write_text("[]")
    prefs = load_preferences(path)
    assert prefs.schema_version == 1

def test_load_missing_keys(tmp_path):
    path = tmp_path / "missing_keys.json"
    path.write_text('{"onboarded": true}')
    prefs = load_preferences(path)
    assert prefs.onboarded is True
    assert prefs.voice_enabled is True  # default
    assert prefs.goal is None

def test_load_wrong_types(tmp_path):
    path = tmp_path / "wrong_types.json"
    path.write_text('{"onboarded": "yes", "voice_enabled": 1, "goal": 123, "schema_version": "2"}')
    prefs = load_preferences(path)
    assert prefs.onboarded is False  # default
    assert prefs.voice_enabled is True  # default
    assert prefs.goal is None  # default
    assert prefs.schema_version == 1  # default

def test_load_unknown_keys(tmp_path):
    path = tmp_path / "unknown.json"
    path.write_text('{"onboarded": true, "extra_key": "value"}')
    prefs = load_preferences(path)
    assert prefs.onboarded is True
    assert not hasattr(prefs, "extra_key")

def test_round_trip(tmp_path):
    path = tmp_path / "prefs.json"
    prefs = Preferences(
        goal="strength",
        onboarded=True,
        voice_enabled=False,
        show_measurements=True,
        schema_version=2
    )
    assert save_preferences(prefs, path)
    
    loaded = load_preferences(path)
    assert loaded.goal == "strength"
    assert loaded.onboarded is True
    assert loaded.voice_enabled is False
    assert loaded.show_measurements is True
    assert loaded.schema_version == 2

def test_atomic_save_leaves_no_temp_files(tmp_path):
    path = tmp_path / "prefs.json"
    prefs = Preferences()
    save_preferences(prefs, path)
    
    # Check that no .json.tmp files exist
    temps = list(tmp_path.glob("*.tmp"))
    assert len(temps) == 0

def test_unwritable_path(tmp_path):
    # Create a file so it cannot be used as a directory
    file_path = tmp_path / "not_a_dir.txt"
    file_path.write_text("hello")
    
    path = file_path / "prefs.json"
    
    prefs = Preferences()
    success = save_preferences(prefs, path)
    assert not success

def test_get_goal():
    assert get_goal("strength") is not None
    assert get_goal("strength").key == "strength"
    assert get_goal("unknown") is None
    assert get_goal(None) is None

def test_goal_categories():
    assert goal_categories("strength") == ("strength", "standing", "balance")
    assert goal_categories("unknown") == ()
    assert goal_categories(None) == ()

def test_all_goal_categories_in_loader():
    for goal in GOALS:
        for cat in goal.categories:
            assert cat in VALID_CATEGORIES
