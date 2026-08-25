import pytest
from yoga.voice.throttle import SpeechThrottle

def test_fresh_throttle_speaks():
    t = SpeechThrottle()
    assert t.should_speak("First line", 0.0)

def test_empty_string_refused():
    t = SpeechThrottle()
    assert not t.should_speak("", 0.0)
    assert not t.should_speak("   ", 0.0)

def test_different_line_refused_within_min_gap():
    t = SpeechThrottle(min_gap_seconds=4.0)
    t.mark_spoken("First line", 0.0)
    # At t=2.0 (< 4.0), a different line should be refused
    assert not t.should_speak("Second line", 2.0)

def test_different_line_allowed_after_min_gap():
    t = SpeechThrottle(min_gap_seconds=4.0)
    t.mark_spoken("First line", 0.0)
    # At t=5.0 (> 4.0), a different line should be allowed
    assert t.should_speak("Second line", 5.0)

def test_same_line_refused_within_repeat_after():
    t = SpeechThrottle(min_gap_seconds=4.0, repeat_after_seconds=12.0)
    t.mark_spoken("First line", 0.0)
    # At t=5.0, min_gap has passed, but it's the SAME line and < 12.0
    assert not t.should_speak("First line", 5.0)

def test_same_line_allowed_after_repeat_after():
    t = SpeechThrottle(min_gap_seconds=4.0, repeat_after_seconds=12.0)
    t.mark_spoken("First line", 0.0)
    # At t=13.0, repeat_after has passed
    assert t.should_speak("First line", 13.0)

def test_should_speak_does_not_mutate_state():
    t = SpeechThrottle(min_gap_seconds=4.0)
    t.mark_spoken("First line", 0.0)
    
    # Check should_speak twice
    res1 = t.should_speak("Second line", 5.0) # True
    res2 = t.should_speak("Second line", 5.0) # True
    
    assert res1 is True
    assert res2 is True

def test_reset():
    t = SpeechThrottle(min_gap_seconds=4.0)
    t.mark_spoken("First line", 0.0)
    assert not t.should_speak("Second line", 1.0)
    
    t.reset()
    assert t.should_speak("Second line", 1.0)
