import pytest
from client.main import widget_status_text

def test_widget_status_text_learning():
    headline, sub = widget_status_text("learning", None)
    assert headline == "Learning how you sit"
    assert sub == "Sit the way you normally do for a few seconds."

def test_widget_status_text_good():
    headline, sub = widget_status_text("good", None)
    assert headline == "Sitting well"
    assert sub == "I'll speak up if that changes."

def test_widget_status_text_slipping():
    # test specific deviation
    headline, sub = widget_status_text("slipping", "forward_head")
    assert headline == "Your head has drifted forward"
    assert sub == "Straighten up in the next few seconds and nothing happens."

    # test unknown deviation
    headline, sub = widget_status_text("slipping", "something_unknown")
    assert headline == "Your posture has slipped"

    # test None deviation
    headline, sub = widget_status_text("slipping", None)
    assert headline == "Your posture has slipped"

def test_widget_status_text_alerting():
    headline, sub = widget_status_text("alerting", "slouch")
    assert headline == "You're slouching"
    assert sub == "This has been going on a while now."

def test_widget_status_text_paused():
    headline, sub = widget_status_text("paused", None)
    assert headline == "Paused"
    assert sub == "I'm not watching right now."

def test_widget_status_text_cant_see():
    headline, sub = widget_status_text("cant_see", None)
    assert headline == "I can't see you"
    assert sub == "Move back into view of the camera."

def test_widget_status_text_unknown_state():
    # Unknown state does not raise, just falls back to something or generic
    headline, sub = widget_status_text("unknown_state", None)
    assert isinstance(headline, str)
    assert isinstance(sub, str)

def test_all_deviation_types():
    phrases = {
        "lateral_head_tilt": "Your head is tilted to one side",
        "shoulder_tilt": "One shoulder is higher than the other",
        "trunk_lean": "You're leaning to one side",
        "forward_head": "Your head has drifted forward",
        "slouch": "You're slouching",
    }
    for dev, expected in phrases.items():
        headline, _ = widget_status_text("slipping", dev)
        assert headline == expected
