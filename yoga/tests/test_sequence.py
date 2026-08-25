import pytest
from yoga.programmes.sequence import Sequence

def test_sequence_three_poses():
    seq = Sequence(day_index=2, pose_ids=["p1", "p2", "p3"])
    
    # Init state
    assert seq.day_index == 2
    assert seq.current_pose_id == "p1"
    assert seq.position == (1, 3)
    assert not seq.is_finished
    
    # Advance 1 -> 2
    assert seq.advance() == "p2"
    assert seq.current_pose_id == "p2"
    assert seq.position == (2, 3)
    assert not seq.is_finished
    
    # Advance 2 -> 3
    assert seq.advance() == "p3"
    assert seq.current_pose_id == "p3"
    assert seq.position == (3, 3)
    assert not seq.is_finished
    
    # Advance 3 -> None
    assert seq.advance() is None
    assert seq.current_pose_id is None
    assert seq.position == (3, 3)
    assert seq.is_finished
    
def test_sequence_empty_raises():
    with pytest.raises(ValueError, match="empty list of pose_ids"):
        Sequence(day_index=1, pose_ids=[])

def test_transition_ms():
    from yoga.programmes.sequence import transition_ms, TRANSITION_MS, TRANSITION_MS_VIEW_CHANGE
    assert transition_ms("front", "front") == TRANSITION_MS
    assert transition_ms("side", "side") == TRANSITION_MS
    assert transition_ms("front", "side") == TRANSITION_MS_VIEW_CHANGE
    assert transition_ms("side", "front") == TRANSITION_MS_VIEW_CHANGE
