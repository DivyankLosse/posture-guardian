"""
Unit tests for the event emitter.
"""

import pytest
from src.events.emitter import EventEmitter, PostureAlertEvent, MESSAGES, DEFAULT_MESSAGE

def create_event(dev_type="trunk_lean", msg=""):
    return PostureAlertEvent(
        deviation_type=dev_type,
        severity=1.0,
        duration_seconds=3.0,
        timestamp=0.0,
        message=msg
    )

def test_single_callback():
    emitter = EventEmitter()
    calls = []
    
    def cb(event):
        calls.append(event)
        
    emitter.register_callback(cb)
    emitter.emit(create_event(msg="custom"))
    
    assert len(calls) == 1
    assert calls[0].message == "custom"

def test_multiple_callbacks():
    emitter = EventEmitter()
    calls1 = []
    calls2 = []
    
    emitter.register_callback(lambda e: calls1.append(e))
    emitter.register_callback(lambda e: calls2.append(e))
    
    emitter.emit(create_event(msg="test"))
    
    assert len(calls1) == 1
    assert len(calls2) == 1

def test_autofill_known_deviation():
    emitter = EventEmitter()
    calls = []
    emitter.register_callback(lambda e: calls.append(e))
    
    emitter.emit(create_event("trunk_lean", ""))
    
    assert len(calls) == 1
    assert calls[0].message == MESSAGES["trunk_lean"]

def test_autofill_unknown_deviation():
    emitter = EventEmitter()
    calls = []
    emitter.register_callback(lambda e: calls.append(e))
    
    emitter.emit(create_event("unknown_dev", ""))
    
    assert len(calls) == 1
    assert calls[0].message == DEFAULT_MESSAGE

def test_does_not_overwrite_existing_message():
    emitter = EventEmitter()
    calls = []
    emitter.register_callback(lambda e: calls.append(e))
    
    emitter.emit(create_event("trunk_lean", "Do not overwrite"))
    
    assert len(calls) == 1
    assert calls[0].message == "Do not overwrite"

def test_exception_in_callback_does_not_block_others():
    emitter = EventEmitter()
    calls = []
    
    def broken_cb(e):
        raise ValueError("I crash")
        
    def normal_cb(e):
        calls.append(e)
        
    emitter.register_callback(broken_cb)
    emitter.register_callback(normal_cb)
    
    # Should not raise exception out of emit
    emitter.emit(create_event("trunk_lean", "test"))
    
    assert len(calls) == 1

def test_unregister():
    emitter = EventEmitter()
    calls = []
    
    def cb(e):
        calls.append(e)
        
    emitter.register_callback(cb)
    emitter.emit(create_event("trunk_lean", "test1"))
    assert len(calls) == 1
    
    emitter.unregister_callback(cb)
    emitter.emit(create_event("trunk_lean", "test2"))
    assert len(calls) == 1  # Did not increase
    
    # Unregistering something not there should not crash
    def unknown_cb(e): pass
    emitter.unregister_callback(unknown_cb)
