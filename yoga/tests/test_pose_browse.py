import pytest
from yoga.poses.loader import load_pose_library, VALID_CATEGORIES
from yoga.ui.yoga_mode_window import (
    filter_poses, 
    available_categories, 
    format_pose_meta
)
from common.paths import resource_path

REAL_YAML_PATH = str(resource_path("yoga", "poses", "pose_library.yaml"))

def test_filter_poses_all_empty_query():
    poses_dict = load_pose_library(REAL_YAML_PATH)
    poses_list = list(poses_dict.values())
    
    filtered = filter_poses(poses_list, category="all", query="")
    
    # Returns every pose, in library order
    assert len(filtered) == len(poses_list)
    assert filtered == poses_list

def test_filter_poses_by_strength():
    poses_dict = load_pose_library(REAL_YAML_PATH)
    poses_list = list(poses_dict.values())
    
    filtered = filter_poses(poses_list, category="strength", query="")
    
    assert len(filtered) == 10
    assert filtered[0].pose_id == "downward_dog"
    assert filtered[1].pose_id == "plank_pose"

def test_filter_poses_query_warrior():
    poses_dict = load_pose_library(REAL_YAML_PATH)
    poses_list = list(poses_dict.values())
    
    filtered = filter_poses(poses_list, category="all", query="warrior")
    
    assert len(filtered) == 4
    assert filtered[0].pose_id == "warrior_two"
    assert filtered[1].pose_id == "warrior_one"

def test_filter_poses_query_whitespace():
    poses_dict = load_pose_library(REAL_YAML_PATH)
    poses_list = list(poses_dict.values())
    
    filtered = filter_poses(poses_list, category="all", query="  ")
    
    assert len(filtered) == len(poses_list)
    assert filtered == poses_list

def test_filter_poses_query_no_match():
    poses_dict = load_pose_library(REAL_YAML_PATH)
    poses_list = list(poses_dict.values())
    
    filtered = filter_poses(poses_list, category="all", query="xyzabcnomatch")
    assert len(filtered) == 0

def test_filter_poses_category_and_query():
    poses_dict = load_pose_library(REAL_YAML_PATH)
    poses_list = list(poses_dict.values())
    
    # Category "standing" plus query "chair" returns only chair_pose
    filtered = filter_poses(poses_list, category="standing", query="chair")
    assert len(filtered) == 1
    assert filtered[0].pose_id == "chair_pose"

def test_available_categories_shipped_library():
    poses_dict = load_pose_library(REAL_YAML_PATH)
    poses_list = list(poses_dict.values())
    
    cats = available_categories(poses_list)
    
    assert cats[0] == "all"
    
    # Ensure all returned categories have at least one pose
    present_in_library = {p.category for p in poses_list}
    for c in cats[1:]:
        assert c in present_in_library
        
    # Ensure they follow VALID_CATEGORIES order
    valid_iter = iter(VALID_CATEGORIES)
    for c in cats[1:]:
        while True:
            expected = next(valid_iter)
            if expected == c:
                break
            
def test_format_pose_meta():
    poses_dict = load_pose_library(REAL_YAML_PATH)
    chair = poses_dict["chair_pose"]
    assert format_pose_meta(chair) == "beginner · 0:20 · side view"

def test_get_initial_category():
    from yoga.ui.yoga_mode_window import get_initial_category
    from common.preferences import GOALS
    
    poses_dict = load_pose_library(REAL_YAML_PATH)
    poses_list = list(poses_dict.values())
    available = available_categories(poses_list)
    
    # Ensure it returns a valid category for every goal in GOALS
    for goal in GOALS:
        cat = get_initial_category(goal.key, available)
        assert cat in available
        assert cat != "all"  # Shipped library has poses for all goals
        
def test_get_initial_category_empty_fallback():
    from yoga.ui.yoga_mode_window import get_initial_category
    
    # Construct a small synthetic library for this rather than editing the real one
    class DummyPose:
        def __init__(self, cat):
            self.category = cat
    
    poses_list = [DummyPose("seated")]
    available = available_categories(poses_list)  # ["all", "seated"]
    
    # "strength" categories: ("strength", "standing", "balance")
    # None of these are in available_cats
    cat = get_initial_category("strength", available)
    assert cat == "all"
