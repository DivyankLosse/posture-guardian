import json
import pytest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dataclasses import asdict

from yoga.history.practice_log import PracticeRecord, append_record, read_records, summarize

def create_record(ts, pose="pose1", seconds=30.0, target=60.0, completed=False):
    return PracticeRecord(
        timestamp=ts,
        pose_id=pose,
        display_name="Test Pose",
        held_seconds=seconds,
        target_seconds=target,
        completed=completed
    )

def test_round_trip(tmp_path):
    log_path = tmp_path / "log.jsonl"
    r = PracticeRecord(
        timestamp="2026-08-18T14:03:11+00:00",
        pose_id="downward_dog",
        display_name="Downward Dog",
        held_seconds=15.5,
        target_seconds=30.0,
        completed=False
    )
    append_record(r, path=log_path)
    records = read_records(path=log_path)
    assert len(records) == 1
    rec = records[0]
    assert rec.timestamp == "2026-08-18T14:03:11+00:00"
    assert rec.pose_id == "downward_dog"
    assert rec.display_name == "Downward Dog"
    assert rec.held_seconds == 15.5
    assert type(rec.held_seconds) is float
    assert rec.target_seconds == 30.0
    assert rec.completed is False

def test_preserves_order(tmp_path):
    log_path = tmp_path / "log.jsonl"
    for i in range(3):
        r = create_record(f"2026-08-18T14:03:1{i}+00:00")
        append_record(r, path=log_path)
    records = read_records(path=log_path)
    assert len(records) == 3
    assert records[0].timestamp == "2026-08-18T14:03:10+00:00"
    assert records[1].timestamp == "2026-08-18T14:03:11+00:00"
    assert records[2].timestamp == "2026-08-18T14:03:12+00:00"

def test_read_nonexistent(tmp_path):
    records = read_records(path=tmp_path / "missing.jsonl")
    assert records == []

def test_skip_garbage_line(tmp_path):
    log_path = tmp_path / "log.jsonl"
    r1 = create_record("2026-08-18T14:03:11+00:00")
    r2 = create_record("2026-08-18T14:03:12+00:00")
    append_record(r1, path=log_path)
    with log_path.open("a", encoding="utf-8") as f:
        f.write("this is just garbage\n")
    append_record(r2, path=log_path)
    
    records = read_records(path=log_path)
    assert len(records) == 2
    assert records[0].timestamp == r1.timestamp
    assert records[1].timestamp == r2.timestamp

def test_skip_truncated_line(tmp_path):
    log_path = tmp_path / "log.jsonl"
    r = create_record("2026-08-18T14:03:11+00:00")
    append_record(r, path=log_path)
    with log_path.open("a", encoding="utf-8") as f:
        f.write('{"timestamp": "2026')
        
    records = read_records(path=log_path)
    assert len(records) == 1
    assert records[0].timestamp == r.timestamp

def test_unknown_key_ignored(tmp_path):
    log_path = tmp_path / "log.jsonl"
    r = create_record("2026-08-18T14:03:11+00:00")
    d = asdict(r)
    d["some_future_key"] = 42
    with log_path.open("a", encoding="utf-8") as f:
        json.dump(d, f)
        f.write("\n")
        
    records = read_records(path=log_path)
    assert len(records) == 1
    assert records[0].timestamp == r.timestamp
    assert not hasattr(records[0], "some_future_key")

def test_append_unwritable_does_not_raise(tmp_path):
    log_dir = tmp_path / "readonly_dir"
    log_dir.mkdir()
    r = create_record("2026-08-18T14:03:11+00:00")
    append_record(r, path=log_dir)

def test_summarize_window():
    now = datetime(2026, 8, 20, tzinfo=timezone.utc)
    records = [
        create_record((now - timedelta(days=9)).isoformat(), seconds=10.0),
        create_record((now - timedelta(days=8)).isoformat(), seconds=10.0),
        create_record((now - timedelta(days=6)).isoformat(), seconds=10.0),
        create_record((now - timedelta(days=1)).isoformat(), seconds=10.0),
    ]
    summary = summarize(records, now=now, days=7)
    assert summary.session_count == 2
    assert summary.total_held_seconds == 20.0


def test_old_practice_log_loads_without_session_fields_and_new_fields_round_trip(tmp_path):
    """Old practice logs lacking session_id/started_at/ended_at still load cleanly,
    and new records preserve those fields."""
    log_path = tmp_path / "practice_log.jsonl"
    old_line = {
        "timestamp": "2026-08-18T14:03:11+00:00",
        "pose_id": "tree_pose",
        "display_name": "Tree Pose",
        "held_seconds": 25.0,
        "target_seconds": 30.0,
        "completed": False,
    }
    with log_path.open("w", encoding="utf-8") as f:
        json.dump(old_line, f)
        f.write("\n")

    new_rec = PracticeRecord(
        timestamp="2026-08-19T10:00:00+00:00",
        pose_id="warrior_ii",
        display_name="Warrior II",
        held_seconds=30.0,
        target_seconds=30.0,
        completed=True,
        session_id="sess-abc-123",
        started_at="2026-08-19T09:59:00+00:00",
        ended_at="2026-08-19T10:00:00+00:00",
    )
    append_record(new_rec, path=log_path)

    records = read_records(path=log_path)
    assert len(records) == 2
    assert records[0].session_id is None
    assert records[0].started_at is None
    assert records[0].ended_at is None
    assert records[1].session_id == "sess-abc-123"
    assert records[1].started_at == "2026-08-19T09:59:00+00:00"
    assert records[1].ended_at == "2026-08-19T10:00:00+00:00"


def test_practice_record_mode_camera_and_timer(tmp_path):
    """Item 6: mode defaults to 'camera' for old logs, supports 'timer', and timer
    sessions must never claim correct form (held_seconds > 0)."""
    log_path = tmp_path / "practice_log.jsonl"
    old_line = {
        "timestamp": "2026-08-18T14:03:11+00:00",
        "pose_id": "tree_pose",
        "display_name": "Tree Pose",
        "held_seconds": 25.0,
        "target_seconds": 30.0,
        "completed": False,
    }
    with log_path.open("w", encoding="utf-8") as f:
        json.dump(old_line, f)
        f.write("\n")

    timer_rec = PracticeRecord(
        timestamp="2026-08-19T10:00:00+00:00",
        pose_id="tree_pose",
        display_name="Tree Pose",
        held_seconds=0.0,
        target_seconds=30.0,
        completed=False,
        mode="timer",
    )
    append_record(timer_rec, path=log_path)

    records = read_records(path=log_path)
    assert len(records) == 2
    assert records[0].mode == "camera"
    assert records[1].mode == "timer"

    with pytest.raises(ValueError, match="Timer sessions"):
        PracticeRecord(
            timestamp="2026-08-19T10:05:00+00:00",
            pose_id="tree_pose",
            display_name="Tree Pose",
            held_seconds=10.0,
            target_seconds=30.0,
            completed=False,
            mode="timer",
        )

def test_summarize_days_practised():
    now = datetime(2026, 8, 20, tzinfo=timezone.utc)
    ts1 = "2026-08-15T10:00:00+00:00"
    ts2 = "2026-08-15T16:00:00+00:00"
    ts3 = "2026-08-18T10:00:00+00:00"
    records = [
        create_record(ts1),
        create_record(ts2),
        create_record(ts3),
    ]
    summary = summarize(records, now=now, days=7)
    assert summary.days_practised == 2

def test_summarize_per_pose():
    now = datetime(2026, 8, 20, tzinfo=timezone.utc)
    records = [
        create_record("2026-08-18T10:00:00+00:00", pose="p1", seconds=20.0),
        create_record("2026-08-18T11:00:00+00:00", pose="p1", seconds=40.0),
        create_record("2026-08-18T12:00:00+00:00", pose="p1", seconds=30.0),
        create_record("2026-08-18T13:00:00+00:00", pose="p2", seconds=15.0),
    ]
    summary = summarize(records, now=now, days=7)
    assert summary.per_pose["p1"]["count"] == 3
    assert summary.per_pose["p1"]["best_held_seconds"] == 40.0
    assert summary.per_pose["p2"]["count"] == 1
    assert summary.per_pose["p2"]["best_held_seconds"] == 15.0

def test_summarize_empty():
    now = datetime(2026, 8, 20, tzinfo=timezone.utc)
    summary = summarize([], now=now, days=7)
    assert summary.session_count == 0
    assert summary.total_held_seconds == 0.0
    assert summary.completed_count == 0
    assert summary.days_practised == 0
    assert summary.per_pose == {}

def test_summarize_unparseable_timestamp():
    now = datetime(2026, 8, 20, tzinfo=timezone.utc)
    records = [
        create_record("2026-08-18T10:00:00+00:00", seconds=10.0),
        create_record("not-a-timestamp", seconds=20.0),
    ]
    summary = summarize(records, now=now, days=7)
    assert summary.session_count == 1
    assert summary.total_held_seconds == 10.0
