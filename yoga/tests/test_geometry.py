import pytest
from yoga.scoring.geometry import (
    angle_at_vertex,
    angle_from_horizontal,
    torso_length,
    relative_height_check
)

def test_angle_at_vertex_right_angle():
    a = (0, 1)
    b = (0, 0)
    c = (1, 0)
    assert pytest.approx(angle_at_vertex(a, b, c)) == 90.0

def test_angle_at_vertex_straight_line():
    a = (0, 1)
    b = (0, 0)
    c = (0, -1)
    assert pytest.approx(angle_at_vertex(a, b, c)) == 180.0

def test_angle_at_vertex_degenerate_case():
    a = (0, 0) # Coincides with b
    b = (0, 0)
    c = (1, 0)
    assert angle_at_vertex(a, b, c) == 0.0

def test_angle_from_horizontal_perfectly_horizontal():
    p1 = (10, 5)
    p2 = (20, 5)
    assert pytest.approx(angle_from_horizontal(p1, p2)) == 0.0

def test_angle_from_horizontal_perfectly_vertical():
    p1 = (10, 5)
    p2 = (10, 15)
    assert pytest.approx(angle_from_horizontal(p1, p2)) == 90.0

def test_torso_length():
    mid_shoulder = (10, 10)
    mid_hip = (10, 50)
    assert pytest.approx(torso_length(mid_shoulder, mid_hip)) == 40.0
    
    mid_shoulder = (0, 0)
    mid_hip = (3, 4)
    assert pytest.approx(torso_length(mid_shoulder, mid_hip)) == 5.0

def test_relative_height_check_above_within_tolerance():
    # Image coords: y increases downward.
    # point_a is at y=10, point_b is at y=20 (a is above b)
    point_a = (5, 10)
    point_b = (5, 20)
    torso_len = 100.0
    
    # above_or_equal should pass easily
    is_valid, diff = relative_height_check(point_a, point_b, "above_or_equal", 0.05, torso_len)
    assert is_valid is True
    assert diff == 10.0

def test_relative_height_check_above_outside_tolerance():
    # point_a is at y=30, point_b is at y=20 (a is below b)
    point_a = (5, 30)
    point_b = (5, 20)
    torso_len = 100.0
    tolerance_pct = 0.05 # tolerance is 5 units
    
    # above_or_equal should fail because it's 10 units below, tolerance is only 5
    is_valid, diff = relative_height_check(point_a, point_b, "above_or_equal", tolerance_pct, torso_len)
    assert is_valid is False
    assert diff == -10.0

def test_relative_height_check_exact_boundary():
    # point_a is at y=25, point_b is at y=20 (a is below b by exactly 5 units)
    point_a = (5, 25)
    point_b = (5, 20)
    torso_len = 100.0
    tolerance_pct = 0.05 # tolerance is 5 units
    
    # The condition for 'above_or_equal' is measured_difference >= -tolerance_amount
    # Here, measured_difference = 20 - 25 = -5.
    # tolerance_amount = 0.05 * 100 = 5
    # -5 >= -5 is True, so it passes on the exact boundary
    is_valid, diff = relative_height_check(point_a, point_b, "above_or_equal", tolerance_pct, torso_len)
    assert is_valid is True
    assert diff == -5.0

def test_relative_height_check_degenerate_torso():
    point_a = (5, 10)
    point_b = (5, 20)
    torso_len = 0.0
    
    is_valid, diff = relative_height_check(point_a, point_b, "above_or_equal", 0.05, torso_len)
    assert is_valid is False
    assert diff == 0.0
