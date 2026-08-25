from yoga.timing.hold_timer import HoldTimer

def test_hold_timer_fresh():
    timer = HoldTimer(hold_seconds=30.0)
    assert timer.elapsed_at(10.0) == 0.0
    assert timer.is_paused is True
    assert timer.is_complete(10.0) is False

def test_hold_timer_update_open():
    timer = HoldTimer(hold_seconds=30.0)
    timer.update(True, 100.0)
    assert timer.elapsed_at(103.0) == 3.0
    assert timer.is_paused is False

def test_hold_timer_pausing_and_resuming():
    timer = HoldTimer(hold_seconds=30.0)
    timer.update(True, 100.0)
    timer.update(False, 103.0) # Banked 3.0
    assert timer.is_paused is True
    timer.update(True, 110.0)  # Starts new segment
    assert timer.elapsed_at(112.0) == 5.0 # 3.0 + 2.0
    assert timer.is_paused is False

def test_hold_timer_elapsed_at_paused():
    timer = HoldTimer(hold_seconds=30.0)
    timer.update(True, 100.0)
    timer.update(False, 105.0) # Banked 5.0
    
    # Still paused, time passes but elapsed doesn't grow
    assert timer.elapsed_at(200.0) == 5.0
    assert timer.is_paused is True

def test_hold_timer_is_complete():
    timer = HoldTimer(hold_seconds=10.0)
    timer.update(True, 100.0)
    assert timer.is_complete(109.9) is False
    assert timer.is_complete(110.0) is True
    assert timer.is_complete(110.1) is True

def test_hold_timer_reset():
    timer = HoldTimer(hold_seconds=10.0)
    timer.update(True, 100.0)
    assert timer.elapsed_at(105.0) == 5.0
    
    timer.reset()
    assert timer.elapsed_at(105.0) == 0.0
    assert timer.is_paused is True
